"""Readers of the records that the benchmarks of the repository write under benchmarks/results/.

Each reader turns one kind of record into values under the keys that tools/results.py uses for a
table cell or a mark of a chart. Several records of one kind (repeats of a run) give the median.

Which record feeds which block of the results chapter:

    links/<host>_link_baseline*.json             link_baseline.py R1      (run R1)
    fabric/<host>_libfabric_vs_libibverbs*.json  notebook 03      E1, E2, E4 (run R2)
    fabric/<host>_hol_blocking*.json             notebook 01      E3      (run R2)
    fabric/<host>_completion_signaling*.json     notebook 02      E5      (run R2)
    fabric/*.json with "tool": "blob_bench"      blob_bench.py    E6      (run R5)
    local_gpu/<host>_local_gpu*.json             notebook 08      E7      (run R6)
    vllm_disagg/<host>_ttft_<setup>*.json        notebook 06      E8      (run R7)

For E8 the record holds the time to first token, the prefill time that the proxy saw and the
inter-token latency. The first decode step is taken as the inter-token latency and the transfer
term as the remainder.

A record is refused, with the reason kept in Source.refused, when

  - it says that it is simulated;
  - a notebook wrote it in local mode: under the rules for results a run on a development machine
    is a smoke test and not data;
  - its host is not listed in data/hosts.json. That file maps the host name in a record to the
    server number of the thesis (1 and 2 are the lab pair, 3 and 4 the home pair), and the
    direction of a run follows from it: the host that wrote the record ran the client. A record
    from a machine that is not one of the four servers is therefore never taken for one of them.
"""
from __future__ import annotations

import json
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

STACK_OF = {"libibverbs RC (native)": "verbs", "libfabric verbs MSG": "fi-msg", "libfabric verbs;ofi_rxm RDM": "fi-rxm"}
SETUP_OF = {"single": "single", "scuffed-fabric-verbs": "verbs", "scuffed-tcp": "tcp", "nixl": "nixl-ucx", "nixl-libfabric": "nixl-fi"}
PEER = {1: 2, 2: 1, 3: 4, 4: 3}
LINKS = {"tcp": "lab", "rxe1500": "lab", "rxe9000": "lab", "3to4": "home", "4to3": "home"}


def read_hosts(thesis: Path) -> Dict[str, int]:
    """Host name to server number, from data/hosts.json. Keys that start with an underscore are comments."""
    p = thesis / "data" / "hosts.json"
    if not p.exists():
        return {}
    return {k: int(v) for k, v in json.loads(p.read_text(encoding="utf-8")).items() if not k.startswith("_")}


class _Acc:
    """Collects the values of every key over the records of one kind and gives their medians."""

    def __init__(self) -> None:
        self.v: Dict[Tuple[str, str], List[float]] = defaultdict(list)

    def add(self, tb: str, key: str, value: Optional[float]) -> None:
        if value is not None and value == value:
            self.v[(tb, key)].append(float(value))

    def into(self, measured: Dict[str, Dict[str, float]]) -> None:
        for (tb, key), vals in self.v.items():
            measured[tb][key] = statistics.median(vals)


def _refusal(d: dict, notebook: bool) -> Optional[str]:
    if d.get("simulated") or str(d.get("mode", "")).lower() == "simulated":
        return "says that it is simulated"
    if notebook and d.get("mode") != "cluster":
        return f"written in {d.get('mode', 'an unknown')} mode, which is a smoke test"
    return None


def load_measured(S, results: Path, hosts: Optional[Dict[str, int]] = None) -> None:
    thesis = Path(__file__).resolve().parent.parent
    hosts = read_hosts(thesis) if hosts is None else hosts
    acc = _Acc()

    def name(p: Path) -> str:
        return str(p.relative_to(results))

    def files(sub: str, pattern: str) -> List[Path]:
        d = results / sub
        return sorted(d.glob(pattern)) if d.is_dir() else []

    def read(p: Path, notebook: bool) -> Optional[dict]:
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            S.refused.append(f"{name(p)}: not readable ({e})")
            return None
        why = _refusal(d, notebook) if isinstance(d, dict) else "not a record"
        if why:
            S.refused.append(f"{name(p)}: {why}")
            return None
        return d

    def server(p: Path, d: dict, only: Tuple[int, ...] = (1, 2, 3, 4)) -> Optional[int]:
        """The server number of the host that wrote the record, or None with the reason kept."""
        host = d.get("host", "")
        n = hosts.get(host)
        if n is None:
            S.refused.append(f"{name(p)}: host '{host}' is not in thesis/data/hosts.json")
            return None
        if n not in only:
            S.refused.append(f"{name(p)}: written on server {n}, and this run is made on servers {' and '.join(map(str, only))}")
            return None
        return n

    def where(p: Path, d: dict) -> Optional[Tuple[str, str]]:
        """(pair, direction) of a record: the host that wrote it ran the client."""
        n = server(p, d)
        return None if n is None else (("lab" if n in (1, 2) else "home"), f"{n}to{PEER[n]}")

    def used(block: str, p: Path) -> None:
        S.files.setdefault(block, []).append(str(p.relative_to(results.parent.parent)))

    # ---- link_baseline.py: perftest and a TCP reference on each link (R1)
    for p in files("links", "*_link_baseline*.json"):
        d = read(p, False)
        if not d:
            continue
        if d.get("tool") != "link_baseline":
            S.refused.append(f"{name(p)}: not written by link_baseline.py")
            continue
        got = False
        for r in d.get("rows", []):
            tb = LINKS.get(r.get("link"))
            if tb is None:
                continue
            for q in ("bw", "lat50", "lat99", "cpu"):
                acc.add(tb, f"R1|{tb}|{r['link']}|{q}", r.get(q))
            got = True
        if got:
            used("R1", p)

    # ---- notebook 01: head-of-line blocking (E3)
    for p in files("fabric", "*_hol_blocking*.json"):
        d = read(p, True)
        at = where(p, d) if d else None
        if not at:
            continue
        tb, dn = at
        got = False
        for r in d.get("rows", []):
            if r.get("error") or r.get("hot_p99_us") is None:
                continue
            stack = STACK_OF.get(str(r.get("label", "")).split(" | ")[0])
            if stack is None:
                continue
            ep = "1ep" if r.get("single_ep") else "2ep"
            cold = int(r["cold_size"]) if r.get("cold_on") else "off"
            k = f"E3|{dn}|{stack}|{ep}|{int(r['hot_size'])}|{cold}"
            acc.add(tb, k + "|p50", r.get("hot_p50_us"))
            acc.add(tb, k + "|p99", r.get("hot_p99_us"))
            if r.get("cold_on"):
                acc.add(tb, k + "|MBps", r.get("cold_MBps"))
            got = True
        if got:
            used("E3", p)

    # ---- notebook 02: completion signals (E5)
    for p in files("fabric", "*_completion_signaling*.json"):
        d = read(p, True)
        at = where(p, d) if d else None
        if not at:
            continue
        tb, dn = at
        got = False
        for r in d.get("rows", []):
            stack = STACK_OF.get(r.get("label", ""))
            if stack is None or r.get("p50_us") is None:
                continue
            k = f"E5|{dn}|{stack}|{r.get('mech')}|{int(r['size'])}"
            for q, f in (("p50", "p50_us"), ("p99", "p99_us"), ("p999", "p999_us"), ("instr", "post_instructions_mean")):
                acc.add(tb, f"{k}|{q}", r.get(f))
            got = True
        if got:
            used("E5", p)

    # ---- notebook 03: latency and bandwidth by stack, the configuration matrix (E1, E2, E4)
    for p in files("fabric", "*_libfabric_vs_libibverbs*.json"):
        d = read(p, True)
        at = where(p, d) if d else None
        if not at:
            continue
        tb, dn = at
        got = {"E1": False, "E2": False, "E4": False}
        for r in d.get("latency", []):
            stack = STACK_OF.get(r.get("label", ""))
            if stack and r.get("p50_us") is not None:
                acc.add(tb, f"E1|{dn}|{stack}|{int(r['size'])}|p50", r.get("p50_us"))
                acc.add(tb, f"E1|{dn}|{stack}|{int(r['size'])}|p99", r.get("p99_us"))
                got["E1"] = True
        for r in d.get("bandwidth", []):
            stack = STACK_OF.get(r.get("label", ""))
            if stack and r.get("MBps") is not None:
                wait = "wait" if r.get("cold_wait") else "poll"
                acc.add(tb, f"E2|{dn}|{stack}|{wait}|{int(r['size'])}|MBps", r.get("MBps"))
                acc.add(tb, f"E2|{dn}|{stack}|{wait}|{int(r['size'])}|cpu", r.get("cpu_pct"))
                got["E2"] = True
        for r in d.get("matrix", []):
            if r.get("error") or r.get("hot_p99_us") is None:
                continue
            k = f"E4|{dn}|{r.get('label')}"
            acc.add(tb, f"{k}|{'on' if r.get('cold_on') else 'off'}|p99", r.get("hot_p99_us"))
            if r.get("cold_on"):
                acc.add(tb, f"{k}|MBps", r.get("cold_MBps"))
            got["E4"] = True
        for b, ok in got.items():
            if ok:
                used(b, p)

    # ---- blob_bench.py: the blob channel against TCP (E6), between the servers of the lab pair
    for p in files("fabric", "*.json"):
        try:
            head = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(head, dict) or head.get("tool") != "blob_bench":
            continue
        d = read(p, False)
        if not d or server(p, d, only=(1, 2)) is None:
            continue
        kind = "tcp" if d.get("transport") == "tcp" else ("verbs" if str(d.get("provider", "")).startswith("verbs") else "fabric-tcp")
        for r in d.get("results", []):
            acc.add("lab", f"E6|{kind}|{int(r['blob_bytes'])}|ms", None if r.get("p50_us") is None else r["p50_us"] / 1e3)
        used("E6", p)

    # ---- notebook 08: the split engine on one GPU (E7)
    for p in files("local_gpu", "*_local_gpu*.json"):
        d = read(p, False)
        if not d:
            continue
        if d.get("mode") != "gpu":
            S.refused.append(f"{name(p)}: written in {d.get('mode')} mode, without a GPU")
            continue
        n = server(p, d)
        if n is None:
            continue
        srv, tb = f"server{n}", ("lab" if n in (1, 2) else "home")
        serve = d.get("serve", {})
        got = False
        for run in serve.get("runs", []):
            label = str(run.get("label", ""))
            if label.startswith("nixl") and label != "nixl-ucx":
                continue                # the table has one row for the engine's connector: its UCX back end
            setup = "single" if label.startswith("single") else "nixl" if label.startswith("nixl") else "quant" if "quant" in label else "raw"
            for r in run.get("results", []):
                acc.add(tb, f"E7|{srv}|{setup}|{int(r['prompt_len'])}", r.get("ttft_p50_ms"))
                acc.add(tb, f"E7|{srv}|{setup}|{int(r['prompt_len'])}|itl", r.get("itl_p50_ms"))
                got = True
        match = serve.get("greedy_match")
        if match:
            acc.add(tb, f"E7|{srv}|agree", 100.0 * sum(bool(x) for x in match) / len(match))
        if got:
            used("E7", p)
        else:
            S.refused.append(f"{name(p)}: holds no sweep of the time to first token")

    # ---- notebook 06: time to first token across the lab pair (E8)
    for p in files("vllm_disagg", "*_ttft_*.json"):
        d = read(p, True)
        if not d or server(p, d, only=(1, 2)) is None:
            continue
        setup = SETUP_OF.get(str(d.get("label", "")))
        if setup is None:
            continue
        for r in d.get("results", []):
            n = int(r["prompt_len"])
            acc.add("lab", f"E8|1to2|{setup}|{n}", r.get("ttft_p50_ms"))
            acc.add("lab", f"E8|1to2|{setup}|{n}|itl", r.get("itl_p50_ms"))
            if setup == "verbs":
                acc.add("lab", f"E8|1to2|verbs|{n}|prefill", r.get("proxy_prefill_p50_ms"))
        used("E8", p)

    acc.into(S.measured)
    # The three terms of the time to first token (E8). The proxy records the prefill time. The first decode step is
    # taken as the inter-token latency of the same setup, and the transfer term is what remains of the time to first
    # token. These are differences of medians, which the text of the section states.
    lab = S.measured["lab"]
    for k in [k for k in lab if k.startswith("E8|1to2|verbs|") and k.endswith("|prefill")]:
        base = k[:-len("|prefill")]
        first, itl = lab.get(base), lab.get(base + "|itl")
        if first is not None and itl is not None:
            lab[base + "|first_decode"] = itl
            lab[base + "|transfer"] = first - lab[k] - itl
    # the penalty of E3 and E4: the loaded 99th percentile over the unloaded one
    for tb, cells in S.measured.items():
        for k in [k for k in cells if k.startswith("E3|") and k.endswith("|p99") and "|off|" not in k]:
            base = "|".join(k.split("|")[:5] + ["off", "p99"])
            if cells.get(base):
                cells[k[:-4] + "|pen"] = cells[k] / cells[base]
        for k in [k for k in cells if k.startswith("E4|") and k.endswith("|on|p99")]:
            base = k[:-len("|on|p99")] + "|off|p99"
            if cells.get(base):
                cells[k[:-len("|on|p99")] + "|pen"] = cells[k] / cells[base]
