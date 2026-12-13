#!/usr/bin/env python3
"""
Computational checks of the formal statements of the thesis
"Adaptive RDMA Middleware for Disaggregated LLM Inference over Commodity Ethernet".

Each check is written from the statement and the pseudocode in the thesis text only.
It imports nothing from the repository, so a pass says that the statement holds for
an independent implementation of what the thesis describes.

What a check is, and is not:
  exact       finite, exhaustive or exact arithmetic: the statement is verified for the
              cases named (not for all sizes)
  model check every reachable state of a small instance of a protocol is visited
  random      a property test over random inputs (evidence, not a proof)
  numeric     floating point or Monte Carlo, with the tolerance printed

Run:  python3 validate_proofs.py            (about three minutes on two cores, about 3 GB of memory)
      python3 validate_proofs.py --json out.json
Needs numpy and scipy. Standard library otherwise.
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import random
import sys
import zlib
from collections import deque
from fractions import Fraction

import numpy as np
from scipy import integrate, stats

RESULTS = []


def record(ident, title, kind, ok, detail):
    RESULTS.append(dict(id=ident, title=title, kind=kind, ok=bool(ok), detail=detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {ident:<10} {kind:<11} {title}\n             {detail}")


# ----------------------------------------------------------------------------------------
# Arithmetic of chapters 3, 5 and 8 (equations 3.1 to 3.5, 5.1, 5.4, table of lower bounds)
# ----------------------------------------------------------------------------------------
def check_arithmetic():
    MiB = 2 ** 20
    C10, C60 = 10e9, 60e9   # the lab pair, and the home pair as limited by its PCIe 3.0 slot
    ok, notes = True, []

    def near(name, got, want, tol):
        nonlocal ok
        good = abs(got - want) <= tol
        ok &= good
        notes.append(f"{name}={got:.4g} (thesis {want})" + ("" if good else " MISMATCH"))

    # eq. 3.1: cache size of Granite 3.3 2B
    per_tok_layer = 2 * 8 * 64 * 2
    near("bytes/token/layer", per_tok_layer, 2048, 0)
    near("KiB/token", per_tok_layer * 40 / 1024, 80, 0)
    near("MiB for 2,048 tokens", per_tok_layer * 40 * 2048 / MiB, 160, 0)
    # eq. 3.2: wire time, and with 82 bytes of overhead per RoCEv2 packet
    t = 8 * 160 * MiB / C10 * 1e3
    near("t_wire ms", t, 134.2, 0.05)
    near("t_wire 4096-byte packets ms", t * (4096 + 82) / 4096, 137, 0.5)
    near("t_wire 1024-byte packets ms", t * (1024 + 82) / 1024, 145, 0.5)
    # eq. 3.3: wait behind four 1 MiB blocks
    near("FIFO wait behind 4 MiB ms", 8 * 4 * MiB / C10 * 1e3, 3.36, 0.005)
    # table 3.2: Pollaczek-Khinchine, non-preemptive priority, packet interleaving
    Sc, Sh = 8 * MiB / C10, 8 * 4096 / C10
    lam_c, lam_h = 0.6 / Sc, 10_000.0
    rho_h = lam_h * Sh
    rho = 0.6 + rho_h
    R = (lam_c * Sc ** 2 + lam_h * Sh ** 2) / 2          # mean residual work found by an arrival
    near("FIFO mean wait ms", R / (1 - rho) * 1e3, 0.69, 0.005)
    near("priority mean hot wait ms", R / (1 - rho_h) * 1e3, 0.26, 0.005)
    pk = (lam_c * (MiB // 4096) + lam_h) * Sh ** 2 / 2   # cold messages cut into 4096-byte packets
    near("interleaved mean hot wait us", pk / (1 - rho_h) * 1e6, 1.07, 0.005)
    # section 5.3.3: credit window of 8 slots of 4 MiB (eq. 5.1)
    near("t_credit limit at 10 Gb/s ms", 8 * 8 * 4 * MiB / C10 * 1e3, 27, 0.5)
    near("t_credit limit at 60 Gb/s ms", 8 * 8 * 4 * MiB / C60 * 1e3, 4.5, 0.05)
    # table of lower bounds in chapter 8: at 10 Gb/s with 4,096-byte packets and 82 bytes of overhead
    # per packet; at 60 Gb/s, the limit of the PCIe 3.0 slot of the home pair, 7,500 MB/s of payload
    f = (4096 + 82) / 4096
    near("payload rate 10 Gb/s MB/s", C10 / 8 / f / 1e6, 1225, 0.6)
    near("payload rate 60 Gb/s MB/s", C60 / 8 / 1e6, 7500, 0)
    for mib, want10, want60 in [(1, 0.86, 0.14), (32, 27.4, 4.5), (10, 8.6, 1.4), (40, 34.2, 5.6),
                                (80, 68.5, 11.2), (160, 136.9, 22.4), (320, 273.8, 44.7)]:
        near(f"{mib} MiB at 10 Gb/s ms", 8 * mib * MiB / C10 * f * 1e3, want10, 0.06)
        near(f"{mib} MiB at 60 Gb/s ms", 8 * mib * MiB / C60 * 1e3, want60, 0.05)
    # section 6.4: the two switching rules with the default parameters
    a, b, mh, mc = 2, 1, 10_000, 2_000
    near("implemented rule threshold q_H/q_C", b * mc / (a * mh), 0.1, 0)
    near("consistent rule threshold q_H/q_C", (b / mc) / (a / mh), 2.5, 0)
    # equation of the sketch bound: sqrt(pi / (2 m)) at m = 256
    near("sketch factor at m=256", math.sqrt(math.pi / 512), 0.078, 0.0005)
    bad = [n for n in notes if "MISMATCH" in n]
    record("arith", "Arithmetic of eqs. 3.1-3.4 and 5.1, the switching rules, the sketch factor and the table of lower bounds", "exact", ok,
           f"{len(notes)} values recomputed, {len(bad)} mismatches" + ("" if ok else ": " + "; ".join(bad)))


# ----------------------------------------------------------------------------------------
# Proposition 2.1: with a causal mask, keys and values of positions 1..t do not change
# when a token is appended
# ----------------------------------------------------------------------------------------
def tiny_transformer_kv(tokens, params, causal=True):
    """A small decoder-only transformer in float64. Returns the keys and values of every layer."""
    emb, pos, layers = params["emb"], params["pos"], params["layers"]
    T = len(tokens)
    x = emb[tokens] + pos[:T]
    kv = []
    for L in layers:
        h = x - x.mean(axis=1, keepdims=True)              # normalisation of each position on its own
        h = h / np.sqrt((h ** 2).mean(axis=1, keepdims=True) + 1e-6)
        H, dh = L["heads"], L["dh"]
        q = (h @ L["Wq"]).reshape(T, H, dh)
        k = (h @ L["Wk"]).reshape(T, H, dh)
        v = (h @ L["Wv"]).reshape(T, H, dh)
        kv.append((k.copy(), v.copy()))
        out = np.zeros_like(q)
        for hd in range(H):
            s = q[:, hd] @ k[:, hd].T / math.sqrt(dh)
            if causal:
                s = np.where(np.tril(np.ones((T, T), bool)), s, -np.inf)
            w = np.exp(s - s.max(axis=1, keepdims=True))
            w = w / w.sum(axis=1, keepdims=True)
            out[:, hd] = w @ v[:, hd]
        x = x + out.reshape(T, H * dh) @ L["Wo"]
        x = x + np.maximum(x @ L["W1"], 0) @ L["W2"]       # two-layer network, position by position
    return kv


def check_prop_2_1():
    rng = np.random.default_rng(7)
    vocab, d, H, nl, tmax = 50, 32, 4, 6, 24
    params = dict(emb=rng.normal(size=(vocab, d)), pos=rng.normal(size=(tmax + 1, d)), layers=[])
    for _ in range(nl):
        params["layers"].append(dict(heads=H, dh=d // H, Wq=rng.normal(size=(d, d)) / 5, Wk=rng.normal(size=(d, d)) / 5,
                                     Wv=rng.normal(size=(d, d)) / 5, Wo=rng.normal(size=(d, d)) / 5,
                                     W1=rng.normal(size=(d, 2 * d)) / 5, W2=rng.normal(size=(2 * d, d)) / 5))
    worst, worst_nomask = 0.0, 0.0
    for trial in range(40):
        t = int(rng.integers(1, tmax))
        toks = rng.integers(0, vocab, size=t + 1)
        for causal in (True, False):
            a = tiny_transformer_kv(toks[:t], params, causal)
            b = tiny_transformer_kv(toks, params, causal)
            diff = max(max(np.abs(ka - kb[:t]).max(), np.abs(va - vb[:t]).max()) for (ka, va), (kb, vb) in zip(a, b))
            if causal:
                worst = max(worst, diff)
            else:
                worst_nomask = max(worst_nomask, diff)
    # Row-wise BLAS calls on a longer matrix may round differently, so allow the last bits.
    ok = worst < 1e-9 and worst_nomask > 1e-3
    record("P2.1", "The cache is exact (keys and values of earlier positions do not change)", "numeric", ok,
           f"6 layers, 4 heads, 40 random prompts: largest difference with the mask {worst:.1e}; "
           f"without the mask {worst_nomask:.2f} (the control fails, as it should)")


# ----------------------------------------------------------------------------------------
# Proposition 6.1 and algorithm 6.1: the phase detector never reports decode on layer-ordered
# traffic; the counts quoted in sections 6.2.1, 8.5 and 8.5.1
# ----------------------------------------------------------------------------------------
class PhaseDetector:
    def __init__(self):
        self.window = deque(maxlen=8)
        self.last = "unknown"

    def phase(self, layer):
        self.window.append(layer)
        w = list(self.window)
        if len(w) < 3:
            return self.last
        if all(b == a + 1 for a, b in zip(w, w[1:])):
            self.last = "prefill"
        elif w[-1] == w[-2] == w[-3]:
            self.last = "decode"
        else:
            self.last = "unknown"
        return self.last


def phase_counts(layers):
    d, c = PhaseDetector(), dict(prefill=0, decode=0, unknown=0)
    for l in layers:
        c[d.phase(l)] += 1
    return c


def check_prop_6_1():
    never = True
    for L in range(2, 129):                       # every model depth from 2 to 128 layers
        for start in range(L):                    # every phase of the cycle at which the stream may begin
            stream = [(start + i) % L for i in range(4 * L + 16)]
            never &= phase_counts(stream)["decode"] == 0
    c8000 = phase_counts([i % 40 for i in range(8000)])
    c1000 = phase_counts([i % 32 for i in range(1000)])
    c64 = phase_counts(list(range(32)) + list(range(32)))
    control = phase_counts([5] * 20)["decode"]    # a stream that does repeat a layer is reported as decode
    ok = (never and c8000 == dict(prefill=6605, decode=0, unknown=1395)
          and c1000 == dict(prefill=781, decode=0, unknown=219)
          and c64 == dict(prefill=55, decode=0, unknown=9) and control > 0)
    record("P6.1", "The static detector never reports decode", "exact", ok,
           f"no decode label for L=2..128 from every starting layer; 8,000 transfers at L=40 give {c8000['prefill']}/"
           f"{c8000['unknown']}/0 (thesis 6,605/1,395/0); 1,000 at L=32 give {c1000['prefill']}/{c1000['unknown']}/0 "
           f"(thesis 781/219/0); two passes of 32 give {c64['prefill']}/{c64['unknown']}/0 (thesis 55/9/0)")


# ----------------------------------------------------------------------------------------
# Lemmas 6.7 and 6.8: the rotation is orthogonal; every rotated coordinate has mean 0, variance 1/d
# ----------------------------------------------------------------------------------------
def hadamard(d):
    H = np.array([[1]], dtype=np.int64)
    while H.shape[0] < d:
        H = np.block([[H, H], [H, -H]])
    return H


def check_lemma_6_7():
    ok = True
    for k in range(0, 11):                         # d = 1 .. 1024, integer arithmetic
        d = 2 ** k
        H = hadamard(d)
        ok &= np.array_equal(H @ H.T, d * np.eye(d, dtype=np.int64))
    rng = np.random.default_rng(1)
    worst = 0.0
    for d in (8, 64, 128, 512):
        D = np.diag(rng.choice([-1.0, 1.0], size=d))
        R = hadamard(d) @ D / math.sqrt(d)
        u, v = rng.normal(size=d), rng.normal(size=d)
        worst = max(worst, np.abs(R @ R.T - np.eye(d)).max(), abs((R @ u) @ (R @ v) - u @ v),
                    np.abs(R.T @ (R @ u) - u).max())
    ok &= worst < 1e-10
    record("L6.7", "The rotation is orthogonal", "exact", ok,
           f"H H^T = d I in integers for d = 1 .. 1024; R R^T = I, inner products and R^T R u = u within {worst:.1e}")


def check_lemma_6_8():
    ok, detail = True, []
    for d in (2, 4, 8, 16):                        # all 2^d sign patterns, exact rational arithmetic
        H = hadamard(d)
        rng = random.Random(d)
        raw = [Fraction(rng.randint(-9, 9), rng.randint(1, 9)) for _ in range(d)]
        n2 = sum(x * x for x in raw)               # squared length; work with d*y_i^2*n2 to stay rational
        mean = [Fraction(0)] * d
        second = [Fraction(0)] * d
        for signs in itertools.product((-1, 1), repeat=d):
            for i in range(d):
                yi = sum(int(H[i, j]) * signs[j] * raw[j] for j in range(d))   # sqrt(d)*|u|*y_i
                mean[i] += yi
                second[i] += yi * yi
        count = 2 ** d
        good = all(m == 0 for m in mean) and all(s / count == n2 for s in second)   # E[y_i^2] = 1/d
        ok &= good
        detail.append(f"d={d}: {count} patterns")
    record("L6.8", "Every rotated coordinate has mean 0 and variance 1/d", "exact", ok,
           "exact over all sign patterns, " + ", ".join(detail) + " (rational arithmetic, equality not tolerance)")


# ----------------------------------------------------------------------------------------
# Proposition 6.15: what the 32-bit cyclic redundancy check detects
# ----------------------------------------------------------------------------------------
G = 0x104C11DB7                                    # x^32+x^26+x^23+x^22+x^16+x^12+x^11+x^10+x^8+x^7+x^5+x^4+x^2+x+1


def pmod(a, m=G):
    dm = m.bit_length()
    while a.bit_length() >= dm:
        a ^= m << (a.bit_length() - dm)
    return a


def pmulmod(a, b, m=G):
    r = 0
    while b:
        if b & 1:
            r ^= a
        b >>= 1
        a <<= 1
        if a.bit_length() >= m.bit_length():
            a ^= m
    return pmod(r, m)


def ppowmod_x(e, m=G):
    """x^e mod m over GF(2)."""
    result, base = 1, 2
    while e:
        if e & 1:
            result = pmulmod(result, base, m)
        base = pmulmod(base, base, m)
        e >>= 1
    return result


def check_prop_6_15():
    n = 2 ** 32 - 1
    primes = [3, 5, 17, 257, 65537]
    assert math.prod(primes) == n
    terms = bin(G).count("1")
    order_ok = ppowmod_x(n) == 1 and all(ppowmod_x(n // p) != 1 for p in primes)
    odd_terms = terms == 15 and (terms % 2 == 1)   # G(1) = 1, so x + 1 is not a factor
    # The check that the storage tier uses is zlib's CRC-32. Exhaustive tests on a 64-byte block.
    rng = random.Random(3)
    block = bytearray(rng.randrange(256) for _ in range(64))
    base = zlib.crc32(block)
    nbits = len(block) * 8

    def flipped(bits):
        b = bytearray(block)
        for i in bits:
            b[i // 8] ^= 1 << (i % 8)
        return zlib.crc32(b)

    one = all(flipped([i]) != base for i in range(nbits))
    two = all(flipped([i, j]) != base for i in range(nbits) for j in range(i + 1, nbits))
    burst = True
    for start_byte in range(len(block) - 3):       # every non-zero change inside four consecutive bytes: sample
        for _ in range(400):
            mask = rng.getrandbits(32)
            if mask == 0:
                continue
            bits = [start_byte * 8 + k for k in range(32) if mask >> k & 1]
            burst &= flipped(bits) != base
    # An undetected change of an odd number of bits: add the generator itself (15 bits within 33 positions).
    # zlib reflects the bits of each byte, so the coefficient of x^k of a 64-bit window maps to bit (63-k) in
    # transmission order, and transmission order puts the least significant bit of each byte first.
    def odd_undetected():
        for shift in range(0, nbits - 33):
            b = bytearray(block)
            for k in range(33):
                if G >> k & 1:
                    pos = shift + (32 - k)          # transmission-order bit index
                    b[pos // 8] ^= 1 << (pos % 8)
            if zlib.crc32(b) == base and b != block:
                return True
        return False

    odd = odd_undetected()
    ok = order_ok and odd_terms and one and two and burst and odd
    record("P6.15", "What the checksum detects", "exact", ok,
           f"x has order 2^32-1 modulo the generator (x^(2^32-1)=1 and not for the five maximal divisors); generator has "
           f"{terms} terms; on a 64-byte block all {nbits} single-bit and all {nbits * (nbits - 1) // 2} two-bit changes are "
           f"detected, {('all' if burst else 'NOT all')} sampled changes within four bytes are detected, and a 15-bit "
           f"change equal to the generator is {'not detected, as the remark after the proof says' if odd else 'DETECTED (unexpected)'}")


# ----------------------------------------------------------------------------------------
# Propositions 5.1 and 5.3 and lemma 5.5: the blob channel (algorithms 5.2 to 5.6) as a model
# in which every interleaving of the two sides and the four endpoints is visited
# ----------------------------------------------------------------------------------------
HOT, COLD = 0, 1


class Violation(Exception):
    pass


def blob_model(N, K, classes, credit_before_copy=False, skip_mark_wait=False, limit=3_000_000):
    """
    Two sides, each with N receive slots and N staging slots. Side i sends one blob of K[i] chunks on
    class classes[i] and receives the blob of the other side. A posted write waits in its endpoint
    (wire), is then delivered (the device reads the staging slot and places the bytes), and is later
    acknowledged (the sender gets its completion). Each endpoint keeps its own order. Transitions:
    a side posts its next chunk, a side drains (algorithm 5.5), an endpoint delivers, an endpoint
    acknowledges. Returns (states, terminal states) or raises Violation with the property broken.

    credit_before_copy: a faulty receiver that returns the credit when the chunk arrives and copies it
                        out one drain later (breaks proposition 5.1).
    skip_mark_wait:     a faulty sender that reuses a staging slot without waiting for the completion
                        of the write that used it (breaks lemma 5.5).
    """
    def side0(i):
        return dict(off=0, free=tuple(range(N)), mark=(None,) * N, staging=(None,) * N, busy=(0,) * N,
                    posted=(0, 0), done=(0, 0), cq=(0, 0), recv=(None,) * N, rxq=((), ()), got=frozenset(),
                    delivered=False, late=())

    def freeze(sides, wire, unacked):
        return (tuple(tuple(sorted(s.items())) for s in sides), wire, unacked)

    def thaw(st):
        return [dict(s) for s in st[0]], st[1], st[2]

    def put(t, i, v):
        return t[:i] + (v,) + t[i + 1:]

    def consume(s, me, slot, post):
        """The receiver copies the chunk of a receive slot to its blob and returns the credit."""
        chunk = s["recv"][slot]
        if chunk is None:
            raise Violation("a chunk was announced for an empty receive slot")
        sender, idx = chunk
        if sender != 1 - me or idx in s["got"]:
            raise Violation("P5.3: a chunk arrived twice or from the wrong blob")
        s["got"] = s["got"] | {idx}
        s["recv"] = put(s["recv"], slot, None)
        post(("credit", slot, None))
        if len(s["got"]) == K[1 - me]:
            if s["got"] != frozenset(range(K[1 - me])):
                raise Violation("P5.3: the delivered blob is not the blob that was sent")
            s["delivered"] = True

    def successors(st):
        sides, wire, unacked = thaw(st)
        out = []
        for me in (0, 1):
            # --- the side posts its next chunk (algorithms 5.3 and 5.4)
            s = dict(sides[me])
            if s["off"] < K[me] and s["free"]:
                slot = s["free"][0]
                m = s["mark"][slot]
                if skip_mark_wait or m is None or s["done"][m[0]] >= m[1]:
                    if s["busy"][slot]:
                        raise Violation("L5.5: a staging slot was rewritten before its write completed")
                    c = classes[me]
                    s["free"] = s["free"][1:]
                    s["staging"] = put(s["staging"], slot, (me, s["off"]))
                    s["busy"] = put(s["busy"], slot, 1)
                    s["posted"] = put(s["posted"], c, s["posted"][c] + 1)
                    s["mark"] = put(s["mark"], slot, (c, s["posted"][c]))
                    w = list(wire)
                    w[me] = put(w[me], c, w[me][c] + (("data", slot, (me, s["off"])),))
                    s["off"] += 1
                    ns = list(sides)
                    ns[me] = s
                    out.append(freeze(ns, tuple(w), unacked))
            # --- the side drains both endpoints (algorithm 5.5)
            s = dict(sides[me])
            w = list(wire)

            def post(op, s=s, w=w, me=me):                # a credit is an 8-byte write on the hot endpoint
                s["posted"] = put(s["posted"], HOT, s["posted"][HOT] + 1)
                w[me] = put(w[me], HOT, w[me][HOT] + (op,))

            for slot in s["late"]:                         # only in the faulty receiver
                consume(s, me, slot, lambda op: None)
            s["late"] = ()
            for c in (HOT, COLD):
                s["done"] = put(s["done"], c, s["done"][c] + s["cq"][c])
                s["cq"] = put(s["cq"], c, 0)
                for kind, slot in s["rxq"][c]:
                    if kind == "credit":
                        s["free"] = s["free"] + (slot,)
                    elif credit_before_copy:
                        post(("credit", slot, None))
                        s["late"] = s["late"] + (slot,)
                    else:
                        consume(s, me, slot, post)
                s["rxq"] = put(s["rxq"], c, ())
            ns = list(sides)
            ns[me] = s
            out.append(freeze(ns, tuple(w), unacked))
            # --- an endpoint of this side delivers its oldest write, or acknowledges its oldest delivered write
            for c in (HOT, COLD):
                if wire[me][c]:
                    kind, slot, expect = wire[me][c][0]
                    snd, rcv = dict(sides[me]), dict(sides[1 - me])
                    if kind == "data":
                        content = snd["staging"][slot]     # the device reads the staging slot now
                        if content != expect:
                            raise Violation("L5.5: a write carried bytes of a later chunk")
                        if rcv["recv"][slot] is not None or slot in rcv["late"]:
                            raise Violation("P5.1: a receive slot was written while its chunk was still in use")
                        rcv["recv"] = put(rcv["recv"], slot, content)
                    rcv["rxq"] = put(rcv["rxq"], c, rcv["rxq"][c] + ((kind, slot),))
                    w, u = list(wire), list(unacked)
                    w[me] = put(w[me], c, wire[me][c][1:])
                    u[me] = put(u[me], c, unacked[me][c] + ((kind, slot),))
                    ns = list(sides)
                    ns[me], ns[1 - me] = snd, rcv
                    out.append(freeze(ns, tuple(w), tuple(u)))
                if unacked[me][c]:
                    kind, slot = unacked[me][c][0]
                    snd = dict(sides[me])
                    snd["cq"] = put(snd["cq"], c, snd["cq"][c] + 1)
                    if kind == "data":
                        snd["busy"] = put(snd["busy"], slot, 0)
                    u = list(unacked)
                    u[me] = put(u[me], c, unacked[me][c][1:])
                    ns = list(sides)
                    ns[me] = snd
                    out.append(freeze(ns, wire, tuple(u)))
        return out

    empty = (((), ()), ((), ()))
    start = freeze([side0(0), side0(1)], empty, empty)
    seen, todo, terminal = {start}, deque([start]), 0
    while todo:
        st = todo.popleft()
        nxt = [n for n in successors(st) if n != st]
        if not nxt:
            sides, wire, unacked = thaw(st)
            finished = all(s["off"] == K[i] and s["delivered"] and s["done"] == s["posted"] and not s["late"]
                           for i, s in enumerate(sides)) and wire == empty and unacked == empty
            if not finished:
                raise Violation("deadlock: no step is possible and a blob is not delivered")
            terminal += 1
        for n in nxt:
            if n not in seen:
                seen.add(n)
                todo.append(n)
                if len(seen) > limit:
                    raise RuntimeError("state limit reached")
    return len(seen), terminal


def check_blob_channel():
    # K > N in every run, so that credits and staging slots are used more than once.
    runs, ok, total = [], True, 0
    for N, K, classes in [(1, (2, 2), (COLD, COLD)), (1, (3, 2), (HOT, COLD)), (2, (3, 2), (COLD, COLD)),
                          (2, (3, 3), (COLD, COLD)), (2, (3, 2), (HOT, COLD)), (2, (2, 3), (HOT, HOT))]:
        name = f"N={N}, {K[0]}+{K[1]} chunks, {'hot' if classes[0] == HOT else 'cold'}/{'hot' if classes[1] == HOT else 'cold'}"
        try:
            states, terminal = blob_model(N, K, classes)
            total += states
            runs.append(f"{name}: {states:,} states")
            ok &= terminal >= 1
        except Violation as e:
            ok = False
            runs.append(f"{name}: VIOLATION {e}")
    controls, caught = [], {}
    for name, kw, want in [("credit returned before the copy", dict(credit_before_copy=True), "P5.1"),
                           ("no wait on the mark", dict(skip_mark_wait=True), "L5.5")]:
        try:
            blob_model(2, (3, 2), (COLD, COLD), **kw)
            caught[want] = False
            controls.append(f"{name}: NOT caught")
        except Violation as e:
            caught[want] = str(e).startswith(want)
            controls.append(f"{name}: caught as {str(e)[:4]}")
    ok &= all(caught.values())
    record("P5.1/5.3", "Slots are not overwritten in use; reassembly; no deadlock while both sides drain", "model check",
           ok, f"every interleaving of two sides and four endpoints, {total:,} states in all ({'; '.join(runs)}); each run ends "
           f"only in the state where both blobs are delivered. Controls with a fault built in: {'; '.join(controls)}")
    record("L5.5", "Staging slots are not reused early", "model check", ok and caught.get("L5.5", False),
           "in the same runs no state rewrites a staging slot whose write is unacknowledged; without the wait of "
           "line 5 of algorithm 5.4 the model reaches such a state")


# ----------------------------------------------------------------------------------------
# Proposition 5.4: the throughput bound, on random traces of credit round trips
# ----------------------------------------------------------------------------------------
def check_prop_5_4():
    rng = random.Random(11)
    ok, worst_slack, tight = True, float("inf"), 0.0
    for trial in range(4000):
        N = rng.randint(1, 16)
        B = rng.choice([4096, 1 << 20, 4 << 20])
        t_obs = rng.uniform(0.5, 50.0)
        writes, bytes_moved, trips = 0, 0, []
        style = rng.choice(["busy", "idle", "bursty"])
        for slot in range(N):
            t = rng.uniform(0, 0.2) if style != "busy" else 0.0
            while t < t_obs:
                writes += 1
                bytes_moved += rng.randint(1, B) if style != "busy" else B
                dur = rng.uniform(0.001, 0.5) if style != "busy" else 0.01
                if t + dur <= t_obs:
                    trips.append(dur)                      # a complete round trip inside the period
                gap = 0.0 if style == "busy" else rng.expovariate(1 / 0.05) * (10 if style == "bursty" and rng.random() < 0.1 else 1)
                t += dur + gap
        if not trips:
            continue
        t_credit = sum(trips) / len(trips)
        X = bytes_moved / t_obs
        bound = N * B / t_obs + N * B / t_credit
        ok &= (writes - N) * t_credit <= N * t_obs * (1 + 1e-12) and X <= bound * (1 + 1e-12)
        worst_slack = min(worst_slack, bound - X)
        if style == "busy":
            tight = max(tight, X / (N * B / t_credit))
    record("P5.4", "Throughput bound X <= N B / t_obs + N B / t_credit", "random", ok,
           f"4,000 random traces: the bound held in every one; with full slots and no idle time the throughput "
           f"reaches {tight:.3f} of N B / t_credit, so the bound is tight")


# ----------------------------------------------------------------------------------------
# Propositions 6.2 and 6.3: the learned classifier
# ----------------------------------------------------------------------------------------
def check_prop_6_2():
    from scipy.optimize import minimize
    rng = np.random.default_rng(5)
    n, F, S, eta = 300, 8, 3, 0.05
    X = np.hstack([rng.normal(size=(n, F - 1)), np.ones((n, 1))])
    s_prev, y = rng.integers(0, S, n), rng.integers(0, S, n)

    def unpack(w):
        return w.reshape(S, S, F)

    def J(w):
        W = unpack(w)
        z = np.einsum("nrf,nf->nr", W[s_prev], X)
        lse = np.log(np.exp(z - z.max(1, keepdims=True)).sum(1)) + z.max(1)
        return float((lse - z[np.arange(n), y]).mean() + eta / 2 * (w @ w))

    def grad(w):
        W = unpack(w)
        z = np.einsum("nrf,nf->nr", W[s_prev], X)
        p = np.exp(z - z.max(1, keepdims=True))
        p /= p.sum(1, keepdims=True)
        p[np.arange(n), y] -= 1
        g = np.zeros((S, S, F))
        for s in range(S):
            m = s_prev == s
            g[s] = p[m].T @ X[m] / n
        return g.ravel() + eta * w

    def hessian(w):
        W = unpack(w)
        z = np.einsum("nrf,nf->nr", W[s_prev], X)
        p = np.exp(z - z.max(1, keepdims=True))
        p /= p.sum(1, keepdims=True)
        Hm = np.zeros((S * S * F, S * S * F))
        for i in range(n):
            A = (np.diag(p[i]) - np.outer(p[i], p[i])) / n
            blk = np.kron(A, np.outer(X[i], X[i]))
            o = s_prev[i] * S * F
            Hm[o:o + S * F, o:o + S * F] += blk
        return Hm + eta * np.eye(S * S * F)

    eig_min = min(np.linalg.eigvalsh(hessian(rng.normal(size=S * S * F) * sc)).min() for sc in (0.0, 0.5, 3.0, 10.0))
    sols = [minimize(J, rng.normal(size=S * S * F) * 5, jac=grad, method="L-BFGS-B",
                     options=dict(maxiter=5000, ftol=1e-15, gtol=1e-10)).x for _ in range(4)]
    spread = max(np.abs(a - sols[0]).max() for a in sols[1:])
    # midpoint convexity on random pairs
    conv = True
    for _ in range(2000):
        a, b = rng.normal(size=S * S * F) * 4, rng.normal(size=S * S * F) * 4
        conv &= J((a + b) / 2) < (J(a) + J(b)) / 2
    ok = eig_min >= eta * (1 - 1e-9) and spread < 1e-4 and conv
    record("P6.2", "The training objective is strictly convex and has one minimizer", "numeric", ok,
           f"smallest eigenvalue of the second-derivative matrix {eig_min:.4f} >= eta = {eta} at four points; "
           f"four starts reach the same weights within {spread:.1e}; strict midpoint inequality on 2,000 random pairs")


def check_prop_6_3():
    rng = np.random.default_rng(9)
    ok, worst = True, 0.0
    for trial in range(200):
        tau_p, tau_d = rng.uniform(5, 15, 2)
        g_p, g_d = rng.uniform(0.1, 5, 2)
        mu, sd = rng.normal(size=5), rng.uniform(0.2, 3, 5)      # standardisation of t, p, e, t*p, t*e
        # raw feature = sd * standardised + mu * constant, so the vector v follows by matching coefficients
        coef_raw = dict(tp=-g_p, te=-g_d, p=g_p * tau_p, e=g_d * tau_d)
        v = np.zeros(6)                                           # (t, p, e, tp, te, 1) standardised
        for name, idx in (("p", 1), ("e", 2), ("tp", 3), ("te", 4)):
            v[idx] = coef_raw[name] * sd[idx]
            v[5] += coef_raw[name] * mu[idx]
        for _ in range(50):
            t = rng.uniform(0, 20)
            for p, e, want in ((1, 0, -g_p * (t - tau_p)), (0, 1, -g_d * (t - tau_d))):
                raw = np.array([t, p, e, t * p, t * e])
                phi = np.append((raw - mu) / sd, 1.0)
                delta = v @ phi
                worst = max(worst, abs(delta - want))
                ok &= (delta > 0) == (t < (tau_p if p else tau_d))
    ok &= worst < 1e-9
    record("P6.3", "A size cut-off per phase is representable", "numeric", ok,
           f"200 random cut-offs, slopes and standardisations: the constructed weights give the stated score "
           f"difference within {worst:.1e} and prefer the first state exactly below each cut-off")


# ----------------------------------------------------------------------------------------
# Propositions 6.4 to 6.6: the rule tree (algorithm 6.2)
# ----------------------------------------------------------------------------------------
FIELDS = ("route", "compress")


def rand_cond(rng, depth=0):
    r = rng.random()
    if depth >= 3 or r < 0.35:
        k = rng.random()
        if k < 0.6:
            return ("cmp", rng.choice("abcd"), rng.choice(["<", ">="]), rng.randint(0, 9))
        if k < 0.75:
            return ("in", rng.choice("abcd"), tuple(rng.sample(range(10), rng.randint(1, 4))))
        if k < 0.9:
            return ("route_is", rng.choice(["hot", "cold", "spill"]))
        return ("clf", rng.choice(["c1", "c2"]))
    if r < 0.5:
        return ("not", rand_cond(rng, depth + 1))
    return (rng.choice(["and", "or"]), tuple(rand_cond(rng, depth + 1) for _ in range(rng.randint(2, 4))))


def size(c):
    if c[0] in ("and", "or"):
        return 1 + sum(size(x) for x in c[1])
    if c[0] == "not":
        return 1 + size(c[1])
    return 1 + (len(c[2]) if c[0] == "in" else 0)


def evaluate(policy, x, clf, lazy):
    """lazy=True is algorithm 6.2 with both kinds of early stop; lazy=False evaluates every node of every rule."""
    decision, owner, visits, memo, calls = {}, {}, 0, {}, 0

    def leaf(c):
        nonlocal calls
        if c[0] == "cmp":
            return x[c[1]] < c[3] if c[2] == "<" else x[c[1]] >= c[3]
        if c[0] == "in":
            return x[c[1]] in c[2]
        if c[0] == "route_is":
            return decision.get("route") == c[1]
        if c[1] not in memo:                              # a classifier is called once per decision
            calls += 1
            memo[c[1]] = clf[c[1]](x)
        return memo[c[1]]

    def ev(c):
        nonlocal visits
        visits += 1
        if c[0] == "and":
            if lazy:
                return all(ev(k) for k in c[1])
            return all([ev(k) for k in c[1]])
        if c[0] == "or":
            if lazy:
                return any(ev(k) for k in c[1])
            return any([ev(k) for k in c[1]])
        if c[0] == "not":
            return not ev(c[1])
        return leaf(c)

    for idx, (cond, action, final) in enumerate(policy):
        if ev(cond):
            for f, val in action.items():
                if f not in decision:
                    decision[f], owner[f] = val, idx
            if final:
                break
            if lazy and len(decision) == len(FIELDS):
                break
    decision.setdefault("route", "cold")
    decision.setdefault("compress", False)
    return decision, owner, visits, calls


def check_rule_tree():
    rng = random.Random(21)
    ok_owner = ok_same = ok_cost = True
    cases = 0
    for trial in range(6000):
        policy = []
        for _ in range(rng.randint(1, 9)):
            action = {}
            if rng.random() < 0.7:
                action["route"] = rng.choice(["hot", "cold", "spill"])
            if rng.random() < 0.4 or not action:
                action["compress"] = rng.random() < 0.5
            policy.append((rand_cond(rng), action, rng.random() < 0.1))
        nodes = sum(size(c) for c, _, _ in policy)
        for _ in range(5):
            cases += 1
            x = {k: rng.randint(0, 9) for k in "abcd"}
            hist = {"c1": 0, "c2": 0}

            def mk(name):
                def f(x):
                    hist[name] += 1                        # a classifier with history: counts its calls
                    return (x["a"] + hist[name]) % 2 == 0
                return f

            clf = {"c1": mk("c1"), "c2": mk("c2")}
            d1, o1, v1, calls1 = evaluate(policy, x, clf, lazy=True)
            hist = {"c1": 0, "c2": 0}
            d2, o2, v2, calls2 = evaluate(policy, x, clf, lazy=False)
            ok_same &= d1 == d2 and o1 == o2               # proposition 6.5
            ok_cost &= v1 <= nodes and calls1 <= 2         # proposition 6.6
            for f in FIELDS:                               # proposition 6.4, against a third evaluation
                first, dec = None, {}
                memo = {}
                hist = {"c1": 0, "c2": 0}
                for idx, (cond, action, final) in enumerate(policy):
                    def holds(c):
                        if c[0] == "and":
                            return all([holds(k) for k in c[1]])
                        if c[0] == "or":
                            return any([holds(k) for k in c[1]])
                        if c[0] == "not":
                            return not holds(c[1])
                        if c[0] == "cmp":
                            return x[c[1]] < c[3] if c[2] == "<" else x[c[1]] >= c[3]
                        if c[0] == "in":
                            return x[c[1]] in c[2]
                        if c[0] == "route_is":
                            return dec.get("route") == c[1]
                        if c[1] not in memo:
                            memo[c[1]] = clf[c[1]](x)
                        return memo[c[1]]
                    if holds(cond):
                        for g, val in action.items():
                            if g not in dec:
                                dec[g] = val
                                if g == f:
                                    first = idx
                        if final:
                            break
                ok_owner &= o1.get(f) == first
    ok = ok_owner and ok_same and ok_cost
    record("P6.4-6.6", "Rule tree: field ownership, early stopping, linear cost", "random", ok,
           f"{cases} random decisions over 6,000 random policies with stateful classifiers: same decision and same "
           f"owning rule with and without early stopping; node visits never above the size of the policy")


# ----------------------------------------------------------------------------------------
# Proposition 6.9: the conditions of Lloyd and Max, and the levels quoted in the thesis
# ----------------------------------------------------------------------------------------
def check_prop_6_9():
    K, nrm = 8, stats.norm
    c = np.linspace(-2, 2, K)
    for _ in range(3000):
        th = np.concatenate(([-np.inf], (c[:-1] + c[1:]) / 2, [np.inf]))
        c = (nrm.pdf(th[:-1]) - nrm.pdf(th[1:])) / (nrm.cdf(th[1:]) - nrm.cdf(th[:-1]))
    classical = np.array([0.2451, 0.7560, 1.3439, 2.1520])
    match = np.abs(c[4:] - classical).max()

    def mse(levels, thr):
        t = np.concatenate(([-np.inf], thr, [np.inf]))
        return sum(integrate.quad(lambda y, k=k: (y - levels[k]) ** 2 * nrm.pdf(y), t[k], t[k + 1])[0] for k in range(K))

    base = mse(c, (c[:-1] + c[1:]) / 2)
    rng = np.random.default_rng(2)
    worse = True
    for _ in range(60):                                   # any small change of levels or thresholds raises the error
        dc, dt = rng.normal(size=K) * 0.02, rng.normal(size=K - 1) * 0.02
        worse &= mse(np.sort(c + dc), np.sort((c[:-1] + c[1:]) / 2 + dt)) > base
    # The table of the implementation: 200,000 samples of one coordinate of a random unit vector in 64
    # dimensions, thresholds started at equal quantiles, 50 rounds (seed 43 = 42 + 1), levels times sqrt(64).
    r = np.random.RandomState(43)
    v = r.randn(200000, 64).astype(np.float32)
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    s = v[:, 0].astype(np.float64)
    b = np.percentile(s, np.linspace(0, 100, K + 1)[1:-1])
    track = {}
    for it in range(1, 401):
        bins = np.digitize(s, b)
        cb = np.array([s[bins == i].mean() for i in range(K)])
        b = (cb[:-1] + cb[1:]) / 2
        if it in (50, 400):
            bins2 = np.digitize(s, b)
            gap = max(abs(cb[i] - s[bins2 == i].mean()) for i in range(K)) * 8
            track[it] = (cb * 8, gap)
    quoted = np.array([-2.118, -1.338, -0.764, -0.257, 0.233, 0.738, 1.316, 2.097])
    repro = np.abs(track[50][0] - quoted).max()
    drift = np.abs(track[400][0] - track[50][0]).max()
    ok = match < 2e-4 and worse and repro < 6e-4
    record("P6.9", "Conditions of Lloyd and Max; the eight levels", "numeric", ok,
           f"the fixed point for a normal variable is +-{c[4]:.4f}, {c[5]:.4f}, {c[6]:.4f}, {c[7]:.4f} (classical values "
           f"within {match:.0e}) and 60 random changes all raise the error; the levels quoted in the thesis are "
           f"reproduced within {repro:.0e}; after 50 rounds a level is within {track[50][1]:.4f} of its cell mean, and "
           f"350 more rounds still move the levels by up to {drift:.3f}")


# ----------------------------------------------------------------------------------------
# Lemma 6.10, propositions 6.11 and 6.12: the sign sketch
# ----------------------------------------------------------------------------------------
def check_sketch():
    rng = np.random.default_rng(4)
    # lemma 6.10 by numerical integration over the plane, for several covariances
    worst = 0.0
    for sx, sy, rho in [(1, 1, 0.3), (2, 0.5, -0.7), (0.3, 3, 0.9), (1, 2, 0.0)]:
        kappa = rho * sx * sy
        cov = [[sx * sx, kappa], [kappa, sy * sy]]
        rv = stats.multivariate_normal([0, 0], cov)
        val = integrate.dblquad(lambda yy, xx: np.sign(xx) * yy * rv.pdf([xx, yy]), -8 * sx, 8 * sx,
                                lambda _: -8 * sy, lambda _: 8 * sy, epsabs=1e-9)[0]
        worst = max(worst, abs(val - math.sqrt(2 / math.pi) * kappa / sx))
    ok10 = worst < 1e-5
    record("L6.10", "E[sign(X) Y] = sqrt(2/pi) cov / sigma for jointly normal X, Y", "numeric", ok10,
           f"numerical integration for four covariance matrices: largest difference {worst:.1e}")

    d, m, trials = 64, 256, 20000
    r = rng.normal(size=d)
    q = rng.normal(size=d)
    q = 0.6 * r / np.linalg.norm(r) * np.linalg.norm(q) + 0.8 * (q - (q @ r) / (r @ r) * r)   # correlated with r
    truth = q @ r
    bound = math.sqrt(math.pi / (2 * m)) * np.linalg.norm(r) * np.linalg.norm(q)

    def estimates(kind, rvec):
        est = np.empty(trials)
        rb = rvec / np.linalg.norm(rvec)
        for i in range(0, trials, 500):
            S = rng.normal(size=(500, m, d)) if kind == "normal" else rng.choice([-1.0, 1.0], size=(500, m, d))
            z = np.sign(S @ rb)
            z[z == 0] = 1.0
            est[i:i + 500] = np.linalg.norm(rvec) * math.sqrt(math.pi / 2) / m * (z * (S @ q)).sum(axis=1)
        return est

    g = estimates("normal", r)
    se = g.std() / math.sqrt(trials)
    ok11 = abs(g.mean() - truth) < 4 * se
    record("P6.11", "The estimate is unbiased for normal projections", "numeric", ok11,
           f"20,000 sketches, d=64, m=256: mean {g.mean():.4f} against the inner product {truth:.4f} "
           f"(difference {abs(g.mean() - truth) / se:.1f} standard errors)")
    pm = estimates("signs", r)
    ok12 = g.std() <= bound and pm.std() <= bound
    record("P6.12", "Standard deviation of the estimate is at most sqrt(pi/2m) |r| |q|", "numeric", ok12,
           f"standard deviation {g.std():.3f} with normal entries and {pm.std():.3f} with +-1 entries, bound {bound:.3f}")
    # The quantity the thesis leaves open: the bias with +-1 entries at d = 64.
    se_pm = pm.std() / math.sqrt(trials)
    dense = (pm.mean() - truth) / truth
    sparse_r = np.zeros(d)
    sparse_r[:2] = [3.0, 1.0]                              # a residual with two nonzero coordinates
    sp = estimates("signs", sparse_r)
    sparse = (sp.mean() - q @ sparse_r) / (q @ sparse_r)
    record("bias", "Bias of the estimate with +-1 projections at d = 64 (not a statement of the thesis)", "numeric", True,
           f"dense residual: relative bias {dense * 100:+.2f}% (standard error {se_pm / abs(truth) * 100:.2f}%); "
           f"residual with two nonzero coordinates: {sparse * 100:+.1f}%")


# ----------------------------------------------------------------------------------------
# Propositions 6.13 and 6.14: the allocator of the storage tier (algorithm 6.6)
# ----------------------------------------------------------------------------------------
class Allocator:
    A = 4096

    def __init__(self):
        self.end, self.free = 0, []                       # free: list of [offset, size], sorted by offset

    def allocate(self, w):
        for ext in self.free:
            if ext[1] >= w:
                o = ext[0]
                if ext[1] == w:
                    self.free.remove(ext)
                else:
                    ext[0], ext[1] = o + w, ext[1] - w
                return o
        o = self.end
        self.end += w
        return o

    def release(self, o, w):
        self.free.append([o, w])
        self.free.sort()
        merged = []
        for ext in self.free:
            if merged and merged[-1][0] + merged[-1][1] == ext[0]:
                merged[-1][1] += ext[1]
            else:
                merged.append(ext)
        self.free = merged
        if self.free and self.free[-1][0] + self.free[-1][1] == self.end:
            self.end = self.free[-1][0]
            self.free.pop()


def check_allocator():
    rng = random.Random(8)
    A = Allocator.A
    ok, steps, need_extra = True, 0, False
    for trial in range(400):
        al, live = Allocator(), {}                       # live: slot offset -> slot size
        for _ in range(400):
            steps += 1
            if live and rng.random() < 0.45:
                o = rng.choice(list(live))
                al.release(o, live.pop(o))
            else:
                sizes = [math.ceil(rng.randint(1, 5 * A) / A) * A for _ in range(rng.randint(1, 4))]   # a batch
                base = al.allocate(sum(sizes))
                for w in sizes:                            # a release returns one slot of the batch
                    live[base] = w
                    base += w
            fr = al.free
            aligned = al.end % A == 0 and all(o % A == 0 and w % A == 0 and w > 0 for o, w in fr) and \
                all(o % A == 0 and w % A == 0 for o, w in live.items())                       # proposition 6.13
            sorted_gap = all(fr[i][0] + fr[i][1] < fr[i + 1][0] for i in range(len(fr) - 1))  # sorted, disjoint, not adjacent
            below = all(o + w < al.end for o, w in fr)
            spans = sorted(live.items())
            no_overlap = all(spans[i][0] + spans[i][1] <= spans[i + 1][0] for i in range(len(spans) - 1))
            free_vs_live = all(o + w <= lo or lo + lw <= o for o, w in fr for lo, lw in live.items())
            live_below = all(o + w <= al.end for o, w in live.items())      # used by the proof, not in its invariant
            covered = sum(w for _, w in fr) + sum(live.values()) == al.end  # every byte below the end is free or in use
            ok &= aligned and sorted_gap and below and no_overlap and free_vs_live and live_below and covered
    record("P6.13/14", "Storage tier: aligned offsets and lengths; no two blocks share space", "random", ok,
           f"{steps} random allocations and releases in 400 runs: every offset and size a multiple of 4,096; free "
           f"extents sorted, disjoint, not adjacent and below the end; allocated ranges disjoint and below the end; "
           f"free and allocated bytes add up to the end of the file")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    args = ap.parse_args()
    check_arithmetic()
    check_prop_2_1()
    check_blob_channel()
    check_prop_5_4()
    check_prop_6_1()
    check_prop_6_2()
    check_prop_6_3()
    check_rule_tree()
    check_lemma_6_7()
    check_lemma_6_8()
    check_prop_6_9()
    check_sketch()
    check_allocator()
    check_prop_6_15()
    bad = [r for r in RESULTS if not r["ok"]]
    print(f"\n{len(RESULTS) - len(bad)} of {len(RESULTS)} checks passed")
    if args.json:
        json.dump(RESULTS, open(args.json, "w"), indent=1)
    sys.exit(1 if bad else 0)
