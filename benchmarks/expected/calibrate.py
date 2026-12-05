#!/usr/bin/env python3
"""
Time the copy steps of the connector path on this machine, and write a hardware profile for
benchmarks/expected/expected.py.

The steps on the device and in the codec are timed through the functions of the repository
(take_blocks, encode_kv, decode_kv, put_blocks) on one layer of a model-shaped cache. The two copies
of the blob channel are timed as the channel executes them: a slice assignment into memory that has
been touched before (the staging slot), and a slice assignment into a new bytearray followed by
bytes() (the receive side). "encode" starts from the blocks on the device and "pack" from the same
blocks in host memory, so their difference is the copy from the device to host memory.

    python -m benchmarks.expected.calibrate --name server4 --device cuda:0 --link-gbps 100
    python -m benchmarks.expected.calibrate --name server3 --device cuda:0 --link-gbps 100
    python -m benchmarks.expected.calibrate --name here                      # host memory only

Each step is fitted as  time = fixed + bytes / rate  over the prompt lengths, and the profile holds
the two numbers of every step with the samples behind them. With no GPU the device steps are those
of host memory, which says nothing about a GPU.

Writes benchmarks/expected/profiles/<name>.measured.json.
"""

from __future__ import annotations

import argparse
import json
import platform
import socket
import statistics
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
PROFILES = Path(__file__).resolve().parent / "profiles"
STEPS = ("gather", "encode", "pack", "stage", "consume", "finalize", "unpack", "scatter")


def _median_us(fn: Callable[[], Any], repeats: int, sync: Callable[[], None]) -> float:
    fn()
    sync()                                  # first call: allocation, first touch, lazy initialization
    out = []
    for _ in range(repeats):
        sync()
        t = time.perf_counter()
        fn()
        sync()
        out.append((time.perf_counter() - t) * 1e6)
    return statistics.median(out)


def fit(samples: Dict[int, float]) -> Tuple[float, float]:
    """Least squares for time_us = fixed_us + bytes / rate. Returns (fixed_us, bytes_per_s)."""
    xs = np.array(sorted(samples), dtype=np.float64)
    ys = np.array([samples[int(x)] for x in xs], dtype=np.float64)
    if len(xs) < 2:
        return 0.0, float(xs[0] / max(ys[0], 1e-9) * 1e6)
    slope, icpt = np.polyfit(xs, ys, 1)
    if slope <= 0:                           # too fast to resolve at these sizes
        return float(max(ys.min(), 0.0)), float("inf")
    return float(max(icpt, 0.0)), float(1e6 / slope)


def _socket_rate(nbytes: int) -> float:
    """Bytes per second of one TCP stream over the loopback interface, as TcpBlobChannel sends and receives."""
    import socket as _s
    import threading
    srv = _s.socket(_s.AF_INET, _s.SOCK_STREAM)
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)
    a = _s.create_connection(srv.getsockname())
    b, _addr = srv.accept()
    srv.close()
    a.setsockopt(_s.IPPROTO_TCP, _s.TCP_NODELAY, 1)
    payload = memoryview(bytearray(b"\x01" * nbytes))
    got = bytearray(nbytes)

    def rx() -> None:
        view, n = memoryview(got), 0
        while n < nbytes:
            r = b.recv_into(view[n:], nbytes - n)
            if r == 0:
                break
            n += r

    best = 0.0
    for _ in range(3):
        th = threading.Thread(target=rx)
        t = time.perf_counter()
        th.start()
        a.sendall(payload)
        th.join()
        best = max(best, nbytes / (time.perf_counter() - t))
    a.close()
    b.close()
    return best


def run(device: str, prompt_lens: List[int], repeats: int, geom: Dict[str, int], dtype: str,
        block_size: int, nslots: int, slot_bytes: int) -> Dict[str, Any]:
    sys.path.insert(0, str(ROOT))
    from middleware.vllm_plugin.kv_codec import decode_kv, encode_kv
    from middleware.vllm_plugin.kv_layout import put_blocks, take_blocks

    cuda = device.startswith("cuda")
    use_torch = cuda
    torch = None
    try:
        import torch as _t
        torch, use_torch = _t, True
    except ImportError:
        if cuda:
            raise SystemExit("a GPU device needs torch")

    def sync() -> None:
        if cuda:
            torch.cuda.synchronize(device)

    nb_max = -(-max(prompt_lens) // block_size)
    num_blocks = max(2 * nb_max, 64)
    shape = (2, num_blocks, block_size, geom["kv_heads"], geom["head_dim"])
    rng = np.random.default_rng(0)
    if use_torch:
        tdt = getattr(torch, dtype)
        src = torch.randn(shape).to(tdt).to(device)
        dst = torch.zeros(shape, dtype=tdt, device=device)
    else:
        npdt = np.float16 if dtype in ("bfloat16", "float16") else np.float32
        src = rng.standard_normal(shape).astype(npdt)
        dst = np.zeros(shape, npdt)
        dst[...] = 0                                           # touch the pages once
    arena = bytearray(2 * nslots * slot_bytes)                 # stands for the registered region
    arena[:] = b"\x01" * len(arena)
    aview = memoryview(arena)
    key = "0" * 36 + "/model.layers.39.self_attn.attn"
    cap = slot_bytes - 64 - len(key)

    samples: Dict[str, Dict[int, float]] = {s: {} for s in STEPS}
    sizes: Dict[int, int] = {}
    for n in prompt_lens:
        nb = -(-n // block_size)
        ids = rng.choice(num_blocks, nb, replace=False).tolist()
        blocks = take_blocks(src, ids, 1)
        blob = encode_kv(blocks, layer="model.layers.39.self_attn.attn", axis=1, block_size=block_size, num_tokens=n)
        total = len(blob)
        sizes[n] = total
        bview = memoryview(blob)
        chunks = [(o, min(cap, total - o)) for o in range(0, total, cap)]

        samples["gather"][total] = _median_us(lambda: take_blocks(src, ids, 1), repeats, sync)
        samples["encode"][total] = _median_us(
            lambda: encode_kv(blocks, layer="model.layers.39.self_attn.attn", axis=1, block_size=block_size,
                              num_tokens=n), repeats, sync)
        host = blocks.to("cpu") if (use_torch and cuda) else blocks
        samples["pack"][total] = _median_us(
            lambda: encode_kv(host, layer="model.layers.39.self_attn.attn", axis=1, block_size=block_size,
                              num_tokens=n), repeats, lambda: None)

        def stage() -> None:                                    # as FabricBlobChannel.send copies each chunk
            for i, (o, c) in enumerate(chunks):
                a = (nslots + i % nslots) * slot_bytes + 64 + len(key)
                aview[a:a + c] = bview[o:o + c]

        for i, (o, c) in enumerate(chunks):                     # the receive slots hold the chunks
            a = (i % nslots) * slot_bytes + 64 + len(key)
            aview[a:a + c] = bview[o:o + c]

        def consume() -> bytearray:                             # as FabricBlobChannel._consume copies them out
            st = bytearray(total)
            for i, (o, c) in enumerate(chunks):
                a = (i % nslots) * slot_bytes + 64 + len(key)
                st[o:o + c] = aview[a:a + c]
            return st

        st0 = consume()
        samples["stage"][total] = _median_us(stage, repeats, lambda: None)
        samples["consume"][total] = _median_us(consume, repeats, lambda: None)
        samples["finalize"][total] = _median_us(lambda: bytes(st0), repeats, lambda: None)
        samples["unpack"][total] = _median_us(lambda: decode_kv(blob, want_torch=use_torch), repeats, lambda: None)
        _hdr, host_blocks = decode_kv(blob, want_torch=use_torch)
        samples["scatter"][total] = _median_us(lambda: put_blocks(dst, host_blocks, ids, 1), repeats, sync)

    steps = {}
    for s in STEPS:
        fixed, rate = fit(samples[s])
        steps[s] = {"fixed_us": round(fixed, 2), "bytes_per_s": rate if rate != float("inf") else 1e15,
                    "samples_us": {str(k): round(v, 2) for k, v in samples[s].items()}}
    info: Dict[str, Any] = {"device": device, "torch": getattr(torch, "__version__", None),
                            "numpy": np.__version__, "python": platform.python_version(),
                            "machine": platform.machine(), "processor": platform.processor()}
    if cuda:
        info["gpu"] = torch.cuda.get_device_name(device)
        info["gpu_memory_bytes"] = int(torch.cuda.get_device_properties(device).total_memory)
    return {"steps": steps, "blob_bytes_by_prompt": {str(k): v for k, v in sizes.items()}, "info": info,
            "dtype": dtype, "repeats": repeats, "tcp_loopback_bytes_per_s": _socket_rate(64 << 20)}


def main(argv: Optional[List[str]] = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--name", default=socket.gethostname(), help="name of the profile, for example server3")
    ap.add_argument("--device", default="cpu", help="cpu or cuda[:N]")
    ap.add_argument("--prompt-lens", default="128,512,1024,2048,4096")
    ap.add_argument("--repeats", type=int, default=9)
    ap.add_argument("--dtype", default="bfloat16", help="dtype of the cache: bfloat16 or float16")
    ap.add_argument("--link-gbps", type=float, default=None, help="rate of the link to the peer, if known")
    ap.add_argument("--kv-heads", type=int, default=8)
    ap.add_argument("--head-dim", type=int, default=64)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    res = run(a.device, [int(x) for x in a.prompt_lens.split(",")], a.repeats,
              {"kv_heads": a.kv_heads, "head_dim": a.head_dim}, a.dtype, 16, 8, 4 << 20)
    doc = {"what": "hardware profile measured by benchmarks/expected/calibrate.py", "name": a.name,
           "host": socket.gethostname(), "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "measured": True, "link_gbps": a.link_gbps, **res}
    out = Path(a.out) if a.out else PROFILES / f"{a.name}.measured.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w") as f:
        json.dump(doc, f, indent=1)
    print(f"{a.name} on {doc['host']}, device {a.device}")
    print(f"{'step':10s} {'fixed':>10s} {'rate':>12s}   time for one layer at each prompt length (us)")
    for s in STEPS:
        st = res["steps"][s]
        rate = st["bytes_per_s"]
        rtxt = f"{rate / 1e9:9.2f} GB/s" if rate < 1e14 else "   very fast"
        print(f"{s:10s} {st['fixed_us']:8.1f}us {rtxt}   " + "  ".join(f"{v:9.1f}" for v in st["samples_us"].values()))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
