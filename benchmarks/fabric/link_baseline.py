#!/usr/bin/env python3
"""
Link baselines (run R1): turn the saved output of perftest and of a TCP reference into one results record.

The runs themselves are made by hand with the stock tools, so that the links are characterized without any of
our own code. Save the output of every run in one folder, one file per run:

    <link>_bw_<n>.txt      output of ib_write_bw   (bandwidth of the link)
    <link>_lat_<n>.txt     output of ib_write_lat  (latency of a small write)
    tcp_iperf_<n>.json     output of iperf3 -J     (the TCP reference of the lab pair)

<link> names the link and, on the home pair, the direction from client to server:

    rxe1500   lab pair, Soft-RoCE, MTU 1500 on the interface under rxe0
    rxe9000   lab pair, Soft-RoCE, MTU 9000
    3to4      home pair, RoCEv2, server 3 is the client
    4to3      home pair, RoCEv2, server 4 is the client

<n> counts the repeats of a run (1, 2, ...). Other files in the folder (the output of ethtool, of lspci, the pause
counters) are listed in the record and not read. Save the output of the client, which is the sender. A first line
that starts with "$ " is kept as the command of the run:

    ( echo '$ ib_write_bw -d rxe0 -D 10 --cpu_util --report_gbits 10.0.0.2'
      ib_write_bw -d rxe0 -D 10 --cpu_util --report_gbits 10.0.0.2 ) | tee rxe9000_bw_1.txt

Then, on either server:

    python3 benchmarks/fabric/link_baseline.py benchmarks/results/links/raw

writes benchmarks/results/links/<host>_link_baseline.json: for each link the median over its repeats of the
bandwidth in Gb/s, the typical (median) and 99th percentile latency in microseconds and the processor load of
the sender in percent, with the values of every single run and the name of its file beside them.

What is read from the output of perftest is the line under the header that begins with "#bytes". The columns
are taken by the names in that header, so both units of the bandwidth are understood: Gb/sec (--report_gbits)
and MiB/sec (the default; older releases print the same unit as MB/sec). The processor load is the column
CPU_Util[%], which perftest prints with --cpu_util in a run of fixed duration (-D seconds). The percentiles of
the latency are printed in a run of a fixed number of iterations, which is the default of ib_write_lat.
"""
from __future__ import annotations

import argparse
import json
import re
import socket
import statistics
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional

LINKS = ("tcp", "rxe1500", "rxe9000", "3to4", "4to3")
NAME = re.compile(r"^(?P<link>tcp|rxe1500|rxe9000|3to4|4to3)_(?P<kind>bw|lat|iperf)_(?P<n>\d+)\.(?:txt|json)$")
NUMBER = re.compile(r"^-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?$")
MIB_TO_GBIT = (1 << 20) * 8 / 1e9


def command_of(text: str) -> Optional[str]:
    first = text.lstrip().splitlines()[0] if text.strip() else ""
    return first[2:].strip() if first.startswith("$ ") else None


def perftest_info(text: str) -> Dict[str, str]:
    """The settings that perftest prints above its result, such as the device and the MTU of the transport."""
    info: Dict[str, str] = {}
    for line in text.splitlines():
        for part in re.split(r"\t+", line):
            if " : " in part:
                k, v = part.split(" : ", 1)
                if k.strip() and v.strip() and not k.strip().startswith(("local address", "remote address", "GID")):
                    info[k.strip()] = v.strip()
    return info


def perftest_row(text: str) -> Dict[str, float]:
    """The result line of a perftest run as {column name: value}, with the names of the header above it."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if not line.lstrip().startswith("#bytes"):
            continue
        names: List[str] = []
        for tok in re.split(r"\s{2,}|\t+", line.strip()):         # columns stand two or more spaces apart
            names += tok.split() if tok.startswith("#") else ([tok] if tok else [])
        rows = []
        for r in lines[i + 1:]:
            vals = r.split()
            if vals and all(NUMBER.match(v) for v in vals):
                rows.append([float(v) for v in vals])
            elif rows:
                break
        if len(rows) != 1:
            raise ValueError(f"{len(rows)} result lines under the header; one run with one message size is expected")
        if len(rows[0]) != len(names):
            raise ValueError(f"{len(rows[0])} values under {len(names)} column names")
        return dict(zip(names, rows[0]))
    raise ValueError("no header that begins with #bytes: not the output of a perftest run, or the run failed")


def read_bw(text: str) -> Dict[str, object]:
    row = perftest_row(text)
    key = next((k for k in row if k.startswith("BW average[")), None)
    if key is None:
        raise ValueError("no column 'BW average': not the output of ib_write_bw")
    unit = key[key.index("[") + 1:-1]
    if unit == "Gb/sec":
        gbps = row[key]
    elif unit in ("MiB/sec", "MB/sec"):       # perftest counts 2^20 bytes under both labels
        gbps = row[key] * MIB_TO_GBIT
    else:
        raise ValueError(f"unit of the bandwidth not understood: {unit}")
    return {"bw": gbps, "cpu": row.get("CPU_Util[%]"), "bytes": int(row["#bytes"]), "columns": row}


def read_lat(text: str) -> Dict[str, object]:
    row = perftest_row(text)
    if "t_typical[usec]" not in row or "99% percentile[usec]" not in row:
        raise ValueError("no columns t_typical and 99% percentile: run ib_write_lat with a number of iterations, without -D")
    return {"lat50": row["t_typical[usec]"], "lat99": row["99% percentile[usec]"], "bytes": int(row["#bytes"]), "columns": row}


def read_iperf(text: str) -> Dict[str, object]:
    d = json.loads(text)
    if d.get("error"):
        raise ValueError(f"iperf3 reports an error: {d['error']}")
    end = d["end"]
    cpu = end.get("cpu_utilization_percent", {})
    return {"bw": end["sum_received"]["bits_per_second"] / 1e9, "cpu": cpu.get("host_total"),
            "columns": {"sum_sent_bits_per_second": end["sum_sent"]["bits_per_second"],
                        "sum_received_bits_per_second": end["sum_received"]["bits_per_second"],
                        "retransmits": end["sum_sent"].get("retransmits")}}


READ = {"bw": read_bw, "lat": read_lat, "iperf": read_iperf}


def build(raw: Path) -> dict:
    runs: List[dict] = []
    problems: List[str] = []
    ignored: List[str] = []
    for p in sorted(raw.iterdir()):
        m = NAME.match(p.name)
        if not m:
            if p.is_file() and re.search(r"_(bw|lat|iperf)_", p.name):
                problems.append(f"{p.name}: name not understood (see the head of link_baseline.py)")
            elif p.is_file():
                ignored.append(p.name)          # other saved output of the run: ethtool, lspci, the pause counters
            continue
        link, kind = m.group("link"), m.group("kind")
        if (kind == "iperf") != (link == "tcp"):
            problems.append(f"{p.name}: the TCP reference is tcp_iperf_<n>.json, and the other links have _bw_ and _lat_ files")
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        try:
            body = text if kind == "iperf" else "\n".join(l for l in text.splitlines() if not l.startswith("$ "))
            run = READ[kind](body)
        except (ValueError, KeyError) as e:
            problems.append(f"{p.name}: {e}")
            continue
        run.update({"file": p.name, "link": link, "kind": kind, "repeat": int(m.group("n")), "command": command_of(text)})
        if kind != "iperf":
            run["perftest"] = perftest_info(text)
        runs.append(run)

    def median(link: str, q: str) -> Optional[float]:
        vals = [r[q] for r in runs if r["link"] == link and r.get(q) is not None]
        return statistics.median(vals) if vals else None

    rows = []
    for link in LINKS:
        mine = [r for r in runs if r["link"] == link]
        if not mine:
            continue
        rows.append({"link": link, "bw": median(link, "bw"), "lat50": median(link, "lat50"), "lat99": median(link, "lat99"),
                     "cpu": median(link, "cpu"), "runs_bw": sum(r["kind"] in ("bw", "iperf") for r in mine),
                     "runs_lat": sum(r["kind"] == "lat" for r in mine)})
    return {"tool": "link_baseline", "host": socket.gethostname(), "written_utc": time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()),
            "raw_dir": raw.name, "units": {"bw": "Gb/s", "lat50": "us", "lat99": "us", "cpu": "percent of the sender"},
            "rows": rows, "runs": runs, "problems": problems, "other_files": ignored}


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Turn the saved output of the link baselines (run R1) into one results record.")
    ap.add_argument("raw", type=Path, help="folder with the saved output of the runs")
    ap.add_argument("--out", type=Path, default=None, help="record to write (default: <raw>/../<host>_link_baseline.json)")
    a = ap.parse_args(argv)
    if not a.raw.is_dir():
        print(f"{a.raw}: not a folder", file=sys.stderr)
        return 2
    rec = build(a.raw)
    for line in rec["problems"]:
        print("problem:", line, file=sys.stderr)
    if not rec["rows"]:
        print("no run was read: nothing written", file=sys.stderr)
        return 1
    out = a.out or a.raw.resolve().parent / f"{rec['host']}_link_baseline.json"
    out.write_text(json.dumps(rec, indent=2), encoding="utf-8")
    for r in rec["rows"]:
        def f(v):
            return "-" if v is None else f"{v:.3g}"
        print(f"{r['link']:8s} bw {f(r['bw'])} Gb/s   lat50 {f(r['lat50'])} us   lat99 {f(r['lat99'])} us   cpu {f(r['cpu'])} %"
              f"   ({r['runs_bw']} bandwidth runs, {r['runs_lat']} latency runs)")
    print("wrote", out)
    return 1 if rec["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
