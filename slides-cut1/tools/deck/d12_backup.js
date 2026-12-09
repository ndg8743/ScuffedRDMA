// Backup: what stood on the 84 slides outside the defense route of the deck of 199 slides, consolidated for questions,
// and the list of references. These slides follow the Questions slide and are not part of the talk (route.js).
// A statement here is one that the thesis makes; the checks by computation and the Lean proofs are those of the folder proof-validation.
const { pres, A, H, INK, NAVY, WHITE, PANEL, BLUE, ORANGE, RULE, HAIR, GRAY, BRIGHT, W, MX, CW, Y0, Y1, FX, FW, NX, NW, def,
  newSlide, B, B2, T, L, note, src, take, claim, stat, node, arrow, hline, vline, rect, eq, tbl, BIBLIO, linesOf, CHARTS, val, sourceOf } = require("./lib");

const bold = (t) => ({ text: t, options: { bold: true } });
const ASK = "This slide is not part of the talk. It is here for questions.";

// ------------------------------------------------------------------ the 21 formal statements and their checks
// One row per statement: what it says, why it holds, and how it was checked by computation.
function statements(id, title, notes, rows, o = {}) {
  def(id, () => {
    const s = newSlide(id, "Title only", title, ASK + " " + notes);
    const bottom = tbl(s, ["No.", "Statement", "Why it holds", "Checked by computation"],
      rows.map(([n, st, why, chk]) => [bold(n), st, why, chk]), MX, 1.48, CW, [0.85, 3.35, 4.05, 3.683],
      { size: o.size || 15, rowH: o.rowH || 0.66, headH: 0.4, name: "statements " + id });
    if (o.after) o.after(s, bottom);
  });
}
statements("x01", "Statements and checks: the cache and the channel",
  "Every formal statement of the thesis has a proof on paper. Each was also checked by a program written from the statements and the pseudocode alone. For the channel the program explores a model in full: every interleaving of two sides and four endpoints, 1.1 million states, with no violation and no deadlock while both sides keep reading their queues. Proposition 5.2 rests on the ordering rule of the transport and is taken as given.", [
  ["2.1", "Reusing the cache gives the same keys and values", "induction on the layers: with the mask, attention at a position reads the positions before it", "a small model in 64-bit arithmetic: largest difference 4.7e-15, and 3.12 without the mask"],
  ["5.1", "A slot in use is not overwritten", "a write is posted to a slot only while the sender holds its credit", "a model of the channel, explored in full: 1,107,065 states"],
  ["5.2", "A notification does not precede its data", "the chunk and its notification are one operation", "taken from the ordering rule of the transport"],
  ["5.3", "Reassembly does not depend on arrival order", "each chunk carries blob identifier, total length, offset and length", "the same model: every interleaving ends with both blobs delivered"],
  ["5.4", "The throughput is at most the window over the time a credit needs", "two writes to one slot are separated by one round trip of its credit", "4,000 random traces: the bound holds, and is reached within 1.4 %"],
  ["5.5", "A staging slot is not reused early", "the sender waits for the completion of the write that used it", "the same model; without the wait it reaches a violation"],
]);
statements("x02", "Statements and checks: classifier, rule tree",
  "Proposition 6.1 is the negative result on the static classifier, and the program reproduces the three counts that the thesis reports. Propositions 6.2 and 6.3 concern the learned classifier, and 6.4 to 6.6 the rule tree.", [
  ["6.1", "The static phase detector does not report decode", "it needs three equal layer numbers in a row, and consecutive transfers have different ones", "exact for 2 to 128 layers; the counts of the thesis reproduced: 6,605, 1,395 and 0 of 8,000"],
  ["6.2", "The training objective has one minimizer", "the loss is convex and the penalty strictly convex, and the objective grows without bound", "four starts reach the same weights within 1.8e-8"],
  ["6.3", "A size cut-off per phase is representable", "the wanted difference of scores is linear in the features", "200 random cut-offs: the constructed weights give it within 5.2e-14"],
  ["6.4", "Each field of a decision belongs to one rule", "a rule sets only the fields that are still unset", "30,000 random decisions over 6,000 random policies"],
  ["6.5", "Stopping early does not change the decision", "a false child settles an and node, and no leaf changes its value during one decision", "the same runs: equal decisions with and without early stopping"],
  ["6.6", "The cost is linear in the size of the policy", "each rule is evaluated at most once per decision, and each of its nodes at most once", "the same runs: node visits stay within the size of the policy"],
]);
statements("x03", "Statements and checks: the quantizer",
  "The quantizer is assembled from published methods, and these six statements are the ones it rests on. The last row is not a statement of the thesis: with entries of plus and minus one instead of normal entries the estimate is close for dense residuals and can be far off for a residual with two nonzero coordinates, which the thesis now states.", [
  ["6.7", "The rotation is orthogonal", "induction on the doubling, and the signs square to one", "exact in integers for dimensions 1 to 1,024"],
  ["6.8", "Each rotated coordinate has mean 0 and variance 1/d", "the signs are independent with mean 0", "exact over all sign patterns up to dimension 16"],
  ["6.9", "At a minimum each level is the mean of its cell", "the conditions of Lloyd and Max", "the eight levels of the thesis reproduced; 350 more rounds move them by up to 0.007"],
  ["6.10", "The mean of a sign times a normal variable", "write one variable as its regression on the other plus an independent part", "numerical integration: difference 5.6e-14"],
  ["6.11", "The estimate is unbiased for normal projections", "Lemma 6.10 applied to each projection", "20,000 sketches: the mean is within 0.3 standard errors"],
  ["6.12", "The standard deviation of the estimate is bounded", "256 independent signs, each of bounded size", "4.42 against the bound 5.06, for the pair of vectors of the test"],
]);
def("x04", () => {
  const s = newSlide("x04", "Title only", "Statements and checks: the storage tier",
    ASK + " The proofs were validated in three ways. Each has a proof on paper in the thesis. Twenty of the 21 were checked by an independent program, written from the statements and the pseudocode and importing nothing from the middleware; the one left out is the ordering rule of the transport, which is taken as given. The program finds no false statement. It also found six places where a statement or an algorithm needed tighter wording, and those are corrected in the thesis.\n\n" +
    "Fifteen of the statements are also proved in the proof assistant Lean 4, two of them in part, for models written from the same statements and pseudocode. The six that are not are the ordering rule of the transport, the training objective, and the four statements about the levels and the sketch.\n\nWhat none of the checks shows is that the C and Python code implement the pseudocode.");
  const bottom = tbl(s, ["No.", "Statement", "Why it holds", "Checked by computation"], [
    [bold("6.13"), "Every transfer meets the conditions of direct I/O", "lengths, offsets and buffer addresses are multiples of 4,096 bytes", "160,000 random allocations and releases"],
    [bold("6.14"), "No two blocks share space", "blocks take the first free run that fits, and freed runs are merged", "the same runs: ranges disjoint, free and allocated bytes add up"],
    [bold("6.15"), "What the checksum detects", "the generator divides no single-bit change and no change within four bytes", "exact: all one-bit and two-bit changes of a 64-byte block are caught"],
  ], MX, 1.48, CW, [0.85, 3.35, 4.05, 3.683], { size: 15, rowH: 0.66, headH: 0.4, name: "statements x04" });
  hline(s, MX, bottom + 0.22, CW);
  T(s, "How the 21 statements were checked", MX, bottom + 0.34, CW, 0.4, { fontSize: 19, bold: true, color: NAVY, valign: "middle", objectName: "heading" });
  L(s, ["**On paper:** 17 propositions and 4 lemmas, each with its proof in the thesis or its repository",
    "**By computation:** exact where the statement is finite, a full exploration of a model of the channel, random inputs and numerical integration elsewhere. All 18 checks pass"],
    MX, bottom + 0.82, 5.75, 1.9, { size: 15, gap: 7, name: "how, first part" });
  L(s, ["**In Lean 4:** 15 of the 21 statements, two of them in part. The kernel accepts the proofs on its three standard axioms",
    "**Not shown:** that the C and Python code implement the pseudocode"],
    6.98, bottom + 0.82, 5.65, 1.9, { size: 15, gap: 7, name: "how, second part" });
  src(s, "folder proof-validation of the repository, run of December 7, 2026 (thesis, Section 7.4.3)");
});

// ------------------------------------------------------------------ RDMA, the channel, the path from the GPU
const head3 = (t) => ({ t, plain: true, bold: true, color: NAVY, size: 17 });
const n = (t) => ({ t, num: true });

def("x05", () => {
  const s = newSlide("x05", "Title only", "RDMA in detail: objects, operations, ordering",
    ASK + " A program creates five kinds of object before it can send data. Of the four operations the blob channel is built on the write with immediate data: the data goes directly to its slot, and the 32 bits identify the slot.\n\n" +
    "Fact 2 is easy to overlook. The specification does not promise that the bytes of a large write are placed front to back, so looking at a block is not a safe way for the receiver to decide that it has arrived.\n\n" +
    "The software has not run on Ultra Ethernet. A port needs four changes: the endpoint type, since the mapping lists reliable-datagram endpoints and the pool uses connected ones by default; memory registration per endpoint, where the pool registers one arena per domain; the write with completion data, which the smallest profile does not require; and the library version, where the pool already builds against release 2.7.0.");
  tbl(s, ["Verbs object", "What it is"], [
    [bold("Device context"), "an open handle on one RDMA device"],
    [bold("Protection domain"), "groups memory regions and queue pairs"],
    [bold("Memory region"), "pinned memory, with two keys"],
    [bold("Queue pair"), "one connection: send and receive queue"],
    [bold("Completion queue"), "where finished requests are reported"],
  ], MX, 1.48, 5.8, [1.95, 3.85], { size: 14, rowH: 0.42, headH: 0.38, name: "verbs objects" });
  tbl(s, ["Operation", "What the target learns"], [
    ["Send and receive", "a completion"],
    ["RDMA write", "nothing"],
    [bold("RDMA write with immediate data"), bold("a completion with 32 bits")],
    ["RDMA read", "nothing"],
  ], 6.83, 1.48, 5.8, [3.2, 2.6], { size: 14, rowH: 0.42, headH: 0.38, name: "operations" });
  hline(s, MX, 4.14, CW);
  L(s, [head3("Three facts about ordering"),
    n("Operations posted to one send queue are carried out at the target in that order"),
    n("Placement within one message is not ordered: a reader can see the end before the middle"),
    n("A completion follows placement: when it arrives, all bytes of that write are in place")],
    MX, 4.26, 5.8, 2.0, { size: 14, gap: 5, name: "ordering" });
  L(s, [head3("Around them"),
    "Bring-up: queue pair numbers and addresses travel over TCP first, in a record of 64 bytes",
    "libfabric providers: verbs on both pairs, tcp and shm for development and tests, rxm in experiment E4",
    "Ultra Ethernet: a port needs four changes, listed in the notes"],
    6.83, 4.26, 5.8, 2.0, { size: 14, gap: 5, name: "around" });
  src(s, ["@rdmacore", "@grun2015ofi", "@uecspec"]);
});

def("x06", () => {
  const s = newSlide("x06", "Title only", "The channel in detail",
    ASK + " The first column is what opens the pool for one class on the connecting side. After it the pool holds two connected endpoints, their completion queues and one registered arena that both use.\n\n" +
    "The second column is the protocol for one chunk. A chunk and its notification are a single operation, so the notification comes once the data is in place.\n\n" +
    "The third column is one request through the connector. The engine threads of the two servers are coupled through the staging area of the decode server, which is why a lost or late layer costs a timeout and a recomputation. Sending returns when every chunk has completed and serves both endpoints while it waits; before that change, blobs larger than one slot stalled at times on the TCP provider.\n\n" +
    "There are five ways for a receiver to learn that a write has landed: a completion with immediate data, which is the default, a flag in the payload, a sentinel write, a counter of remote writes, and a read by the sender after its write. Experiment E5 compares them.");
  const w = (CW - 0.6) / 3, x = (k) => MX + k * (w + 0.3), y = 1.5, h = 4.45;
  L(s, [head3("Opening the pool, once per class"),
    n("Ask what is available: provider, endpoint type, capabilities"),
    n("Open the fabric and the domain, which is the device"),
    n("Create the event queue and the two completion queues of this class"),
    n("Create the endpoint with the queue depths of this class, attach the queues, enable it"),
    n("Register the buffer arena for local and remote use"),
    n("Connect, and exchange base address and key of the arena over TCP"),
    n("Post receive buffers: each write with immediate data consumes one")], x(0), y, w, h, { size: 14, gap: 5, name: "opening the pool" });
  L(s, [head3("One chunk"),
    { t: "A slot begins with a 64-byte header: magic number, blob identifier, key length, flags, total length, chunk offset, chunk length", plain: true },
    n("The sender takes a credit for slot s"),
    n("It builds header, key and chunk in its staging slot s"),
    n("One RDMA write with immediate data goes to receive slot s"),
    n("The receiver copies the chunk out, by blob identifier and offset"),
    n("It returns the credit: an 8-byte write on the hot endpoint")], x(1), y, w, h, { size: 14, gap: 5, name: "one chunk" });
  L(s, [head3("One request"),
    n("The proxy assigns a transfer identifier, and prefill runs with an output length of one token"),
    n("Around each attention layer the connector gathers the blocks from the GPU, copies them to host memory and encodes them"),
    n("One blob per layer, then a done marker on the hot class"),
    n("The decode instance reports all but the last prompt token as already computed"),
    n("Its worker waits for each layer, decodes, and writes into the block table on the GPU"),
    n("Decoding starts and tokens stream")], x(2), y, w, h, { size: 14, gap: 5, name: "one request" });
  vline(s, x(1) - 0.15, y + 0.05, 4.2); vline(s, x(2) - 0.15, y + 0.05, 4.2);
  note(s, "The decode instance does not wait for the marker. The default timeout of a layer is 30 seconds.", { y: 6.02, h: 0.4, size: 15 });
});

def("x07", () => {
  const s = newSlide("x07", "Title only", "From GPU memory to the card, and NUMA",
    ASK + " The survey of Unat and others sorts the ways in which GPUs communicate across servers into five types. From the first to the fifth, fewer copies are needed to reach the network card, and more of the work moves from the processor to the GPU. This work is of the first type: the connector runs on the processor and stages the cache through host memory.\n\n" +
    "On a server with two processor sockets, memory has a location. Linux places a page on the node of the thread that first writes it, so the arena of the pool lands where the opening thread happened to run. A pool that reads the node of the network card and binds the arena to it was planned at the start of the work and is not implemented. Servers 2, 3 and 4 have one socket each, so the placement cannot be evaluated on this testbed.");
  T(s, "Five ways to send GPU data to another server", MX, 1.46, 6.5, 0.34, { fontSize: 17, bold: true, color: NAVY, objectName: "heading types" });
  const b1 = tbl(s, ["Type", "Path to the network card", "Started by"], [
    [bold("1  Host native"), "through the host, 2 copies", "processor"],
    [bold("2  GPUDirect 1.0"), "through the host, 1 copy", "processor"],
    [bold("3  GPUDirect RDMA"), "direct", "processor"],
    [bold("4  GPUDirect Async"), "direct, with type 3", "GPU"],
    [bold("5  Device native"), "direct, with type 3", "GPU, which also builds the messages"],
  ], MX, 1.86, 6.5, [2.2, 2.45, 1.85], { size: 14, rowH: 0.42, headH: 0.38, name: "five types" });
  claim(s, "This work", "is of the first type. On server 4 the third type is blocked by a kernel module that the installed kernel cannot load.", MX, b1 + 0.2, 6.5, 0.95, { size: 15 });
  T(s, "NUMA: where the arena of the pool lands", 7.5, 1.46, 5.13, 0.34, { fontSize: 17, bold: true, color: NAVY, objectName: "heading numa" });
  const b2 = tbl(s, ["Arena", "Copying thread", "Crosses the interconnect"], [
    ["on the node of the card", "on the node of the card", bold("nothing")],
    ["on the node of the card", "on the other node", bold("every copy")],
    ["on the other node", "on either node", bold("every transfer of the card")],
  ], 7.5, 1.86, 5.13, [1.6, 1.6, 1.93], { size: 14, rowH: 0.5, headH: 0.38, name: "three cases" });
  L(s, ["Linux places a page on the node of the thread that first writes it, so the arena lands where the opening thread happened to run",
    "A pool that binds the arena to the node of the card was planned and is not implemented",
    "Servers 2, 3 and 4 have one socket each, so placement cannot be evaluated here"],
    7.5, b2 + 0.2, 5.13, 2.0, { size: 14, gap: 6, name: "numa status" });
  vline(s, 7.35, 1.5, 4.6);
  src(s, ["@unat2024landscape, Table 2", "@nvidia_cx4_tuning"]);
});

// ------------------------------------------------------------------ quantizer, rule tree
def("x08", () => {
  const s = newSlide("x08", "Title only", "The quantizer in detail",
    ASK + " Ours has the same three steps as TurboQuant. The rotation is a diagonal of random signs followed by a Hadamard matrix, so only 64 signs are random where a rotation matrix has 4,096 random numbers, and the transform takes additions and subtractions. The rounding stays in ordinary coordinates, as in the TurboQuant paper. For the error we keep 256 signs for every vector, four per coordinate here, where TurboQuant keeps one.\n\n" +
    "The rotation is built by doubling: three copies of a matrix and one copy with every sign flipped, repeated until the matrix has as many rows as the vector has coordinates. Its inverse is its transpose, so the receiver can undo it.\n\n" +
    "The same packing was run on three other models on both GPU servers, on sequences of 18 to 30 tokens: the overlap is 96 percent on Granite 4.0 H Micro, 100 percent on H Tiny and 97 percent on Mamba 130M. That supports a limited statement, that the packing runs on attention caches, hybrid models and a state-space model.");
  T(s, "Three steps, here and in TurboQuant", MX, 1.46, 6.6, 0.34, { fontSize: 17, bold: true, color: NAVY, objectName: "heading steps" });
  const b1 = tbl(s, ["Step", "This work", "TurboQuant"], [
    [bold("Rotate"), "64 random signs and a Hadamard matrix: additions and subtractions", "a random rotation matrix, 4,096 numbers for 64 coordinates"],
    [bold("Round"), "each coordinate to one of eight fixed levels, 3 bits; the length is stored once", "levels per coordinate in the paper; a radius and angles in the polar form"],
    [bold("Signs of the error"), "256 signs per vector, from projections with entries plus and minus one", "one sign per coordinate, from Gaussian projections"],
  ], MX, 1.86, 6.6, [1.3, 2.75, 2.55], { size: 14, rowH: 0.9, headH: 0.38, name: "three steps" });
  L(s, ["The levels can be fixed in advance because the rotation makes the distribution of a coordinate known",
    "The rotation is built by doubling, and its inverse is its transpose"], MX, b1 + 0.18, 6.6, 1.2, { size: 14, gap: 6, name: "two remarks" });
  T(s, "Packed size for other settings", 7.6, 1.46, 5.03, 0.34, { fontSize: 17, bold: true, color: NAVY, objectName: "heading sizes" });
  const b = (t) => ({ text: t, options: { bold: true } });
  const b2 = tbl(s, ["Dimension", "Bits", "Sketch", "Bytes", "Ratio to 16-bit"], [
    ["64", "2", "64", "32", "4.00"], ["64", "3", "64", "40", "3.20"], [b("64"), b("3"), b("256"), b("64"), b("2.00")],
    ["64", "4", "256", "72", "1.78"], ["128", "3", "64", "64", "4.00"], ["128", "3", "256", "88", "2.91"], ["128", "4", "256", "104", "2.46"],
  ], 7.6, 1.86, 5.03, [1.15, 0.75, 0.95, 0.85, 1.33], { size: 14, rowH: 0.37, headH: 0.38, align: ["right", "right", "right", "right", "right"], name: "packed sizes" });
  T(s, "The row in bold is the configuration used on the cache of the model. Sizes are computed from the formula and confirmed against the bytes written.", 7.6, b2 + 0.12, 5.03, 0.8, { fontSize: 14, color: GRAY, objectName: "note sizes" });
  vline(s, 7.45, 1.5, 4.6);
  src(s, ["@zandieh2025turboquant", "@zandieh2024qjl", "Google Research, post on TurboQuant (March 24, 2026)", "recorded run, test_arch (thesis, Table 8.2)"]);
});

def("x09", () => {
  const cold = (t) => ({ text: t, options: { bold: true, color: BLUE } }), hot = (t) => ({ text: t, options: { bold: true, color: ORANGE } });
  const s = newSlide("x09", "Title only", "The rule tree and its default policy",
    ASK + " A decision has two fields: the route, and whether to compress. Rules are tried from the highest priority down, and a rule sets the fields that are still unset. Control messages go to the hot route. Large transfers go to storage when GPU memory is nearly full, and they are compressed when the link is busy. The thresholds are initial values, and the results we report do not depend on them.\n\n" +
    "The learned classifier is a linear model over features of a transfer, among them the phase and its product with the logarithm of the size. Its training objective is strictly convex and has one minimizer. For the controller there are two consistent repairs, and neither is applied in the code: keep it a router and use the rule that follows from the model, or make it allocate service and correct the sign.");
  L(s, [head3("How a decision is made"),
    "A decision has two fields: the route, and whether to compress",
    "Rules are tried from the highest priority down",
    "A rule sets the fields that are still unset",
    "Defaults: route cold, no compression",
    "The connector does not call the tree yet: it is evaluated on its own"], MX, 1.5, 3.9, 4.4, { size: 15, gap: 8, name: "how a decision is made" });
  const bottom = tbl(s, ["Priority", "Condition", "Action"], [
    ["100", "control message", hot("route hot")],
    ["90", "GPU memory at least 90 % full, size over 256 KiB, not decode", bold("route to storage")],
    ["80", "decode phase and a small cache update", hot("route hot")],
    ["70", "prefill phase and size over 64 KiB", cold("route cold")],
    ["60", "link at least 80 % busy, route cold or storage, size at least 256 KiB", bold("compress")],
    ["30", "classifier says hot and size at most 256 KiB", hot("route hot")],
    ["20", "size under 4 KiB", hot("route hot")],
  ], 4.95, 1.5, 7.683, [1.05, 4.75, 1.883], { size: 14, rowH: 0.46, headH: 0.38, name: "default policy" });
  note(s, "The thresholds are initial values, and the reported results do not depend on them.", { x: 4.95, y: bottom + 0.1, w: 7.683, h: 0.4, size: 15 });
  vline(s, 4.78, 1.55, 4.4);
});

// ------------------------------------------------------------------ servers, experiments, related work
def("x10", () => {
  const s = newSlide("x10", "Title only", "The four servers in detail",
    ASK + " The laboratory pair has the newer GPUs and ordinary network cards. The home pair has older or smaller GPUs and network cards with RDMA in hardware.\n\n" +
    "Server 4 needed the most work. With either V100 installed the board did not complete its power-on self test, because a V100 asks for one very large 64-bit memory region above the 4 GB line, and the vendor's firmware ends in 2018. Two changes were made: a replacement ACPI table loaded by the boot loader, and a Resizable BAR driver inserted into the firmware image. Which of the two lets the regions fit is not claimed. The ConnectX-4 cards arrived configured for InfiniBand and were set to Ethernet mode. GPUDirect RDMA needs a kernel module that the installed kernel cannot load. A rebuilt kernel exists and is not installed.");
  const b1 = tbl(s, ["Server", "Site", "Processor and board", "Memory", "GPUs", "Network card"], [
    [bold("1"), "Laboratory", "Threadripper 9960X, ASUS Pro WS TRX50-SAGE WIFI", "64 GB DDR5 ECC", "2 × RTX 5090, 64 GB in total", "Intel X710-DA2, 10 GbE"],
    [bold("2"), "Laboratory", "Threadripper 3960X, ASRock TRX40 Creator", "256 GB DDR4", "3 × RTX 3090, 72 GB in total", "Aquantia AQC107, 10 GbE"],
    [bold("3"), "Home", "Ryzen 9 7950X, Gigabyte B850 AI TOP", "192 GB DDR5", "RTX 5070 Ti, 16 GB", "Mellanox ConnectX-4, 100 GbE"],
    [bold("4"), "Home", "Xeon E5-2697A v4, Gigabyte GA-X99-UD4P", "128 GB DDR4 ECC", "2 × Tesla V100, 32 GB each", "Mellanox ConnectX-4, 100 GbE"],
  ], MX, 1.48, CW, [0.9, 1.4, 3.6, 1.75, 2.1, 2.183], { size: 14, rowH: 0.58, headH: 0.38, name: "hardware" });
  tbl(s, ["Capability", "Server 1", "Server 2", "Server 3", "Server 4"], [
    [bold("RDMA"), "in software (Soft-RoCE)", "in software (Soft-RoCE)", "in the card, RoCEv2", "in the card, RoCEv2"],
    [bold("GPUDirect RDMA"), "no", "no", "no", "blocked (kernel module)"],
    [bold("Serving engine starts unmodified"), "no (import-order fix)", "yes", "not tested", "not tested"],
    [bold("Board starts with its GPUs unmodified"), "yes", "yes", "yes", "no (firmware work)"],
  ], MX, b1 + 0.28, CW, [3.6, 2.15, 2.1, 1.95, 2.133], { size: 14, rowH: 0.4, headH: 0.38, name: "capabilities" });
});

def("x11", () => {
  const rowsOf = (key) => CHARTS.tables[key].rows;
  const B0 = rowsOf("baseline"), T4 = rowsOf("e4"), T5 = rowsOf("e5"), T7 = rowsOf("e7");
  const s = newSlide("x11", "Title only", "The other experiments of the testbed model",
    ASK + " These are model-based results: the testbed model gives the expected performance of the specified configurations. They are not hardware measurements. The talk shows E1, E3 and E8, and this slide gives the one line to take from each of the others. Their tables and charts are in Chapter 8 of the thesis.");
  tbl(s, ["Experiment", "What the testbed model gives"], [
    [bold("The two links alone"), `Soft-RoCE with large frames carries ${B0[2][1]} Gb/s on the lab pair, and the home pair ${B0[3][1]} Gb/s`],
    [bold("E2: bulk writes by stack"), `bulk writes reach the payload rate of the link on both stacks: ${val("e2-fi")} MB/s on the lab pair`],
    [bold("E4: six configurations"), `five configurations with two endpoints keep the hot tail near ${T4[0][2]} µs, and one shared endpoint gives ${T4[5][2]} µs`],
    [bold("E5: completion signals"), `a write followed by a read costs ${T5[3][1]} µs at the median on the lab pair, against ${T5[0][1]} µs for a completion with immediate data`],
    [bold("E6: blob channel and TCP"), `a 32 MiB blob takes ${val("e6-blob")} ms through the blob channel and ${val("e6-tcp")} ms over plain TCP, where the wire alone needs 27.4 ms`],
    [bold("E7: the split on one GPU"), `at 2,048 tokens the first token arrives after ${T7[0][2]} ms on a single instance and after ${T7[1][2]} ms through the connector`],
    [bold("E8: five setups"), `a 4,096-token prompt reaches its first token in ${val("e8-verbs")} ms through the connector and in ${val("e8-single")} ms on one machine`],
    [bold("Steps of one transfer"), "the wire is the longest of the nine steps on the lab pair, and it runs beside the forward pass"],
  ], MX, 1.48, CW, [2.9, 9.033], { size: 14, rowH: 0.46, headH: 0.4, name: "other experiments" });
  src(s, sourceOf("e4"));
});

def("x12", () => {
  const s = newSlide("x12", "Title only", "Related work",
    ASK + " The systems for disaggregated inference separate prefill and decode and assume a data-center network. We take the split as given and study the mix of traffic on the link, without that network. Among the transfer libraries we looked at, we did not find one that separates traffic by urgency or one that targets software RoCE.\n\n" +
    "For the interfaces we measure one narrow quantity. Job-level scheduling is complementary to what we do. The quantizer is assembled from published methods, and we do not propose a new compression method. The thesis discusses these in Section 3.3.");
  const bottom = tbl(s, ["Area", "Systems", "How this work differs"], [
    [bold("Disaggregated inference"), "DistServe, Splitwise, Mooncake, Dynamo, llm-d, LMCache", "We take the split as given and study the mix of traffic on the link, without a data-center network"],
    [bold("Libraries for cache transfer"), "NIXL, fabric-lib, UCCL", "We did not find one that separates traffic by urgency or one that targets software RoCE"],
    [bold("RDMA over Ethernet at scale"), "DCQCN, Slingshot", "Two machines and a cable, where the effects we study are inside one host"],
    [bold("Transport interfaces"), "UCX, libfabric", "One narrow quantity: the cost of libfabric against raw verbs for small messages"],
    [bold("Small messages, scheduling"), "NCCL, TACCL, Cassini", "A scheduler decides when jobs use the network; the middleware decides which message goes first"],
    [bold("Compression of the cache"), "KIVI, TurboQuant, QJL", "A packed format with measured sizes, applied per transfer and built from the published methods"],
  ], MX, 1.48, CW, [3.0, 3.6, 5.333], { size: 15, rowH: 0.62, headH: 0.4, name: "related work" });
  note(s, "Slingshot separates traffic classes inside the network: the in-network counterpart of what the middleware does at the endpoints.", { y: bottom + 0.1, h: 0.5, size: 15 });
  src(s, ["@zhong2024distserve", "@patel2024splitwise", "@qin2024mooncake", "@nixl", "@licker2026fabriclib", "@uccl", "@zhu2015dcqcn", "@desensi2020slingshot", "@shamis2015ucx", "@shah2023taccl", "@rajasekaran2024cassini", "@liu2024kivi"]);
});

// ------------------------------------------------------------------ references
// Every source that a slide names with src("@key") is listed here in full, from the bibliography of the thesis. The
// keys are read from the sources of the slides, because the number of reference slides has to be known before the
// first slide is built.
(() => {
  const fs = require("fs"), path = require("path");
  const keys = new Set();
  for (const f of fs.readdirSync(__dirname).filter((n) => /^d\d+_.*\.js$/.test(n))) {
    const text = fs.readFileSync(path.join(__dirname, f), "utf8");
    for (const m of text.matchAll(/"@([A-Za-z0-9_+]+)/g)) m[1].split("+").forEach((k) => { if (BIBLIO.has(k)) keys.add(k); });
  }
  const entries = [...keys].sort((a, b) => BIBLIO.sortKey(a).localeCompare(BIBLIO.sortKey(b))).map((k) => BIBLIO.full(k));
  // pages: as many entries as fit under the title at 14 pt
  const SIZE = 14, LH = (SIZE * 1.2) / 72, GAP = 2 / 72, ROOM = 5.3;
  const pages = [[]];
  let used = 0;
  for (const e of entries) {
    const h = linesOf(e, SIZE, CW, false) * LH + GAP;
    if (used + h > ROOM) { pages.push([]); used = 0; }
    pages[pages.length - 1].push(e); used += h;
  }
  if (pages.length > 9) throw new Error("the list of references needs more than nine slides");
  pages.forEach((page, k) => {
    const id = "x9" + (k + 1);
    def(id, () => {
      const s = newSlide(id, "Title only", "References (" + (k + 1) + " of " + pages.length + ")",
        "The sources that the slides name, in the order of their authors. The slides give a source as author and year, and this list gives it in full. The complete bibliography is in the thesis.");
      T(s, page.map((e, i) => ({ text: e, options: { breakLine: i < page.length - 1, paraSpaceAfter: 2 } })), MX, 1.4, CW, ROOM + 0.1,
        { fontSize: SIZE, color: INK, valign: "top", objectName: "references" });
    });
  });
})();
