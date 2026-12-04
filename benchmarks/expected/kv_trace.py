#!/usr/bin/env python3
"""
Capture memory and tensor access on the connector's data path.

Runs the path of middleware/vllm_plugin/loopback.py (take_blocks -> encode_kv -> KVSender ->
BlobChannel -> KVReceiver -> decode_kv -> put_blocks) with a model-shaped cache, and records every
access to a tensor or buffer on the way: the step, the layer, the bytes, where they come from and
where they go, the time the step took, and the memory of the process (and of the GPU) at that
moment. The functions of the connector are wrapped, not copied, so the trace is of the code as it
is in the repository.

  one machine, two processes
      python -m benchmarks.expected.kv_trace --role both --transport tcp
  two servers, consumer first (the GPU caches need torch with CUDA)
      python -m benchmarks.expected.kv_trace --role consumer --transport fabric --provider verbs --device cuda:0
      python -m benchmarks.expected.kv_trace --role producer --peer <address of the consumer> \
          --transport fabric --provider verbs --device cuda:0

Each side writes benchmarks/results/expected/trace_<role>_<host>.json with a summary per prompt
length, the memory high-water marks and, unless --no-events is given, every event.

Steps in the trace (op):
  gather        take_blocks: the blocks of one layer are gathered into a new tensor on the same device
  copy_out      kv_codec._as_bytes: the gathered blocks leave the device (0 bytes if they are in host memory)
  pack          kv_codec._pack: header and arrays become one byte string (zero fill, copy, bytes())
  encode        encode_kv as a whole (copy_out and pack, and the quantizer if it is selected)
  enqueue       KVSender.send: the blob enters the queue of the sender thread
  channel_send  BlobChannel.send in the sender thread, until the blob has completed locally
  rdma_write    FabricPool.write: one write of the libfabric pool (a chunk, or a credit of 8 bytes)
  consume       FabricBlobChannel._consume: one chunk is copied out of its receive slot
  tcp_recv      TcpBlobChannel.recv: one blob read from the socket (the time includes waiting for it)
  wait          KVReceiver.wait: start_load_kv waits for the blob of one layer
  unpack        decode_kv: the byte string becomes an array again
  scatter       put_blocks: the blocks are copied to the device of the cache and written at their block ids

The time of a step that contains other steps (save_kv_layer, encode, channel_send) includes the
tracing of the steps inside it, a few tens of microseconds each.
"""

from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import platform
import socket
import sys
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "benchmarks" / "results" / "expected"
_PAGE = os.sysconf("SC_PAGE_SIZE") if hasattr(os, "sysconf") else 4096


def rss_bytes() -> int:
    """Resident memory of this process in bytes (Linux); 0 where /proc is not there."""
    try:
        with open("/proc/self/statm") as f:
            return int(f.read().split()[1]) * _PAGE
    except (OSError, ValueError, IndexError):
        return 0


def _is_torch(x: Any) -> bool:
    return type(x).__module__.startswith("torch")


def _desc(x: Any) -> Tuple[Optional[List[int]], Optional[str], str, int]:
    """(shape, dtype, device, bytes) of a numpy array or a torch tensor."""
    try:
        shape = [int(s) for s in x.shape]
        if _is_torch(x):
            return shape, str(x.dtype).replace("torch.", ""), str(x.device), int(x.numel() * x.element_size())
        return shape, str(x.dtype), "cpu", int(x.nbytes)
    except Exception:  # noqa: BLE001
        return None, None, "cpu", 0


def _contiguous(x: Any) -> bool:
    try:
        return bool(x.is_contiguous()) if _is_torch(x) else bool(x.flags.c_contiguous)
    except Exception:  # noqa: BLE001
        return True


class Tracer:
    def __init__(self, role: str, device: str = "cpu"):
        self.role, self.device = role, device
        self.cuda = device.startswith("cuda")
        self.t0 = time.perf_counter()
        self.events: List[Dict[str, Any]] = []
        self.static: Dict[str, Any] = {}
        self.ctx = threading.local()
        self._lock = threading.Lock()
        self.rss0 = rss_bytes()

    def gpu_bytes(self) -> Optional[int]:
        if not self.cuda:
            return None
        import torch
        return int(torch.cuda.memory_allocated(self.device))

    def sync(self) -> None:
        """Wait for the GPU, so that the time of a step on the device is the time of that step."""
        if self.cuda:
            import torch
            torch.cuda.synchronize(self.device)

    def get(self, name: str) -> Any:
        return getattr(self.ctx, name, None)

    def add(self, op: str, nbytes: int = 0, t_start: Optional[float] = None, **kw: Any) -> None:
        now = time.perf_counter()
        ev: Dict[str, Any] = {"t_ms": round((now - self.t0) * 1e3, 3), "role": self.role,
                              "thread": threading.current_thread().name, "op": op, "nbytes": int(nbytes)}
        if t_start is not None:
            ev["dur_us"] = round((now - t_start) * 1e6, 1)
        for k, v in kw.items():
            if v is not None:
                ev[k] = v
        ev["rss"] = rss_bytes()
        g = self.gpu_bytes()
        if g is not None:
            ev["gpu"] = g
        with self._lock:
            self.events.append(ev)


def _xfer_of(key: Optional[str]) -> Optional[str]:
    return key.split("/", 1)[0] if key else None


def _layer_of(key: Optional[str]) -> Optional[str]:
    return key.split("/", 1)[1] if key and "/" in key else None


def install(tr: Tracer) -> None:
    """Wrap the functions of the connector path so that each call adds an event to tr."""
    from middleware.fabric import channel as tcpch
    from middleware.fabric import pool
    from middleware.vllm_plugin import core, kv_codec, transport

    pc = time.perf_counter

    # ---- producer, thread of the forward pass
    _take = core.take_blocks

    def take_blocks(layer, block_ids, axis):
        t = pc()
        out = _take(layer, block_ids, axis)
        tr.sync()
        shape, dt, dev, nb = _desc(out)
        tr.add("gather", nb, t, layer=tr.get("layer"), xfer=tr.get("xfer"), src=dev, dst=dev,
               shape=shape, dtype=dt, blocks=len(block_ids))
        return out

    core.take_blocks = take_blocks

    _asb = kv_codec._as_bytes

    def _as_bytes(x):
        _shape, _dt, dev, nb = _desc(x)
        copied = nb if (dev != "cpu" or not _contiguous(x)) else 0
        t = pc()
        mv = _asb(x)
        tr.add("copy_out", copied, t, layer=tr.get("layer"), xfer=tr.get("xfer"), src=dev, dst="host",
               viewed=nb - copied)
        return mv

    kv_codec._as_bytes = _as_bytes

    _pk = kv_codec._pack

    def _pack(header, arrays):
        t = pc()
        out = _pk(header, arrays)
        tr.add("pack", len(out), t, layer=header.get("layer"), xfer=tr.get("xfer"), src="host", dst="host")
        return out

    kv_codec._pack = _pack

    _enc = core.encode_kv

    def encode_kv(blocks, **kw):
        _shape, _dt, dev, _nb = _desc(blocks)
        t = pc()
        out = _enc(blocks, **kw)
        tr.add("encode", len(out), t, layer=kw.get("layer"), xfer=tr.get("xfer"), codec=kw.get("codec"),
               src=dev, dst="host")
        return out

    core.encode_kv = encode_kv

    _snd = transport.KVSender.send

    def kv_send(self, key, payload, **kw):
        hot = _snd(self, key, payload, **kw)
        tr.add("enqueue", len(payload), None, key=key, xfer=_xfer_of(key), layer=_layer_of(key),
               cls="hot" if hot else "cold", depth=self._q.qsize())
        return hot

    transport.KVSender.send = kv_send

    _save = core.WorkerSide.save_kv_layer

    def save_kv_layer(self, layer_name, kv_layer, meta):
        tr.ctx.layer = layer_name
        tr.ctx.xfer = next((r.xfer_id for r in meta.requests if not r.load), None)
        t = pc()
        n = _save(self, layer_name, kv_layer, meta)
        tr.add("save_kv_layer", 0, t, layer=layer_name, xfer=tr.get("xfer"), blobs=n)
        return n

    core.WorkerSide.save_kv_layer = save_kv_layer

    # ---- sender thread and receiver thread
    def wrap_send(cls_, via: str, dst: str) -> None:
        orig = cls_.send

        def send(self, key, payload, hot=False, **kw):
            tr.ctx.key = key
            t = pc()
            try:
                return orig(self, key, payload, hot=hot, **kw)
            finally:
                tr.add("channel_send", len(payload), t, key=key, xfer=_xfer_of(key), layer=_layer_of(key),
                       cls="hot" if hot else "cold", via=via, src="host", dst=dst)
                tr.ctx.key = None

        cls_.send = send

    wrap_send(tcpch.TcpBlobChannel, "tcp", "socket")
    wrap_send(pool.FabricBlobChannel, "fabric", "registered")

    _w = pool.FabricPool.write

    def write(self, cls, loff, nbytes, roff, imm=None, inject=True, more=False):
        t = pc()
        r = _w(self, cls, loff, nbytes, roff, imm, inject, more)
        tag = imm or 0
        key = tr.get("key")
        kind = "credit" if (tag & pool._KIND_MASK) == pool._CREDIT else "data"
        tr.add("rdma_write", nbytes, t, key=key if kind == "data" else None,
               xfer=_xfer_of(key) if kind == "data" else None, cls="hot" if cls == pool.HOT else "cold",
               kind=kind, slot=tag & pool._SLOT_MASK, src="registered", dst="wire")
        return r

    pool.FabricPool.write = write

    _cons = pool.FabricBlobChannel._consume

    def _consume(self, slot):
        key, total, off, clen = None, 0, 0, 0
        try:
            base = slot * self.slot_bytes
            buf = self.pool.buf
            _m, _bid, klen, _fl, _pad, total, off, clen = pool._HDR.unpack_from(buf, base)
            key = bytes(buf[base + pool._HDR_BYTES: base + pool._HDR_BYTES + klen]).decode(errors="replace")
        except Exception:  # noqa: BLE001
            pass
        t = pc()
        r = _cons(self, slot)
        tr.add("consume", clen, t, key=key, xfer=_xfer_of(key), layer=_layer_of(key), slot=slot, total=total,
               last=bool(off + clen >= total), src="registered", dst="host")
        return r

    pool.FabricBlobChannel._consume = _consume

    _init = pool.FabricBlobChannel.__init__

    def ch_init(self, p, nslots=8, slot_bytes=4 << 20):
        _init(self, p, nslots, slot_bytes)
        try:
            o = p._opts
            slabs = (o.rx_depth[0] + o.rx_depth[1]) * o.rx_slot_bytes
            tr.static["channel"] = {"nslots": nslots, "slot_bytes": slot_bytes, "data_region_bytes": p.data_len,
                                    "registered_bytes": p.data_len + slabs, "hot": p.describe(pool.HOT),
                                    "cold": p.describe(pool.COLD)}
        except Exception as e:  # noqa: BLE001
            tr.static["channel"] = {"error": repr(e)}

    pool.FabricBlobChannel.__init__ = ch_init

    _rcv = tcpch.TcpBlobChannel.recv

    def tcp_recv(self, timeout=None):
        t = pc()
        key, payload = _rcv(self, timeout)
        tr.add("tcp_recv", len(payload), t, key=key, xfer=_xfer_of(key), layer=_layer_of(key), src="socket",
               dst="host")
        return key, payload

    tcpch.TcpBlobChannel.recv = tcp_recv

    # ---- consumer, thread of the engine
    _wait = transport.KVReceiver.wait

    def kv_wait(self, key, timeout=30.0):
        tr.ctx.xfer, tr.ctx.layer = _xfer_of(key), _layer_of(key)
        t = pc()
        p = _wait(self, key, timeout)
        tr.add("wait", len(p) if p else 0, t, key=key, xfer=_xfer_of(key), layer=_layer_of(key))
        return p

    transport.KVReceiver.wait = kv_wait

    _dec = core.decode_kv

    def decode_kv(blob, **kw):
        t = pc()
        hdr, blocks = _dec(blob, **kw)
        shape, dt, _dev, nb = _desc(blocks)
        tr.add("unpack", nb, t, layer=hdr.get("layer"), xfer=tr.get("xfer"), codec=hdr.get("codec"), src="host",
               dst="host", shape=shape, dtype=dt)
        return hdr, blocks

    core.decode_kv = decode_kv

    _put = core.put_blocks

    def put_blocks(layer, blocks, block_ids, axis):
        _s, _d, sdev, nb = _desc(blocks)
        _s2, _d2, ddev, _n2 = _desc(layer)
        t = pc()
        n = _put(layer, blocks, block_ids, axis)
        tr.sync()
        tr.add("scatter", nb, t, layer=tr.get("layer"), xfer=tr.get("xfer"), src=sdev, dst=ddev, blocks=n)
        return n

    core.put_blocks = put_blocks

    _load = core.WorkerSide.start_load_kv

    def start_load_kv(self, meta):
        xfer = next((r.xfer_id for r in meta.requests if r.load), None)
        t = pc()
        w = _load(self, meta)
        tr.add("start_load_kv", 0, t, xfer=xfer, blocks=w)
        return w

    core.WorkerSide.start_load_kv = start_load_kv


# ------------------------------------------------------------------ summary

def summarize(events: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Per transfer and step: calls, bytes and time. Per transfer: the memory seen while it ran.

    sender_queue_peak_bytes is the largest sum of blobs that were encoded and not yet sent, and
    receiver_staged_peak_bytes the largest sum of blobs that had arrived and were not yet loaded.
    The resident memory also contains the first touch of a cache that lies in host memory.
    """
    out: Dict[str, Any] = {}
    queued = staged = 0
    for ev in events:
        x = ev.get("xfer")
        if x is None:
            continue
        d = out.setdefault(x, {"ops": {}, "rss_min": ev["rss"], "rss_max": ev["rss"],
                               "sender_queue_peak_bytes": 0, "receiver_staged_peak_bytes": 0})
        op = ev["op"]
        if op == "enqueue":
            queued += ev["nbytes"]
        elif op == "channel_send":
            queued -= ev["nbytes"]
        elif op == "tcp_recv" or (op == "consume" and ev.get("last")):
            staged += ev.get("total", ev["nbytes"])
        elif op == "wait":
            staged -= ev["nbytes"]
        d["sender_queue_peak_bytes"] = max(d["sender_queue_peak_bytes"], queued)
        d["receiver_staged_peak_bytes"] = max(d["receiver_staged_peak_bytes"], staged)
        o = d["ops"].setdefault(ev["op"], {"calls": 0, "bytes": 0, "ms": 0.0, "durs_us": []})
        o["calls"] += 1
        o["bytes"] += ev["nbytes"]
        if "dur_us" in ev:
            o["ms"] += ev["dur_us"] / 1e3
            o["durs_us"].append(ev["dur_us"])
        d["rss_min"], d["rss_max"] = min(d["rss_min"], ev["rss"]), max(d["rss_max"], ev["rss"])
        if "gpu" in ev:
            d["gpu_min"] = min(d.get("gpu_min", ev["gpu"]), ev["gpu"])
            d["gpu_max"] = max(d.get("gpu_max", ev["gpu"]), ev["gpu"])
    for d in out.values():
        for o in d["ops"].values():
            ds = sorted(o.pop("durs_us"))
            o["ms"] = round(o["ms"], 3)
            if ds:
                o["median_us"] = ds[len(ds) // 2]
                o["max_us"] = ds[-1]
    return out


def finish(tr: Tracer, harness: Dict[str, Any], args: Dict[str, Any], keep_events: bool) -> Dict[str, Any]:
    vers = {"python": platform.python_version()}
    try:
        import numpy
        vers["numpy"] = numpy.__version__
    except ImportError:
        pass
    try:
        import torch
        vers["torch"] = torch.__version__
        if tr.cuda:
            tr.static["gpu"] = {"name": torch.cuda.get_device_name(tr.device),
                                "max_memory_allocated": int(torch.cuda.max_memory_allocated(tr.device)),
                                "memory_allocated_end": int(torch.cuda.memory_allocated(tr.device))}
    except ImportError:
        pass
    rss = [e["rss"] for e in tr.events] or [tr.rss0]
    harness = {k: v for k, v in harness.items() if k != "telemetry"}
    doc = {"what": "trace of the connector data path (benchmarks/expected/kv_trace.py)",
           "host": socket.gethostname(), "role": tr.role, "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "versions": vers, "args": args, "static": tr.static,
           "memory": {"rss_start": tr.rss0, "rss_peak": max(rss), "rss_end": rss_bytes()},
           "harness": harness, "summary": summarize(tr.events)}
    if keep_events:
        doc["events"] = tr.events
    return doc


def _write(doc: Dict[str, Any], out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    p = out_dir / f"trace_{doc['role']}_{doc['host']}.json"
    with open(p, "w") as f:
        json.dump(doc, f, default=str)
    return p


def run_role(role: str, peer: str, port: int, args: Dict[str, Any], out_dir: Path, keep_events: bool) -> Path:
    tr = Tracer(role, args.get("device", "cpu"))
    install(tr)
    from middleware.vllm_plugin import loopback
    res = loopback.consumer(port, args) if role == "consumer" else loopback.producer(peer, port, args)
    return _write(finish(tr, res, args, keep_events), out_dir)


def _consumer_child(port: int, args: Dict[str, Any], out_dir: str, keep_events: bool, q: Any) -> None:
    q.put(str(run_role("consumer", "", port, args, Path(out_dir), keep_events)))


def run_both(args: Dict[str, Any], out_dir: Path, keep_events: bool) -> Tuple[Path, Path, bool]:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    ctx = mp.get_context("spawn")
    q = ctx.Queue()
    child = ctx.Process(target=_consumer_child, args=(port, dict(args, bind="127.0.0.1"), str(out_dir), keep_events, q),
                        daemon=True)
    child.start()
    p_path = run_role("producer", "127.0.0.1", port, args, out_dir, keep_events)
    c_path = Path(q.get(timeout=args.get("timeout", 120.0) + 600))
    child.join(timeout=30)
    with open(p_path) as f:
        pd = [r["digest"] for r in json.load(f)["harness"]["requests"]]
    with open(c_path) as f:
        cd = [r["digest"] for r in json.load(f)["harness"]["requests"]]
    return p_path, c_path, pd == cd


def print_summary(path: Path) -> None:
    with open(path) as f:
        doc = json.load(f)
    mem = doc["memory"]
    print(f"\n{doc['role']} on {doc['host']}: resident memory {mem['rss_start'] / 2**20:.0f} MiB at start, "
          f"{mem['rss_peak'] / 2**20:.0f} MiB at the peak")
    if "gpu" in doc["static"]:
        g = doc["static"]["gpu"]
        print(f"  GPU {g['name']}: {g['max_memory_allocated'] / 2**20:.0f} MiB allocated at the peak")
    if "channel" in doc["static"]:
        c = doc["static"]["channel"]
        if "registered_bytes" in c:
            print(f"  registered memory {c['registered_bytes'] / 2**20:.1f} MiB, {c['nslots']} slots of "
                  f"{c['slot_bytes'] / 2**20:.0f} MiB")
    for xfer, d in doc["summary"].items():
        if xfer == "lb-warmup":
            continue
        print(f"  {xfer}: resident memory +{(d['rss_max'] - d['rss_min']) / 2**20:.0f} MiB while it ran, "
              f"at most {d['sender_queue_peak_bytes'] / 2**20:.1f} MiB encoded and not yet sent, "
              f"{d['receiver_staged_peak_bytes'] / 2**20:.1f} MiB arrived and not yet loaded")
        for op, o in d["ops"].items():
            med = f"{o['median_us']:10.0f}" if "median_us" in o else " " * 10
            print(f"    {op:14s} calls {o['calls']:4d}  bytes {o['bytes']:12d}  total {o['ms']:9.2f} ms  median {med} us")


def main(argv: Optional[List[str]] = None) -> None:
    sys.path.insert(0, str(ROOT))
    from middleware.vllm_plugin import loopback
    g = loopback.GRANITE_33_2B
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--role", choices=["both", "producer", "consumer"], default="both")
    ap.add_argument("--peer", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=14600)
    ap.add_argument("--transport", choices=["tcp", "fabric"], default="tcp")
    ap.add_argument("--provider", default=None)
    ap.add_argument("--ep-type", default=None)
    ap.add_argument("--compress", choices=["scuffedquant"], default=None)
    ap.add_argument("--layers", type=int, default=g["layers"])
    ap.add_argument("--kv-heads", type=int, default=g["kv_heads"])
    ap.add_argument("--head-dim", type=int, default=g["head_dim"])
    ap.add_argument("--num-blocks", type=int, default=512)
    ap.add_argument("--block-size", type=int, default=16)
    ap.add_argument("--dtype", default="bfloat16")
    ap.add_argument("--prompt-lens", default="128,512,1024,2048,4096")
    ap.add_argument("--timeout", type=float, default=120.0)
    ap.add_argument("--device", default="cpu", help="cpu or cuda[:N]: where the model-shaped caches live")
    ap.add_argument("--out", default=str(OUT_DIR))
    ap.add_argument("--no-events", action="store_true", help="write the summary without the list of events")
    a = ap.parse_args(argv)
    args = loopback.default_args(layers=a.layers, kv_heads=a.kv_heads, head_dim=a.head_dim, block_size=a.block_size,
                                 num_blocks=a.num_blocks, dtype=a.dtype,
                                 prompt_lens=[int(x) for x in a.prompt_lens.split(",")], transport=a.transport,
                                 provider=a.provider, ep_type=a.ep_type, compress=a.compress, timeout=a.timeout,
                                 device=a.device)
    out_dir, keep = Path(a.out), not a.no_events
    if a.role == "both":
        p, c, same = run_both(args, out_dir, keep)
        print_summary(p)
        print_summary(c)
        print(f"\nboth sides hold the same bytes: {same}\nwrote {p}\nwrote {c}")
        if not same:
            sys.exit(1)
    else:
        p = run_role(a.role, a.peer, a.port, args, out_dir, keep)
        print_summary(p)
        print(f"\nwrote {p}")


if __name__ == "__main__":
    main()
