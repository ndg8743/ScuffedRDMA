// Part IV: RDMA at a low level.
const { pres, H, INK, NAVY, WHITE, PANEL, BLUE, ORANGE, RULE, HAIR, GRAY, BRIGHT, W, MX, CW, Y0, Y1, FX, FW, num, def,
  newSlide, opener, B, B2, T, L, note, src, take, star, claim, stat, node, arrow, hline, vline, rect, eq, gif, tbl, CH } = require("./lib");

const two = (a, b, size) => [{ text: a, options: { bold: true, breakLine: true } }, { text: b, options: { fontSize: size || 15 } }];
const bold = (t) => ({ text: t, options: { bold: true } });
const mono = (t) => ({ text: t, options: { fontFace: "Courier New", fontSize: 16 } });

opener("n", "The design decisions in the middleware depend on what RDMA allows, so we look at it briefly before the middleware itself: what the network card does in place of the kernel, and the portable interface above it.");

// One slide for the step from a socket to RDMA and to RoCE (the deck of 199 slides had three: n01, n02, n03). The verbs
// objects, the operations and the ordering facts are on the backup slide x05.
def("n01", () => {
  const s = newSlide("n01", "Title only", "From a socket to RDMA",
    "A program that sends through a socket hands a buffer to the kernel, which copies the bytes and adds headers. On the other machine the kernel checks, copies again, and wakes the program. For a block of 4 mebibytes these costs are small next to the wire time. For a credit of 8 bytes they are nearly all of the cost.\n\n" +
    "RDMA moves the work to the network cards. The application registers a region of its memory and receives a key. A peer that holds the key asks its own card to write into that region, and the receiving application does not have to run.\n\n" +
    "RoCE carries this transport over Ethernet. Soft-RoCE implements it in the kernel on any card, which keeps the semantics without the hardware offload.\n\n" +
    "For questions: the verbs objects, the four operations and the three facts about ordering are on a backup slide.");
  const w = 2.45, top = 1.5;
  const half = (x0, title, rdma) => {
    const xs = x0, xr = x0 + 5.6 - w;
    T(s, title, x0, top, 5.6, 0.36, { fontSize: 19, bold: true, color: NAVY, align: "center", objectName: "heading " + title });
    T(s, "sender", xs, top + 0.38, w, 0.28, { fontSize: 14, color: GRAY, align: "center", objectName: "label sender" });
    T(s, "receiver", xr, top + 0.38, w, 0.28, { fontSize: 14, color: GRAY, align: "center", objectName: "label receiver" });
    if (!rdma) {
      node(s, xs, 2.2, w, 0.5, "application", { size: 17, bold: true });
      node(s, xr, 2.2, w, 0.5, "application", { size: 17, bold: true });
      node(s, xs, 2.98, w, 0.9, two("kernel", "copies, adds headers", 14), { size: 17, kind: "panel", name: "sender kernel" });
      node(s, xr, 2.98, w, 0.9, two("kernel", "checks, copies, wakes the program", 14), { size: 17, kind: "panel", name: "receiver kernel" });
      node(s, xs, 4.16, w, 0.5, "network card", { size: 17 });
      node(s, xr, 4.16, w, 0.5, "network card", { size: 17 });
      arrow(s, xs + w / 2, 2.72, xs + w / 2, 2.96); arrow(s, xs + w / 2, 3.9, xs + w / 2, 4.14);
      arrow(s, xr + w / 2, 4.14, xr + w / 2, 3.9); arrow(s, xr + w / 2, 2.96, xr + w / 2, 2.72);
      arrow(s, xs + w + 0.03, 4.41, xr - 0.03, 4.41, { width: 2, name: "wire" });
    } else {
      node(s, xs, 2.2, w, 0.7, two("application", "asks its card to write", 14), { size: 17 });
      node(s, xr, 2.2, w, 0.7, two("application", "does not run", 14), { size: 17 });
      node(s, xs + 0.7, 3.12, w - 0.7, 0.72, "kernel: not on the data path", { size: 14, color: GRAY, dash: "dash", name: "sender kernel" });
      node(s, xr, 3.12, w - 0.7, 0.72, "kernel: not on the data path", { size: 14, color: GRAY, dash: "dash", name: "receiver kernel" });
      node(s, xs, 4.16, w, 0.5, "network card", { size: 17, kind: "panel", bold: true });
      node(s, xr, 4.16, w, 0.5, "network card", { size: 17, kind: "panel", bold: true });
      arrow(s, xs + 0.34, 2.92, xs + 0.34, 4.14, { color: NAVY, width: 2 });
      arrow(s, xr + w - 0.34, 4.14, xr + w - 0.34, 2.92, { color: NAVY, width: 2 });
      arrow(s, xs + w + 0.03, 4.41, xr - 0.03, 4.41, { color: NAVY, width: 2, name: "wire" });
    }
  };
  half(MX, "Through a socket", false);
  half(MX + CW - 5.6, "With RDMA", true);
  vline(s, W / 2, top + 0.1, 3.1);
  L(s, ["**Socket:** two transitions into the kernel, two copies and a wake-up. For an 8-byte credit that is nearly all of the cost",
    "**RDMA:** a peer that holds the key of a registered region asks its own card to write into it. No system call, no extra copy",
    "**RoCEv2** carries this over Ethernet. **Soft-RoCE** does it in the kernel on any card: the laboratory pair. The home pair has it in hardware"],
    MX, 4.88, CW, 1.4, { size: 17, gap: 6, name: "three statements" });
  src(s, ["@snia2025rdma", "@mellanox_ibwp", "@ibta_softroce2015"]);
});

def("n10", () => {
  const s = newSlide("n10", "Narrow text and figure", "libfabric: a portable interface",
    "The verbs interface is specific to RDMA devices, so the middleware is written against libfabric, where applications state what they need and providers state what they can do.\n\nWe keep a second implementation on raw verbs, so that the cost of the portable layer can be measured.\n\n" +
    "For questions: both pairs of servers use the verbs provider. The tcp and shm providers serve development and tests, rxm serves experiment E4, and the Slingshot provider is not used here. The providers and the four changes that a port to Ultra Ethernet needs are on a backup slide.");
  B(s, ["Verbs is specific to RDMA devices",
    "libfabric: applications state what they need, providers state what they can do",
    "Three reasons to build on it",
    ["development without RDMA hardware", "a like-for-like baseline with NIXL", "published comparisons to stand on"]]);
  const NXX = 5.75, NWW = W - MX - NXX;
  const bottom = tbl(s, ["Purpose", "Verbs", "libfabric"], [
    ["Group resources", "protection domain", "domain"],
    ["Connection endpoint", "queue pair", "endpoint"],
    ["Report completions", "completion queue", "completion queue"],
    ["Count completions", "none", "counter"],
    ["One-sided write", "post send, write opcode", mono("fi_write, fi_writedata")],
  ], NXX, 1.68, NWW, [2.2, 2.3, 2.383], { size: 17, rowH: 0.6, name: "verbs and libfabric" });
  note(s, "The pool is also implemented on raw verbs, so that the cost of the portable layer can be measured.", { x: NXX, y: bottom + 0.2, w: NWW, h: 0.7, size: 17 });
  src(s, ["@grun2015ofi", "@libfabric_man"]);
});

