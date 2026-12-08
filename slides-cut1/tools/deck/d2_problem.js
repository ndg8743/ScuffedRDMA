// Part III: the problem, the research questions, the contributions and the scope.
const { pres, H, INK, NAVY, WHITE, PANEL, BLUE, ORANGE, RULE, HAIR, GRAY, BRIGHT, W, MX, CW, Y0, Y1, FX, FW, num, def,
  newSlide, opener, B, B2, T, L, note, src, take, star, claim, stat, node, arrow, hline, vline, rect, eq, gif, tbl, CH } = require("./lib");
const bold = (t) => ({ text: t, options: { bold: true } });

const cold = (t) => ({ text: t, options: { bold: true, color: BLUE } });
const hot = (t) => ({ text: t, options: { bold: true, color: ORANGE } });

opener("p", "Now we turn to the problem: how large the cache is, what else crosses the link with it, and why the order in which things are sent matters.");

def("p02", () => {
  const s = newSlide("p02", "Text and figure", "How large the cache is",
    "The size follows from the shape of the model. A layer keeps one key and one value for each head and each token, which is where the factor two comes from. With the numbers of Granite 3.3 2B, one token is 2,048 bytes in a layer and 80 kibibytes over the 40 layers. A prompt of 2,048 tokens is 160 mebibytes in total.");
  B(s, ["A layer keeps one key and one value for each head and each token",
    "One token: 2 KiB per layer, 80 KiB over the 40 layers",
    "A prompt of 2,048 tokens: 4 MiB per layer, 160 MiB in total"]);
  eq(s, "cache_layer", FX, 1.78, { size: 26 });
  eq(s, "cache_total", FX + 3.2, 1.78, { size: 26 });
  tbl(s, ["Symbol", "Meaning", "Granite 3.3 2B"], [
    [{ text: "h", options: { italic: true } }, "key-value heads", "8"],
    [{ text: "d", options: { italic: true } }, "dimensions per head", "64"],
    [{ text: "w", options: { italic: true } }, "bytes per value", "2"],
    [{ text: "T", options: { italic: true } }, "tokens in the prompt", "2,048"],
    [{ text: "L", options: { italic: true } }, "layers", "40"],
  ], FX, 2.75, FW, [1.15, 2.6, 1.93], { size: 18, rowH: 0.5, align: ["left", "left", "right"], name: "symbols" });
});

def("p03", () => {
  const s = newSlide("p03", "Text and figure", "What the bytes cost on the wire",
    "At 10 gigabits per second the 160 mebibytes need 134.2 milliseconds, before any header. With the headers of RoCE version 2 it is about 137 milliseconds with packets of 4,096 bytes and 145 with packets of 1,024 bytes.\n\n" +
    "These are lower bounds from arithmetic, so a measured transfer will take longer.");
  B(s, ["On the laboratory link the bytes alone need 134.2 ms",
    "With packet headers: about 137 ms with 4,096-byte packets, 145 ms with 1,024-byte packets",
    "These are lower bounds from arithmetic, so a measured transfer will take longer"]);
  eq(s, "wire_num", FX, 1.8, { size: 22, maxW: FW });
  stat(s, "134.2 ms", "160 MiB at 10 Gb/s, before headers", FX, 3.3, FW, { size: 60 });
});

def("p04", () => {
  const s = newSlide("p04", "Title only", "Two kinds of traffic share the link",
    "The traffic between the two servers is mixed. The cache is megabytes, and a single block of it is not urgent. We call that kind cold.\n\nThe other rows are a few bytes each, and something is waiting for each of them: the decode server, the sender's next block, or the next token. We call that kind hot. One cache block against one credit is about half a million to one, and in one queue the small one waits for the large one.");
  const bottom = tbl(s, ["Traffic", "Size", "What waits on it", "Class"], [
    ["Prefill cache, one layer", "4 MiB for 2,048 tokens", "nothing, until the whole request has arrived", cold("cold")],
    ["End-of-request marker", "under 100 bytes", "the decode server", hot("hot")],
    ["Flow-control credit", "8 bytes", "the sender's next block", hot("hot")],
    ["Token identifiers, request metadata", "tens of bytes", "the request itself", hot("hot")],
    ["Decode-side cache update", "2 KiB per token per layer", "the next token of a running request", hot("hot")],
  ], MX, 1.7, CW, [3.9, 2.9, 4.1, 1.033], { size: 19, rowH: 0.66, name: "traffic classes" });
  take(s, "One 4 MiB block against one 8-byte credit: 524,288 to 1. In one queue they stand in the same line.", { y: bottom + 0.14, h: 0.5 });
});

def("p06", () => {
  const s = newSlide("p06", "Title only", "Head-of-line blocking",
    "This is the problem in its simplest form. A message of 64 bytes arrives behind four blocks of one mebibyte and waits 3.36 milliseconds, although its own transmission takes a few microseconds.\n\nWith one endpoint per class the message has its own send queue, so the blocks are not in front of it there. Below the endpoints the packets still meet, and experiment E3 measures whether that matters.");
  gif(s, "m3_head_of_line", "Animation in two parts. First, one send queue: a 64-byte message waits behind four 1 mebibyte blocks while a clock counts to 3.36 milliseconds. Second, one endpoint per class: the small message travels on the hot endpoint, where it has its own send queue; this is marked follows from the design. Both endpoints lead into one device and one cable, marked measured by E3.");
  note(s, "The link carries one block at a time: 0.84 ms for each block of 1 MiB at 10 Gb/s.", { align: "center", y: 6.28 });
});

def("p09", () => {
  const s = newSlide("p09", "Text below", "A queueing model: three ways to share the link",
    "A queueing model says how large the effect can be. In the formula of Pollaczek and Khinchine the mean wait grows with the second moment of the service time, so a few very large messages raise the wait of the small ones as well.\n\n" +
    "For an assumed load the model gives three numbers. The step from the first row to the second comes from giving each class its own queue pair. The step to the third depends on what sits below the queue pairs, because a hardware card arbitrates packet by packet and the software driver may not.");
  const bottom = tbl(s, ["Arrangement of the queues", "Mean wait, hot"], [
    ["One queue for both classes", "0.69 ms"],
    ["Two queues, hot served first, cold not interrupted", "0.26 ms"],
    ["Two queues, hot packets interleaved between cold packets", { text: "1.07 µs", options: { bold: true } }],
  ], MX, 1.55, 7.45, [5.45, 2.0], { size: 19, rowH: 0.56, align: ["left", "right"], name: "three arrangements" });
  T(s, "Mean wait in one queue (Pollaczek and Khinchine)", 8.5, 1.6, 4.13, 0.4, { fontSize: 16, color: GRAY, objectName: "label" });
  eq(s, "pk", 8.5, 2.1, { size: 30, maxW: 4.13 });
  T(s, "S is the time one message holds the link, λ the arrival rate, ρ the load. The wait grows with the second moment of S.", 8.5, 3.2, 4.13, 0.9, { fontSize: 15, color: GRAY, objectName: "symbols" });
  B(s, ["From the first row to the second: this comes from a queue pair per class",
    "From the second to the third: depends on what sits below the queue pairs, which experiment E3 measures"], { gap: 10 });
  note(s, "Model output for an assumed load: link of 10 Gb/s, cold messages of 1 MiB at 60 % load, hot messages of 4 KiB at 10,000 per second.", { y: 4.12, h: 0.5, size: 15 });
});

def("p10", () => {
  const s = newSlide("p10", "Title and text", "Existing systems split the phases",
    "The split itself is established. DistServe and Splitwise showed that the two phases have different bottlenecks. Mooncake builds its architecture around the cache. The vLLM engine offers a connector interface, and NVIDIA's NIXL is the usual transport under it.\n\n" +
    "These systems assume a data-center network.");
  B(s, ["**DistServe, Splitwise:** separate prefill and decode, and treat the cache transfer as one bulk copy",
    "**Mooncake:** an architecture built around the cache",
    "**vLLM:** a connector interface for split serving, with NVIDIA NIXL as the usual transport",
    "**LMCache, llm-d, Dynamo:** a cache layer for the same engine, and the pattern packaged for clusters",
    "They assume a data-center network, and the mix of traffic on the link is not their subject"]);
  src(s, ["@zhong2024distserve", "@patel2024splitwise", "@qin2024mooncake", "@vllm_disagg", "@nixl", "@lmcache2025", "@llmd", "@dynamo"]);
});

def("p11", () => {
  const s = newSlide("p11", "Title only", "Five gaps",
    "Five gaps motivate the design. The first is the one this thesis is about: the transports we studied are built for bulk and do not distinguish an 8-byte credit from a 4 mebibyte block when they choose a queue. The other four are reasons why we did not reuse an existing transport on this hardware.\n\n" +
    "So the gap is this: the traffic between the two halves of a split inference server is not treated as mixed. Our contribution is the classification and scheduling of that mixed traffic, and we do not propose a faster bulk path.");
  const bottom = tbl(s, ["No.", "Gap", "What we found"], [
    ["1", { text: "Built for bulk", options: { bold: true } }, "The transports we studied do not distinguish an 8-byte credit from a 4 MiB block when they choose a queue"],
    ["2", { text: "One kind of adapter", options: { bold: true } }, "The libfabric back end of NIXL looks for Slingshot, then a cloud adapter, then TCP"],
    ["3", { text: "Side effects", options: { bold: true } }, "A leak of hundreds of megabytes per minute, traced to memory hooks of a transport library"],
    ["4", { text: "Quiet failures", options: { bold: true } }, "In a production file system: a race that returned incorrect data, and a reconnection fault"],
    ["5", { text: "Unchecked completions", options: { bold: true } }, "A benchmark that does not read the status counts a failed operation as a very fast one"],
  ], MX, 1.55, CW, [0.8, 3.0, 8.133], { size: 19, rowH: 0.72, name: "five gaps" });
  take(s, "The gap: this traffic is not treated as mixed. The contribution is its classification and scheduling.", { y: bottom + 0.16, h: 0.5 });
});

// Evidence from operation, in three slides: a study of two training clusters, reports from the serving stack, and
// what this work does about each kind of failure. Every number is from the source named on the slide.
// Evidence from operation on one slide, by project and at a high level. The thesis describes the reports with their
// references in Section 3.4. This work does not set out to repair them: they set the standard for its measurements.
def("p22", () => {
  const s = newSlide("p22", "Title only", "What goes wrong in operation",
    "The arithmetic so far assumes a link that delivers its rate and a transport that delivers the bytes it was given. Records from operation show that neither can be taken for granted.\n\nIn a study of two training clusters with 24,000 GPUs, failures of the infrastructure touch 0.2 percent of the jobs and 18.7 percent of the GPU runtime, and degraded links cost as much as 50 to 75 percent of the bandwidth during bring-up. That is training on InfiniBand. What carries over is that the rate printed on a link is not the rate it delivers.\n\nThe software on which split serving runs today has reported a cache that arrived with wrong contents, and in the transport library under it memory and locks cost time while each transfer looks fast.\n\nThis work does not set out to repair any of these. They set the standard for its measurements.\n\nSources: Kokolis et al., Revisiting Reliability in Large-Scale Machine Learning Research Clusters, arXiv:2410.21680 (2024) and HPCA 2025; reports in the issue trackers of vLLM, NIXL and UCX; an engineering report of Mistral AI (January 2026). Section 3.4 of the thesis describes them with their references.");
  tbl(s, ["Where", "What goes wrong", "What it means for a measurement"], [
    [bold("Training clusters at scale"), "failures of the infrastructure reach the large jobs: 0.2\u00a0% of the jobs and 18.7\u00a0% of the GPU runtime; degraded links cost as much as 50 to 75\u00a0% of the bandwidth during bring-up", "the rate printed on a link is not the rate it delivers, so the link is measured first"],
    [bold("Split serving with vLLM and NIXL"), "a cache can arrive with wrong contents, the two sides can fail to agree at the handshake, and one restart can take both sides down", "a fast transfer can be a wrong one, so completions are checked and bytes compared"],
    [bold("The UCX transport library"), "memory held for registrations can grow without bound, and workers that share one context contend for a lock", "costs build up inside the library, so results are distributions with their configuration"],
  ], MX, 1.5, CW, [2.75, 5.35, 3.833], { size: 17, rowH: 1.12, name: "evidence from operation, by project" });
  take(s, "The standard for a result: distributions, checked completions, compared bytes, recorded configuration.", { y: 5.62, h: 0.48 });
  src(s, ["@kokolis2024reliability+kokolis2025reliability", "issue trackers of vLLM, NIXL and UCX (read in December 2026)", "@mistral2026leak"]);
});

def("p13", () => {
  const s = newSlide("p13", "Title only", "Research questions",
    "There are three research questions. The first asks whether the separation works, on the software path and on the hardware path. The second asks what the portable interface costs, which is why the pool is implemented twice. The third asks how much of the time to first token the transfer is, and whether deciding per transfer reduces it.");
  tbl(s, ["No.", "Question", "Experiments"], [
    [{ text: "RQ1", options: { bold: true, color: NAVY } }, "Does giving each traffic class its own endpoint keep the tail latency of small messages flat while bulk transfers run, on software RoCE and on hardware RoCE?", "E3, E4"],
    [{ text: "RQ2", options: { bold: true, color: NAVY } }, "What does a portable transport interface cost against the raw RDMA interface on the path small messages take?", "E1, E2, E5"],
    [{ text: "RQ3", options: { bold: true, color: NAVY } }, "How much of the time to first token is cache transfer, and do per-transfer routing, compression and spilling reduce it against a transport that treats every transfer alike?", "E6, E7, E8"],
  ], MX, 1.7, CW, [1.0, 9.0, 1.933], { size: 19, rowH: 1.15, name: "research questions" });
  note(s, "The first half of RQ3 is measured on the serving path. The decisions in its second half are made by components that are evaluated separately.", { y: 5.82, h: 0.6 });
});

def("p14", () => {
  const s = newSlide("p14", "Two columns", "Contributions",
    "There are six contributions, in two groups. The first three are the transport. The pool exists twice behind one interface so that the cost of the portable interface can be measured. The channel comes with proofs. The connector puts the middleware under a production serving engine.\n\n" +
    "The other three decide, shrink and measure. The analysis of the classifier and the controller produced two negative results, which we count as contributions. The quantizer and the storage tier reduce the bytes and move them. And the method stores each result with the commands that produced it.");
  B(s, [{ t: "The transport", plain: true, bold: true, color: NAVY },
    { t: "**A dual-endpoint pool.** One endpoint per traffic class, built twice behind one interface: on libfabric and on raw verbs", num: true },
    { t: "**A blob channel.** Credit-based flow control with proved properties: no overwrite, order, a throughput bound", num: true },
    { t: "**A connector.** The channel under the vLLM serving engine", num: true }], { size: 20, gap: 14 });
  B2(s, [{ t: "Decisions, bytes and method", plain: true, bold: true, color: NAVY },
    { t: "**A classifier and a rule tree.** With a proof that size thresholds do not recognize decode traffic, and an analysis of the controller's switching rule", num: true },
    { t: "**A quantizer and a storage tier.** A packed wire format, and an NVMe tier with a model of its batching", num: true },
    { t: "**A measurement method.** Each result is stored with the commands that produced it", num: true }], { size: 20, gap: 14, start: 4 });
  vline(s, 6.66, Y0 + 0.05, 4.3);
});

def("p16", () => {
  const s = newSlide("p16", "Text above", "Scope",
    "The scope is narrow. The work covers inference on two machines joined by one link, and training and clusters with a switch are outside it. The cache is staged through host memory, because the network cards in the laboratory cannot reach the GPUs directly.\n\n" +
    "We also do not claim a faster way of moving bulk data.");
  B(s, ["In scope: inference, on two machines joined by one link",
    "Outside the scope: training, and clusters with a switch",
    "The cache is staged through host memory, because the network cards in the laboratory cannot reach the GPUs directly"], { gap: 10 });
  claim(s, "", "The subject is the order in which data is sent, the number of bytes sent, and the place where they wait. A faster way of moving bulk data is outside the scope.", MX, 4.2, CW, 1.4, { size: 23 });
});
