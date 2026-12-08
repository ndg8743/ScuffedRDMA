// Builds the defense deck:  node build.js [out.pptx]   then   python3 ../post.py out.pptx final.pptx theme.json
// DECK_STATIC=1 builds the handout variant (last frame of each animation instead of the GIF).
// DECK_LOOSE=1 lets a partial build through while slide modules are missing: a link to a slide that is not built
// points at slide 1.
const fs = require("fs");
const path = require("path");
const lib = require("./lib");
const { pres, ROOT, SL, defineLayouts, finish } = lib;

const out = process.argv[2] || path.resolve(__dirname, "..", "..", "out", "deck_raw.pptx");
// slide modules, in deck order
const MODULES = ["d1_front", "d2_problem", "d3_rdma", "d4_middleware", "d5_decisions", "d6_compression", "d7_method", "d8_results", "d9_closing", "d11_added", "d12_backup"];
for (const m of MODULES) if (fs.existsSync(path.join(__dirname, m + ".js"))) require("./" + m);

// The theme colors and fonts are written by tools/post.py, which runs on the file this script writes.

(async () => {
  defineLayouts();
  for (const { id, fn } of SL) {
    try { fn(); finish(); } catch (e) { console.error("slide " + id + ": " + e.message); throw e; }
  }
  lib.finishLate();                             // the timing line in the notes of the Outline
  fs.mkdirSync(path.dirname(out), { recursive: true });
  await pres.writeFile({ fileName: out });
  const t = require("./route").summarize(SL.map((x) => x.id), lib.wordsBy);
  console.log("wrote", out, "| slides", SL.length, "| spoken words in the notes:", lib.wordCount(),
    "| the talk:", t.route.slides, "slides,", t.route.minutes.toFixed(1), "min | backup and references:", t.skipped.length, "| next: post.py");
  if (SL.length > 120) console.warn("  ! the deck has " + SL.length + " slides, and the limit agreed on December 7, 2026 is 120");
})().catch((e) => { console.error(e); process.exit(1); });
