#!/usr/bin/env python3
"""The charts of the results chapter as pictures for the deck, with what the deck says about them.

    python3 presentation/tools/charts.py            # writes presentation/assets/charts/*.png and manifest.json

The charts are the ones of the thesis: the same program (thesis/tools/results.py) draws them from the same
values, and this script only sets them in the font of the slides and cuts each to its own picture. The state of
each chart travels with it in the manifest. A chart of expected values has the state "expected", and the deck
names the testbed model in the source line at the foot of its slide, as the thesis puts a compact model-based benchmark-results heading into the caption. The deck never gets a number of the model without that state.

Needs lualatex with pgfplots and unicode-math (the TeX Live that builds the thesis), the font Carlito, pdftoppm and Pillow.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUT = HERE.parent / "assets" / "charts"
sys.path.insert(0, str(ROOT / "thesis" / "tools"))

import results as R  # noqa: E402
from PIL import Image, ImageChops  # noqa: E402

DPI = 300
# the charts of the deck, in the order of the talk; e8 and e8terms are the two panels that the thesis prints side by side
NAMES = ("quanterr", "arch", "autokernel", "loopback", "baseline", "e1", "e2", "e3", "e4", "e5", "e6", "e7", "e8", "e8terms",
         "summary", "path", "pairhw", "pairs", "pairttft", "paireff", "speedup")
# charts that read more than one run: the runs behind each, and the blocks whose records feed it
GROUPS = {"ALL": ("R1", "E1", "E2", "E3", "E6", "E8"), "PAIRS": tuple(R.RUN_OF), "SERVE": ("E7", "E8"),
          "EFF": ("R1", "E1", "E2", "E3", "E6", "E8")}


def tex(s: str) -> str:
    """LaTeX of a caption or a cell as plain text for a slide."""
    s = re.sub(r"\\[cC]ref\{tab:bounds\}", "the table of lower bounds", s)
    s = re.sub(r"\\[cC]ref\{eq:ttft\}", "the equation of the time to first token", s)
    s = re.sub(r"\\[cC]ref\{tab:loopback\}", "the table of the loopback run", s)
    s = re.sub(r"\\[cC]ref\{tab:pairs\}", "the table of the two pairs in the thesis", s)
    s = re.sub(r"\\[cC]ref\{[^}]*\}", "the thesis", s)
    s = s.replace("$\\times$", "×").replace("$\\div$", "÷").replace("$\\rightarrow$", "→")
    s = s.replace("{,}", ",").replace("\\textmu s", "µs").replace("\\textmu{}s", "µs").replace("\\%", "%").replace("\\,", " ")
    s = re.sub(r"\\nolinkurl\{([^}]*)\}", r"\1", s)
    return " ".join(s.replace("~", " ").split())


def rows_of(table_tex: str) -> dict:
    """Header and rows of a generated table."""
    head = table_tex.split("\\toprule")[1].split("\\midrule")[0]
    body = table_tex.split("\\midrule")[1].split("\\bottomrule")[0]
    cells = lambda line: [tex(c.strip()) for c in line.strip().rstrip("\\").strip().split("&")]  # noqa: E731
    return {"head": cells(head), "rows": [cells(l) for l in body.strip().splitlines() if "\\multicolumn" not in l and l.strip()]}


def build(out: Path = OUT) -> dict:
    S = R.Source()
    charts = {c.name: c for c in [f() for f in R.MEASURED_CHARTS] + [f(S) for f in R.TRANSPORT_CHARTS]}
    pre = (R.THESIS / "thesis.tex").read_text(encoding="utf-8")
    colors = "\n".join(line for line in pre.splitlines() if line.startswith("\\definecolor{d"))
    start = pre.index("\\tikzset{")
    tikzset = pre[start:pre.index("\n}\n", start) + 3]
    macros = (R.THESIS / "thesis-macros.tex").read_text(encoding="utf-8")
    style = macros[macros.index("\\pgfplotsset{thesis chart"):]
    doc = ["\\documentclass[12pt]{article}", "\\usepackage[letterpaper,margin=1in]{geometry}", "\\usepackage{fontspec}",
           "\\usepackage{unicode-math}", "\\setmainfont{Carlito}", "\\setmathfont{Latin Modern Math}",
           "\\setmathfont[range=up/{num}]{Carlito}", "\\usepackage{tikz}",       # the digits of the axes in the font of the slides
           "\\usetikzlibrary{arrows.meta, positioning, calc, fit, backgrounds, shapes.geometric, shapes.misc, patterns}",
           "\\usepackage{pgfplots}", "\\pgfplotsset{compat=1.18}", "\\usepackage{textcomp}", colors, tikzset, "\\tikzset{alt/.code={}}",
           style, "\\newcommand{\\cref}[1]{the thesis}", "\\newcommand{\\nolinkurl}[1]{\\texttt{\\detokenize{#1}}}",
           "\\pagestyle{empty}", "\\begin{document}"]
    drawn = [n for n in NAMES if n in charts and charts[n].state != "blank"]
    for n in drawn:                       # one chart to a page, in the text width of the thesis; each page is cut to the chart below
        doc += ["\\begin{center}", charts[n].tikz(), "\\end{center}", "\\newpage"]
    doc.append("\\end{document}")
    out.mkdir(parents=True, exist_ok=True)
    manifest = {"label": R.PREDICTION, "charts": {}, "tables": {}, "states": {b: S.state(b) for b in R.RUN_OF}}
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / "charts.tex").write_text("\n".join(doc), encoding="utf-8")
        run = subprocess.run(["lualatex", "-interaction=nonstopmode", "-halt-on-error", "charts.tex"], cwd=t, capture_output=True, text=True)
        if run.returncode != 0:
            sys.exit("lualatex failed:\n" + run.stdout[-3000:])
        subprocess.run(["pdftoppm", "-r", str(DPI), "-png", "charts.pdf", "page"], cwd=t, check=True)
        pages = sorted(t.glob("page-*.png"), key=lambda p: int(p.stem.split("-")[1]))
        if len(pages) != len(drawn):
            sys.exit(f"{len(pages)} pictures for {len(drawn)} charts")
        for n, page in zip(drawn, pages):
            im = Image.open(page).convert("RGB")
            box = ImageChops.difference(im, Image.new("RGB", im.size, (255, 255, 255))).getbbox()
            pad = DPI // 12
            box = (max(0, box[0] - pad), max(0, box[1] - pad), min(im.width, box[2] + pad), min(im.height, box[3] + pad))
            im = im.crop(box)
            im.save(out / f"{n}.png", optimize=True)
            c = charts[n]
            alt = " ".join(c.alt.split())
            if c.state == "expected":
                alt += " Source: testbed model; matching hardware run not recorded."
            manifest["charts"][n] = {"w": round(im.width / DPI, 3), "h": round(im.height / DPI, 3), "state": c.state, "alt": tex(alt),
                                     "title": tex(c.short), "caption": tex(c.caption)}
            if c.take:                    # the one line that a slide takes from the chart, with the numbers of the chart
                manifest["charts"][n]["take"] = tex(c.take)
    for name, f in R.TABLES.items():
        manifest["tables"][name] = dict(rows_of(f(S)), state=S.state(R.BLOCK_OF_TABLE[name]))
    # the two pairs side by side: the hardware as installed, and one operating point of each run
    manifest["tables"]["pairhw"] = dict(rows_of(R.table_pair_hw()), state="measured")
    manifest["tables"]["pairs"] = dict(rows_of(R.table_pairs(S)), state=R.pair_rows(S)[0])
    v = R.values(S, list(charts.values()))
    manifest["values"] = {k: tex(x) for k, x in re.findall(r"rv@([\w-]+)\\endcsname\{((?:[^{}]|\{,\})*)\}", v)}
    # Per-chart/table run provenance: a result file may fill one block, not every block.
    by_key = {"baseline": ("R1", "R1"), **{f"e{i}": ("R2", f"E{i}") for i in range(1, 6)},
              "e6": ("R5", "E6"), "e7": ("R6", "E7"), "e8": ("R7", "E8"),
              "e8terms": ("R7", "E8"), "e8split": ("R7", "E8"), "e8pair": ("R7", "E8"),
              "summary": ("R1/R2/R5/R7", "ALL"), "path": ("No instrumented run", "P"),
              "pairs": ("R1/R2/R5/R6/R7", "PAIRS"), "pairttft": ("R6/R7", "SERVE"), "paireff": ("R1/R2/R5/R7", "EFF"),
              "speedup": ("R1/R2/R5/R7", "ALL")}
    component = {"quanterr": ["benchmarks/results/scuffed_quant_llm.json"],
                 "arch": ["benchmarks/results/test_arch/"],
                 "autokernel": ["benchmarks/results/test_arch/{cerberus,chimera}_auto_kernel.json"],
                 "loopback": ["benchmarks/results/ucx_comparison.json"]}
    manifest["provenance"] = {}
    for name, item in {**manifest["charts"], **manifest["tables"]}.items():
        state = item["state"]
        if name == "pairhw":
            prov = dict(run="No run", state=state, records=["thesis/data/hardware.json"],
                        qualification="Hardware as installed, and arithmetic on the rate of each link; not a benchmark result.")
        elif name in component:
            prov = dict(run="Exploratory observation" if name == "loopback" else "Recorded component",
                        state=state, records=component[name],
                        qualification="Recorded exploratory sweep; completion status not validated; UCX rows absent." if name == "loopback" else
                        "Recorded component benchmark; scope and limitations are in the thesis.")
        elif name in by_key:
            run, block = by_key[name]
            blocks = GROUPS.get(block, (block,))
            records = (["thesis/data/results.json"] if state == "expected" else
                       sorted({f for b in blocks for f in S.files.get(b, [])}) if state == "measured" else [])
            prov = dict(run=run, experiment=block, state=state, records=records,
                        qualification={"expected": "Model-based result; not a recorded measurement.",
                                       "measured": "Recorded result; missing rows and columns are not observations.",
                                       "blank": "No matching record."}.get(state, state))
        else:
            continue
        manifest["provenance"][name] = prov
        for collection in ("charts", "tables"):
            if name in manifest[collection]:
                manifest[collection][name]["provenance"] = prov
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


if __name__ == "__main__":
    m = build()
    print("wrote", len(m["charts"]), "charts and", len(m["tables"]), "tables to", OUT.relative_to(ROOT),
          "|", ", ".join(f"{k} {v}" for k, v in m["states"].items()))
