// node words.js : spoken words in the speaker notes, by part, for the whole deck and for the defense route (route.js).
// node words.js --route : also lists the slides of the route and the slides it leaves out.
const lib = require("./lib");
const route = require("./route");
for (const m of ["d1_front", "d2_problem", "d3_rdma", "d4_middleware", "d5_decisions", "d6_compression", "d7_method", "d8_results", "d9_closing", "d10_details"]) require("./" + m);
lib.defineLayouts();
for (const { fn } of lib.SL) { fn(); lib.finish(); }
const by = lib.wordsBy, order = lib.SL.map((x) => x.id);
const t = route.summarize(order, by);          // stops when route.js names a slide that is not in the deck
const sum = (ids) => ids.reduce((a, id) => a + (by[id] || 0), 0);
const min = (w) => (w / route.WPM).toFixed(1).padStart(5);
console.log("part".padEnd(5), "title".padEnd(32), "deck: slides  words   min", "  route: slides  words   min");
for (const p of lib.PARTS) {
  const ids = order.filter((id) => id[0] === p.key), kept = ids.filter((id) => !route.SKIP.includes(id));
  console.log((p.n || "-").padEnd(5), p.title.padEnd(32), String(ids.length).padStart(12), String(sum(ids)).padStart(6), min(sum(ids)),
    String(kept.length).padStart(15), String(sum(kept)).padStart(6), min(sum(kept)));
}
console.log("whole deck:", t.whole.slides, "slides,", t.whole.words, "words,", t.whole.minutes.toFixed(1), "min at", route.WPM, "words a minute");
console.log("proofs and details:", route.DETAILS.length, "slides,", sum(route.DETAILS), "words,", (sum(route.DETAILS) / route.WPM).toFixed(1), "min");
console.log("defense route:", t.route.slides, "slides,", t.route.words, "words,", t.route.minutes.toFixed(1), "min");
if (t.route.minutes < 50 || t.route.minutes > 60) console.log("note: the route is outside 50 to 60 minutes");
if (process.argv.includes("--route")) {
  const n = (id) => String(order.indexOf(id) + 1).padStart(3);
  console.log("\nslides of the route (number id):\n" + order.filter((id) => !route.SKIP.includes(id)).map((id) => n(id) + " " + id).join(", "));
  console.log("\nleft out (number id):\n" + t.skipped.map((id) => n(id) + " " + id).join(", "));
}
