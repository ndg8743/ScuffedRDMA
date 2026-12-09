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
    src(s, sourceOf(key));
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
    "This is measured on the cache of Granite 3.3 2B. For each of the 40 layers the key of the last token is the query, and we compare the eight highest-scoring positions with the original keys and with the reconstructed keys. On average the two agree on 91.1 percent, with 82.8 percent in the weakest layer, layer 1.\n\n" +
    "The bytes are halved against 16-bit. On this cache the sketch is worth its 32 bytes, since the error in the inner products falls from 58.2 to 25.1. A measurement on long prompts is future work.");
  s.addChart(pres.charts.BAR, [{ name: "Top-8 overlap, %", labels: OVERLAP.map((_, i) => String(i)), values: OVERLAP }], Object.assign({}, CH, {
    x: MX, y: 1.45, w: 5.9, h: 4.3, barDir: "col", chartColors: [H.dk2], barGapWidthPct: 35,
    valAxisMinVal: 70, valAxisMaxVal: 100, valAxisMajorUnit: 10, catAxisLabelFrequency: 5,
    title: "Agreement of the eight most-attended positions, by layer (%)", titleFontSize: 14, showLegend: false,
    showCatAxisTitle: true, catAxisTitle: "layer", showValue: false,
    altText: "Column chart of the top-8 attention overlap for each of the 40 layers of Granite 3.3 2B after packing to 3 bits with a 256-bit sign sketch. The values lie between 82.8 percent at layer 1 and 96.9 percent, with a mean of 91.1 percent.",
  }));
  tbl(s, ["Quantity", "Value"], [
    ["Top-8 overlap, mean of 40 layers", "91.1 %, deviation 3.3"],
    ["Lowest layer", "82.8 % (layer 1)"],
    ["Highest layer", "96.9 %"],
    ["Inner-product error, with the sketch", "25.1"],
    ["Inner-product error, without it", "58.2"],
    ["Packed size per vector", "64 bytes"],
    ["Compression time per layer", "5.8 ms, processor"],
  ], 6.78, 1.55, 5.853, [3.55, 2.303], { size: 14, rowH: 0.44, align: ["left", "right"], name: "quantizer results" });
  take(s, "Half the bytes of 16-bit, and the two rankings agree on 91.1 % of the eight most-attended positions.", { y: 5.8 });
  src(s, "recorded run, scuffed_quant_llm.json, one prompt of 58 tokens (thesis, Section 8.1)");
});

def("r04", () => {
  const s = newSlide("r04", "Title and text", "Five limits of this result",
    "Five limits apply to the previous slide. The most important ones are the single prompt of 58 tokens, where the top 8 of 58 is easier than the top 8 of thousands, and the fact that the overlap is a proxy for the text the model produces.");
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

const B0 = rowsOf("baseline"), T4 = rowsOf("e4"), T5 = rowsOf("e5"), T7 = rowsOf("e7");

chartSlide("r23", "e1", "E1: small writes by stack",
  said("e1", `a 64-byte write takes ${val("e1-fi")} µs through libfabric and ${val("e1-verbs")} µs on raw verbs on the lab pair, at the median.`),
  "E1 asks what the path of a hot message costs when nothing else is on the link. The same benchmark runs on raw verbs and on two endpoint types of libfabric, so the distance between the lines is the price of the portable interface.\n\nThe upper group of lines is the lab pair with its software RDMA device, the lower group the home pair with RDMA in hardware.");

chartSlide("r21", "e3", "E3: one and two endpoints",
  said("e3", `the hot tail on the lab pair is ${val("e3-two")} µs with two endpoints and ${val("e3-one")} µs with one.`),
  "This is the central experiment. Hot writes of 64 bytes run alone and then under a stream of cold writes, first with both classes on one endpoint and then with one endpoint per class. One part follows from the design: with one endpoint per class the hot class has its own send queue, so cold messages do not queue ahead of hot ones there.\n\n" +
  "The picture gives the rest, for both pairs of servers. The horizontal axis is the size of the cold writes, and the vertical axis is the 99th percentile of the hot round trip on a logarithmic scale. With one endpoint the tail grows with the size of the cold writes. With one endpoint per class it stays near its unloaded value.\n\n" +
  "For questions: the table of this experiment with the penalty and the cold throughput is Table 8.8 of the thesis, and the other experiments are on a backup slide.");

def("r10", () => {
  const s = newSlide("r10", "Title only", "E8: time to first token",
    (expected("e8") ? PRED + "\n\n" : "") + "E8 is the experiment at which the question of the thesis is asked. Prefill runs on server 1 and decode on server 2. The time to first token splits into prefill, transfer and first decode, and the middle term is the part that belongs to the transport.\n\nThe rows compare one machine, our connector over verbs and over TCP, and the engine's own connector on two back ends. The columns are prompt lengths in tokens, and the values are milliseconds." + "\n\n" + sourceNote("e8"));
  const bottom = thesisTable(s, "e8", [5.0, 1.4, 1.3, 1.4, 1.4, 1.433]);
  src(s, sourceOf("e8"));
  eq(s, "ttft", MX, bottom + 0.45, { size: 22 });
  T(s, "The middle term is the part that belongs to the transport.", MX + 6.2, bottom + 0.37, CW - 6.2, 0.6, { fontSize: 18, color: GRAY, valign: "middle", objectName: "ttft explained" });
});

chartSlide("r29", "e8terms", "E8: the three terms",
  said("e8terms", `at 2,048 tokens the transfer term is ${val("e8m-transfer")} ms, which is ${val("e8m-share")} % of ${val("e8m-verbs")} ms.`),
  "Each column is the time to first token of our connector over verbs, divided into prefill, cache transfer and the first decode step. The black bar is the wire time of the cache.\n\nThe connector sends each layer while the prefill pass computes the next, so the bar is read against the whole column and not against the transfer term alone.");

// Before and after on both pairs: the comparisons of the summary chart as values, with the factor between the two.
// The line under the chart is written by the program that draws it (thesis/tools/results.py). It stands where the
// summary chart (r30) stood, because the deck is at its limit of 120 slides; the deck of 205 slides has both.
chartSlide("r38", "speedup", "Before and after: what each part changes", (CHARTS.charts.speedup || {}).take || "",
  "This slide sets each comparison before and after. The gray bar is the value without the part of our work that the row names, and the colored bar the value with it, on the lab pair at the left and on the home pair at the right. The factor beside each is the speed-up, or the loss where it carries a division sign." +
  (expected("speedup") ? "\n\nThe separation of the classes is the one large gain: two endpoints shorten the hot tail " + val("e3-factor") + " times on the lab pair and " + val("e3-home-factor") + " times on the home pair, and the bulk stream keeps its rate. The portable interface and the blob channel stay near level.\n\nOn the serving path the split is a cost for one request at a time. Our connector is slightly ahead of NIXL on the lab pair and behind it on the home pair, whose values for E6 and E8 come from the testbed model alone." : ""));

// The two pairs on one scale: one operating point of every run, as the factor of the home pair against the lab pair.
// The line under the chart is written by the program that draws it (thesis/tools/results.py), so it holds the numbers
// of the chart. The deck of 205 slides has four more slides on the comparison (r33, r34, r36, r37).
const PAIRS = rowsOf("pairs");                    // quantity, unit, lab pair, home pair, "6.12 times ahead"
const homeIs = (start) => { const r = PAIRS.find((x) => x[0].startsWith(start)); if (!r) throw new Error("no comparison " + start); return r[4]; };
chartSlide("r35", "pairs", "Home pair against lab pair", (CHARTS.charts.pairs || {}).take || "",
  "This slide sets the two pairs of servers side by side. The home pair has the network: RDMA in the card, and about six times the payload rate. The lab pair has the GPUs. Each bar is the factor between the two pairs at one operating point of a run. Right of the line the home pair is ahead, and left of it the home pair is behind.\n\nWhere the network decides, the home pair is ahead: on the bandwidth of the link it is " + homeIs("R1: bandwidth") + ". Where the serving path decides, it is behind: on the first token through our connector it is " + homeIs("E8: first token through the connector") + ", because its GPUs are slower.\n\nE6 and E8 are specified on the lab pair, so their values for the home pair come from the testbed model alone.");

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

