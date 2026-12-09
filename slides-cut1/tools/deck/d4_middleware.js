// Part V: the middleware (pool, blob channel, connector).
const { pres, H, INK, NAVY, WHITE, PANEL, BLUE, ORANGE, RULE, HAIR, GRAY, BRIGHT, W, MX, CW, Y0, Y1, FX, FW, num, def,
  newSlide, opener, B, B2, T, L, note, take, star, claim, stat, node, arrow, hline, vline, rect, eq, gif, tbl, CH, src } = require("./lib");

const two = (a, b, size) => [{ text: a, options: { bold: true, breakLine: true } }, { text: b, options: { fontSize: size || 15 } }];
const bold = (t) => ({ text: t, options: { bold: true } });
const row = (name, what) => [{ text: name + "   ", options: { bold: true } }, { text: what, options: { fontSize: 15 } }];

opener("m", "This is what we built: a pool with one endpoint per class, a channel that moves named byte strings over it, and a connector into the serving engine. The part ends with the path from a GPU to the network card.");

def("m01", () => {
  const s = newSlide("m01", "Title only", "The layers of the middleware",
    "This is the middleware as the connector executes it. The gray boxes are existing software, which are the serving engine and the RDMA library, and the other boxes were built in this work. The engine calls the connector once per layer, the codec packs the blocks or leaves them raw, the sender chooses a class, and the blob channel cuts the layer into chunks.\n\nThe marker and the credits travel on the hot endpoint, the chunks on the cold endpoint. The class comes from the static classifier, by size. The learned classifier, the rule tree, the controller and the storage tier are evaluated on their own.");
  const left = [["serving engine", "prefill pass, called per layer"], ["connector", "gather blocks, copy to host memory"], ["codec", "raw, or packed by the quantizer"], ["sender", "class from the static classifier"], ["blob channel", "chunks, credits, staging slots"]];
  const right = [["serving engine", "decode steps"], ["connector", "write blocks into the block table"], ["codec", "unpack, reconstruct"], ["receiver", "staging area, by key"], ["blob channel", "reassembly, return of credits"]];
  const xL = MX, xR = W - MX - 4.6, Wd = 4.6, y0 = 1.9, rh = 0.48, pitch = 0.55;
  T(s, "Prefill side", xL, 1.45, Wd, 0.38, { fontSize: 18, bold: true, color: NAVY, objectName: "heading prefill side" });
  T(s, "Decode side", xR, 1.45, Wd, 0.38, { fontSize: 18, bold: true, color: NAVY, objectName: "heading decode side" });
  [[left, xL], [right, xR]].forEach(([rows, x]) => {
    rows.forEach(([name, what], k) => node(s, x, y0 + k * pitch, Wd, rh, row(name, what), { size: 17, align: "left", margin: 9, kind: k === 0 ? "panel" : "plain", name: name }));
    const yp = y0 + 5 * pitch;
    node(s, x, yp, Wd / 2 - 0.04, 0.62, two("hot endpoint", "depth 64, busy polling", 14), { size: 16, kind: "hot", color: ORANGE, name: "hot endpoint" });
    node(s, x + Wd / 2 + 0.04, yp, Wd / 2 - 0.04, 0.62, two("cold endpoint", "depth 512, blocking wait", 14), { size: 16, kind: "cold", color: BLUE, name: "cold endpoint" });
    node(s, x, yp + 0.69, Wd, rh, row("libfabric or raw verbs", "one RDMA device"), { size: 17, align: "left", margin: 9, kind: "panel", name: "transport library" });
  });
  const yp = y0 + 5 * pitch, xa = xL + Wd + 0.06, xb = xR - 0.06;
  arrow(s, xa, yp + 0.17, xb, yp + 0.17, { color: ORANGE, width: 2.25, both: true, name: "hot traffic" });
  T(s, "marker, credits", xa, yp - 0.2, xb - xa, 0.3, { fontSize: 15, bold: true, color: ORANGE, align: "center", objectName: "label hot traffic" });
  arrow(s, xa, yp + 0.46, xb, yp + 0.46, { color: BLUE, width: 4, name: "cold traffic" });
  T(s, "chunks", xa, yp + 0.54, xb - xa, 0.3, { fontSize: 15, bold: true, color: BLUE, align: "center", objectName: "label cold traffic" });
  T(s, "one link: Soft-RoCE on commodity Ethernet, or RoCEv2 on 100 GbE", xa + 0.1, y0 + 0.75, xb - xa - 0.2, 1.5, { fontSize: 16, color: GRAY, align: "center", valign: "middle", objectName: "label link" });
  T(s, "Gray boxes: existing software. The other boxes were built in this work.", xa + 0.1, 1.42, xb - xa - 0.2, 0.95, { fontSize: 15, color: NAVY, bold: true, align: "center", valign: "middle", objectName: "legend" });
  node(s, MX, 6.03, CW, 0.5, [{ text: "Evaluated separately from this path:  ", options: { bold: true } }, { text: "learned classifier, rule tree and controller, storage tier" }], { size: 17, dash: "dash", align: "left", margin: 11, name: "evaluated separately" });
});

def("m03", () => {
  const s = newSlide("m03", "Title only", "One endpoint per traffic class",
    "The pool gives each class its own endpoint and its own completion handling. The hot class spends a processor core on busy polling to save microseconds. The cold class sleeps on a kernel wait object, so it does not keep a core busy.");
  tbl(s, ["Property", { text: "Hot endpoint", options: { color: ORANGE } }, { text: "Cold endpoint", options: { color: BLUE } }], [
    [bold("Goal"), "low latency for small messages", "high throughput for large ones"],
    [bold("Queue depth"), "64", "512"],
    [bold("Waiting for completions"), "busy polling: a core is spent to save microseconds", "blocking wait: the core is free in the meantime"],
    [bold("Small payloads"), "copied by the provider at the call, so the buffer is free at once", "not applicable"],
    [bold("Transport"), "reliable connection", "reliable connection"],
  ], MX, 1.7, CW, [3.1, 4.6, 4.233], { size: 19, rowH: 0.66, name: "traffic classes of the pool" });
});

def("m04", () => {
  const s = newSlide("m04", "Text above, tall", "What a separate endpoint changes",
    "A separate endpoint removes the shared send queue, and a separate completion queue removes a second, less visible queue.\n\n" +
    "This property is about the queues of the endpoints. What happens below them is measured by E3.");
  B(s, ["A separate endpoint removes the shared send queue",
    "A separate completion queue removes a second, less visible queue: a hot completion behind k cold completions costs k polls",
    "Below the endpoints the packets still meet on one device and one cable. A hardware card arbitrates between queue pairs; on Soft-RoCE the kernel does"], { gap: 12 });
  claim(s, "By construction", "The hot class has its own send queue and its own completion queue, so cold messages and cold completions do not queue ahead of hot ones there.", MX, 5.05, CW, 1.25, { size: 21 });
});

def("m05", () => {
  const s = newSlide("m05", "Text and figure", "Two libraries behind one header",
    "The pool is one small C header and two libraries. The benchmark is one source file that is linked against either, so the library beneath the header is what changes between the two builds. This is the comparison behind the second research question.");
  B(s, ["The pool is one small C header and two libraries",
    "The benchmark is one source file, linked against either",
    "The library beneath the header is what changes between the two builds, which is the comparison behind RQ2",
    "A completion with an error status ends the operation with that error"]);
  const cx = FX + FW / 2;
  node(s, cx - 2.3, 1.75, 4.6, 0.7, "benchmark: one source file", { size: 18, bold: true });
  arrow(s, cx, 2.47, cx, 2.93);
  node(s, cx - 2.3, 2.95, 4.6, 0.7, "one small C header: the pool interface", { size: 18, bold: true, kind: "panel" });
  arrow(s, cx - 0.9, 3.67, FX + 1.35, 4.33); arrow(s, cx + 0.9, 3.67, FX + FW - 1.35, 4.33);
  node(s, FX, 4.35, 2.7, 1.15, two("libscuffedfabric", "on libfabric, the portable interface", 15), { size: 18 });
  node(s, FX + FW - 2.7, 4.35, 2.7, 1.15, two("libscuffedverbs", "on raw RDMA verbs, reliable connected queue pairs", 15), { size: 18 });
});

def("m06", () => {
  const s = newSlide("m06", "Text and figure", "The blob channel: slots",
    "A layer of the cache is a blob: a key and a byte string. Each side registers one memory region with 8 receive slots of 4 mebibytes, 8 staging slots, and a small area for credits. Each slot begins with a header of 64 bytes.");
  B(s, ["A blob is a key and a byte string: here, one layer of the cache",
    "Each side registers one memory region: 8 receive slots of 4 MiB, 8 staging slots, and a small area for credits",
    "Each slot begins with a 64-byte header, then the key, then the chunk"]);
  T(s, "One slot of 4 MiB", FX, 1.7, FW, 0.36, { fontSize: 17, color: GRAY, objectName: "label slot" });
  node(s, FX, 2.1, 1.35, 0.7, [{ text: "header", options: { bold: true, breakLine: true } }, { text: "64 bytes", options: { fontSize: 14 } }], { size: 16, kind: "navy", name: "header" });
  node(s, FX + 1.35, 2.1, 0.9, 0.7, "key", { size: 16, bold: true, kind: "panel", name: "key" });
  node(s, FX + 2.25, 2.1, FW - 2.25, 0.7, "chunk payload", { size: 16, bold: true, kind: "cold", color: BLUE, name: "chunk payload" });
  eq(s, "chunk_max", FX, 3.0, { size: 20 });
  T(s, "One registered memory region on each side", FX, 3.85, FW, 0.36, { fontSize: 17, color: GRAY, objectName: "label region" });
  for (let k = 0; k < 8; k++) {
    rect(s, FX + k * 0.36, 4.3, 0.3, 0.75, { name: "receive slot" });
    rect(s, FX + 3.1 + k * 0.3, 4.3, 0.25, 0.75, { fill: { color: PANEL }, name: "staging slot" });
  }
  T(s, "8 receive slots", FX, 5.1, 2.9, 0.34, { fontSize: 16, objectName: "label receive slots" });
  T(s, "8 staging slots", FX + 3.1, 5.1, 2.5, 0.34, { fontSize: 16, objectName: "label staging slots" });
});

def("m07", () => {
  const s = newSlide("m07", "Title only", "The blob channel: credits",
    "A credit is the right to write into one specific receive slot of the peer. The sender starts with all eight, and takes one for each chunk.\n\nThe receiver copies the chunk out and then returns the credit, as an 8-byte write on the hot endpoint. With eight slots of 4 mebibytes, up to 32 mebibytes are in flight.");
  gif(s, "m9_credits", "Animation of the blob channel. A sender has 8 staging slots and 8 credits; a receiver has 8 slots of 4 mebibytes. The sender spends one credit and writes a chunk into the matching receive slot. The receiver copies the chunk out and then returns the credit as an 8-byte message. Then all eight slots are in flight at once, the sender waits without credit, and the credits return. The final line is the bound X at most N times B divided by t credit.");
  note(s, "A chunk and its notification are one RDMA write with immediate data. The credit returns on the hot endpoint.", { align: "center", y: 6.28 });
});

def("m09", () => {
  const s = newSlide("m09", "Title only", "What is proved about the channel",
    "The correctness of the channel rests on three choices. A chunk and its notification are a single operation. The receiver posts the credit after it has copied the chunk out. And the credit travels on the hot endpoint, also when the data used the cold one.\n\n" +
    "Four properties follow, and they are proved in the thesis. A slot is not overwritten while it is being read. A notification does not arrive before its data. Reassembly does not depend on the order of arrival. And the throughput is bounded by the window divided by the time a credit needs to come back.\n\n" +
    "For questions: each statement was also checked by computation. A model of the channel was explored in full, 1.1 million states, with no violation and no deadlock while both sides keep reading their queues. The statements and their checks are on the backup slides.");
  tbl(s, ["Proposition", "Statement", "Why"], [
    [bold("5.1"), "A slot in use is not overwritten", "a write is posted to a slot only while the sender holds its credit"],
    [bold("5.2"), "A notification does not precede its data", "the chunk and its notification are one operation"],
    [bold("5.3"), "Reassembly does not depend on arrival order", "each chunk carries blob identifier, total length, offset and length"],
    [bold("5.4"), "The throughput is bounded", "two writes to one slot are separated by one round trip of its credit"],
  ], MX, 1.7, CW, [1.6, 4.7, 5.633], { size: 19, rowH: 0.8, name: "propositions" });
});

def("m10", () => {
  const s = newSlide("m10", "Text and figure", "Why credits travel on the hot endpoint",
    "The bound explains a design choice. The window is 32 mebibytes, so the link remains the tighter limit as long as a credit returns quickly, which is why the credits are kept off the cold endpoint.");
  B(s, ["The window is 32 MiB in flight",
    "At 10 Gb/s the link is the tighter limit while a credit returns within about 27 ms; at the home pair's 60 Gb/s, within about 4.5 ms",
    "Credits therefore need to come back quickly, so they are kept off the cold endpoint"]);
  eq(s, "bound", FX, 1.75, { size: 34 });
  eq(s, "window", FX, 3.25, { size: 22 });
  note(s, "X throughput, N slots, B slot size, t credit the time for a credit to return.", { x: FX, y: 3.85, w: FW, h: 0.7 });
});

def("m12", () => {
  const s = newSlide("m12", "Two columns", "Into the serving engine",
    "The connector implements the connector interface of the vLLM engine on top of the blob channel. One request passes through these eight steps: the prefill instance runs with an output of one token, the connector sends one blob per layer, and the decode instance starts without recomputing the prompt.");
  B(s, [{ t: "The proxy assigns a transfer identifier", num: true },
    { t: "The prefill instance runs with an output length of one token", num: true },
    { t: "For each layer: gather the blocks from the GPU, copy them to host memory, encode", num: true },
    { t: "One blob per layer, keyed by transfer and layer", num: true }], { gap: 14 });
  B2(s, [{ t: "A done marker follows on the hot class", num: true },
    { t: "The proxy forwards the request to the decode instance", num: true },
    { t: "Its worker waits for each layer, decodes, and writes the block table on the GPU", num: true },
    { t: "Decoding starts and tokens stream", num: true }], { gap: 14, start: 5 });
  vline(s, 6.66, Y0 + 0.05, 3.9);
});

def("m13", () => {
  const s = newSlide("m13", "Text above, tall", "When a layer is lost",
    "This slide covers what happens when a layer is lost. A layer that does not arrive within its timeout is reported as a failed load, and the engine recomputes it. One of the tests drops a layer on purpose.\n\n" +
    "There is one limit here, which is that the connector's sender still keeps one queue for both classes.");
  B(s, ["A layer that misses its timeout is reported as a failed load, and the engine recomputes it",
    "A test drops a layer on purpose",
    "If the RDMA channel cannot be opened, the connector falls back to TCP and records an event",
    "Limit: the connector's sender keeps one queue for both classes. A send queue per class is future work"], { gap: 12 });
  claim(s, "", "A lost layer costs time, because the engine recomputes it instead of using incomplete data.", MX, 5.15, CW, 0.95, { size: 22 });
});

// ------------------------------------------------------------------ from GPU memory to the network
// One slide since version 16. The two routes and the five types of the survey of Unat and others are on the backup
// slide x07 (d12_backup.js).


def("m14", () => {
  const s = newSlide("m14", "Text and figure", "Staging through host memory, and its cost",
    "One step has been passed over so far: how the bytes of the cache reach the network. The cache is in the memory of a GPU, and a GPU has no network port. Because the network cards in the laboratory cannot reach the GPUs directly, each block is copied to host memory first.\n\n" +
    "The cost of that copy relative to the wire time depends on the link rate and the copy rate. For an assumed copy rate it is small at 10 gigabits and large at 60 gigabits, the rate that the home pair delivers. E7 times the real copies.\n\n" +
    "For questions: the two routes from GPU memory to the card are on a backup slide.");
  B(s, ["The cache is in the memory of a GPU, and a GPU has no network port: the bytes leave through a network card",
    "The cards here cannot reach the GPUs directly, so each block is copied to host memory first",
    "Relative to the wire time, the copy costs the link rate over eight times the copy rate. Experiment E7 times the real copies"]);
  eq(s, "staging", FX, 1.75, { size: 26, maxW: FW });
  T(s, "Copy time as a share of the wire time", FX, 3.05, FW, 0.38, { fontSize: 18, color: GRAY, objectName: "label" });
  stat(s, "6 %", "at 10 Gb/s", FX, 3.45, 2.7, { size: 54, lh: 0.4 });
  stat(s, "38 %", "at 60 Gb/s", FX + 2.95, 3.45, 2.7, { size: 54, lh: 0.4 });
  note(s, "Computed for an assumed copy rate of 20 GB/s.", { x: FX, y: 5.05, w: FW, h: 0.45, size: 17 });
});

// ------------------------------------------------------------------ NUMA (added in version 9; thesis section 5.6)
