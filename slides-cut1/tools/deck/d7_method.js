// Part VIII: testbed and method.
const { pres, H, INK, NAVY, WHITE, PANEL, BLUE, ORANGE, RULE, HAIR, GRAY, BRIGHT, W, MX, CW, Y0, Y1, FX, FW, num, def,
  newSlide, opener, B, B2, T, L, note, take, star, claim, stat, node, arrow, hline, vline, rect, eq, gif, pic, caption, code, tbl, CH, src } = require("./lib");

const two = (a, b, size) => [{ text: a, options: { bold: true, breakLine: true } }, { text: b, options: { fontSize: size || 15 } }];
const three = (a, b, c) => [{ text: a, options: { bold: true, breakLine: true } }, { text: b, options: { fontSize: 15, breakLine: true } }, { text: c, options: { fontSize: 15 } }];
const bold = (t) => ({ text: t, options: { bold: true } });
const mono = (t) => ({ text: t, options: { fontFace: "Courier New", bold: true } });

opener("e", "The numbers come from a small laboratory, so before any result we describe the machines and how a result is taken.");

def("e01", () => {
  const s = newSlide("e01", "Title only", "Four servers, two sites",
    "There are four servers on two sites. Servers 1 and 2 are in the university laboratory, with the GPUs that run the model and commodity Ethernet. The research question is asked on this pair.\n\nServers 3 and 4 have RoCE in hardware, which lets us separate the cost of our software from the cost of the software network card.\n\n* The hardware record of server 1 is still to be taken (run R0).");
  const pair = (x, title, a, b, link, lines) => {
    const w = 5.6, bw = 2.35;
    T(s, title, x, 1.55, w, 0.42, { fontSize: 20, bold: true, color: NAVY, valign: "middle", objectName: "heading " + title });
    node(s, x, 2.1, bw, 1.3, three(...a), { size: 18, name: a[0] });
    node(s, x + w - bw, 2.1, bw, 1.3, three(...b), { size: 18, name: b[0] });
    arrow(s, x + bw + 0.04, 2.75, x + w - bw - 0.04, 2.75, { color: NAVY, width: 2.5, both: true, name: "link" });
    T(s, link, x, 3.5, w, 0.38, { fontSize: 16, color: GRAY, align: "center", valign: "middle", objectName: "link label" });
    L(s, lines, x, 4.1, w, 1.5, { size: 19, gap: 8 });
  };
  pair(MX, "Laboratory pair: servers 1 and 2", ["Server 1", "2 × RTX 5090", "Intel X710, 10 GbE"], ["Server 2", "3 × RTX 3090", "Aquantia AQC107, 10 GbE"], "direct cable, commodity Ethernet at 10 Gb/s",
    ["RDMA in software (Soft-RoCE)", "The research question is asked on this pair"]);
  pair(W - MX - 5.6, "Home pair: servers 3 and 4", ["Server 3", "RTX 5070 Ti", "ConnectX-4, 100 GbE"], ["Server 4", "2 × Tesla V100", "ConnectX-4, 100 GbE"], "direct-attach copper cable, 100 Gb/s",
    ["RoCEv2 in hardware", "Lets us separate the cost of our software from the cost of the software network card"]);
  vline(s, W / 2, 1.6, 4.0);
  note(s, "Server 1 is the prefill side and benchmark client, server 2 the decode side and benchmark target.", { y: 5.82, h: 0.4 });
});

def("e40", () => {
  const s = newSlide("e40", "Title only", "What the home pair cost",
    "The home pair was bought part by part, most of it used. The table gives what was paid for each part and what the same part costs to buy today.\n\nThe parts in the table cost 3,112 dollars, against more than 8,100 dollars today. Memory is the largest difference: the 192 gigabytes of DDR5 cost 338 dollars and are listed at about 3,000 dollars now. The two V100 cards cost 1,296 dollars and are listed at 2,300 dollars. The network cards cost today what they cost then.\n\nThe table counts processors, memory, GPUs and the network. Boards, cases, power supplies and coolers are not in it.\n\nThis is the sense in which the hardware is commodity hardware: it is what a small group can buy.\n\nSources: order records of this work and its first progress report, January 2026 (what was paid; the two V100 cards were 626.40 and 669.60 dollars with tax). Listings read on December 7, 2026: 192 GB of DDR5 as two kits of 96 GB at 1,508.99 dollars each, and an RTX 5070 Ti at 1,599 dollars at Amazon, a Tesla V100 with 32 GB at 1,150 dollars at eBay, and the Xeon at 30 dollars. A ConnectX-4 card with two 100 GbE ports is listed at 112.89 dollars at AliExpress on December 8, 2026, against 114 dollars paid for one. The prices of the Ryzen and the DDR4 memory are those of January 2026.");
  const usd = (t) => ({ text: t, options: { align: "right" } });
  const bottom = tbl(s, ["Part", "Paid", "List or market price"], [
    ["Server 3: Ryzen 9 7950X", usd("$351"), usd("$499")],
    ["Server 3: 192 GB of DDR5 memory", usd("$338"), usd("$3,018")],
    ["Server 3: RTX 5070 Ti, 16 GB", usd("$825"), usd("$1,599")],
    ["Server 4: Xeon E5-2697A v4", usd("$30"), usd("$30")],
    ["Server 4: 128 GB of DDR4 ECC memory", usd("$0"), usd("more than $400")],
    ["Server 4: 2 × Tesla V100, 32 GB each", usd("$1,296"), usd("$2,300")],
    ["Network: two 100 GbE cards and a cable", usd("$272"), usd("$272")],
    [bold("Total"), { text: "$3,112", options: { bold: true, align: "right" } }, { text: "more than $8,100", options: { bold: true, align: "right" } }],
  ], MX, 1.5, CW, [5.4, 2.4, 4.133], { size: 18, rowH: 0.43, name: "cost of the home pair" });
  note(s, "Right column: listings of December 2026 for the DDR5 memory, the GPUs, the Xeon and the network cards, and prices of January 2026 for the Ryzen and the DDR4 memory. Boards, cases, power supplies and coolers are not counted.", { y: bottom + 0.2, h: 0.62, size: 15 });
  src(s, ["order records and first progress report of this work (January 2026)", "Amazon, eBay and AliExpress, listings read on December 7 and 8, 2026"]);
});

def("e44", () => {
  const s = newSlide("e44", "Title only", "What similar systems cost",
    "The same money can be compared with systems that a group could buy or rent instead. The table gives the cost of each and the GPU memory it provides, because memory decides which model fits.\n\nThe parts of the home pair on the slide before cost 3,112 dollars and hold 80 gigabytes of GPU memory. Renting one GPU with the same memory costs about 28,000 dollars for a year.\n\nThe figure for the home pair counts processors, memory, GPUs and the network. The other rows are complete systems.\n\nThe table compares the cost of memory and not speed. The V100 is a card of 2017 and is slower than an A100, and we did not measure the token rate of systems we do not own.\n\nSources: order records and first progress report of this work, January 2026 (home pair). Apple, list prices of the Mac Studio at its release in June 2023: 3,999 dollars with 64 GB and 1,600 dollars more for 192 GB. Lambda, pricing page as read on December 4, 2026: 3.19 dollars a GPU-hour for an A100 with 80 GB. Amazon Web Services, on-demand price of p4d.24xlarge in US East after the reduction of June 2025: 21.96 dollars an hour, against 32.77 dollars at its release in November 2020. NVIDIA, list price of the DGX A100 at its release in May 2020, with eight A100 cards of 40 GB.");
  const usd = (t) => ({ text: t, options: { align: "right" } });
  const bottom = tbl(s, ["System", "Terms", "Cost", "GPU memory", "Per GB"], [
    [bold("Home pair, servers 3 and 4"), "bought used in parts, 2025 to 2026", usd("$3,112"), usd("80 GB"), usd("$39")],
    ["Mac Studio with M2 Ultra", "list price with 192 GB, 2023", usd("$5,599"), usd("192 GB"), usd("$29")],
    ["Lambda, one A100 with 80 GB", "rent for a year, $3.19 an hour", usd("about $27,900"), usd("80 GB"), usd("$349 a year")],
    ["AWS p4d.24xlarge, 8 × A100", "rent for a year, $21.96 an hour", usd("about $192,300"), usd("320 GB"), usd("$601 a year")],
    ["NVIDIA DGX A100, 8 × A100", "list price at its release, 2020", usd("$199,000"), usd("320 GB"), usd("$622")],
  ], MX, 1.5, CW, [3.2, 3.8, 1.85, 1.65, 1.433], { size: 17, rowH: 0.54, name: "cost of similar systems" });
  note(s, "The home pair figure counts processors, memory, GPUs and the network. The Mac Studio shares its 192 GB between processor and GPU. Token rates of these systems were not measured in this work.", { y: bottom + 0.16, h: 0.6, size: 15 });
  take(s, "For 80 GB of GPU memory, buying used cost about a ninth of renting it for one year.", { y: 5.62 });
  src(s, ["order records and first progress report of this work (January 2026)", "Apple, list prices (2023)", "Lambda, pricing page (December 2026)", "Amazon Web Services, on-demand prices (2025)", "NVIDIA, list price (2020)"]);
});

// ------------------------------------------------------------------ the home pair and the firmware work on server 4
def("e20", () => {
  const s = newSlide("e20", "Text and figure", "Six layers were changed on server 4",
    "Each of the four servers needed some work before it could run an experiment. Server 4 needed the most, on six layers from the firmware of the board, which is the BIOS, up to the RDMA device.\n\nWe go through them from the bottom, because this work explains several limits of the testbed.");
  B(s, ["Each of the four servers needed some work before it could run an experiment",
    "Server 4 needed the most, on six layers from the firmware of the board (the BIOS) up to the RDMA device",
    "Servers 1 and 2 did not need firmware work, since their network cards have no RDMA function to configure"]);
  const layers = [["6", "RDMA device", "RoCEv2 ports active"],
    ["5", "Drivers and kernel", "legacy GPU driver, CUDA, a rebuilt kernel"],
    ["4", "Network card firmware", "from InfiniBand to Ethernet (mstconfig)"],
    ["3", "Kernel command line", "PCI reallocation options"],
    ["2", "ACPI table", "a 64-bit window on the PCI root, loaded at boot"],
    ["1", "Board firmware (BIOS)", "an image with a Resizable BAR driver added"]];
  const x = FX + 0.62, w = FW - 0.62, h = 0.66, pitch = 0.75, y0 = 1.68;
  layers.forEach(([n, name, what], k) => {
    node(s, x, y0 + k * pitch, w, h, [{ text: n + "   ", options: { bold: true, color: NAVY } }, { text: name, options: { bold: true, breakLine: true } }, { text: "      " + what, options: { fontSize: 14 } }],
      { size: 17, align: "left", margin: 8, kind: k >= 4 ? "panel" : "plain", name: "layer " + n });
  });
  arrow(s, FX + 0.3, y0 + 5 * pitch + h, FX + 0.3, y0, { color: NAVY, width: 2, name: "order of work" });
  T(s, "order of work", FX - 0.02, y0 + 1.2, 0.3, 2.2, { fontSize: 15, color: GRAY, align: "center", valign: "middle", vert: "vert270", objectName: "label order of work" });
});

def("e03", () => {
  const s = newSlide("e03", "Title only", "Hardware limits and what we decided",
    "Each limit of the hardware led to one decision. The first row matters most. Soft-RoCE keeps the semantics of RDMA without its speed, because the kernel builds and parses the packets, so we report latencies per stack and per pair.\n\nThe last row belongs to server 4, where the slot is slower than the cable and so the slot bounds the numbers.");
  tbl(s, ["Limit of the hardware", "Decision"], [
    ["No RDMA hardware in the laboratory pair", "Soft-RoCE: the semantics of RDMA without its speed. Latencies are reported per stack and per pair"],
    ["No RDMA hardware on development machines", "Software providers (TCP, shared memory). Such runs are used as smoke tests"],
    ["The network cards cannot reach the GPUs directly", "The cache is staged through host memory"],
    ["Two GPU generations", "A neutral byte format on the wire"],
    ["Write and read need connected reliable queue pairs", "Both classes use reliable connections"],
    ["The network card of server 4 sits in a slot with eight PCI Express lanes", "63 Gb/s on the lanes and about 60 Gb/s of payload, so the slot bounds the numbers from the home pair"],
  ], MX, 1.66, CW, [5.2, 6.733], { size: 17, rowH: 0.66, name: "limits and decisions" });
});

def("e04", () => {
  const s = newSlide("e04", "Text above, tall", "What we count as a result",
    "We use four rules for what we call a result. A number has a results file written by the program that measured it. A transfer is counted when its completion was checked for success. A run on a development machine is treated as a smoke test. And numbers from models are labeled and kept in their own tables.\n\n" +
    "The second rule comes from arithmetic. At 10 gigabits a transfer of 4 mebibytes needs at least 3.4 milliseconds on the wire. So a reported time of a few microseconds means that the completions had failed.");
  B(s, [{ t: "A number has a results file in the repository, written by the program that measured it, with the commands that were run", num: true },
    { t: "A transfer is counted when its completion was checked for success", num: true },
    { t: "A run without the real link is a smoke test", num: true },
    { t: "Models and arithmetic are labeled and kept apart from the tables of measurements", num: true }], { size: 21, gap: 12 });
  claim(s, "Why rule 2", "At 10 Gb/s a transfer of 4 MiB needs at least 3.4 ms on the wire, so a reported time of a few microseconds points to error completions. A completion with an error status is counted as a failed transfer.", MX, 5.08, CW, 1.2, { size: 19 });
});

def("e07", () => {
  const s = newSlide("e07", "Narrow text and figure", "The benchmark",
    "The benchmark is one C program linked against the pool, with three modes. The hol mode is the head-of-line experiment: a cold stream runs while a hot ping-pong is timed, and a switch makes both classes share one endpoint as the baseline.");
  B(s, ["One C program, linked against the pool",
    "The same source runs against raw verbs",
    "1,000 warm-up iterations, then 20,000",
    "Median, 99th and 99.9th percentile, with pinned threads"]);
  const NXX = 5.75, NWW = W - MX - NXX;
  tbl(s, ["Mode", "What it does"], [
    [mono("sig"), "a hot ping-pong with each of the five signals: latency by message size"],
    [mono("bw"), "one class streams: megabytes per second by message size"],
    [mono("hol"), "cold streams while hot ping-pongs; a switch makes both classes share one endpoint, the baseline"],
  ], NXX, 1.7, NWW, [1.1, 5.783], { size: 18, rowH: 0.8, name: "benchmark modes" });
});

def("e08", () => {
  const s = newSlide("e08", "Title only", "Eight experiments",
    "Eight experiments answer the three questions. E1, E2 and E5 compare the two implementations of the pool and the five signals. E3 and E4 are the head-of-line experiments. E6 to E8 move up the stack: the blob channel, the split engine on one GPU, and the split engine across two machines.");
  tbl(s, ["No.", "What it measures", "Where", "For"], [
    ["E1", "Hot-path latency of each stack: 8 B to 64 KB", "both pairs", "RQ2"],
    ["E2", "Cold bandwidth: 4 KB to 16 MB, 16 writes in flight", "both pairs", "RQ2"],
    [bold("E3"), bold("Does a second endpoint remove head-of-line blocking?"), bold("both pairs"), bold("RQ1")],
    ["E4", "Which libfabric configuration: the E3 load over six combinations", "both pairs", "RQ1"],
    ["E5", "Which completion signal: the five mechanisms", "both pairs", "RQ2"],
    ["E6", "The blob channel against TCP: blobs of 4 KB to 32 MB", "laboratory pair", "RQ3"],
    ["E7", "The split engine on one GPU: agreement token for token", "one GPU machine", "RQ3"],
    ["E8", "The split engine across machines: prompts of 128 to 4,096 tokens", "laboratory pair", "RQ3"],
  ], MX, 1.62, CW, [1.0, 7.4, 2.4, 1.133], { size: 18, rowH: 0.5, name: "experiments" });
});

def("e09", () => {
  const s = newSlide("e09", "Text above, tall", "The criterion for E3, set before the runs",
    "We wrote down the criterion for the central experiment before running it. If the hot latency with two endpoints stays near its unloaded value while the one-endpoint value grows, the claim holds on that stack. If both grow on the hardware pair as well, the design does not work and a different mechanism is needed.");
  B(s, ["The claim holds on a stack if the hot p99 with two endpoints stays near its unloaded value, while the one-endpoint value grows with the size of the cold writes",
    "If both grow, the contention is below the queue pair",
    "If both grow on the hardware pair as well, the design does not work and a different mechanism is needed"], { gap: 14 });
  eq(s, "penalty", MX, 5.15, { size: 20 });
  T(s, "Near one: the small messages did not notice the bulk stream.", MX + 5.4, 5.15, CW - 5.4, 0.75, { fontSize: 18, color: GRAY, valign: "middle", objectName: "penalty explained" });
});
