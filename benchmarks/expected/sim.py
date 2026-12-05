"""
A small discrete-event model of one transfer through the connector.

It follows the code path of middleware/vllm_plugin and middleware/fabric step by step:

  producer, thread of the forward pass   per layer: compute, gather on the device, copy to host memory,
                                         pack into one byte string, put the blob into the sender queue
  producer, sender thread                per blob, per chunk: take a credit, copy the chunk into its
                                         staging slot, post one write; return when the last write of the
                                         blob has completed locally
  link                                   one first-in first-out server at the rate of the wire
  consumer, receiver thread              per chunk: copy it out of the receive slot, return the credit;
                                         per blob: bytes() of the assembled data, then hand it over
  consumer, thread of the engine         per layer, in order: wait for the blob, unpack, copy to the
                                         device and write the blocks; then the first decode step

Two things that the code implies are modeled as resources: the interpreter lock of each process (the
packing and the two slice copies of the channel hold it, the steps in torch, numpy and libfabric do
not), and the processor cores of each host. A fixed cost per layer and per chunk stands for the
interpreter between the steps. Times are in microseconds.

The model has no packet loss, no retransmission, no other traffic and one request at a time. A
thread that polls is not charged for a core while it has nothing to do.
"""

from __future__ import annotations

import heapq
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Dict, Generator, Iterable, List, Optional, Tuple


class Sim:
    def __init__(self) -> None:
        self.now = 0.0
        self._q: List[Tuple[float, int, Any, tuple]] = []
        self._n = 0

    def call_at(self, t: float, fn: Any, *a: Any) -> None:
        heapq.heappush(self._q, (t, self._n, fn, a))
        self._n += 1

    def start(self, gen: Generator) -> None:
        self._step(gen, None)

    def _step(self, gen: Generator, value: Any) -> None:
        try:
            req = gen.send(value)
        except StopIteration:
            return
        kind = req[0]
        if kind == "delay":
            self.call_at(self.now + max(req[1], 0.0), self._step, gen, None)
        elif kind == "lock":
            req[1].acquire(self, gen)
        elif kind == "unlock":
            req[1].release(self)
            self.call_at(self.now, self._step, gen, None)
        elif kind == "get":
            req[1].get(self, gen)
        elif kind == "until":
            req[1].wait(self, gen)
        else:
            raise ValueError(kind)

    def run(self) -> None:
        while self._q:
            t, _n, fn, a = heapq.heappop(self._q)
            self.now = t
            fn(*a)


class Resource:
    """k units, granted in the order of the requests."""

    def __init__(self, k: int = 1) -> None:
        self.free = k
        self.waiters: deque = deque()

    def acquire(self, sim: Sim, gen: Generator) -> None:
        if self.free > 0:
            self.free -= 1
            sim.call_at(sim.now, sim._step, gen, None)
        else:
            self.waiters.append(gen)

    def release(self, sim: Sim) -> None:
        if self.waiters:
            sim.call_at(sim.now, sim._step, self.waiters.popleft(), None)
        else:
            self.free += 1


class Store:
    def __init__(self, items: Iterable[Any] = ()) -> None:
        self.items: deque = deque(items)
        self.waiters: deque = deque()

    def put(self, sim: Sim, item: Any) -> None:
        if self.waiters:
            sim.call_at(sim.now, sim._step, self.waiters.popleft(), item)
        else:
            self.items.append(item)

    def get(self, sim: Sim, gen: Generator) -> None:
        if self.items:
            sim.call_at(sim.now, sim._step, gen, self.items.popleft())
        else:
            self.waiters.append(gen)


class Event:
    def __init__(self) -> None:
        self.t: Optional[float] = None
        self.waiters: List[Generator] = []

    def set(self, sim: Sim) -> None:
        if self.t is None:
            self.t = sim.now
            for g in self.waiters:
                sim.call_at(sim.now, sim._step, g, None)
            self.waiters = []

    def wait(self, sim: Sim, gen: Generator) -> None:
        if self.t is not None:
            sim.call_at(sim.now, sim._step, gen, None)
        else:
            self.waiters.append(gen)


STEPS = ("gather", "copy_out", "pack", "stage", "consume", "finalize", "unpack", "scatter")


@dataclass
class Host:
    """One server: time = fixed_us + bytes / bytes_per_s for every step, and its cores."""
    steps: Dict[str, Tuple[float, float]]
    cores: int = 16
    gpu: bool = True                       # the cache is on a GPU: gather and scatter need no core

    def us(self, step: str, nbytes: float) -> float:
        fixed, rate = self.steps[step]
        return fixed + nbytes / rate * 1e6

    @classmethod
    def from_profile(cls, prof: Dict[str, Any], cores: int = 16) -> "Host":
        s = prof["steps"]
        g = lambda k: (float(s[k]["fixed_us"]), float(s[k]["bytes_per_s"]))  # noqa: E731
        enc, pack = g("encode"), g("pack")
        co_fixed = max(enc[0] - pack[0], 0.0)
        inv = 1.0 / enc[1] - 1.0 / pack[1]
        steps = {k: g(k) for k in ("gather", "pack", "stage", "consume", "finalize", "unpack", "scatter")}
        steps["copy_out"] = (co_fixed, 1.0 / inv if inv > 1e-15 else 1e15)
        return cls(steps, cores, str(prof.get("info", {}).get("device", "cpu")).startswith("cuda"))


@dataclass
class Link:
    kind: str = "rdma"                     # "rdma": chunks with credits; "tcp": one stream
    bits_per_s: float = 100e9              # the wire, or the software path where that is slower
    mtu: int = 4096
    pkt_overhead: int = 82                 # Ethernet, IP, UDP, transport header, checksums, preamble and gap
    hot_latency_us: float = 8.0            # one way, for a credit of 8 bytes or an acknowledgement
    tcp_bytes_per_s: float = 2.5e9         # ceiling of one TCP stream from the copies in the kernels

    def wire_us(self, nbytes: int) -> float:
        pk = -(-nbytes // self.mtu)
        return (nbytes + pk * self.pkt_overhead) * 8 / self.bits_per_s * 1e6


@dataclass
class Result:
    push_us: float = 0.0                   # the producer: first layer to the last blob completed locally
    prefill_end_us: float = 0.0            # the forward pass with its saves has finished
    load_start_us: float = 0.0             # the engine on the decode side starts to load
    load_end_us: float = 0.0               # every layer is in the cache of the decode side
    first_token_us: float = 0.0
    last_staged_us: float = 0.0            # the last blob has arrived in host memory of the decode side
    waited_us: float = 0.0                 # of the load: time the engine waited for blobs to arrive
    busy: Dict[str, float] = field(default_factory=dict)   # time spent per step, summed over the layers
    chunks: int = 0
    wire_bytes: int = 0


def simulate(blob_bytes: int, layers: int, prod: Host, cons: Host, link: Link, *,
             chunk_cap: int, nslots: int = 8, slot_header: int = 64, key_bytes: int = 67,
             payload_bytes: Optional[int] = None, layer_us: float = 0.0, tail_us: float = 0.0,
             load_after_prefill: bool = False, handover_us: float = 0.0, first_decode_us: float = 0.0,
             same_host: bool = False, prod_layer_overhead_us: float = 0.0,
             cons_layer_overhead_us: float = 0.0, encode: bool = True, decode: bool = True,
             chunk_overhead_us: float = 0.0) -> Result:
    """One request. blob_bytes is the encoded size of one layer, payload_bytes the tensor inside it."""
    sim = Sim()
    B = payload_bytes if payload_bytes is not None else blob_bytes
    res = Result()
    busy: Dict[str, float] = {s: 0.0 for s in STEPS + ("overhead",)}
    cores_p = Resource(prod.cores)
    cores_c = cores_p if same_host else Resource(cons.cores)
    gil_p, gil_c = Resource(1), Resource(1)
    wire = Resource(1)
    sendq, rxq, credits = Store(), Store(), Store(range(nslots))
    staged = [Event() for _ in range(layers)]
    sent = [Event() for _ in range(layers)]
    prefill_end, pushed, load_start = Event(), Event(), Event()

    def cpu(cores: Resource, dt: float, step: str, gil: Optional[Resource] = None):
        if gil is not None:
            yield ("lock", gil)
        yield ("lock", cores)
        yield ("delay", dt)
        yield ("unlock", cores)
        if gil is not None:
            yield ("unlock", gil)
        busy[step] += dt

    def dev(host: Host, cores: Resource, dt: float, step: str):
        if host.gpu:
            yield ("delay", dt)
            busy[step] += dt
        else:
            yield from cpu(cores, dt, step)

    def producer():
        for i in range(layers):
            if layer_us:
                yield ("delay", layer_us)
            if encode:                                         # False: the blob exists already (E6)
                yield from dev(prod, cores_p, prod.us("gather", B), "gather")
                yield from cpu(cores_p, prod.us("copy_out", B), "copy_out")
                yield from cpu(cores_p, prod.us("pack", blob_bytes), "pack", gil_p)
            if prod_layer_overhead_us:                        # the interpreter between the steps of one layer
                yield from cpu(cores_p, prod_layer_overhead_us, "overhead", gil_p)
            sendq.put(sim, i)
        if tail_us:
            yield ("delay", tail_us)
        sendq.put(sim, "done")
        prefill_end.set(sim)

    def on_wire(i: int, slot: int, c: int, last: bool, done: Event):
        nb = c + slot_header + key_bytes
        yield ("lock", wire)
        yield ("delay", link.wire_us(nb))
        yield ("unlock", wire)
        res.wire_bytes += nb
        rxq.put(sim, (i, slot, c, last))
        yield ("delay", link.hot_latency_us)
        done.set(sim)

    def sender_rdma():
        while True:
            i = yield ("get", sendq)
            if i == "done":
                yield ("delay", link.hot_latency_us)          # the marker, on the hot endpoint
                pushed.set(sim)
                return
            off, done = 0, None
            while off < blob_bytes:
                c = min(chunk_cap, blob_bytes - off)
                slot = yield ("get", credits)
                yield from cpu(cores_p, prod.us("stage", c) + chunk_overhead_us, "stage", gil_p)
                done = Event()
                sim.start(on_wire(i, slot, c, off + c >= blob_bytes, done))
                res.chunks += 1
                off += c
            yield ("until", done)
            sent[i].set(sim)

    def receiver_rdma():
        while True:
            i, slot, c, last = yield ("get", rxq)
            yield from cpu(cores_c, cons.us("consume", c) + chunk_overhead_us, "consume", gil_c)
            sim.call_at(sim.now + link.hot_latency_us, credits.put, sim, slot)
            if last:
                yield from cpu(cores_c, cons.us("finalize", blob_bytes), "finalize", gil_c)
                staged[i].set(sim)

    # one TCP stream: the wire, the copies in the kernels, and the receiver filling a new bytearray; a slower
    # receiver holds the sender back through the socket buffers
    stream = min(link.bits_per_s / 8, link.tcp_bytes_per_s, cons.steps["consume"][1])

    def sender_tcp():
        while True:
            i = yield ("get", sendq)
            if i == "done":
                yield ("delay", link.hot_latency_us)
                pushed.set(sim)
                return
            rxq.put(sim, i)
            yield from cpu(cores_p, blob_bytes / stream * 1e6 + chunk_overhead_us, "stage")   # sendall: the copy into the kernel
            res.chunks += 1
            res.wire_bytes += blob_bytes + 15 + key_bytes
            sent[i].set(sim)

    def receiver_tcp():
        while True:
            i = yield ("get", rxq)
            yield from cpu(cores_c, blob_bytes / stream * 1e6 + chunk_overhead_us, "consume")  # recv_into a new bytearray
            yield ("until", sent[i])
            yield from cpu(cores_c, cons.us("finalize", blob_bytes), "finalize", gil_c)
            staged[i].set(sim)

    def consumer():
        yield ("until", load_start)
        res.load_start_us = sim.now
        for i in range(layers):
            t = sim.now
            yield ("until", staged[i])
            res.waited_us += sim.now - t
            if not decode:
                continue
            yield from cpu(cores_c, cons.us("unpack", blob_bytes), "unpack")
            yield from dev(cons, cores_c, cons.us("scatter", B), "scatter")
            if cons_layer_overhead_us:
                yield from cpu(cores_c, cons_layer_overhead_us, "overhead")
        res.load_end_us = sim.now
        if first_decode_us:
            yield ("delay", first_decode_us)
        res.first_token_us = sim.now

    def starter():
        if load_after_prefill:
            yield ("until", prefill_end)
            yield ("delay", handover_us)
        load_start.set(sim)

    sim.start(producer())
    sim.start(sender_tcp() if link.kind == "tcp" else sender_rdma())
    sim.start(receiver_tcp() if link.kind == "tcp" else receiver_rdma())
    sim.start(consumer())
    sim.start(starter())
    sim.run()
    res.push_us = pushed.t or 0.0
    res.prefill_end_us = prefill_end.t or 0.0
    res.last_staged_us = max((e.t or 0.0) for e in staged)
    res.busy = busy
    return res
