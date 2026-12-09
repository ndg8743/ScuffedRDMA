// The defense route: which slides are shown in a talk of 50 to 60 minutes, by slide id.
//
// The deck holds every slide, so that a proof or a detail is one click away when the committee asks for it. The route
// is the deck without the slides listed in SKIP. It keeps the argument in one line: the history and why hardware became
// specialized, the model and its cache, the problem with the evidence from production, the research questions, the
// middleware, the decisions per transfer, compression and storage, the method, the main results, and the conclusions.
//
// Slides are named by id and not by number, so adding or moving a slide does not change the route. build.js and
// words.js stop with an error when an id below is not in the deck.
const WPM = 130;                               // spoken words a minute, the pace the notes are written for

// proofs and details, each placed after the slide it belongs to (d10_details.js)
const DETAILS = ["k31", "p31", "n21", "n22", "m51", "m52", "m53", "m54", "m55", "m56", "d21", "d22", "d23", "c31", "c32", "c33", "e41", "e42", "e43", "r41"];

// the list of references after the last slide (d9_closing.js writes as many slides as the list needs)
const REFERENCES = /^z3\d$/;

const SKIP = DETAILS.concat([
  // I. history: the dated milestones, Amdahl's example, and the two slides on GPUs. Kept: the moving bottleneck (h01),
  // why speed stopped being free (h26), heterogeneous hardware (h25), the models of parallel computing (h27), h06.
  "h02", "h21", "h22", "h03", "h04", "h05", "h23", "h24",
  // III. the picture of the post office before the queueing model
  "p21",
  // IV. RDMA at a low level, except the portable interface that research question 2 is about (n10)
  "n00", "n01", "n02", "n03", "n04", "n05", "n06", "n07", "n08", "n09", "n11",
  // V. the parcel lockers, the fourth design choice, the five signals, two of the three slides on the path from GPU
  // memory to the network card, and NUMA
  "m21", "m15", "m11", "m42", "m43", "m31", "m32", "m33", "m34", "m35", "m36",
  // VI. the rule tree
  "d08", "d09",
  // VII. the comparison with TurboQuant, the construction of the rotation, and the batching of the storage tier
  "c22", "c23", "c03", "c21", "c05", "c10",
  // VIII. the firmware work on server 4, except its summary (e20). The cost of the home pair (e40) and of similar systems (e44) stays on the route.
  "e21", "e22", "e23", "e24", "e25", "e26", "e27",
  // IX. the model-based results that the main line does not need: the links alone, E2, E4 to E7, and two views of E8.
  // Of the two pairs side by side, the factor chart (r35) is on the route; the hardware as a table and as a picture
  // (r33, r34), the first token on both pairs (r36) and the share of its reference (r37) stay for questions.
  // The comparisons before and after (r38) are on the route, and the same factors on one scale (r30) stay for questions.
  "r20", "r24", "r22", "r25", "r26", "r27", "r28", "r30", "r31", "r33", "r34", "r36", "r37",
  // X. related work and the further future work
  "z01", "z02", "z09",
]);

const out = (id) => SKIP.includes(id) || REFERENCES.test(id);   // left out of the route

// Slides, spoken words and minutes of the whole deck and of the route. order: slide ids in deck order; by: words by id.
function summarize(order, by) {
  const unknown = SKIP.filter((id) => !order.includes(id));
  if (unknown.length) throw new Error("route.js names slides that are not in the deck: " + unknown.join(", "));
  const count = (ids) => ({ slides: ids.length, words: ids.reduce((a, id) => a + (by[id] || 0), 0) });
  const whole = count(order), route = count(order.filter((id) => !out(id)));
  for (const x of [whole, route]) x.minutes = x.words / WPM;
  return { whole, route, skipped: order.filter(out) };
}
// One line for the notes of the Outline slide.
function timingLine(order, by) {
  const { whole, route } = summarize(order, by);
  return "Timing: read in full, the notes of all " + whole.slides + " slides take about " + Math.round(whole.minutes) + " minutes at " + WPM +
    " words a minute. The defense route has " + route.slides + " slides and takes about " + Math.round(route.minutes) +
    " minutes. It is the list of slide ids in tools/deck/route.js, and presentation/README.md gives it by part; every other slide stays in the deck for questions.";
}
module.exports = { WPM, DETAILS, SKIP, out, summarize, timingLine };
