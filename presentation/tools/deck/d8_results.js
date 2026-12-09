// Part IX: results (measured, fixed by arithmetic, model-based results).
const { pres, H, INK, NAVY, WHITE, PANEL, BLUE, ORANGE, RULE, HAIR, GRAY, BRIGHT, W, MX, CW, Y0, Y1, FX, FW, num, def,
  newSlide, opener, B, B2, T, L, note, take, star, claim, stat, node, arrow, hline, vline, rect, eq, gif, tbl, CH,
  CHARTS, expected, resultState, sourceOf, sourceNote, said, val, chart, src } = require("./lib");

const bold = (t) => ({ text: t, options: { bold: true } });
const NXX = 5.75, NWW = W - MX - NXX;
const OVERLAP = [90.62, 82.81, 90.62, 85.94, 96.88, 92.19, 90.62, 90.62, 89.06, 93.75, 89.06, 87.50, 89.06, 89.06, 93.75, 89.06, 92.19, 89.06, 92.19, 90.62, 96.88, 92.19, 87.50, 87.50, 93.75, 87.50, 87.50, 92.19, 90.62, 89.06, 87.50, 92.19, 89.06, 96.88, 93.75, 93.75, 95.31, 93.75, 96.88, 95.31];

opener("r", "The results come in three kinds: what is measured, what follows from arithmetic, and model-based results for the specified transport configurations.");

// What a slide of model-based results says first in its notes, and how its status reads in a table. Such a slide keeps
// the title it will have with recorded values, and its source line names the testbed model.
const PRED = "These are model-based results: the testbed model gives the expected performance of the specified configurations. They are not hardware measurements.";
const status = (key) => bold(({expected:"model-based", measured:"recorded", blank:"not recorded"})[resultState(key)] || "not recorded");
const groupStatus = (keys) => { const states = new Set(keys.map(resultState)); return states.size === 1 ? status(keys[0]) : bold("mixed; see slides"); };
const rowsOf = (key) => CHARTS.tables[key].rows;
// a table of the results chapter, as the thesis prints it
function thesisTable(s, key, colW, o = {}) {
  const t = CHARTS.tables[key];
  return tbl(s, t.head, t.rows, MX, o.y || 1.62, CW, colW, Object.assign({ size: 18, rowH: 0.5, name: "table " + key }, o));
}
// a chart of the results chapter with the one line to take from it
function chartSlide(id, key, title, takeText, notes, o = {}) {
  def(id, () => {
    const s = newSlide(id, "Title only", title, (expected(key) ? PRED + "\n\n" : "") + notes + "\n\n" + sourceNote(key));
    chart(s, key, { y: 1.42, h: o.h || 4.3 });
    take(s, takeText, { y: 5.8 });
    src(s, o.source || sourceOf(key));
  });
}

def("r01", () => {
  const s = newSlide("r01", "Title only", "Measured, calculated, and model-based results",
    "Before the numbers, this slide gives their status. Three kinds appear. A recorded result has a results file in the repository: the quantizer, the decompression on the GPU and the storage sweep, and two earlier runs of the Python pool that were taken before completions were checked. The lower bounds are arithmetic. The link baselines and the eight transport experiments are results of the testbed model until their runs are recorded, and the source line of each such slide says so." +
    ("\n\n" + ["baseline","e1","e2","e3","e4","e5","e6","e7","e8"].map(k=>k.toUpperCase()+": "+sourceNote(k)).join("\n")));
  tbl(s, ["Result", "Status", "Remark"], [
    ["Quantizer on a real cache", bold("recorded"), "58-token prompt"],
    ["GPU decompression", bold("recorded"), "servers 1 and 2"],
    ["Storage sweep", bold("recorded"), "drive not identified"],
    ["Python pool: loopback and remote runs", bold("recorded"), "before completions were checked"],
    ["Cache transfer lower bounds", bold("arithmetic"), "sizes and link rate"],
    ["R1: link baselines", status("baseline"), "both server pairs"],
    ["R2: E1-E5 transport pool", groupStatus(["e1","e2","e3","e4","e5"]), "both server pairs"],
    ["R5: E6 blob channel", status("e6"), "laboratory pair"],
    ["R6: E7 single-GPU split", status("e7"), "one GPU"],
    ["R7: E8 remote split", status("e8"), "laboratory pair"],
  ], MX, 1.48, CW, [4.8, 3.0, 4.133], { size: 16, rowH: 0.43, name: "status of the results" });
});

def("r02", () => {
  const s = newSlide("r02", "Title only", "The quantizer on a real cache",
    "This is measured on the cache of Granite 3.3 2B. For each of the 40 layers the key of the last token is the query, and we compare the eight highest-scoring positions with the original keys and with the reconstructed keys.\n\nOn average the two agree on 91.1 percent, with 82.8 percent in the weakest layer, layer 1.");
  s.addChart(pres.charts.BAR, [{ name: "Top-8 overlap, %", labels: OVERLAP.map((_, i) => String(i)), values: OVERLAP }], Object.assign({}, CH, {
    x: MX, y: 1.45, w: CW, h: 4.3, barDir: "col", chartColors: [H.dk2], barGapWidthPct: 35,
    valAxisMinVal: 70, valAxisMaxVal: 100, valAxisMajorUnit: 10, catAxisLabelFrequency: 5,
    title: "Agreement of the eight most-attended positions, by layer (%)", showLegend: false,
    showCatAxisTitle: true, catAxisTitle: "layer", showValue: false,
    altText: "Column chart of the top-8 attention overlap for each of the 40 layers of Granite 3.3 2B after packing to 3 bits with a 256-bit sign sketch. The values lie between 82.8 percent at layer 1 and 96.9 percent, with a mean of 91.1 percent.",
  }));
  take(s, "On average the two rankings agree on 91.1 % of the eight most-attended positions.", { y: 5.8 });
  src(s, "recorded run, scuffed_quant_llm.json (thesis, Section 8.1)");
});

def("r03", () => {
  const s = newSlide("r03", "Narrow text and figure", "The quantizer in numbers",
    "The bytes are halved against 16-bit. On this cache the sketch is worth its 32 bytes, since the error in the inner products falls from 58.2 to 25.1.\n\nA measurement on long prompts is future work.");
  B(s, ["The bytes are halved against 16-bit",
    "With the 32-byte sketch, the inner-product error on this cache falls by more than half",
    "Layer 1 is the weakest, the last layers the strongest"]);
  const bottom = tbl(s, ["Quantity", "Value"], [
    ["Top-8 overlap, mean of 40 layers", "91.1 %, deviation 3.3"],
    ["Lowest layer", "82.8 % (layer 1)"],
    ["Highest layer", "96.9 %"],
    ["Inner-product error with the sketch", "25.1"],
    ["Inner-product error without it", "58.2"],
    ["Packed size per vector", "64 bytes"],
    ["Compression time per layer, processor", "5.8 ms"],
  ], NXX, 1.62, NWW, [4.3, 2.583], { size: 18, rowH: 0.48, align: ["left", "right"], name: "quantizer results" });
  note(s, "One prompt of 58 tokens. A measurement on long prompts is future work.", { x: NXX, y: bottom + 0.12, w: NWW, h: 0.42 });
  src(s, "recorded run, scuffed_quant_llm.json (thesis, Section 8.1)");
});

def("r04", () => {
  const s = newSlide("r04", "Title and text", "Five limits of this result",
    "Five limits apply to the previous two slides. The most important ones are the single prompt of 58 tokens, where the top 8 of 58 is easier than the top 8 of thousands, and the fact that the overlap is a proxy for the text the model produces.");
  B(s, ["The overlap is computed with the sketch in use, and the connector's receiver reconstructs without it",
    "One prompt of 58 tokens: the top 8 of 58 is easier than the top 8 of thousands",
    "The query is a key, standing in for a real query vector",
    "The cache was held in 32-bit",
    "The overlap is a proxy for the text the model produces"], { size: 23 });
});

def("r05", () => {
  const s = newSlide("r05", "Narrow text and figure", "Decompression on the GPU",
    "Unpacking 131,072 vectors takes 20.8 milliseconds on the GPU of server 1 and 33.6 on server 2, against 572 and 1,026 milliseconds on the processors. That is about 28 and 31 times faster. Compiling the routine gave no gain, which we report as a negative result.");
  B(s, ["20.8 ms and 33.6 ms on the GPUs of servers 1 and 2",
    "572 ms and 1,026 ms on their processors",
    "About 28 and 31 times faster, on two GPU generations",
    "Compiling the routine gave no gain, which we report as a negative result"]);
  s.addChart(pres.charts.BAR, [{ name: "GPU", labels: ["Server 1", "Server 2"], values: [20.763, 33.583] }, { name: "Processor", labels: ["Server 1", "Server 2"], values: [572.297, 1026.065] }], Object.assign({}, CH, {
    x: NXX, y: 1.5, w: NWW, h: 4.6, barDir: "col", chartColors: [H.dk2, H.accent3], barGapWidthPct: 60,
    valAxisLogScaleBase: 10, valAxisMinVal: 1, valAxisMaxVal: 10000,
    title: "Unpacking 131,072 vectors (ms, logarithmic axis)", showLegend: true, legendPos: "b",
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "#,##0.0",
    altText: "Column chart on a logarithmic axis. Unpacking 131,072 vectors of 128 dimensions at 3 bits takes 20.8 milliseconds on the GPU of server 1 and 33.6 on the GPU of server 2, against 572.3 and 1,026.1 milliseconds on the processors.",
  }));
  src(s, "recorded runs on servers 1 and 2, test_arch (thesis, Section 8.3)");
});

def("r06", () => {
  const s = newSlide("r06", "Narrow text and figure", "The storage tier: batching",
    "On server 2, batching raises the write rate from 662 megabytes per second for single blocks to 827 for batches of 50. Most of the gain is reached at a batch of 20.\n\nThe sweep wrote to a temporary directory and did not record the drive, so it is not certain that the writes reached the NVMe drive.");
  B(s, ["From 662 MB/s for single blocks to 827 MB/s for batches of 50",
    "About a quarter most of it reached at a batch of 20",
    "The model fits the larger batches and overestimates a single-block write by about 45 %"]);
  s.addChart(pres.charts.BAR, [{ name: "Write with flush, MB/s", labels: ["1", "10", "20", "50"], values: [662.1, 730.7, 802.7, 827.4] }], Object.assign({}, CH, {
    x: NXX, y: 1.5, w: NWW, h: 4.1, barDir: "col", chartColors: [H.dk2], barGapWidthPct: 60,
    valAxisMinVal: 0, valAxisMaxVal: 1000, valAxisMajorUnit: 250,
    title: "Write rate by batch size (MB/s)", showLegend: false,
    showCatAxisTitle: true, catAxisTitle: "blocks per write", showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0",
    altText: "Column chart of the write rate of the storage tier on server 2 by batch size: 662.1 megabytes per second for single blocks, 730.7 for batches of 10, 802.7 for 20 and 827.4 for 50.",
  }));
  note(s, "The sweep wrote to a temporary directory and did not record the drive.", { x: NXX, y: 5.68, w: NWW, h: 0.6 });
  src(s, "recorded run on server 2, test_arch (thesis, Section 8.4)");
});

def("r07", () => {
  const s = newSlide("r07", "Narrow text and figure", "The wire time",
    "Arithmetic already bounds part of the answer to the third question. A prompt of 2,048 tokens needs at least about 137 milliseconds on the laboratory link. In the terms of Amdahl's law the transfer is the sequential part of a request, since faster GPUs do not shorten it.\n\n" +
    "What we can change is the number of bytes and the order in which they are sent. The quantizer works on the first and the endpoints on the second.");
  B(s, ["Lower bounds of the cache transfer, with packet headers",
    "2,048 tokens: at least 137 ms on the laboratory link",
    "4,096 tokens: at least 274 ms",
    "What can be changed: the number of bytes, and the order in which they are sent"]);
  s.addChart(pres.charts.BAR, [{ name: "10 Gb/s (lab pair)", labels: ["128", "512", "1,024", "2,048", "4,096"], values: [8.6, 34.2, 68.5, 136.9, 273.8] }, { name: "60 Gb/s (home pair, slot limit)", labels: ["128", "512", "1,024", "2,048", "4,096"], values: [1.4, 5.6, 11.2, 22.4, 44.7] }], Object.assign({}, CH, {
    x: NXX, y: 1.5, w: NWW, h: 4.6, barDir: "col", chartColors: [H.dk2, H.accent3], barGapWidthPct: 45,
    valAxisMinVal: 0, valAxisMaxVal: 300, valAxisMajorUnit: 50,
    title: "Lower bound of the cache transfer (ms)", showLegend: true, legendPos: "b",
    showCatAxisTitle: true, catAxisTitle: "prompt length, tokens", showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0",
    altText: "Column chart of the lower bound of the cache transfer time by prompt length. At 10 gigabits per second: 8.6, 34.2, 68.5, 136.9 and 273.8 milliseconds for 128, 512, 1,024, 2,048 and 4,096 tokens. At 60 gigabits per second, the limit of the eight-lane slot of the home pair: 1.4, 5.6, 11.2, 22.4 and 44.7 milliseconds.",
  }));
  src(s, "arithmetic on the size of the cache and the rate of the link (thesis, Table 8.5)");
});

const B0 = rowsOf("baseline"), T4 = rowsOf("e4"), T5 = rowsOf("e5"), T7 = rowsOf("e7");

chartSlide("r20", "baseline", "The two links alone",
  said("baseline", `Soft-RoCE with large frames carries ${B0[2][1]} Gb/s on the lab pair, and the home pair ${B0[3][1]} Gb/s.`),
  "The baseline protocol characterizes each link with perftest, the standard tool at the level of raw verbs. The left panel is the bandwidth of a stream of large writes, and the right panel the one-way latency of a small write.\n\nOn the lab pair the RDMA device is software, so the processor is the limit. The home pair stays below its nominal rate, as its card sits in an eight-lane slot.");

chartSlide("r23", "e1", "E1: small writes by stack",
  said("e1", `a 64-byte write takes ${val("e1-fi")} µs through libfabric and ${val("e1-verbs")} µs on raw verbs on the lab pair, at the median.`),
  "E1 asks what the path of a hot message costs when nothing else is on the link. The same benchmark runs on raw verbs and on two endpoint types of libfabric, so the distance between the lines is the price of the portable interface.\n\nThe upper group of lines is the lab pair with its software RDMA device, the lower group the home pair with RDMA in hardware.");

chartSlide("r24", "e2", "E2: bulk writes by stack",
  said("e2", `bulk writes reach the payload rate of the link on both stacks: ${val("e2-fi")} MB/s on the lab pair.`),
  "E2 is the same comparison for the cold class: the throughput of bulk writes against their size, with 16 writes in flight. The dashed lines are the payload rates that the link rate allows.\n\nThe question is whether the portable interface or a blocking wait for completions costs throughput.");

def("r08", () => {
  const s = newSlide("r08", "Title only", "E3: head-of-line blocking",
    (expected("e3") ? PRED + "\n\n" : "") + "This is the central experiment. Hot writes of 64 bytes run alone and then under a stream of 1 MiB cold writes, first with both classes on one endpoint and then with one endpoint per class.\n\nOne part follows from the design: with one endpoint per class the hot class has its own send queue, so cold messages do not queue ahead of hot ones there. The table gives the rest: the 99th percentile of the hot round trip in microseconds, the penalty against the unloaded value, and the cold throughput." + "\n\n" + sourceNote("e3"));
  const bottom = thesisTable(s, "e3", [4.6, 1.9, 2.3, 1.4, 1.733], { headH: 0.78 });
  claim(s, "From the design", "With one endpoint per class, the hot class has its own send queue, so cold messages do not queue ahead of hot messages there.", MX, bottom + 0.25, CW, 0.95, { size: 19 });
  src(s, sourceOf("e3"));
});

chartSlide("r21", "e3", "E3: one and two endpoints",
  said("e3", `the hot tail on the lab pair is ${val("e3-two")} µs with two endpoints and ${val("e3-one")} µs with one.`),
  "The same experiment as a picture, for both pairs of servers. The horizontal axis is the size of the cold writes that stream beside the hot ones, and the vertical axis is the 99th percentile of the hot round trip on a logarithmic scale.\n\nWith one endpoint the tail grows with the size of the cold writes. With one endpoint per class it stays near its unloaded value.");

chartSlide("r22", "e4", "E4: six configurations",
  said("e4", `five configurations with two endpoints keep the hot tail near ${T4[0][2]} µs, and one shared endpoint gives ${T4[5][2]} µs.`),
  "E4 varies how the pool is configured on libfabric: the endpoint types of the two classes and the way completions are collected. Each row shows the hot tail without a cold stream and under one.\n\nThe last row is the baseline with one endpoint for both classes.");

chartSlide("r25", "e5", "E5: completion signals",
  said("e5", `a write followed by a read costs ${T5[3][1]} µs at the median on the lab pair, against ${T5[0][1]} µs for a completion with immediate data.`),
  "E5 compares the mechanisms by which the receiver learns that a write has landed. The filled marks are medians and the open marks 99th percentiles, for both pairs of servers.\n\nInstruction counts are unavailable in the testbed model; small differences between the two fastest signals do not establish a winner.");

chartSlide("r26", "e6", "E6: blob channel and TCP",
  said("e6", `a 32 MiB blob takes ${val("e6-blob")} ms through the blob channel and ${val("e6-tcp")} ms over plain TCP, where the wire alone needs 27.4 ms.`),
  "E6 moves one blob of the size of a cache layer between server 1 and server 2, through our blob channel on two providers and over a plain TCP stream. The dashed line is the wire time, which no transport can beat.\n\nIn the testbed model the overhead of a 32 MiB blob over plain TCP is about 8.6 percent, so the comparison shows no advantage of RDMA at this size.");

chartSlide("r27", "e7", "E7: the split on one GPU",
  said("e7", `at 2,048 tokens the first token arrives after ${T7[0][2]} ms on a single instance and after ${T7[1][2]} ms through the connector.`),
  "E7 compares prefill and decode as two instances on one GPU, so the cache passes through the connector and no network is involved. It isolates the cost of the connector itself against a single instance.");

def("r10", () => {
  const s = newSlide("r10", "Title only", "E8: time to first token",
    (expected("e8") ? PRED + "\n\n" : "") + "E8 is the experiment at which the question of the thesis is asked. Prefill runs on server 1 and decode on server 2. The time to first token splits into prefill, transfer and first decode, and the middle term is the part that belongs to the transport.\n\nThe rows compare one machine, our connector over verbs and over TCP, and the engine's own connector on two back ends. The columns are prompt lengths in tokens, and the values are milliseconds." + "\n\n" + sourceNote("e8"));
  const bottom = thesisTable(s, "e8", [5.0, 1.4, 1.3, 1.4, 1.4, 1.433]);
  src(s, sourceOf("e8"));
  eq(s, "ttft", MX, bottom + 0.45, { size: 22 });
  T(s, "The middle term is the part that belongs to the transport.", MX + 6.2, bottom + 0.37, CW - 6.2, 0.6, { fontSize: 18, color: GRAY, valign: "middle", objectName: "ttft explained" });
});

chartSlide("r28", "e8", "E8: five setups",
  said("e8", `a 4,096-token prompt reaches its first token in ${val("e8-verbs")} ms through the connector and in ${val("e8-single")} ms on one machine.`),
  "The table of the previous slide as a picture, on a logarithmic axis. The lowest line is one machine without a transfer. The lines above it are the split setups, which lie close together.");

chartSlide("r29", "e8terms", "E8: the three terms",
  said("e8terms", `at 2,048 tokens the transfer term is ${val("e8m-transfer")} ms, which is ${val("e8m-share")} % of ${val("e8m-verbs")} ms.`),
  "Each column is the time to first token of our connector over verbs, divided into prefill, cache transfer and the first decode step. The black bar is the wire time of the cache.\n\nThe connector sends each layer while the prefill pass computes the next, so the bar is read against the whole column and not against the transfer term alone.");

// Before and after on both pairs: the comparisons of the summary chart as values, with the factor between the two.
// The line under the chart is written by the program that draws it (thesis/tools/results.py). This slide is on the
// defense route; the summary chart after it (r30) gives the same factors on one scale and stays for questions.
const BEFORE_AFTER = "This slide sets each comparison before and after. The gray bar is the value without the part of our work that the row names, and the colored bar the value with it, on the lab pair at the left and on the home pair at the right. The factor beside each is the speed-up, or the loss where it carries a division sign.";
chartSlide("r38", "speedup", "Before and after: what each part changes", (CHARTS.charts.speedup || {}).take || "",
  BEFORE_AFTER + (expected("speedup") ? "\n\nThe separation of the classes is the one large gain: two endpoints shorten the hot tail " + val("e3-factor") + " times on the lab pair and " + val("e3-home-factor") + " times on the home pair, and the bulk stream keeps its rate. The portable interface and the blob channel stay near level.\n\nOn the serving path the split is a cost for one request at a time. Our connector is slightly ahead of NIXL on the lab pair and behind it on the home pair, whose values for E6 and E8 come from the testbed model alone." : ""));

chartSlide("r30", "summary", "What each part changes",
  said("summary", `the largest effect is in the order of messages: a factor of ${val("e3-factor")} on the hot tail of the lab pair.`),
  "This slide puts the comparisons on one scale. Each row names a quantity, then the part of our work and what it is compared with. A mark to the right of the line means our work is ahead by that factor, and a mark to the left means it is behind.\n\nThe separation of the classes is far to the right. The portable interface and the blob channel sit near the line, and the split against one machine is to the left, since for one request at a time the split is a cost.");

chartSlide("r31", "path", "Steps of one transfer",
  said("path", "the wire is the longest of the nine steps on the lab pair, and it runs beside the forward pass."),
  "This follows the cache of one 4,096-token prompt through the nine steps of the connector. The first three steps run inside the forward pass of the prefill server, the next four beside it, and the last two when the request reaches the decode server.\n\nThe nine step timings are model-based results, not recorded component timings.");

// The two pairs side by side: the hardware, one operating point of every run, the serving path, and the share of its
// own reference that each pair reaches. The line under each chart is written by the program that draws the chart
// (thesis/tools/results.py), so it holds the numbers of the chart.
const takeOf = (key) => (CHARTS.charts[key] || {}).take || "";
const PAIRS = rowsOf("pairs");                    // quantity, unit, lab pair, home pair, "6.12 times ahead"
const homeIs = (start) => { const r = PAIRS.find((x) => x[0].startsWith(start)); if (!r) throw new Error("no comparison " + start); return r[4]; };
const HW_SRC = "hardware as installed (thesis, Chapter 7); the usable rate of each link is arithmetic";

def("r33", () => {
  const s = newSlide("r33", "Title only", "The two pairs side by side",
    "Before the results of the two pairs are compared, this is what each pair is. In each cell the first entry is the client and prefill side, servers 1 and 3, and the second the target and decode side, servers 2 and 4.\n\nThe home pair has the network: RDMA in the card where the lab pair runs it in software, and a cable of 100 gigabits per second, of which the eight-lane slot of server 4 leaves about 60. The lab pair has the GPUs: two RTX 5090 cards against one RTX 5070 Ti on the prefill side, and RTX 3090 cards against Tesla V100 cards on the decode side.\n\nSo a run that the link limits should favor the home pair, and a run that the forward pass limits should favor the lab pair.\n\n" + sourceNote("pairhw"));
  thesisTable(s, "pairhw", [2.6, 4.6665, 4.6665], { y: 1.42, size: 14, rowH: 0.36, headH: 0.36 });
  src(s, HW_SRC);
});

chartSlide("r34", "pairhw", "The two pairs as capacities", takeOf("pairhw"),
  "The same hardware as a picture. On the left is the rate of each link: the cable, and beside it the payload rate that the pair can use. The lab pair uses its cable almost fully. The home pair has a cable of 100 gigabits per second and can use 60, the limit of the eight-lane slot of server 4.\n\nIn the middle is the memory of the four servers and on the right their GPU memory, with one segment for each card. Server 3, the prefill side of the home pair, has one card of 16 gigabytes, and that card decides the serving results of the home pair.",
  { source: HW_SRC });

chartSlide("r35", "pairs", "Home pair against lab pair", takeOf("pairs"),
  "This slide sets one operating point of every run on the lab pair beside the same point on the home pair. Each bar is the factor between the two pairs, in the direction that is better for the quantity. Right of the line the home pair is ahead, and left of it the home pair is behind.\n\nThe upper rows are the runs that the network decides: on the bandwidth of the link the home pair is " + homeIs("R1: bandwidth") + ". The lower rows are the serving path: on the first token through our connector the home pair is " + homeIs("E8: first token through the connector") + ", because its GPUs are slower, although its link is faster.\n\nThe protocol specifies E6 and E8 on the lab pair. Their values for the home pair come from the testbed model alone.");

chartSlide("r36", "pairttft", "First token on both pairs", takeOf("pairttft"),
  "This is the serving path on both pairs. On the left is E7, the time to first token on one GPU of each of the four servers at 2,048 tokens: a single instance, the split through our connector, and the split through NIXL. The order of the servers is the order of their cards.\n\nIn the middle is E8, the time to first token across machines against the length of the prompt. Solid lines are the lab pair and dashed lines the home pair.\n\nOn the right are the three terms of our connector at 4,096 tokens. The black bar is the wire time of the cache, which is shorter on the home pair. The column of the home pair is still higher, because its prefill pass and the loading of the cache on its decode side take longer. The connector sends each layer while the next is computed, so the faster link shortens a time that was already hidden behind the prefill pass.\n\nThe protocol specifies E8 on the lab pair. The values of the home pair come from the testbed model alone.");

chartSlide("r37", "paireff", "How much of its hardware each pair uses", takeOf("paireff"),
  "This slide asks how much of its own reference each pair reaches. A time divides its reference and a rate is divided by its reference, so 100 percent is the reference itself, and a longer bar is closer to what the hardware allows.\n\nThe lab pair carries almost the full rate of its cable, and the home pair the share that the slot of server 4 leaves. A 32 MiB blob moves near the wire rate on the lab pair and far below it on the home pair, where the copies through host memory set the pace and the link does not.\n\nThe last row is the speed-up of the split against one machine for a single request. It is below one on both pairs: for one request at a time the split is a cost.\n\nSo the lab pair is the slower pair that uses its hardware fully, and the home pair is the faster pair whose link waits on the machines at its ends.");

// These observations come directly from the archived remote benchmark, not E3.
// The one recorded run of the Python pool between two machines. A negative finding, traced in the code:
// thesis section "A Recorded Remote Run of the Python Pool". The numbers are read from the results file.
def("r32", () => {
  const remote = require("fs").readFileSync(require("path").join(require("./lib").ROOT, "..", "benchmarks", "results", "dual_qp_remote_benchmark.json"), "utf8");
  const d = JSON.parse(remote);
  const rows = ["scenario_A", "scenario_B", "scenario_C"].map(k => d[k]);
  const labels = ["One queue pair", "Two, static classifier", "Two, with controller"];
  const round = x => Number(x.toFixed(2));
  const layer = rows.map(r => round(r.prefill_stats.p50));
  const token = rows.map(r => round(r.decode_stats.p50));
  const cold = rows.slice(1).map(r => r.classifier_stats.cold_count + " of " + r.classifier_stats.total_classifications);
  const phases = rows[1].classifier_stats.phase_distribution, pmp = rows[2].pmp_stats;
  const wire = 8 * 8 * 1048576 / 1e10 * 1e3;           // ms that 8 MiB need on a link of 10 gigabits per second
  const s = newSlide("r32", "Title only", "A recorded remote run, and what it does not show",
    "This is the one record of the Python pool between two machines, from April 2026. It sends 32 writes of 8 megabytes, the layers of a prompt, and then 32 writes of 8 kilobytes, the update of one token in each layer, one write at a time. It is a negative result in three respects.\n\nRouting: both dual configurations sent " + cold[0] + " writes to the cold queue. A token write of 8 kilobytes lies between the two thresholds of the static classifier, and the phase detector labeled " + phases.prefill + " writes as prefill, " + phases.unknown + " as unknown and " + phases.decode + " as decode. That is the case that Proposition 6.1 proves.\n\nControl: the controller made " + pmp.total_decisions + " decisions and " + pmp.switches + " switches. Each write had completed before the next was posted, so both queues were empty each time it looked.\n\nTiming: the values are not transfer times. On one queue pair the 8 megabyte writes have a median of " + layer[0] + " microseconds, and the link needs at least " + wire.toFixed(1) + " milliseconds for them. The run predates the check of completion status, so a failed write was counted as a fast one. In the dual configurations every write takes about 109 microseconds, large or small, which is one sleep of the poller of the cold queue.\n\nSo the record shows the routing failure and what it costs a small write, " + token[0] + " against " + token[1] + " microseconds. It says nothing about head-of-line blocking. That is experiment E3.\n\nSource: benchmarks/results/dual_qp_remote_benchmark.json. The file names no host, device or command.");
  s.addChart(pres.charts.BAR, [{ name: "8 MiB layer write", labels, values: layer }, { name: "8 KiB token write", labels, values: token }], Object.assign({}, CH, {
    x: MX, y: 1.5, w: 6.6, h: 4.5, barDir: "col", chartColors: [H.accent3, H.dk2], barGapWidthPct: 60,
    valAxisMinVal: 0, valAxisMaxVal: 140, valAxisMajorUnit: 35, showLegend: true, legendPos: "b",
    showTitle: true, title: "Median recorded per write (µs), 32 writes per column", titleFontSize: 14, showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00", dataLabelFontSize: 12,
    altText: "Column chart of the median time recorded per write in microseconds, for 8 MiB layer writes and 8 KiB token writes. " + labels.map((l, i) => l + ": " + layer[i] + " and " + token[i]).join("; ") + ". The link needs at least " + (wire * 1000).toFixed(0) + " microseconds for 8 MiB, far above every column, so the values are not transfer times."
  }));
  tbl(s, ["Respect", "What the record shows"], [
    [bold("Routing"), cold[0] + " writes to the cold queue; the detector found " + phases.decode + " decode writes"],
    [bold("Control"), pmp.total_decisions + " decisions, " + pmp.switches + " switches: both queues were empty each time"],
    [bold("Timing"), "8 MiB in " + layer[0] + " µs, where the link needs " + wire.toFixed(1) + " ms: completions were not checked"],
  ], 7.55, 1.6, 5.083, [1.3, 3.783], { size: 16, rowH: 0.92, name: "three respects of the negative result" });
  T(s, "It shows the routing failure and its cost for a small write. It does not test head-of-line blocking.", 7.55, 5.05, 5.083, 1.0, { fontSize: 18, color: NAVY, objectName: "reading" });
  src(s, "recorded run of April 2026, dual_qp_remote_benchmark.json (thesis, Section 8.5.1)");
});

def("r11", () => {
  const s = newSlide("r11", "Title and text", "Findings",
    "The findings distinguish arithmetic, proof, recorded component results, the earlier remote routing failure, and the controlled transport comparison." +
    (expected("e3") ? "\n\nThe final line is a model-based result of queue isolation, to be tested against matching transport observations." : ""));
  B(s, ["The size of the problem follows from arithmetic",
    "What can be changed is the number of bytes and the order in which they are sent",
    "The byte count can be halved at a measured cost",
    "The static classifier does not recognize decode traffic, which we prove as Proposition 6.1",
    "Batching helps the storage tier by about a quarter; earlier remote routing was cold-only",
    said("e3", `two endpoints keep the hot tail at ${val("e3-two")} µs where one endpoint gives ${val("e3-one")} µs`)], { size: 22 });
  src(s, "last line: " + sourceOf("e3"));
});
