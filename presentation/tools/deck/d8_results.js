// Part IX: results (measured, fixed by arithmetic, analytical estimates).
const { pres, H, INK, NAVY, WHITE, PANEL, BLUE, ORANGE, RULE, HAIR, GRAY, BRIGHT, W, MX, CW, Y0, Y1, FX, FW, num, def,
  newSlide, opener, B, B2, T, L, note, take, star, claim, stat, node, arrow, hline, vline, rect, eq, gif, tbl, CH,
  CHARTS, expected, resultState, resultStatus, sourceNote, said, val, chart } = require("./lib");

const bold = (t) => ({ text: t, options: { bold: true } });
const NXX = 5.75, NWW = W - MX - NXX;
const OVERLAP = [90.62, 82.81, 90.62, 85.94, 96.88, 92.19, 90.62, 90.62, 89.06, 93.75, 89.06, 87.50, 89.06, 89.06, 93.75, 89.06, 92.19, 89.06, 92.19, 90.62, 96.88, 92.19, 87.50, 87.50, 93.75, 87.50, 87.50, 92.19, 90.62, 89.06, 87.50, 92.19, 89.06, 96.88, 93.75, 93.75, 95.31, 93.75, 96.88, 95.31];

opener("r", "The results come in three kinds: what is measured, what follows from arithmetic, and analytical estimates for the specified transport configurations.");

// What a slide of expected values says first in its notes, and how its status reads in a table. Such a slide keeps
// the title it will have with measured values, and resultStatus() writes one line above the title.
const PRED = "These analytical estimates describe the expected performance of the specified configurations. They are not hardware measurements.";
const status = (key) => bold(({expected:"estimated", measured:"recorded", blank:"not recorded"})[resultState(key)] || "not recorded");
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
    resultStatus(s, key);
    chart(s, key, { y: 1.42, h: o.h || 4.7 });
    take(s, takeText, { y: 6.2 });
  });
}

def("r01", () => {
  const s = newSlide("r01", "Title only", "Measured, calculated, and estimated results",
    "Before the numbers, this slide gives their status. The recorded component results are from the quantizer, GPU decompression and storage sweep. Earlier transport observations are recorded but exploratory, with missing validation. Lower bounds are arithmetic." +
    (expected("e3") ? "\n\nThe link baselines and E1 to E8 use analytical estimates from the testbed model. Each applicable slide identifies that source. The recorded component benchmarks are separate empirical evidence." : ""));
  tbl(s, ["Result", "Status", "Remark"], [
    ["Quantizer on a real cache", bold("recorded"), "58-token prompt"],
    ["GPU decompression", bold("recorded"), "servers 1 and 2"],
    ["Storage sweep", bold("recorded"), "drive not identified"],
    ["Earlier loopback and remote runs", bold("exploratory"), "completion validation absent"],
    ["Cache transfer lower bounds", bold("arithmetic"), "sizes and link rate"],
    ["R1: link baselines", status("baseline"), "both server pairs"],
    ["R2: E1–E5 transport pool", groupStatus(["e1","e2","e3","e4","e5"]), "both server pairs"],
    ["R5: E6 blob channel", status("e6"), "laboratory pair"],
    ["R6: E7 single-GPU split", status("e7"), "one GPU"],
    ["R7: E8 remote split", status("e8"), "laboratory pair"],
  ], MX, 1.48, CW, [4.8, 3.0, 4.133], { size: 16, rowH: 0.43, name: "status of the results" });
});

def("r02", () => {
  const s = newSlide("r02", "Title only", "The quantizer on a real cache",
    "This is measured on the cache of Granite 3.3 2B. For each of the 40 layers the key of the last token is the query, and we compare the eight highest-scoring positions with the original keys and with the reconstructed keys.\n\nOn average the two agree on 91.1 percent, with 82.8 percent in the weakest layer, layer 1.");
  s.addChart(pres.charts.BAR, [{ name: "Top-8 overlap, %", labels: OVERLAP.map((_, i) => String(i)), values: OVERLAP }], Object.assign({}, CH, {
    x: MX, y: 1.45, w: CW, h: 4.7, barDir: "col", chartColors: [H.dk2], barGapWidthPct: 35,
    valAxisMinVal: 70, valAxisMaxVal: 100, valAxisMajorUnit: 10, catAxisLabelFrequency: 5,
    title: "Agreement of the eight most-attended positions, by layer (%)", showLegend: false,
    showCatAxisTitle: true, catAxisTitle: "layer", showValue: false,
    altText: "Column chart of the top-8 attention overlap for each of the 40 layers of Granite 3.3 2B after packing to 3 bits with a 256-bit sign sketch. The values lie between 82.8 percent at layer 1 and 96.9 percent, with a mean of 91.1 percent.",
  }));
  take(s, "On average the two rankings agree on 91.1 % of the eight most-attended positions.", { y: 6.22 });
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
  note(s, "One prompt of 58 tokens. A measurement on long prompts is future work.", { x: NXX, y: bottom + 0.1, w: NWW, h: 0.42 });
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
    x: NXX, y: 1.5, w: NWW, h: 4.75, barDir: "col", chartColors: [H.dk2, H.accent3], barGapWidthPct: 60,
    valAxisLogScaleBase: 10, valAxisMinVal: 1, valAxisMaxVal: 10000,
    title: "Unpacking 131,072 vectors (ms, logarithmic axis)", showLegend: true, legendPos: "b",
    showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "#,##0.0",
    altText: "Column chart on a logarithmic axis. Unpacking 131,072 vectors of 128 dimensions at 3 bits takes 20.8 milliseconds on the GPU of server 1 and 33.6 on the GPU of server 2, against 572.3 and 1,026.1 milliseconds on the processors.",
  }));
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
  note(s, "The sweep wrote to a temporary directory and did not record the drive.", { x: NXX, y: 5.7, w: NWW, h: 0.6 });
});

def("r07", () => {
  const s = newSlide("r07", "Narrow text and figure", "The wire time",
    "Arithmetic already bounds part of the answer to the third question. A prompt of 2,048 tokens needs at least about 137 milliseconds on the laboratory link. In the terms of Amdahl's law the transfer is the sequential part of a request, since faster GPUs do not shorten it.\n\n" +
    "What we can change is the number of bytes and the order in which they are sent. The quantizer works on the first and the endpoints on the second.");
  B(s, ["Lower bounds of the cache transfer, with packet headers",
    "2,048 tokens: at least 137 ms on the laboratory link",
    "4,096 tokens: at least 274 ms",
    "What can be changed: the number of bytes, and the order in which they are sent"]);
  s.addChart(pres.charts.BAR, [{ name: "10 Gb/s", labels: ["128", "512", "1,024", "2,048", "4,096"], values: [8.6, 34.2, 68.5, 136.9, 273.8] }, { name: "100 Gb/s", labels: ["128", "512", "1,024", "2,048", "4,096"], values: [0.9, 3.4, 6.8, 13.7, 27.4] }], Object.assign({}, CH, {
    x: NXX, y: 1.5, w: NWW, h: 4.75, barDir: "col", chartColors: [H.dk2, H.accent3], barGapWidthPct: 45,
    valAxisMinVal: 0, valAxisMaxVal: 300, valAxisMajorUnit: 50,
    title: "Lower bound of the cache transfer (ms)", showLegend: true, legendPos: "b",
    showCatAxisTitle: true, catAxisTitle: "prompt length, tokens", showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0",
    altText: "Column chart of the lower bound of the cache transfer time by prompt length. At 10 gigabits per second: 8.6, 34.2, 68.5, 136.9 and 273.8 milliseconds for 128, 512, 1,024, 2,048 and 4,096 tokens. At 100 gigabits per second: 0.9, 3.4, 6.8, 13.7 and 27.4 milliseconds.",
  }));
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
    (expected("e3") ? PRED + "\n\n" : "") + "This is the central experiment. Hot writes of 64 bytes run alone and then under a stream of 1 MiB cold writes, first with both classes on one endpoint and then with one endpoint per class.\n\nOne part follows from the design: with one endpoint per class the hot class has its own send queue, so cold messages do not queue ahead of hot ones there. The table gives the rest: the 99th percentile of the hot round trip in microseconds, the penalty against the unloaded value, and the cold throughput.");
  resultStatus(s, "e3");
  const bottom = thesisTable(s, "e3", [4.6, 1.9, 2.3, 1.4, 1.733], { headH: 0.78 });
  claim(s, "From the design", "With one endpoint per class, the hot class has its own send queue, so cold messages do not queue ahead of hot messages there.", MX, bottom + 0.3, CW, 1.0, { size: 19 });
});

chartSlide("r21", "e3", "E3: one and two endpoints",
  said("e3", `the hot tail on the lab pair is ${val("e3-two")} µs with two endpoints and ${val("e3-one")} µs with one.`),
  "The same experiment as a picture, for both pairs of servers. The horizontal axis is the size of the cold writes that stream beside the hot ones, and the vertical axis is the 99th percentile of the hot round trip on a logarithmic scale.\n\nWith one endpoint the tail grows with the size of the cold writes. With one endpoint per class it stays near its unloaded value.");

chartSlide("r22", "e4", "E4: six configurations",
  said("e4", `five configurations with two endpoints keep the hot tail near ${T4[0][2]} µs, and one shared endpoint gives ${T4[5][2]} µs.`),
  "E4 varies how the pool is configured on libfabric: the endpoint types of the two classes and the way completions are collected. Each row shows the hot tail without a cold stream and under one.\n\nThe last row is the baseline with one endpoint for both classes.");

chartSlide("r25", "e5", "E5: completion signals",
  said("e5", `a write followed by a read costs ${T5[3][1]} µs at the median on the lab pair, against ${T5[0][1]} µs for a completion with immediate data.`),
  "E5 compares the mechanisms by which the receiver learns that a write has landed. The filled marks are medians and the open marks 99th percentiles, for both pairs of servers.\n\nInstruction counts are unavailable in the current dataset; small differences between the two fastest signals do not establish an empirical winner.");

chartSlide("r26", "e6", "E6: blob channel and TCP",
  said("e6", `a 32 MiB blob takes ${val("e6-blob")} ms through the blob channel and ${val("e6-tcp")} ms over plain TCP, where the wire alone needs 27.4 ms.`),
  "E6 moves one blob of the size of a cache layer between server 1 and server 2, through our blob channel on two providers and over a plain TCP stream. The dashed line is the wire time, which no transport can beat.\n\nThe estimated 32 MiB overhead over plain TCP is about 8.6 percent; the comparison does not establish measured RDMA superiority.");

chartSlide("r27", "e7", "E7: the split on one GPU",
  said("e7", `at 2,048 tokens the first token arrives after ${T7[0][2]} ms on a single instance and after ${T7[1][2]} ms through the connector.`),
  "E7 compares prefill and decode as two instances on one GPU, so the cache passes through the connector and no network is involved. It isolates the cost of the connector itself against a single instance.");

def("r10", () => {
  const s = newSlide("r10", "Title only", "E8: time to first token",
    (expected("e8") ? PRED + "\n\n" : "") + "E8 is the experiment at which the question of the thesis is asked. Prefill runs on server 1 and decode on server 2. The time to first token splits into prefill, transfer and first decode, and the middle term is the part that belongs to the transport.\n\nThe rows compare one machine, our connector over verbs and over TCP, and the engine's own connector on two back ends. The columns are prompt lengths in tokens, and the values are milliseconds.");
  resultStatus(s, "e8");
  const bottom = thesisTable(s, "e8", [5.0, 1.4, 1.3, 1.4, 1.4, 1.433]);
  eq(s, "ttft", MX, bottom + 0.45, { size: 22 });
  T(s, "The middle term is the part that belongs to the transport.", MX + 6.2, bottom + 0.37, CW - 6.2, 0.6, { fontSize: 18, color: GRAY, valign: "middle", objectName: "ttft explained" });
});

chartSlide("r28", "e8", "E8: five setups",
  said("e8", `a 4,096-token prompt reaches its first token in ${val("e8-verbs")} ms through the connector and in ${val("e8-single")} ms on one machine.`),
  "The table of the previous slide as a picture, on a logarithmic axis. The lowest line is one machine without a transfer. The lines above it are the split setups, which lie close together.");

chartSlide("r29", "e8terms", "E8: the three terms",
  said("e8terms", `at 2,048 tokens the transfer term is ${val("e8m-transfer")} ms, which is ${val("e8m-share")} % of ${val("e8m-verbs")} ms.`),
  "Each column is the time to first token of our connector over verbs, divided into prefill, cache transfer and the first decode step. The black bar is the wire time of the cache.\n\nThe connector sends each layer while the prefill pass computes the next, so the bar is read against the whole column and not against the transfer term alone.");

chartSlide("r30", "summary", "What each part changes",
  said("summary", `the largest effect is in the order of messages: a factor of ${val("e3-factor")} on the hot tail of the lab pair.`),
  "This slide puts the comparisons on one scale. Each row names a quantity, then the part of our work and what it is compared with. A mark to the right of the line means our work is ahead by that factor, and a mark to the left means it is behind.\n\nThe separation of the classes is far to the right. The portable interface and the blob channel sit near the line, and the split against one machine is to the left, since for one request at a time the split is a cost.");

chartSlide("r31", "path", "Steps of one transfer",
  said("path", "the wire is the longest of the nine steps on the lab pair, and it runs beside the forward pass."),
  "This follows the cache of one 4,096-token prompt through the nine steps of the connector. The first three steps run inside the forward pass of the prefill server, the next four beside it, and the last two when the request reaches the decode server.\n\nThe nine step timings are analytical estimates, not recorded component timings.");

// These observations come directly from the archived remote benchmark, not E3.
def("r32", () => {
  const remote = require("fs").readFileSync(require("path").join(require("./lib").ROOT, "..", "benchmarks", "results", "dual_qp_remote_benchmark.json"), "utf8");
  const d = JSON.parse(remote);
  const rows = ["scenario_A", "scenario_B", "scenario_C"].map(k => d[k]);
  const labels = ["One QP", "Two QPs", "Two + controller"];
  const round = x => Number(x.toFixed(2));
  const med = rows.map(r => round(r.decode_stats.p50));
  const p99 = rows.map(r => round(r.decode_stats.p99));
  const s = newSlide("r32", "Title only", "Recorded remote transport observations",
    "Source: benchmarks/results/dual_qp_remote_benchmark.json. Each configuration records 32 prefill and 32 decode timings. The decode median increases from " + med[0] + " to " + med[1] + " and " + med[2] + " microseconds, about 13.4 times. The reported 99th percentiles are effectively maxima with 32 observations. Both dual-queue configurations sent every operation to the cold queue; the controller made no switches. This negative result establishes the routing symptom, not a causal latency penalty or a controlled E3 result. Host, exact command and checked completion metadata are missing.");
  T(s, "Recorded exploratory benchmark | not E3", MX, 0.15, 8, 0.27, {fontSize:14,bold:true,color:NAVY,objectName:"status of the numbers"});
  s.addChart(pres.charts.BAR, [{name:"Median",labels,values:med},{name:"99th percentile",labels,values:p99}], Object.assign({},CH,{
    x:MX,y:1.55,w:7.1,h:4.62,barDir:"col",chartColors:[H.dk2,H.accent3],barGapWidthPct:50,
    valAxisMinVal:0,valAxisMaxVal:140,valAxisMajorUnit:35,showLegend:true,legendPos:"b",
    title:"Decode latency (µs)",showValue:true,dataLabelPosition:"outEnd",dataLabelFormatCode:"0.00",
    altText:"Recorded remote benchmark decode median and 99th percentile in microseconds: " + labels.map((l,i)=>l+": "+med[i]+", "+p99[i]).join("; ") + ". 32 observations per configuration; completion status and host are not verified."
  }));
  T(s,"64/64 operations used the cold queue in both dual-queue configurations.",8.08,1.76,4.4,1.18,{fontSize:23,bold:true,color:NAVY,objectName:"routing result"});
  T(s,"Decode latency increased; no hot-path improvement was observed. This was an alternating-transfer run, not concurrent E3.",8.08,3.10,4.4,1.63,{fontSize:20,objectName:"interpretation"});
  note(s,"Source: dual_qp_remote_benchmark.json; host and completion status unverified.",{x:8.08,y:5.0,w:4.4,h:0.85,size:15});
});

def("r11", () => {
  const s = newSlide("r11", "Title and text", "Findings",
    "The findings distinguish arithmetic, proof, recorded component results, the earlier remote routing failure, and the controlled transport comparison." +
    (expected("e3") ? "\n\nThe final line is an analytical estimate of queue isolation, to be tested against matching transport observations." : ""));
  B(s, ["The size of the problem follows from arithmetic",
    "What can be changed is the number of bytes and the order in which they are sent",
    "The byte count can be halved at a measured cost",
    "The static classifier does not recognize decode traffic, which we prove as Proposition 6.1",
    "Batching helps the storage tier by about a quarter; earlier remote routing was cold-only",
    said("e3", `two endpoints keep the hot tail at ${val("e3-two")} µs where one endpoint gives ${val("e3-one")} µs`)], { size: 22 });
});
