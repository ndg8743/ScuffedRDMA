// node words.js : spoken words in the speaker notes by part, and for the shorter path named in the Outline notes.
const fs = require("fs"), path = require("path");
const lib = require("./lib");
for (const m of ["d1_front", "d2_problem", "d3_rdma", "d4_middleware", "d5_decisions", "d6_compression", "d7_method", "d8_results", "d9_closing", "d10_details"]) require("./" + m);
lib.defineLayouts();
for (const { fn } of lib.SL) { fn(); lib.finish(); }
const WPM = 130, by = lib.wordsBy;
const talk = lib.SL.map((x) => x.id);
const sum = (ids) => ids.reduce((a, id) => a + (by[id] || 0), 0);
for (const p of lib.PARTS) {
  const ids = talk.filter((id) => id[0] === p.key);
  console.log((p.n || "-").padEnd(5), p.title.padEnd(32), String(ids.length).padStart(3), "slides", String(sum(ids)).padStart(5), "words", (sum(ids) / WPM).toFixed(1).padStart(5), "min");
}
// the proofs and details of d10_details.js (backup slides until version 12)
const DETAILS = ["k31", "p31", "n21", "n22", "m51", "m52", "m53", "m54", "m55", "m56", "d21", "d22", "d23", "c31", "c32", "c33", "e41", "e42", "e43", "r41"];
const skip = (id) => id[0] === "h" || id[0] === "n" || DETAILS.includes(id) || ["m11", "m32", "m33", "m34", "m35", "d08", "d09", "c09", "c10", "z01", "z02"].includes(id);
const short = talk.filter((id) => !skip(id));
console.log("whole talk:", talk.length, "slides,", sum(talk), "words,", (sum(talk) / WPM).toFixed(1), "min at", WPM, "words a minute");
console.log("proofs and details:", DETAILS.length, "slides,", sum(DETAILS), "words,", (sum(DETAILS) / WPM).toFixed(1), "min");
console.log("shorter path:", short.length, "slides,", sum(short), "words,", (sum(short) / WPM).toFixed(1), "min");
