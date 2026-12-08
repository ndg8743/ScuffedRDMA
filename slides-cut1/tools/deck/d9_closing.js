// Part X: conclusions (answers, limitations, future work, closing). Security, training and the efficiency slide are in
// d11_added.js; related work is on a backup slide (d12_backup.js).
const { pres, A, STATIC, H, INK, NAVY, WHITE, PANEL, BLUE, ORANGE, RULE, HAIR, GRAY, BRIGHT, W, MX, CW, Y0, Y1, FX, FW, num, def,
  newSlide, opener, B, B2, T, L, note, take, star, claim, stat, node, arrow, hline, vline, rect, eq, gif, tbl, CH,
  expected, val, src, sourceOf, BIBLIO, linesOf } = require("./lib");

const bold = (t) => ({ text: t, options: { bold: true } });
opener("z", "What remains is to answer the three questions as far as the evidence allows, and to say what is open and what the work was for.");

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

def("z06", () => {
  const s = newSlide("z06", "Two columns", "Limitations",
    "The limitations fall into four groups. On the serving path, the components that decide are not called by the connector, and its sender still serializes both classes. The testbed is one pair of machines and one cable, and each server has one processor socket, so memory placement is not evaluated.\n\n" +
    "The workload is one model and generated traffic. And the measurements are single runs, with half a round trip standing in for a one-way latency. Each of these limits what the answers can say.");
  const h2 = (t) => ({ t, plain: true, bold: true, color: NAVY, size: 21 });
  B(s, [h2("Serving path"), "The components that decide are not called by the connector", "The connector's sender serializes both classes in one queue",
    h2("Workload"), "One model of two billion parameters", "Generated traffic for the classifier and the controller"], { size: 19, gap: 9 });
  B2(s, [h2("Testbed"), "One pair and one cable: no switch, no packet loss, one sender", "Results on Soft-RoCE are specific to Soft-RoCE", "One processor socket per server, so memory placement is not evaluated",
    h2("Measurements"), "Half a round trip stands in for a one-way latency", "Single runs, without spread", "The NIXL libfabric baseline runs over TCP here"], { size: 19, gap: 9 });
  vline(s, 6.66, Y0 + 0.05, 4.5);
});

def("z08", () => {
  const s = newSlide("z08", "Two columns", "Future work: four directions",
    "There are five directions. Four continue this work, from the nearest to the furthest. First, complete the serving path, so that the decisions of the rule tree reach the sender and the storage tier. Second, repair and tune the components that decide.\n\n" +
    "Third, the hardware: open the GPU-direct path on server 4, and test with a switch, several senders and packet loss. Fourth, the next transport, where the question is whether separate endpoints still help when packets are spread across paths. The fifth direction is training, on the next slide.\n\n" +
    "For questions: the four changes that a port to Ultra Ethernet needs are on a backup slide.");
  const h2 = (t) => ({ t, plain: true, bold: true, color: NAVY, size: 21 });
  B(s, [h2("1   Complete the serving path"), "Pass the decision of the rule tree to the sender and the storage tier", "A send queue per class in the connector",
    h2("2   Repair the deciding components"), "Replace the switching rule, then measure", "Retrain the classifier on logs labeled by measured latency", "Use the sketch at the receiver, or remove it"], { size: 19, gap: 9 });
  B2(s, [h2("3   The hardware"), "Open the GPU-direct path on server 4, and measure staging by removing it", "A switch, several senders, packet loss, a server with two sockets",
    h2("4   The next transport"), "libfabric 2, with memory registration per endpoint", "Ultra Ethernet: do separate endpoints still help when packets take many paths?"], { size: 19, gap: 9 });
  vline(s, 6.66, Y0 + 0.05, 4.5);
});

def("z10", () => {
  const s = newSlide("z10", "Title and text", "Conclusion: built in software, and checked",
    "The limit on computing has moved from arithmetic, to memory, to the path between machines. Large systems address that limit with dedicated hardware, and this work asked what can be done without that hardware.\n\n" +
    "What we built is in software: a transport with separate traffic classes, a flow-controlled channel, a connector into a serving engine, and a method for taking results.\n\n" +
    "The analysis also found issues in two components, and we count both findings as results. A proof covers the first, and a unit test pins the second as implemented. The reported results do not depend on either component.");
  B(s, [{ t: "The limit on computing has moved from arithmetic, to memory, to the path between machines. This work asked what can be done without the hardware that removes it.", plain: true, color: NAVY },
    "A transport with separate traffic classes, on two libraries behind one interface",
    "A flow-controlled channel with proved properties, and a connector into a production serving engine",
    "A method that stores each result with the commands that produced it",
    "Two components do not do what they were built for: the size-threshold classifier does not recognize decode traffic, and the switching rule of the controller does not match its derivation"], { size: 22, gap: 13 });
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

// The list of references follows the backup slides: d12_backup.js.
