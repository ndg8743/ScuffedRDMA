// Slides added on December 7, 2026, each placed in the part it belongs to: how a model learns and predicts, why the
// ideas waited for the hardware, scaling laws, a timeline of efficiency, and in the conclusions the security scope,
// training as future work, and efficiency as the goal. Their statements are those of the thesis (Sections 1.1.1, 2.3,
// 2.5.4, 9.2, 9.3 and 9.4), and every number on them is a recorded result or arithmetic.
const { pres, A, H, INK, NAVY, WHITE, PANEL, BLUE, ORANGE, RULE, HAIR, GRAY, BRIGHT, W, MX, CW, Y0, Y1, FX, FW, NX, NW, def,
  newSlide, B, B2, T, L, note, src, take, claim, stat, node, arrow, hline, vline, rect, eq, tbl } = require("./lib");

const bold = (t) => ({ text: t, options: { bold: true } });
// two-line label of a diagram node: a name in bold and one line under it
const two = (a, b, size) => [{ text: a, options: { bold: true, breakLine: true } }, { text: b, options: { fontSize: size || 15 } }];
const line = (s, x1, y1, x2, y2, o = {}) => arrow(s, x1, y1, x2, y2, Object.assign({ head: false }, o));

// ------------------------------------------------------------------ Part I: the ideas and the hardware
def("h28", () => {
  const s = newSlide("h28", "Title only", "The ideas waited for the hardware",
    "The ideas behind these models were older than the hardware that made them pay. Backpropagation was published in 1986 and attention in 2014. What changed in between was the machine: the graphics card became programmable in 2006, a network trained on two such cards won an image benchmark in 2012, and by 2017 there were units that do nothing but multiply small matrices.\n\nHooker calls this a hardware lottery: an idea wins when it fits the hardware and software of its time. The transformer of 2017 replaced step-by-step recurrence with an operation on all positions at once, which is the shape of work that a GPU is built for.");
  const years = ["1986", "2006", "2012", "2014", "2017"], slot = CW / years.length, axis = 3.62, nw = slot - 0.3, nh = 1.18;
  const cx = (k) => MX + slot * (k + 0.5);
  T(s, "The ideas", MX, 1.46, 4, 0.3, { fontSize: 16, bold: true, color: GRAY, objectName: "row label ideas" });
  T(s, "The hardware and its software", MX, 5.5, 5, 0.3, { fontSize: 16, bold: true, color: GRAY, objectName: "row label hardware" });
  s.addShape(pres.ShapeType.line, { x: MX, y: axis, w: CW, h: 0, line: { color: NAVY, width: 2, endArrowType: "triangle" }, objectName: "time axis" });
  years.forEach((y, k) => {
    s.addShape(pres.ShapeType.ellipse, { x: cx(k) - 0.09, y: axis - 0.09, w: 0.18, h: 0.18, fill: { color: NAVY }, line: { color: WHITE, width: 1.5 }, objectName: "event " + y });
  });
  const idea = (k, a, b) => {
    node(s, cx(k) - nw / 2, 1.84, nw, nh, two(a, b, 14), { size: 17, name: "idea " + years[k] });
    line(s, cx(k), 1.84 + nh, cx(k), axis - 0.1, { color: RULE, width: 1 });
    T(s, years[k], cx(k) + 0.12, axis - 0.5, 0.9, 0.36, { fontSize: 19, bold: true, color: NAVY, valign: "middle", objectName: "year " + years[k] });
  };
  const hard = (k, a, b, same) => {
    node(s, cx(k) - nw / 2, 4.24, nw, nh, two(a, b, 14), { size: 17, kind: "panel", name: "hardware " + years[k] });
    line(s, cx(k), axis + 0.1, cx(k), 4.24, { color: RULE, width: 1 });
    if (!same) T(s, years[k], cx(k) + 0.12, axis + 0.14, 0.9, 0.36, { fontSize: 19, bold: true, color: NAVY, valign: "middle", objectName: "year " + years[k] });
  };
  idea(0, "Backpropagation", "how a network learns its weights");
  hard(1, "CUDA", "the graphics card runs ordinary programs");
  hard(2, "A network trained on GPUs", "wins an image benchmark");
  idea(3, "Attention", "a layer that looks at every position");
  idea(4, "The transformer", "attention alone, all positions at once");
  hard(4, "Tensor cores, the TPU", "units that only multiply matrices", true);
  take(s, "An idea wins when it fits the hardware and software of its time: the hardware lottery.", { y: 5.82, h: 0.42 });
  src(s, ["@rumelhart1986backprop", "@bahdanau2014attention", "@vaswani2017", "@nickolls2008", "@krizhevsky2017", "@markidis2018tensor", "@jouppi2017tpu", "@hooker2021lottery"]);
}, { after: "h27" });

// ------------------------------------------------------------------ Part II: learning, prediction, scale, efficiency
def("k11", () => {
  const s = newSlide("k11", "Title only", "How the weights are found",
    "The weights are found by training. The model is shown a text and asked, at every position at once, for the token that follows. The difference between its prediction and the text is one number, the loss. Backpropagation passes that error backward through the layers and says how to move every weight, at the cost of about one more pass.\n\nSo training sees every position of a text in one parallel pass. Generation cannot, because each token depends on the one before it. That asymmetry between reading and writing is the origin of the two phases of this talk. Reinforcement learning, which trains a model further on answers that it generates itself, puts the slow loop inside training as well.");
  const y = 1.98, h = 1.0, ws = [1.9, 2.7, 3.3, 2.38], gap = (CW - ws.reduce((a, b) => a + b, 0)) / 3;
  const xs = []; let x = MX; ws.forEach((w) => { xs.push(x); x += w + gap; });
  T(s, "forward pass: one pass over the whole text", MX, 1.5, CW, 0.34, { fontSize: 16, color: GRAY, align: "center", objectName: "label forward" });
  node(s, xs[0], y, ws[0], h, two("a text", "its tokens", 15), { size: 18, name: "text" });
  node(s, xs[1], y, ws[1], h, two("the layers", "their weights", 15), { size: 18, kind: "panel", name: "layers" });
  node(s, xs[2], y, ws[2], h, two("a prediction", "for every position at once", 15), { size: 18, name: "prediction" });
  node(s, xs[3], y, ws[3], h, two("the loss", "one number", 15), { size: 18, name: "loss" });
  [0, 1, 2].forEach((k) => arrow(s, xs[k] + ws[k] + 0.04, y + h / 2, xs[k + 1] - 0.04, y + h / 2, { color: NAVY, width: 2 }));
  // the way back: from the loss under the row into the layers
  const xb = xs[3] + ws[3] / 2, xl = xs[1] + ws[1] / 2, yb = y + h + 0.42;
  line(s, xb, y + h, xb, yb, { color: GRAY, width: 2, dash: "dash" });
  line(s, xl, yb, xb, yb, { color: GRAY, width: 2, dash: "dash" });
  arrow(s, xl, yb, xl, y + h + 0.03, { color: GRAY, width: 2, dash: "dash", name: "backward" });
  T(s, "backward pass: how the loss changes with every weight. Then each weight moves a small step", xl + 0.15, yb + 0.04, xb - xl - 0.3, 0.34, { fontSize: 16, color: GRAY, align: "center", objectName: "label backward" });
  hline(s, MX, 4.08, CW);
  L(s, ["**Backpropagation** (1986) passes the error backward through the layers, at the cost of about one more pass",
    "**Training** sees every position of a text in one parallel pass"], MX, 4.28, 5.65, 2.0, { size: 19, gap: 12, name: "training" });
  L(s, ["**Generation** cannot be parallel in this way: each token depends on the one before it. This is the origin of the two phases",
    "**Reinforcement learning** trains further on answers the model generates itself, so the slow loop sits inside training"], 6.98, 4.28, 5.65, 2.1, { size: 19, gap: 10, name: "generation" });
  src(s, "@rumelhart1986backprop");
}, { after: "k01" });

// The two phases as one timeline: what each computes, what limits it, and what the user sees. It takes the place of the
// table "Two phases with different bottlenecks" (k07 in the deck of 199 slides).
def("k13", () => {
  const s = newSlide("k13", "Title only", "How prediction sets the speed",
    "Prediction sets the speed of a language model. Reading the prompt is one pass over all positions in parallel, limited by the arithmetic units of the GPU. That phase is prefill, and it fills the cache. Writing the answer takes one pass per token. Each step computes little and reads the whole cache, so memory is the limit. That phase is decode.\n\nThe user sees two numbers: the time to first token, and then the time between tokens. When the phases share a GPU, a long prefill delays the decode steps of other requests, which is the reason for running them on separate machines.");
  const y = 2.42, h = 0.8, axis = 3.5, tok = 7.62;
  // what limits each phase
  T(s, "all positions at once: limited by the arithmetic units of the GPU", 2.1, 1.62, 4.2, 0.62, { fontSize: 15, color: GRAY, align: "center", valign: "bottom", objectName: "label prefill limit" });
  T(s, "one token per step, and each step reads the whole cache: limited by memory", tok + 0.25, 1.62, MX + CW - tok - 0.25, 0.62, { fontSize: 15, color: GRAY, align: "center", valign: "bottom", objectName: "label decode limit" });
  node(s, MX, y, 1.3, h, "wait", { size: 17, dash: "dash", color: GRAY, name: "wait" });
  node(s, 2.1, y, 4.2, h, two("prefill", "the whole prompt in one pass, fills the cache", 15), { size: 18, kind: "panel", name: "prefill" });
  node(s, 6.4, y, 1.12, h, two("decode", "step 1", 15), { size: 17, name: "first decode step" });
  for (let k = 0; k < 4; k++) node(s, tok + 0.25 + k * 1.12, y, 1.02, h, "step " + (k + 2), { size: 16, name: "decode step " + (k + 2) });
  T(s, "...", tok + 0.25 + 4 * 1.12, y, 0.3, h, { fontSize: 20, color: GRAY, valign: "middle", objectName: "more steps" });
  s.addShape(pres.ShapeType.line, { x: MX, y: axis, w: CW, h: 0, line: { color: NAVY, width: 2, endArrowType: "triangle" }, objectName: "time axis" });
  T(s, "time", MX + CW - 0.9, axis + 0.05, 0.9, 0.3, { fontSize: 14, color: GRAY, align: "right", objectName: "label time" });
  // the first token
  line(s, tok, y - 0.12, tok, axis, { color: NAVY, width: 2.5, name: "first token" });
  s.addShape(pres.ShapeType.ellipse, { x: tok - 0.1, y: axis - 0.1, w: 0.2, h: 0.2, fill: { color: NAVY }, line: { color: WHITE, width: 1.5 }, objectName: "first token mark" });
  T(s, "the first token appears", tok + 0.16, axis + 0.05, 2.6, 0.3, { fontSize: 15, bold: true, color: NAVY, valign: "middle", objectName: "label first token" });
  arrow(s, MX, 3.95, tok, 3.95, { color: NAVY, width: 1.5, both: true, name: "extent of the time to first token" });
  T(s, "time to first token", MX, 4.0, tok - MX, 0.36, { fontSize: 18, bold: true, color: NAVY, align: "center", valign: "middle", objectName: "label time to first token" });
  arrow(s, tok + 0.25 + 2.24, 3.95, tok + 0.25 + 3.26, 3.95, { color: NAVY, width: 1.5, both: true, name: "extent of one step" });
  T(s, "time between tokens", tok + 0.25 + 1.5, 4.0, 2.5, 0.36, { fontSize: 18, bold: true, color: NAVY, align: "center", valign: "middle", objectName: "label time between tokens" });
  hline(s, MX, 4.55, CW);
  L(s, ["Reading a prompt is one parallel pass. Writing an answer is one pass per token, and the cache is what keeps each of them cheap",
    "On one GPU a long prefill delays the decode steps of the other requests, so the two phases are run on separate machines"],
    MX, 4.7, CW, 1.5, { size: 19, gap: 10, name: "two statements" });
  src(s, ["@pope2023", "@patel2024splitwise", "@zhong2024distserve"]);
}, { after: "k06" });

def("k12", () => {
  const s = newSlide("k12", "Text and figure", "Scaling laws: larger models, larger caches",
    "How large a model should be has a regular answer. The loss of a language model falls as a power law in the number of weights, the amount of training text and the amount of computation, over more than seven orders of magnitude.\n\nThe consequence for a transport is in the size of the cache. Layers, heads and the length of prompts all grow with the models, and the cache grows with their product. So the models grow every year, and efficiency decides who can run them.");
  B(s, ["The loss of a language model falls as a power law in three quantities: weights, training text, computation",
    "The law holds over more than seven orders of magnitude, so models are built larger every year",
    "For a transport: layers, heads and prompt length grow with the models, and the cache grows with their product"], { gap: 14 });
  // a straight line on logarithmic axes, without values
  const x0 = FX + 0.75, y0 = 1.72, pw = 3.9, ph = 2.2;
  line(s, x0, y0, x0, y0 + ph, { color: INK, width: 1.5, name: "vertical axis" });
  line(s, x0, y0 + ph, x0 + pw, y0 + ph, { color: INK, width: 1.5, name: "horizontal axis" });
  line(s, x0 + 0.25, y0 + 0.28, x0 + pw - 0.25, y0 + ph - 0.3, { color: NAVY, width: 3, name: "power law" });
  T(s, "loss", x0 - 0.46, y0, 0.36, ph, { fontSize: 15, color: GRAY, align: "center", valign: "middle", vert: "vert270", objectName: "label loss" });
  T(s, "weights, text, computation", x0, y0 + ph + 0.05, pw, 0.3, { fontSize: 15, color: GRAY, align: "center", objectName: "label size" });
  T(s, "Sketch: both axes logarithmic, no values.", x0, y0 + ph + 0.36, pw, 0.3, { fontSize: 14, color: GRAY, align: "center", objectName: "label sketch" });
  T(s, "Bytes of cache for one prompt", FX, 4.72, FW, 0.36, { fontSize: 17, color: GRAY, objectName: "label" });
  eq(s, "cache_layer", FX, 5.12, { size: 24 });
  eq(s, "cache_total", FX + 3.1, 5.12, { size: 24 });
  note(s, "L layers, h heads, d dimensions per head, w bytes per value, T tokens.", { x: FX, y: 5.82, w: FW, h: 0.4, size: 15 });
  src(s, ["@kaplan2020scaling", "@hoffmann2022chinchilla"]);
}, { after: "k08" });

def("k14", () => {
  const s = newSlide("k14", "Title only", "A timeline of efficiency",
    "So the recent history of inference is a history of efficiency, in which each step removes something that was being wasted. Mixed precision removed half the bits of every number. FlashAttention, now in its fourth version, removed reads and writes of GPU memory. Paged cache blocks removed memory that was reserved and not used. Split serving removed the interference between prefill and decode, and cache quantization, with TurboQuant the best known, removed bits from every entry of the cache.\n\nThis work is one more row. It removes a waste that appears only when inference is split: bytes that cross a link without being needed, and small messages that wait behind them.");
  const ours = (t) => ({ text: t, options: { bold: true, color: NAVY } });
  const bottom = tbl(s, ["Year", "Step", "What it removes"], [
    ["2017", "Mixed precision", "half the bits of every number"],
    ["2019, 2023", "Multi-query and grouped-query attention", "keys and values kept per head"],
    ["2022 to 2026", "FlashAttention, versions 1 to 4", "reads and writes of GPU memory during attention"],
    ["2023", "Paged cache blocks", "GPU memory that is reserved and not used"],
    ["2024", "Split serving", "interference between prefill and decode"],
    ["2024, 2025", "Cache quantization: KIVI, QJL, TurboQuant", "bits per entry of the cache"],
    [ours("this work"), ours("Separate endpoints, a packed format, a storage tier"), ours("waiting behind bulk data, bytes on the link, GPU memory held for cold blocks")],
  ], MX, 1.5, CW, [1.9, 4.9, 5.133], { size: 17, rowH: 0.47, headH: 0.46, name: "steps in the efficiency of inference" });
  take(s, "Each step removes a waste. Ours appears only when inference is split.", { y: bottom + 0.08, h: 0.4, size: 19 });
  src(s, ["@micikevicius2018", "@shazeer2019mqa", "@ainslie2023gqa", "@dao2022fa1+dao2023fa2", "@shah2024fa3", "@zadouri2026fa4", "@kwon2023vllm", "@zhong2024distserve", "@patel2024splitwise", "@liu2024kivi", "@zandieh2024qjl+zandieh2025turboquant"]);
}, { after: "k12" });

// ------------------------------------------------------------------ Part X: security, training, efficiency
def("z23", () => {
  const s = newSlide("z23", "Title only", "Security scope and side channels",
    "The design assumes two machines that trust each other on a cable that no one else can reach, and nothing in it defends against a third party. That scope should be stated, because the mechanisms that make inference efficient are also the ones that leak.\n\nThe first leak is inherited from the serving engine: a cache hit is faster than a miss, and that difference has been used to recover the prompts of other users. The split adds a second on the link, where the size of a transfer gives the length of a prompt. The third is the queue itself, and there one endpoint per class removes the term, which is an argument and not a result. The transport gives no protection, which is why the scope is one cable.");
  // where each channel sits: two servers and the link between them
  const y = 1.55, h = 0.72;
  node(s, MX + 1.2, y, 3.3, h, two("Prefill server", "the engine reuses cache", 14), { size: 17, name: "prefill server" });
  node(s, MX + CW - 4.5, y, 3.3, h, two("Decode server", "the arena is open to its peer", 14), { size: 17, name: "decode server" });
  arrow(s, MX + 4.55, y + h / 2, MX + CW - 4.55, y + h / 2, { color: NAVY, width: 2.5, both: true, name: "link" });
  const mark = (n, x, yy) => {
    s.addShape(pres.ShapeType.ellipse, { x, y: yy, w: 0.36, h: 0.36, fill: { color: NAVY }, line: { color: WHITE, width: 1 }, objectName: "mark " + n });
    T(s, String(n), x, yy, 0.36, 0.36, { fontSize: 15, bold: true, color: WHITE, align: "center", valign: "middle", objectName: "mark number " + n });
  };
  mark(1, MX + 0.7, y + 0.18); mark(2, W / 2 - 0.62, y - 0.06); mark(3, W / 2 + 0.26, y - 0.06); mark(4, MX + CW - 1.06, y + 0.18);
  T(s, "one cable, no switch", W / 2 - 1.5, y + h / 2 + 0.06, 3.0, 0.3, { fontSize: 14, color: GRAY, align: "center", objectName: "label link" });
  tbl(s, ["No.", "Where", "What leaks", "In this work"], [
    ["1", bold("Cache reuse in the engine"), "a cache hit is faster than a miss, which reveals the prompts of other users", "inherited from the engine"],
    ["2", bold("The link"), "the size of a transfer gives the length of the prompt, encrypted or not: 80 KiB per token", "not hidden"],
    ["3", bold("A shared queue"), "a small message waits in proportion to the bytes ahead of it, the prompt of another request", "removed at the queue by one endpoint per class: an argument, not a result"],
    ["4", bold("The RDMA transport"), "no encryption or authentication, and keys and queue pair numbers can be predicted", "outside the scope: two machines that trust each other"],
  ], MX, 2.5, CW, [0.7, 2.45, 5.1, 3.683], { size: 16, rowH: 0.7, headH: 0.42, name: "four channels" });
  src(s, ["@song2024earlybird", "@wu2025promptleak", "@gu2025auditing", "@mcdonald2025whisperleak", "@rothenberger2021redmark", "@tsai2019pythia", "@taranov2020srdma"]);
}, { after: "z06" });

def("z24", () => {
  const s = newSlide("z24", "Text and figure", "Future work: training",
    "The fifth direction is training, which lies outside the scope of this work. The same traffic appears there. In reinforcement learning on a model's own answers, inference engines generate inside the training loop, and after every update the new weights go to each of them. Weights are bulk, and the signals that start and stop generation are small and urgent.\n\nA recent scheduler for that loop moves running requests between engines and reads the prompt again instead of sending the cache. Whether sending would win is the comparison of E8. And a rotation with a coarse quantizer is an established way to send gradients in few bits.");
  B(s, ["Training is outside the scope of this work, and the same traffic appears there",
    "Reinforcement learning on a model's own answers puts inference engines inside the training loop",
    "Moving a running request between engines: send the cache, or read the prompt again? The comparison of E8",
    "A rotation and a coarse quantizer already carry gradients in few bits"], { size: 20, gap: 12 });
  // the loop: a trainer and the engines that generate for it
  const w = 1.95, xt = FX, xe = FX + FW - w - 0.2, y = 2.15, h = 1.7;
  node(s, xt, y, w, h, two("Trainer", "updates the weights", 15), { size: 18, kind: "panel", name: "trainer" });
  node(s, xe + 0.16, y - 0.16, w, h, "", { name: "engine behind" });
  node(s, xe + 0.08, y - 0.08, w, h, "", { name: "engine behind" });
  node(s, xe, y, w, h, two("Inference engines", "generate the answers", 15), { size: 18, name: "engines" });
  T(s, "weights: bulk", xt + w, y + 0.1, xe - xt - w, 0.3, { fontSize: 14, bold: true, color: BLUE, align: "center", valign: "bottom", objectName: "label weights" });
  arrow(s, xt + w + 0.05, y + 0.5, xe - 0.05, y + 0.5, { color: BLUE, width: 3, name: "weights" });
  arrow(s, xt + w + 0.05, y + 1.12, xe - 0.05, y + 1.12, { color: ORANGE, width: 1.5, both: true, name: "control" });
  T(s, "control: urgent", xt + w, y + 1.17, xe - xt - w, 0.3, { fontSize: 14, bold: true, color: ORANGE, align: "center", valign: "top", objectName: "label control" });
  arrow(s, xe + w / 2, y + h + 0.03, xe + w / 2, y + h + 0.62, { color: GRAY, width: 1.5, head: false, name: "answers down" });
  line(s, xt + w / 2, y + h + 0.62, xe + w / 2, y + h + 0.62, { color: GRAY, width: 1.5 });
  arrow(s, xt + w / 2, y + h + 0.62, xt + w / 2, y + h + 0.03, { color: GRAY, width: 1.5, name: "answers back" });
  T(s, "answers and their scores", xt, y + h + 0.66, FW - 0.2, 0.32, { fontSize: 14, color: GRAY, align: "center", objectName: "label answers" });
  note(s, "Not built or measured here: a direction, with the sources that describe each part.", { x: FX, y: 5.3, w: FW, h: 0.6, size: 15 });
  src(s, ["@fu2025areal", "@gholipour2026tailroll", "@vargaftik2021drive"]);
}, { after: "z08" });

def("z22", () => {
  const s = newSlide("z22", "Title only", "Conclusion: efficiency is the goal",
    "The goal throughout was efficiency: to obtain from two machines that a laboratory already owns the service for which a data center buys a fabric.\n\nThe measured part is in the bytes. The quantizer halves a real cache while the eight most-attended positions agree 91 percent of the time, expanding the packed bytes on the GPU is about thirty times faster than on the processor, and batching raises the write throughput of the storage tier by a quarter.\n\nThe order of the bytes is the other half. There the comparison comes from the model of the testbed and has still to be measured, and the model adds a caution: for a single request the split is slower than one machine, so it pays only under load.");
  claim(s, "", "The goal was efficiency: to obtain from two machines that a laboratory already owns the service for which a data center buys a fabric.", MX, 1.55, CW, 1.05, { size: 22, color: NAVY });
  const w3 = (CW - 0.8) / 3;
  stat(s, "2×", "fewer bytes per cache vector than 16-bit, with 91.1 % agreement on the eight most-attended positions", MX, 2.85, w3, { size: 50, ls: 16, lh: 1.1 });
  stat(s, "28× and 31×", "faster expansion of the packed bytes on the GPU than on the processor, on two GPU generations", MX + w3 + 0.4, 2.85, w3, { size: 50, ls: 16, lh: 1.1 });
  stat(s, "+25 %", "write throughput of the storage tier with batches of 50 against single blocks", MX + 2 * (w3 + 0.4), 2.85, w3, { size: 50, ls: 16, lh: 1.1 });
  hline(s, MX, 5.05, CW);
  L(s, ["Measured: the number of bytes. From the testbed model, and still to be measured: the order in which they are sent",
    "A caution from the same model: for a single request the split is slower than one machine, so it pays only under load"],
    MX, 5.18, CW, 1.1, { size: 17, gap: 6, name: "what is measured" });
  src(s, "recorded runs: scuffed_quant_llm.json, test_arch (thesis, Sections 8.1, 8.3 and 8.4)");
}, { after: "z10" });
