#!/usr/bin/env python3
"""
Expected values for the outstanding runs: Granite 3.3 2B on servers 3 and 4.

    python -m benchmarks.expected.expected                 # writes EXPECTED.md and expected.json here
    python -m benchmarks.expected.expected --samples 400 --trace <dir with the two files of kv_trace>

Three kinds of numbers come out, and the report keeps them apart:

  exact      sizes, chunks, writes and registered memory. They follow from the shape of the model and
             from constants that this script reads out of the code of the repository.
  modeled    times. A discrete-event model of the connector path (sim.py) is run with a rate for
             every copy step. A rate comes from profiles/<server>.measured.json when calibrate.py has
             been run on that server. Until then it is an assumption with a range, and the report
             gives the median with the 10th and 90th percentile over draws from the ranges.
  left open  what depends on the scheduling inside a network card or a kernel. For E3 the report gives
             the arithmetic of one queue and what would count as a deviation from it.

Nothing here is a measurement of the testbed, and a value from here does not go into a results
table of the thesis.
"""

from __future__ import annotations

import argparse
import inspect
import json
import math
import random
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from benchmarks.expected.sim import Host, Link, simulate  # noqa: E402

PROMPTS = (128, 512, 1024, 2048, 4096)
BLOCK = 16
LAYER_NAME = "model.layers.39.self_attn.attn"
KEY_BYTES = 36 + 1 + len(LAYER_NAME)          # "<uuid4>/<layer name>", as core.py builds the key

MODEL = {"name": "ibm-granite/granite-3.3-2b-instruct", "layers": 40, "kv_heads": 8, "head_dim": 64,
         "hidden": 2048, "heads": 32, "mlp": 8192, "vocab": 49155, "dtype_bytes": 2}

Tri = Tuple[float, float, float]              # (low, middle, high) of an assumption

# Per server: the host steps are the reference profile times host_scale; the device steps and the
# compute are assumed directly. (fixed microseconds, bytes per second), each as (low, middle, high).
SERVERS: Dict[str, Dict[str, Any]] = {
    "server3": {"label": "server 3 (Ryzen 9 7950X, RTX 5070 Ti)", "gpu": "RTX 5070 Ti", "gpu_bytes": 16 * 2**30,
                "cores": 16, "host_scale": (0.8, 1.2, 2.0),
                "gather": ((30, 60, 150), (100e9, 250e9, 500e9)),
                "copy_out": ((30, 50, 150), (3e9, 6e9, 12e9)),
                "scatter": ((40, 80, 250), (3.5e9, 7e9, 14e9)),
                "flops": (40e12, 80e12, 140e12), "decode_ms": (7, 12, 25)},
    "server4": {"label": "server 4 (Xeon E5-2697A v4, Tesla V100)", "gpu": "Tesla V100", "gpu_bytes": 32 * 2**30,
                "cores": 16, "host_scale": (0.3, 0.45, 0.8),
                "gather": ((40, 80, 200), (60e9, 150e9, 300e9)),
                "copy_out": ((30, 60, 150), (1.5e9, 3e9, 6e9)),
                "scatter": ((50, 100, 250), (1.8e9, 3.5e9, 7e9)),
                "flops": (25e12, 45e12, 75e12), "decode_ms": (9, 16, 30)},
}
COMMON: Dict[str, Tri] = {
    "contention": (1.0, 1.2, 1.6),            # host copies run at 1/contention of their rate when threads copy at once
    "layer_fixed_ms": (0.12, 0.25, 0.5),      # per layer of the forward pass, independent of the prompt
    "tail_ms": (1.5, 3.0, 8.0),               # after the last layer: head, sampling, scheduler
    "request_ms": (2.0, 4.0, 10.0),           # an engine taking a request and returning the first chunk
    "handover_ms": (2.0, 4.0, 10.0),          # prefill response, proxy, decode request, until the load starts
    "prod_overhead_us": (80, 150, 300),       # interpreter per layer on the prefill side
    "cons_overhead_us": (50, 100, 250),       # interpreter per layer on the decode side
    "chunk_overhead_us": (15, 30, 80),        # interpreter per chunk, on the sending and on the receiving side
}
LINKS: Dict[str, Dict[str, Any]] = {
    "verbs": {"label": "connector over libfabric verbs (RoCEv2, 100 GbE)", "kind": "rdma", "bits": (100e9, 100e9, 100e9),
              "tcp": None, "mtu": 4096, "hot_us": (3.0, 8.0, 20.0)},
    "tcp": {"label": "connector over TCP (100 GbE)", "kind": "tcp", "bits": (100e9, 100e9, 100e9),
            "tcp": (1.0e9, 2.0e9, 4.0e9), "hot_us": (15.0, 30.0, 80.0)},
    "local": {"label": "connector over TCP inside one machine", "kind": "tcp", "bits": (1e15, 1e15, 1e15),
              "tcp": None, "hot_us": (10.0, 20.0, 60.0)},
}
HOST_STEPS = ("pack", "stage", "consume", "finalize", "unpack")
DEV_STEPS = ("gather", "copy_out", "scatter")


def params_of(m: Dict[str, Any]) -> Tuple[int, int]:
    """(parameters of one layer, parameters of the model) from the configuration of the model."""
    d, kv = m["hidden"], m["kv_heads"] * m["head_dim"]
    layer = 2 * d * d + 2 * d * kv + 3 * d * m["mlp"] + 2 * d
    return layer, m["layers"] * layer + m["vocab"] * d + d


def layer_us(m: Dict[str, Any], n: int, flops: float, fixed_ms: float) -> float:
    """Time of one layer of the prefill pass for n tokens: operations over an effective rate, plus a fixed part."""
    layer, _total = params_of(m)
    ops = 2.0 * layer * n + 4.0 * n * n * m["heads"] * m["head_dim"]
    return ops / flops * 1e6 + fixed_ms * 1e3


# ------------------------------------------------------------------ exact

def facts(m: Dict[str, Any]) -> Dict[str, Any]:
    from middleware.fabric import pool
    from middleware.vllm_plugin.kv_codec import decode_kv, encode_kv
    sig = inspect.signature(pool.FabricBlobChannel.__init__).parameters
    nslots, slot = sig["nslots"].default, sig["slot_bytes"].default
    psig = inspect.signature(pool.FabricPool.__init__).parameters
    rx_depth, rx_slot = psig["rx_depth"].default, psig["rx_slot_bytes"].default
    cap = slot - pool._HDR_BYTES - KEY_BYTES
    L = m["layers"]
    out: Dict[str, Any] = {"nslots": nslots, "slot_bytes": slot, "slot_header": pool._HDR_BYTES, "key_bytes": KEY_BYTES,
                           "cap": cap, "registered_bytes": (2 * nslots * (slot >> 20) + 1) * 2**20 + sum(rx_depth) * rx_slot,
                           "per_token_bytes": L * 2 * m["kv_heads"] * m["head_dim"] * m["dtype_bytes"], "prompts": {}}
    for n in PROMPTS:
        nb = -(-n // BLOCK)
        shape = (2, nb, BLOCK, m["kv_heads"], m["head_dim"])
        payload = int(np.prod(shape)) * m["dtype_bytes"]
        blob = len(encode_kv(np.zeros(shape, np.float16), layer=LAYER_NAME, axis=1, block_size=BLOCK, num_tokens=n))
        chunks = -(-blob // cap)
        out["prompts"][n] = {"blocks": nb, "payload": payload, "blob": blob, "chunks": chunks, "cache": L * payload,
                             "wire_bytes": L * (blob + chunks * (pool._HDR_BYTES + KEY_BYTES)),
                             "data_writes": L * chunks + 1, "credit_writes": L * chunks + 1}
    # the quantizer codec: its size is exact, its time is measured on the machine that runs this script
    n = 512
    nb = n // BLOCK
    x = np.random.default_rng(0).standard_normal((2, nb, BLOCK, m["kv_heads"], m["head_dim"])).astype(np.float16)
    kw = dict(layer=LAYER_NAME, axis=1, block_size=BLOCK, num_tokens=n, codec="scuffedquant")
    encode_kv(x, **kw)                                         # the first call builds the rotation and the codebook
    t = time.perf_counter()
    q = encode_kv(x, **kw)
    t_enc = time.perf_counter() - t
    t = time.perf_counter()
    decode_kv(q)
    t_dec = time.perf_counter() - t
    vec = 2 * nb * BLOCK * m["kv_heads"]
    hl = int.from_bytes(q[4:8], "big")
    out["quant"] = {"bytes_per_vector": (len(q) - 8 - hl) / vec, "vectors_per_token_per_layer": 2 * m["kv_heads"],
                    "encode_us_per_vector_here": t_enc / vec * 1e6, "decode_us_per_vector_here": t_dec / vec * 1e6}
    return out


# ------------------------------------------------------------------ assumptions and draws

def pick(rng: Optional[random.Random], t: Tri) -> float:
    lo, mid, hi = t
    if rng is None or lo == hi:
        return float(mid)
    return math.exp(rng.uniform(math.log(lo), math.log(hi)))


def draw(rng: Optional[random.Random]) -> Dict[str, Any]:
    """One set of values for every assumption; the middle of every range when rng is None."""
    p: Dict[str, Any] = {"common": {k: pick(rng, v) for k, v in COMMON.items()}}
    for name, s in SERVERS.items():
        p[name] = {"host_scale": pick(rng, s["host_scale"]), "flops": pick(rng, s["flops"]),
                   "decode_ms": pick(rng, s["decode_ms"])}
        for st in DEV_STEPS:
            p[name][st] = (pick(rng, s[st][0]), pick(rng, s[st][1]))
    for name, l in LINKS.items():
        p[name] = {"bits": pick(rng, l["bits"]), "hot_us": pick(rng, l["hot_us"]),
                   "tcp": pick(rng, l["tcp"]) if l.get("tcp") else None}
    return p


class World:
    def __init__(self, m: Dict[str, Any], fx: Dict[str, Any], ref: Dict[str, Any], measured: Dict[str, Any]):
        self.m, self.fx, self.measured = m, fx, measured
        self.ref = {k: (float(v["fixed_us"]), float(v["bytes_per_s"])) for k, v in ref["steps"].items()}
        self.ref_tcp = float(ref.get("tcp_loopback_bytes_per_s") or 2.5e9)

    def host(self, name: str, p: Dict[str, Any]) -> Host:
        if name in self.measured:
            return Host.from_profile(self.measured[name], SERVERS[name]["cores"])
        sc = p[name]["host_scale"] / p["common"]["contention"]
        steps = {k: (self.ref[k][0], self.ref[k][1] * sc) for k in HOST_STEPS}
        for k in DEV_STEPS:
            steps[k] = p[name][k]
        return Host(steps, SERVERS[name]["cores"], True)

    def link(self, key: str, p: Dict[str, Any], server: Optional[str] = None) -> Link:
        l = LINKS[key]
        tcp = p[key]["tcp"] or 2.5e9
        if key == "local":                                     # inside one machine: its own loopback rate
            tcp = self.ref_tcp * (p[server]["host_scale"] if server else 1.0)
        return Link(kind=l["kind"], bits_per_s=p[key]["bits"], mtu=l.get("mtu", 4096), hot_latency_us=p[key]["hot_us"],
                    tcp_bytes_per_s=tcp)

    def _sim(self, n: int, prod: str, cons: str, link: str, p: Dict[str, Any], **kw: Any):
        f, c = self.fx, p["common"]
        return simulate(f["prompts"][n]["blob"], self.m["layers"], self.host(prod, p), self.host(cons, p),
                        self.link(link, p, prod), chunk_cap=f["cap"], nslots=f["nslots"], slot_header=f["slot_header"],
                        key_bytes=f["key_bytes"], payload_bytes=f["prompts"][n]["payload"],
                        prod_layer_overhead_us=c["prod_overhead_us"], cons_layer_overhead_us=c["cons_overhead_us"],
                        chunk_overhead_us=c["chunk_overhead_us"], same_host=(prod == cons), **kw)

    def harness(self, n: int, prod: str, cons: str, link: str, p: Dict[str, Any]) -> Dict[str, float]:
        """What kv_trace.py and loopback.py report with the caches on the GPUs: no forward pass between the layers."""
        r = self._sim(n, prod, cons, link, p)
        out = {"push": r.push_us / 1e3, "load": r.load_end_us / 1e3, "staged": r.last_staged_us / 1e3}
        out.update({"busy_" + k: v / 1e3 for k, v in r.busy.items()})
        return out

    def serving(self, n: int, prod: str, cons: str, link: str, p: Dict[str, Any]) -> Dict[str, float]:
        """What run_ttft_sweep.py reports: time to first token, and its terms as the thesis divides them."""
        c, L = p["common"], self.m["layers"]
        lu = layer_us(self.m, n, p[prod]["flops"], c["layer_fixed_ms"])
        r = self._sim(n, prod, cons, link, p, layer_us=lu, tail_us=c["tail_ms"] * 1e3, load_after_prefill=True,
                      handover_us=c["handover_ms"] * 1e3, first_decode_us=p[cons]["decode_ms"] * 1e3)
        single = c["request_ms"] + L * lu / 1e3 + c["tail_ms"]
        ttft = c["request_ms"] + r.first_token_us / 1e3
        per_layer_us = (r.prefill_end_us - c["tail_ms"] * 1e3) / L        # one layer computed and saved
        return {"single": single, "prefill": c["request_ms"] + r.prefill_end_us / 1e3,
                "breakeven_gbps": self.fx["prompts"][n]["blob"] * 8 / per_layer_us * 1e6 / 1e9,
                "save": r.prefill_end_us / 1e3 - L * lu / 1e3 - c["tail_ms"],
                "transfer": c["handover_ms"] + (r.load_end_us - r.load_start_us) / 1e3,
                "waited": r.waited_us / 1e3, "first_decode": p[cons]["decode_ms"], "ttft": ttft, "added": ttft - single}

    def blob(self, size: int, prod: str, cons: str, link: str, p: Dict[str, Any]) -> Dict[str, float]:
        """What blob_bench.py reports for one blob: send, delivery and the acknowledgement of 8 bytes."""
        f = self.fx
        key = len("b33554432/49")
        lk = self.link(link, p, prod)
        r = simulate(size, 1, self.host(prod, p), self.host(cons, p), lk, chunk_cap=f["slot_bytes"] - f["slot_header"] - key,
                     nslots=f["nslots"], slot_header=f["slot_header"], key_bytes=key, encode=False, decode=False,
                     chunk_overhead_us=p["common"]["chunk_overhead_us"])
        return {"ms": (r.last_staged_us + lk.hot_latency_us) / 1e3}


def quantiles(xs: List[float]) -> Dict[str, float]:
    s = sorted(xs)
    q = lambda f: s[min(len(s) - 1, int(f * (len(s) - 1) + 0.5))]  # noqa: E731
    return {"p10": q(0.10), "p50": q(0.50), "p90": q(0.90)}


def monte_carlo(cases: Dict[str, Callable[[Dict[str, Any]], Dict[str, float]]], samples: int, seed: int) -> Dict[str, Any]:
    mid = draw(None)
    out: Dict[str, Any] = {k: {mk: {"mid": v} for mk, v in f(mid).items()} for k, f in cases.items()}
    acc: Dict[str, Dict[str, List[float]]] = {k: defaultdict(list) for k in cases}
    rng = random.Random(seed)
    for _ in range(samples):
        p = draw(rng)
        for k, f in cases.items():
            for mk, v in f(p).items():
                acc[k][mk].append(v)
    for k in cases:
        for mk, vs in acc[k].items():
            out[k][mk].update(quantiles(vs))
    return out


# ------------------------------------------------------------------ report

def num(v: float) -> str:
    a = abs(v)
    if a >= 1000:
        return f"{v:,.0f}"
    if a >= 100:
        return f"{v:.0f}"
    if a >= 10:
        return f"{v:.0f}"
    if a >= 1:
        return f"{v:.1f}"
    return f"{v:.2f}"


def cell(d: Dict[str, float]) -> str:
    if "p10" not in d:
        return num(d["mid"])
    return f"{num(d['p50'])} ({num(d['p10'])} to {num(d['p90'])})"


def table(head: List[str], rows: List[List[str]]) -> str:
    out = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(out)


def mib(b: float) -> str:
    v = b / 2**20
    return (f"{v:,.2f}" if v < 10 else f"{v:,.1f}").rstrip("0").rstrip(".")


def commit() -> str:
    try:
        return subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                              timeout=10).stdout.strip() or "unknown"
    except Exception:  # noqa: BLE001
        return "unknown"


def trace_check(world: World, trace_dir: Path, prof: Dict[str, Any]) -> List[List[str]]:
    """Model against a kv_trace run on the machine of the profile (TCP channel, caches in host memory)."""
    with open(next(trace_dir.glob("trace_producer_*.json"))) as f:
        pt = json.load(f)
    with open(next(trace_dir.glob("trace_consumer_*.json"))) as f:
        ct = json.load(f)
    h = Host.from_profile(prof, cores=2)
    h.gpu = False
    lk = Link(kind="tcp", bits_per_s=1e15, tcp_bytes_per_s=prof["tcp_loopback_bytes_per_s"], hot_latency_us=20)
    rows = []
    for r in pt["harness"]["requests"]:
        n, xid = r["prompt_len"], r["xfer_id"]
        fx = world.fx["prompts"].get(n)
        if fx is None:
            continue
        s = simulate(fx["blob"], world.m["layers"], h, h, lk, chunk_cap=world.fx["cap"], payload_bytes=fx["payload"],
                     same_host=True, prod_layer_overhead_us=150, cons_layer_overhead_us=100, chunk_overhead_us=30)
        ps, cs = pt["summary"][xid]["ops"], ct["summary"][xid]["ops"]
        rows.append([f"{n:,}", f"{pt['summary'][xid]['ops']['channel_send']['calls']} and {world.m['layers'] + 1}",
                     num(r["push_ms"]), num(s.push_us / 1e3), num(ps["pack"]["ms"]), num(s.busy["pack"] / 1e3),
                     num(cs["unpack"]["ms"]), num(s.busy["unpack"] / 1e3)])
    return rows


def report(world: World, mc: Dict[str, Any], samples: int, trace_rows: Optional[List[List[str]]], ref: Dict[str, Any]) -> str:
    m, fx = world.m, world.fx
    L = m["layers"]
    layer_p, total_p = params_of(m)
    weights = total_p * m["dtype_bytes"]
    measured = sorted(world.measured)
    o: List[str] = []
    w = o.append
    w("# Expected values for the outstanding runs: Granite 3.3 2B on servers 3 and 4\n")
    w(f"Written by `benchmarks/expected/expected.py` on {time.strftime('%B %d, %Y', time.gmtime())} at commit "
      f"`{commit()}`. Do not edit this file by hand; change the script or a profile and run it again.\n")
    w("**These are predictions and not measurements of the testbed.** A value from this file does not go into a "
      "results table of the thesis. Its use is to know before a run what the run should show, and to see during "
      "a run that something is off.\n")
    w("Three kinds of numbers are kept apart:\n")
    w("- **Exact** (sections 1 to 3): sizes, counts and memory. They follow from the shape of the model and from "
      "constants that the script reads out of the code.")
    w("- **Modeled** (sections 4 to 7): times. A discrete-event model of the connector path (`sim.py`) is run with a "
      "rate for every copy step. Each cell gives the median over "
      f"{samples} draws from the ranges of the assumptions, and in brackets the 10th and 90th percentile.")
    w("- **Left open** (section 8): the result of E3 depends on scheduling inside the network card or the kernel, "
      "which this model does not contain.\n")
    if measured:
        w(f"Measured profiles were found for: {', '.join(measured)}. The steps of these servers are measured values. "
          "The remaining servers use the assumptions of section 9.\n")
    else:
        w("No measured profile of server 3 or server 4 is in `profiles/` yet, so every rate of a server is an "
          "assumption (section 9). Two minutes with `calibrate.py` on each server replace them (section 10).\n")

    # ---- 1
    w("## 1. Exact: sizes and counts\n")
    w(f"{m['name']}: {L} layers, {m['kv_heads']} key-value heads of {m['head_dim']} values, 16-bit values. One token "
      f"occupies {fx['per_token_bytes'] // 1024} KiB of cache over all layers. The connector sends whole blocks of "
      f"{BLOCK} tokens, one blob per layer, in chunks that fit a receive slot of {fx['slot_bytes'] >> 20} MiB "
      f"together with a header of {fx['slot_header']} bytes and the key ({fx['key_bytes']} bytes).\n")
    rows = []
    for n in PROMPTS:
        f = fx["prompts"][n]
        rows.append([f"{n:,}", f"{f['blocks']}", mib(f["payload"]), f"{f['blob']:,}", str(f["chunks"]), mib(f["cache"]),
                     f"{f['data_writes']:,}", f"{f['credit_writes']:,}", num(f["wire_bytes"] * 8 / 100e9 * 1e3),
                     num(f["wire_bytes"] * 8 / 10e9 * 1e3)])
    w(table(["Prompt (tokens)", "Blocks", "One layer (MiB)", "One blob (bytes)", "Chunks per layer", "Cache (MiB)",
             "Data writes", "Credit writes", "On the wire at 100 Gb/s (ms)", "At 10 Gb/s (ms)"], rows))
    w("\nThe last two columns are the bytes of all chunks divided by the rate of the link, without packet headers. "
      "They are the floor that no transport on that link goes below.\n")
    f4, f2 = fx["prompts"][4096], fx["prompts"][2048]
    w(f"Two things in this table are easy to miss. A layer of a 4,096-token prompt is {mib(f4['payload'])} MiB, and it "
      f"takes {f4['chunks']} chunks and not 2, because each slot also holds the header and the key. The third chunk "
      f"carries {f4['blob'] - 2 * fx['cap']:,} bytes. At 2,048 tokens a layer takes {f2['chunks']} chunks for the same "
      f"reason. A request of 4,096 tokens therefore issues {f4['data_writes']} data writes and as many credit writes, "
      f"with {fx['nslots']} slots in rotation.\n")
    q = fx["quant"]
    w(f"With the quantizer codec a vector of {m['head_dim']} values takes {q['bytes_per_vector']:.0f} bytes, against "
      f"{m['head_dim'] * m['dtype_bytes']} bytes raw, so every size above is halved. A layer holds "
      f"{q['vectors_per_token_per_layer']} vectors per token.\n")

    # ---- 2
    w("## 2. Exact: memory\n")
    w(f"The weights are {total_p / 1e9:.3f} billion parameters, {weights / 2**30:.2f} GiB at 16 bits. The table gives "
      "what is left for the cache inside the share of the card that the engine is given, before the engine's own "
      "working memory, which this script does not know.\n")
    rows = []
    for name in ("server3", "server4"):
        s = SERVERS[name]
        for share, what in ((0.85, "one instance (launch.sh default)"), (0.40, "each of two instances on one card (E7)")):
            room = share * s["gpu_bytes"] - weights
            rows.append([s["gpu"], what, f"{share:.2f}", f"{share * s['gpu_bytes'] / 2**30:.1f}", f"{room / 2**30:.2f}",
                         f"{int(room // fx['per_token_bytes']):,}" if room > 0 else "does not fit"])
    w(table(["Card", "Use", "Share", "Share (GiB)", "Left after the weights (GiB)", "Cache tokens that fit in it"], rows))
    s3 = 0.40 * SERVERS["server3"]["gpu_bytes"] - weights
    w(f"\nOn the 5070 Ti, E7 with 0.40 of the card per instance leaves {s3 / 2**30:.2f} GiB per instance for the cache "
      f"and for the working memory of the engine together. A context of 8,192 tokens (the default of `launch.sh`) needs "
      f"{8192 * fx['per_token_bytes'] / 2**30:.2f} GiB of cache. If an instance does not start, lower `MAX_MODEL_LEN` "
      "to 4,224 (the longest prompt, the 64 generated tokens and a margin) before raising the share. The sizes of "
      "the cards are the nominal 16 and 32 GiB; `nvidia-smi` reports a little less.\n")
    w("Host memory on the path, per request:\n")
    w(f"- Registered (pinned) memory of the blob channel: {mib(fx['registered_bytes'])} MiB on each side, independent of the prompt.")
    w("- Prefill side: each blob exists twice for a moment while it is packed (a bytearray and the bytes object made "
      "from it), and then waits in the queue of the sender thread. If the link is slower than the encoding, the "
      "queue grows up to the size of the whole cache.")
    w("- Decode side: a blob is assembled in a bytearray, copied once more by bytes(), and stays in the staging "
      "dictionary until the engine loads its layer. When the decode request arrives after all layers have arrived, "
      "the staging area holds the whole cache of the request "
      f"({mib(f4['cache'])} MiB at 4,096 tokens). The receiver's limit for it is 8 GiB.\n")

    # ---- 3
    w("## 3. Exact: tensor access on the path\n")
    w("One layer of one request, in the order of the code. B is the size of the layer in the table above.\n")
    w(table(["Step in the trace", "Function", "Thread", "From", "To", "Bytes", "Holds the interpreter lock"], [
        ["gather", "`take_blocks`", "forward pass", "cache on the GPU", "new tensor on the GPU", "B", "no"],
        ["copy_out", "`_as_bytes`", "forward pass", "GPU", "pageable host memory", "B", "no"],
        ["pack", "`_pack`", "forward pass", "host", "host: zero fill, copy, `bytes()`", "3 passes over B", "yes"],
        ["channel_send", "`FabricBlobChannel.send`", "sender", "host", "staging slot, registered", "B, per chunk", "yes, per copy"],
        ["rdma_write", "`FabricPool.write`", "sender", "staging slot", "receive slot of the peer", "B, per chunk", "no"],
        ["consume", "`_consume`", "receiver", "receive slot, registered", "new bytearray", "B, per chunk", "yes"],
        ["consume (last chunk)", "`bytes(st[\"data\"])`", "receiver", "bytearray", "bytes object", "B", "yes"],
        ["unpack", "`decode_kv`", "engine", "bytes object", "new array (`frombuffer().copy()`)", "B", "no"],
        ["scatter", "`put_blocks`", "engine", "host", "GPU, then `index_copy_` into the cache", "B, twice", "no"],
    ]))
    w("\nIn host memory the bytes of a layer are written 4 times on the prefill side (copy out, the copy inside "
      "the packing, `bytes()`, the staging slot) and 3 times on the decode side (bytearray, `bytes()`, the new "
      "array), with one zero fill of the same size on each side, next to one transfer out of the GPU and one into "
      "it. `kv_trace.py` records each of these steps with its bytes, its time and the memory of the process and of "
      "the GPU at that moment.\n")
    if trace_rows:
        w("Check of the model against a trace of the real code, on the machine that wrote this report (two cores, "
          "caches in host memory, TCP channel). This machine is not a server of the testbed.\n")
        w(table(["Prompt", "Blobs sent, traced and expected", "Push, traced (ms)", "Push, model (ms)", "Packing, traced (ms)",
                 "Packing, model (ms)", "Unpacking, traced (ms)", "Unpacking, model (ms)"], trace_rows))
        w("\nThe counts agree. The traced times are above the model where the four threads of the two processes "
          "compete for the two cores, which the model does not stretch a step for. On a server with 16 cores that "
          "effect should be smaller, and the factor `contention` of section 9 stands for what is left of it.\n")

    # ---- 4
    w("## 4. Modeled: the transfer path alone, between servers 3 and 4\n")
    w("This is what `kv_trace.py` (or `middleware/vllm_plugin/loopback.py`) reports with the model-shaped caches on "
      "the GPUs and no forward pass: `push_ms` on the prefill side, from the first layer until the last blob has "
      "completed locally, and the time until the last layer is in the cache of the decode side. It needs no serving "
      "engine, so it can be run as soon as both servers are under Linux with the RDMA devices up.\n")
    for prod, cons in (("server4", "server3"), ("server3", "server4")):
        w(f"**Prefill side {SERVERS[prod]['label']}, decode side {SERVERS[cons]['label']}** (milliseconds)\n")
        rows = []
        for link in ("verbs", "tcp"):
            for metric, label in (("push", "push"), ("load", "until loaded")):
                rows.append([LINKS[link]["label"], label] + [cell(mc[f"h|{prod}|{cons}|{link}|{n}"][metric]) for n in PROMPTS])
        w(table(["Transport", "Quantity"] + [f"{n:,}" for n in PROMPTS], rows))
        w("")
    k = "h|server4|server3|verbs|4096"
    b = mc[k]
    w("Where the time goes at 4,096 tokens from server 4 to server 3 over verbs, summed over the 40 layers, as "
      "medians (milliseconds): "
      + ", ".join(f"{s} {num(b['busy_' + s]['p50'])}" for s in ("gather", "copy_out", "pack", "stage", "consume", "finalize", "unpack", "scatter"))
      + f". The wire itself is {num(f4['wire_bytes'] * 8 / 100e9 * 1e3)} ms. On this link the copies are several times "
        "the wire time, which is what section 5.5.5 of the thesis says in general.\n")

    # ---- 5
    w("## 5. Modeled: split serving across servers 3 and 4\n")
    w("This is the measurement of E8 (`run_ttft_sweep.py` through the proxy), placed on the home pair. The thesis "
      "specifies E8 for the lab pair, so a run on servers 3 and 4 would be an addition and would be the only E8 on a "
      "hardware RDMA device. The terms are those of the thesis: prefill as the proxy measures it, the transfer from "
      "the prefill response until every layer is loaded, and the first decode step. The row for one machine is the "
      "prefill server alone.\n")
    for prod, cons in (("server4", "server3"), ("server3", "server4")):
        w(f"**Prefill on {SERVERS[prod]['label']}, decode on {SERVERS[cons]['label']}** (milliseconds)\n")
        g = lambda link, metric: [cell(mc[f"s|{prod}|{cons}|{link}|{n}"][metric]) for n in PROMPTS]  # noqa: E731
        rows = [["One machine, no transfer"] + g("verbs", "single"),
                ["Verbs: prefill"] + g("verbs", "prefill"),
                ["Verbs: of which added by saving the layers"] + g("verbs", "save"),
                ["Verbs: cache transfer"] + g("verbs", "transfer"),
                ["Verbs: of which waiting for blobs"] + g("verbs", "waited"),
                ["Verbs: first decode step"] + g("verbs", "first_decode"),
                ["Verbs: time to first token"] + g("verbs", "ttft"),
                ["TCP: time to first token"] + g("tcp", "ttft"),
                ["Verbs: added to one machine"] + g("verbs", "added")]
        w(table(["Term"] + [f"{n:,}" for n in PROMPTS], rows))
        w("")
    w("How to read these tables:\n")
    w("- The prefill and decode terms rest on an assumed effective rate of each GPU and carry the widest ranges. The "
      "row for one machine is measured directly by the first setup of the sweep; once it is known, the row "
      "\"added to one machine\" is the prediction that matters.")
    w("- Saving the layers stops the forward pass for the gather, the copy out of the GPU and the packing, so it is "
      "part of the prefill term and not of the transfer term.")
    w("- The sender thread ships each layer while the forward pass computes the next ones. As long as the link "
      "moves one layer faster than the prefill side produces one, every blob has arrived before the decode request "
      "does. The engine then waits for nothing (the row \"waiting for blobs\"), the transfer term is the loading on "
      "the decode side, and verbs and TCP give the same time to first token. That is the outcome the model expects "
      "on this pair.")
    be = {a_: mc[f"s|{a_}|{b_}|verbs|4096"]["breakeven_gbps"] for a_, b_ in (("server4", "server3"), ("server3", "server4"))}
    w(f"- The link rate below which the transfer shows in the time to first token is the size of one layer over the "
      f"time in which the prefill side computes and saves one layer. For a 4,096-token prompt the model puts it at "
      f"{cell(be['server4'])} Gb/s with server 4 as the prefill side and at {cell(be['server3'])} Gb/s with server 3. "
      "Both are far below 100 Gb/s. On the lab pair the link is 10 Gb/s and the GPUs are faster, so there the "
      "transfer can be on the critical path, which is where E8 is specified.")
    w("- The rows for the NIXL connector are not modeled.\n")

    # ---- 6
    w("## 6. Modeled: split serving on one GPU (E7)\n")
    w("Prefill and decode instance on one card, the cache exchanged through the connector over TCP inside the "
      "machine. Milliseconds.\n")
    rows = []
    for name in ("server3", "server4"):
        g = lambda metric: [cell(mc[f"s|{name}|{name}|local|{n}"][metric]) for n in PROMPTS]  # noqa: E731
        rows.append([SERVERS[name]["gpu"] + ": single instance"] + g("single"))
        rows.append([SERVERS[name]["gpu"] + ": split, raw codec"] + g("ttft"))
        rows.append([SERVERS[name]["gpu"] + ": added by the split"] + g("added"))
    w(table(["Setup"] + [f"{n:,}" for n in PROMPTS], rows))
    enc, dec = q["encode_us_per_vector_here"], q["decode_us_per_vector_here"]
    v1024, v4096 = 1024 * q["vectors_per_token_per_layer"] * L, 4096 * q["vectors_per_token_per_layer"] * L
    w(f"\nThe row \"Split, connector, quantizer codec\" of the thesis table is a different case. The codec of the "
      f"connector runs in numpy on the processor. On the machine that wrote this report it took {enc:.1f} microseconds "
      f"per vector to compress and {dec:.1f} to expand. A prompt of 1,024 tokens has {v1024:,} vectors, which is about "
      f"{v1024 * enc / 1e6:.0f} s to compress and {v1024 * dec / 1e6:.0f} s to expand at that rate, and a prompt of "
      f"4,096 tokens has {v4096:,} vectors, about {v4096 * enc / 1e6:.0f} s and {v4096 * dec / 1e6:.0f} s. The bytes "
      f"saved are {mib(fx['prompts'][1024]['cache'] / 2)} MiB at 1,024 tokens, which is "
      f"{fx['prompts'][1024]['cache'] / 2 * 8 / 100e9 * 1e3:.1f} ms on a 100 Gb/s link and "
      f"{fx['prompts'][1024]['cache'] / 2 * 8 / 10e9 * 1e3:.0f} ms on a 10 Gb/s link. Expect this row to show seconds "
      "where the raw codec shows milliseconds. It is a result on size and on agreement of the tokens, and it says "
      "what the codec would have to cost before it pays for itself on a given link.\n")
    w("Two cautions for E7 on server 3. Under WSL2 the copies between the GPU and host memory pass through the "
      "paravirtual driver, which these assumptions do not contain. And with 0.40 of a 16 GB card per instance the "
      "memory is tight (section 2).\n")

    # ---- 7
    w("## 7. Modeled: E6 on the home pair, and the floors on the lab pair\n")
    sizes = (4096, 65536, 1 << 20, 8 << 20, 32 << 20)
    names = ("4 KiB", "64 KiB", "1 MiB", "8 MiB", "32 MiB")
    rows = [["Blob channel, verbs, server 4 to server 3 (modeled)"] + [cell(mc[f"b|verbs|{s}"]["ms"]) for s in sizes],
            ["Plain TCP channel, server 4 to server 3 (modeled)"] + [cell(mc[f"b|tcp|{s}"]["ms"]) for s in sizes],
            ["Wire only at 100 Gb/s (exact)"] + [num(s * 8 / 100e9 * 1e3) for s in sizes],
            ["Wire only at 10 Gb/s, the lab pair (exact)"] + [num(s * 8 / 10e9 * 1e3) for s in sizes]]
    w(table(["Time for one blob (ms)"] + list(names), rows))
    w(f"\nA blob of 32 MiB needs {-(-(32 << 20) // (fx['slot_bytes'] - fx['slot_header'] - 12))} chunks with "
      f"{fx['nslots']} slots, so at least one credit has to come back before it is sent completely. E6 as specified "
      "runs on the lab pair, for which this script has no host assumptions. The last row is its floor.\n")

    # ---- 8
    w("## 8. Left open, with its arithmetic: E3\n")
    w("With one endpoint the hot message is posted behind the cold writes that are in flight. Notebook 01 keeps a "
      "window of 8 cold writes, so a hot message posted at a random moment has between 7 and 8 writes in front of "
      "it. If the queue is first in, first out, the round trip of the hot message grows by\n")
    w("    added wait = (7 to 8) x cold write size / cold throughput\n")
    w("The cold throughput is printed by the same run (`cold_MBps`), so this line can be checked against each row of "
      "the result without any assumption about the link. At the nominal rates it gives:\n")
    rows = []
    for size, nm in ((256 << 10, "256 KiB"), (1 << 20, "1 MiB"), (4 << 20, "4 MiB")):
        rows.append([nm] + [f"{7 * size * 8 / r * 1e3:.2f} to {8 * size * 8 / r * 1e3:.2f}" for r in (100e9, 10e9)])
    w(table(["Cold write size", "Added wait at 100 Gb/s (ms)", "Added wait at 10 Gb/s (ms)"], rows))
    w("\nWith two endpoints the prediction of the design is that the hot round trip stays near its value without "
      "cold traffic and does not depend on the cold write size. What it adds is what the device has already "
      "committed to the wire for the other queue pair, which is a matter of packets and not of whole writes. That "
      "amount is decided inside the network card on the home pair and inside the kernel driver on the lab pair, and "
      "this script does not model either. What to look for in the result:\n")
    w("- One endpoint: the added wait should follow the line above within the spread of the cold throughput. If it "
      "is much smaller, the hot messages are not queued behind the cold writes on that stack, and the premise of E3 "
      "does not hold there.")
    w("- Two endpoints: the 99th percentile should be flat across the three cold sizes. If it grows with the cold "
      "size, the contention is below the queue pair, as the criterion in the thesis says.\n")

    # ---- 9
    w("## 9. Assumptions\n")
    w("Host steps (packing, the staging copy, the copy out of a receive slot, `bytes()`, unpacking) are the measured "
      f"rates of the reference machine (`profiles/reference.measured.json`, measured {ref.get('utc', '')[:10]} on a "
      "virtual machine with two cores) times a factor per server. Device steps and compute are assumed directly. "
      "Every range is drawn log-uniformly.\n")
    rows = []
    for k in HOST_STEPS:
        rows.append([k, f"{world.ref[k][1] / 1e9:.1f} GB/s"])
    w(table(["Host step", "Reference machine"], rows))
    w("")
    rows = []
    for name in ("server3", "server4"):
        s = SERVERS[name]
        gb = lambda t: f"{t[1] / 1e9:g} ({t[0] / 1e9:g} to {t[2] / 1e9:g})"  # noqa: E731
        rows.append([s["label"], f"{s['host_scale'][1]:g} ({s['host_scale'][0]:g} to {s['host_scale'][2]:g})",
                     gb(s["copy_out"][1]), gb(s["scatter"][1]),
                     f"{s['flops'][1] / 1e12:g} ({s['flops'][0] / 1e12:g} to {s['flops'][2] / 1e12:g})",
                     f"{s['decode_ms'][1]:g} ({s['decode_ms'][0]:g} to {s['decode_ms'][2]:g})"])
    w(table(["Server", "Host steps against the reference", "GPU to host (GB/s)", "Host to GPU and scatter (GB/s)",
             "Prefill, effective (10^12 operations per second)", "One decode step (ms)"], rows))
    w("")
    rows = [[k, f"{v[1]:g} ({v[0]:g} to {v[2]:g})"] for k, v in COMMON.items()]
    rows += [["hot latency one way, verbs (us)", "{1:g} ({0:g} to {2:g})".format(*LINKS["verbs"]["hot_us"])],
             ["one TCP stream between the servers (GB/s)", "{1:g} ({0:g} to {2:g})".format(*[x / 1e9 for x in LINKS["tcp"]["tcp"]])]]
    w(table(["Other assumption", "Middle (range)"], rows))
    w("\nWhat the model leaves out: packet loss and retransmission, other traffic on the link, more than one request "
      "at a time, the cost of a thread that polls while it waits, and the scheduling of the interpreter lock beyond "
      "mutual exclusion. Each of these makes a real run slower than the model, so a measured value below the 10th "
      "percentile of a cell deserves a second look at the measurement, and one above the 90th percentile a look at "
      "the steps of section 3 in a trace.\n")

    # ---- 10
    w("## 10. Replacing the assumptions by measurements\n")
    w("On each server, from the repository root, with the environment that has torch for its GPU:\n")
    w("    python -m benchmarks.expected.calibrate --name server4 --device cuda:0 --dtype float16 --link-gbps 100")
    w("    python -m benchmarks.expected.calibrate --name server3 --device cuda:0 --dtype float16 --link-gbps 100")
    w("    python -m benchmarks.expected.expected          # on either machine, after copying both profiles into profiles/\n")
    w("The transfer path between the two servers, with the trace of memory and tensor access (decode side first):\n")
    w("    python -m benchmarks.expected.kv_trace --role consumer --transport fabric --provider verbs --device cuda:0 --dtype float16")
    w("    python -m benchmarks.expected.kv_trace --role producer --peer <address of the decode side on the 100 GbE link> \\")
    w("        --transport fabric --provider verbs --device cuda:0 --dtype float16\n")
    w("`--dtype float16` on both sides: the V100 has no 16-bit brain floating point in its tensor cores, and both "
      "caches should hold one format. The same holds for the engine (`EXTRA_ARGS=\"--dtype float16\"` in "
      "`launch.sh`).\n")
    return "\n".join(o) + "\n"


def main(argv: Optional[List[str]] = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--samples", type=int, default=300)
    ap.add_argument("--seed", type=int, default=20261129)
    ap.add_argument("--trace", default=None, help="directory with trace_producer_*.json and trace_consumer_*.json of kv_trace.py, "
                    "taken on the reference machine over the TCP channel")
    ap.add_argument("--out", default=str(HERE))
    a = ap.parse_args(argv)
    with open(HERE / "profiles" / "reference.measured.json") as f:
        ref = json.load(f)
    measured = {}
    for name in SERVERS:
        p = HERE / "profiles" / f"{name}.measured.json"
        if p.exists():
            with open(p) as f:
                measured[name] = json.load(f)
    fx = facts(MODEL)
    world = World(MODEL, fx, ref, measured)
    cases: Dict[str, Callable[[Dict[str, Any]], Dict[str, float]]] = {}
    for prod, cons in (("server4", "server3"), ("server3", "server4")):
        for link in ("verbs", "tcp"):
            for n in PROMPTS:
                cases[f"h|{prod}|{cons}|{link}|{n}"] = (lambda p, n=n, a_=prod, b_=cons, l_=link: world.harness(n, a_, b_, l_, p))
                cases[f"s|{prod}|{cons}|{link}|{n}"] = (lambda p, n=n, a_=prod, b_=cons, l_=link: world.serving(n, a_, b_, l_, p))
    for name in SERVERS:
        for n in PROMPTS:
            cases[f"s|{name}|{name}|local|{n}"] = (lambda p, n=n, s_=name: world.serving(n, s_, s_, "local", p))
    for link in ("verbs", "tcp"):
        for size in (4096, 65536, 1 << 20, 8 << 20, 32 << 20):
            cases[f"b|{link}|{size}"] = (lambda p, s_=size, l_=link: world.blob(s_, "server4", "server3", l_, p))
    t0 = time.time()
    mc = monte_carlo(cases, a.samples, a.seed)
    trace_rows = trace_check(world, Path(a.trace), ref) if a.trace else None
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "EXPECTED.md").write_text(report(world, mc, a.samples, trace_rows, ref), encoding="utf-8")
    with open(out / "expected.json", "w") as f:
        json.dump({"what": "predictions of benchmarks/expected/expected.py; not measurements", "commit": commit(),
                   "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "samples": a.samples, "seed": a.seed,
                   "model": MODEL, "facts": fx, "measured_profiles": sorted(measured),
                   "assumptions": {"servers": SERVERS, "common": COMMON, "links": LINKS}, "cases": mc}, f, indent=1)
    print(f"{len(cases)} cases, {a.samples} draws, {time.time() - t0:.0f} s")
    print(f"wrote {out / 'EXPECTED.md'}\nwrote {out / 'expected.json'}")


if __name__ == "__main__":
    main()
