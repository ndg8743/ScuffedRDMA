// Part X: conclusions (related work, answers, limitations, future work, closing).
const { pres, A, STATIC, H, INK, NAVY, WHITE, PANEL, BLUE, ORANGE, RULE, HAIR, GRAY, BRIGHT, W, MX, CW, Y0, Y1, FX, FW, num, def,
  newSlide, opener, B, B2, T, L, note, take, star, claim, stat, node, arrow, hline, vline, rect, eq, gif, tbl, CH,
  expected, val, src, sourceOf, BIBLIO, linesOf } = require("./lib");

const bold = (t) => ({ text: t, options: { bold: true } });
const head = (t) => ({ t, plain: true, bold: true, color: NAVY, size: 24 });

opener("z", "What remains is to place the work among others, to answer the three questions as far as the evidence allows, and to say what is open.");

def("z01", () => {
  const s = newSlide("z01", "Title only", "Related work: serving and transfer",
    "The systems for disaggregated inference separate prefill and decode and assume a data-center network. We take the split as given and study the mix of traffic on the link, without that network. Among the transfer libraries we looked at, we did not find one that separates traffic by urgency or one that targets software RoCE.");
  const bottom = tbl(s, ["Area", "Systems", "How this work differs"], [
    [bold("Disaggregated inference"), "DistServe, Splitwise, Mooncake, Dynamo, llm-d, LMCache", "We take the split as given and study the mix of traffic on the link, without a data-center network"],
    [bold("Libraries for cache transfer"), "NIXL, fabric-lib, UCCL", "We did not find one that separates traffic by urgency or one that targets software RoCE"],
    [bold("RDMA over Ethernet at scale"), "DCQCN, Slingshot", "Two machines and a cable, where the effects we study are inside one host"],
  ], MX, 1.7, CW, [3.3, 3.5, 5.133], { size: 19, rowH: 0.95, name: "related work, first part" });
  note(s, "Slingshot separates traffic classes inside the network: the in-network counterpart of what the middleware does at the endpoints.", { y: bottom + 0.15, h: 0.7, size: 17 });
  src(s, ["@zhong2024distserve", "@patel2024splitwise", "@qin2024mooncake", "@dynamo", "@llmd", "@lmcache2025", "@nixl", "@licker2026fabriclib", "@uccl", "@zhu2015dcqcn", "@desensi2020slingshot"]);
});

def("z02", () => {
  const s = newSlide("z02", "Title only", "Related work: interfaces, scheduling, compression",
    "For the interfaces we measure one narrow quantity. Job-level scheduling is complementary to what we do. The quantizer is assembled from published methods, and we do not propose a new compression method.");
  tbl(s, ["Area", "Systems", "How this work differs"], [
    [bold("Transport interfaces"), "UCX, libfabric", "One narrow quantity: the cost of libfabric against raw verbs for small messages, with the rest of the setup kept the same"],
    [bold("Small messages, scheduling"), "NCCL, TACCL, Cassini", "A scheduler decides when jobs use the network; the middleware decides which message goes first"],
    [bold("Compression of the cache"), "KIVI, TurboQuant, QJL", "A packed format with measured sizes, applied per transfer and built from the published methods"],
  ], MX, 1.7, CW, [3.3, 3.5, 5.133], { size: 19, rowH: 0.95, name: "related work, second part" });
  src(s, ["@shamis2015ucx", "@grun2015ofi", "@nccl", "@shah2023taccl", "@rajasekaran2024cassini", "@liu2024kivi", "@zandieh2025turboquant", "@zandieh2024qjl"]);
});

// one research question: the question, what is established, what the experiment gives, the limit.
// The second row says that its numbers are preview values until a matching record is available.
function answer(id, n, title, q, est, key, numbers, limit, notes) {
  def(id, () => {
    const s = newSlide(id, "Title only", title, notes + (expected(key) ? "\n\nThe numerical comparison uses benchmark preview results; the established statement and its limits are separate." : ""));
    claim(s, "RQ" + n, q, MX, 1.62, CW, 1.2, { size: 20 });
    tbl(s, null, [
      [bold("Established"), est],
      [bold(expected(key) ? "Simulated" : "Measured"), numbers],
      [bold("Limit"), limit],
    ], MX, 3.05, CW, [2.3, 9.633], { size: 19, rowH: 0.95, name: "answer to question " + n });
    src(s, sourceOf(key));
  });
}
answer("z03", 1, "Research question 1: one endpoint per class",
  "Does giving each traffic class its own endpoint keep the tail latency of small messages flat while bulk transfers run, on software RoCE and on hardware RoCE?",
  "With one endpoint per class, the hot class has its own send queue, so cold messages do not queue ahead of hot ones there. This follows from the design.",
  "e3", `The 99th percentile of a 64-byte round trip under 1 MiB writes on the lab pair: ${val("e3-two")} µs with separate endpoints, ${val("e3-one")} µs on a shared endpoint, and ${val("e3-none")} µs with no stream (E3).`,
  "One pair, one cable and one sender, without a switch and without loss. The answer is for the pool, since the connector's sender still serializes both classes.",
  "For the first question the queue property follows from the design. The earlier remote record shows a cold-only routing failure and increased decode latency, not an E3 result. The controlled comparison has its own provenance.");
answer("z04", 2, "Research question 2: the portable interface",
  "What does a portable transport interface cost against the raw RDMA interface on the path small messages take?",
  "A controlled comparison is in place: two implementations behind one interface, testable by the same benchmark source.",
  "e1", `A 64-byte write on the lab pair takes ${val("e1-verbs")} µs on raw verbs and ${val("e1-fi")} µs on libfabric at the median, and 1 MB writes reach ${val("e2-verbs")} and ${val("e2-fi")} MB/s (E1, E2).`,
  "One version of the library and of its verbs provider, on these two pairs of servers.",
  "For the second question the comparison is a controlled one, and its numbers come from E1 and E2.");
answer("z05", 3, "Research question 3: the cost of the transfer",
  "How much of the time to first token is cache transfer, and do per-transfer routing, compression and spilling reduce it against a transport that treats every transfer alike?",
  "By arithmetic the transfer takes at least 134 ms for 2,048 tokens on the laboratory link. The quantizer halves the bytes at a measured cost in attention agreement.",
  "e8", `For 2,048 tokens the transfer term is ${val("e8m-transfer")} ms, which is ${val("e8m-share")} % of a time to first token of ${val("e8m-verbs")} ms (E8).`,
  "One model and random prompts. On the serving path the class follows from the size, and the second half of the question is answered per component.",
  "For the third question the arithmetic bound and the quantizer results are established, and the share of the transfer in the time to first token comes from E8.");

// What a gain in latency is worth to what is built on a model: the reading that the conclusion of the thesis gives.
def("z21", () => {
  const s = newSlide("z21", "Title only", "What a latency gain is worth",
    "Tokens per second describe a serving system from the side of its operator. What is built on it depends on the time by which a result is there. Four cases show the range.\n\nFor a person, the time to first token is the whole wait. For a service with an objective, a request that misses its target counts for nothing, so a lower tail is capacity: the same GPUs serve more requests inside the target. For a program that chains calls, as an agent does, a wait is paid once per call, and ten calls turn 100 milliseconds into a second.\n\nThe fourth case is a deadline set by the physical world. NVIDIA's Aerial Sense platform, presented on December 1, 2026, turns base stations into sensors. Its authors report about 2.4 milliseconds for one range-Doppler map on a GPU, 11 times faster than their processor baseline. By arithmetic that baseline produces fewer than 40 maps a second and the GPU more than 400, which decides how fast an object may move and still be followed.\n\nOur results read the same way. On this link the cache of a 2,048-token prompt needs at least 134 milliseconds. A conversation fits in that, and a loop that needs an answer in tens of milliseconds does not, whatever the middleware does. Fewer bytes move that floor, and separate queues bound the tail. For the transport this reading rests on the model of the testbed until E3 and E8 are recorded.\n\nSources: Zhong et al., DistServe, OSDI 2024; Goh et al., NVIDIA Aerial Sense, NVIDIA Technical Blog, December 1, 2026.");
  tbl(s, ["Who waits", "What counts", "Example"], [
    ["A person", "the time to first token", "nothing appears before it"],
    ["A service with an objective", "requests inside the target, per GPU", "a lower tail is capacity (DistServe)"],
    ["A program that chains calls", "the wait, once per call", "ten calls turn 100 ms into a second"],
    ["A system with a deadline", "a late result has no value", "cellular sensing: 2.4 ms a map on a GPU; by arithmetic about 26 ms on a processor"],
  ], MX, 1.5, CW, [3.4, 3.9, 4.633], { size: 18, rowH: 0.74, name: "four cases of waiting" });
  take(s, "On this link the cache needs at least 134 ms: a conversation fits, a loop of tens of milliseconds does not.", { y: 5.25 });
  src(s, ["@zhong2024distserve", "@nvidia2026aerialsense"]);
}, { after: "z05" });

def("z06", () => {
  const s = newSlide("z06", "Two columns", "Limitations: the serving path and the testbed",
    "The limitations fall into four groups. On the serving path, the components that decide are not called by the connector, and its sender still serializes both classes. The testbed is one pair of machines and one cable, and the servers recorded so far have one processor socket each, so memory placement is not evaluated.");
  B(s, [head("Serving path"), "The components that decide are not called by the connector", "The connector's sender serializes both classes in one queue"]);
  B2(s, [head("Testbed"), "One pair and one cable, without a switch, packet loss or many senders", "Results on Soft-RoCE are specific to Soft-RoCE", "The card of server 4 sits in an eight-lane slot", "One processor socket in each server recorded so far, so memory placement across NUMA nodes is not evaluated"]);
  vline(s, 6.66, Y0 + 0.05, 3.7);
});

def("z07", () => {
  const s = newSlide("z07", "Two columns", "Limitations: the workload and the measurements",
    "The workload is one model and generated traffic. And the measurements are single runs, with half a round trip standing in for a one-way latency. Each of these limits what the answers can say.");
  B(s, [head("Workload"), "One model of two billion parameters", "Generated traffic for the classifier and the controller"]);
  B2(s, [head("Measurements"), "Half a round trip stands in for a one-way latency", "Single runs, without spread", "The NIXL libfabric baseline runs over TCP here"]);
  vline(s, 6.66, Y0 + 0.05, 3.7);
});

def("z08", () => {
  const s = newSlide("z08", "Two columns", "Future work: the nearest steps",
    "There are four directions, from the nearest to the furthest. First, complete the serving path, so that the decisions of the rule tree reach the sender and the storage tier. Second, repair and tune the components that decide.");
  B(s, [head("1   Complete the serving path"), "Pass the decision of the rule tree to the sender and the storage tier", "A send queue per class in the connector"]);
  B2(s, [head("2   Repair the deciding components"), "Replace the switching rule, then measure", "Retrain the classifier on logs labeled by measured latency", "Use the sketch at the receiver, or remove it"]);
  vline(s, 6.66, Y0 + 0.05, 3.7);
});

def("z09", () => {
  const s = newSlide("z09", "Two columns", "Future work: further out",
    "Third, the hardware: open the GPU-direct path on server 4, test with a switch, several senders and packet loss, and place the registered memory on a server with two sockets. Fourth, the next transport, where the question is whether separate endpoints still help when packets are spread across paths.");
  B(s, [head("3   The hardware"), "Open the GPU-direct path on server 4, and measure staging by removing it", "A switch, several senders, packet loss", "A server with two sockets, with the pool placing its registered memory"]);
  B2(s, [head("4   The next transport"), "libfabric 2, with memory registration per endpoint", "Ultra Ethernet: do separate endpoints still help when packets take many paths?"]);
  vline(s, 6.66, Y0 + 0.05, 3.7);
});

def("z10", () => {
  const s = newSlide("z10", "Title and text", "Conclusion: built in software",
    "The limit on computing has moved from arithmetic, to memory, to the path between machines. Large systems address that limit with dedicated hardware, and this work asked what can be done without that hardware.\n\n" +
    "What we built is in software: a transport with separate traffic classes, a flow-controlled channel, a connector into a serving engine, and a method for taking results.");
  B(s, [{ t: "The limit on computing has moved from arithmetic, to memory, to the path between machines. This work asked what can be done without the hardware that removes it.", plain: true, color: NAVY },
    "A transport with separate traffic classes, on two libraries behind one interface",
    "A flow-controlled channel with four proved properties",
    "A connector into a production serving engine",
    "A method that stores each result with the commands that produced it"], { gap: 16 });
});

def("z11", () => {
  const s = newSlide("z11", "Text above, tall", "Conclusion: issues found in two components",
    "The analysis also found issues in two components, and we count both findings as results.");
  B(s, [{ t: "The analysis also found issues in two components.", plain: true, color: NAVY, size: 24 },
    "The size-threshold classifier does not recognize decode traffic",
    "The switching rule of the controller does not match its derivation"], { size: 24, gap: 18 });
  note(s, "A proof covers the first, and a unit test pins the second as implemented. The reported results do not depend on either component.", { y: 5.2, h: 0.6, size: 18 });
});

def("z12", () => {
  const s = newSlide("z12", "Statement", "The main idea",
    "To close, the main idea is that a message of eight bytes should not have to wait behind a block of four megabytes.");
  B(s, [{ t: "A message of eight bytes should not wait behind a block of four megabytes.", plain: true, size: 34 }]);
  s.addImage({ path: A + "/clips/t0_title." + (STATIC ? "first.png" : "gif"), x: MX, y: 4.95, w: CW, h: CW / 8, objectName: "animation strip",
    altText: "Animated strip with two lanes. In the upper lane small orange squares, the short urgent messages, move quickly. In the lower lane large blue blocks, the bulk data, move slowly. The small squares pass without waiting behind the blocks." });
});

def("z13", () => {
  const s = newSlide("z13", "Title only", "Questions",
    "Thank you. I am glad to take questions.\n\nThe names in the footer open the parts of the talk, for a slide that a question refers to.");
  T(s, "Thank you.", MX, 1.55, 6, 0.6, { fontSize: 30, bold: true, color: NAVY, valign: "middle", objectName: "thanks" });
  T(s, [{ text: "Source, results files and the thesis:  " }, { text: "github.com/ndg8743/ScuffedRDMA", options: { bold: true, color: NAVY, hyperlink: { url: "https://github.com/ndg8743/ScuffedRDMA", tooltip: "Open the repository" } } }], MX, 2.2, CW, 0.45, { fontSize: 19, valign: "middle", objectName: "repository" });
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
  const SIZE = 14, LH = (SIZE * 1.2) / 72, GAP = 5 / 72, ROOM = 5.0;
  const pages = [[]];
  let used = 0;
  for (const e of entries) {
    const h = linesOf(e, SIZE, CW, false) * LH + GAP;
    if (used + h > ROOM) { pages.push([]); used = 0; }
    pages[pages.length - 1].push(e); used += h;
  }
  if (pages.length > 9) throw new Error("the list of references needs more than nine slides");
  pages.forEach((page, k) => {
    const id = "z3" + (k + 1);
    def(id, () => {
      const s = newSlide(id, "Title only", "References (" + (k + 1) + " of " + pages.length + ")",
        "The sources that the slides name, in the order of their authors. The slides give a source as author and year, and this list gives it in full. The complete bibliography is in the thesis.");
      T(s, page.map((e, i) => ({ text: e, options: { breakLine: i < page.length - 1, paraSpaceAfter: 5 } })), MX, 1.45, CW, ROOM + 0.2,
        { fontSize: SIZE, color: INK, valign: "top", objectName: "references" });
    });
  });
})();

