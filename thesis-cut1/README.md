# Thesis, cut 1

The cut version of the M.S. thesis "Adaptive RDMA Middleware for Disaggregated LLM Inference over Commodity
Ethernet" (Nathan Gopee, SUNY New Paltz, December 2026). The thesis it was cut from is in `../thesis` and stays
there as it was. This folder follows the audit of December 7, 2026 and the author's answers to it.

| File | What it is |
|---|---|
| `thesis-cut1.pdf` | The cut thesis as a draft: 165 pages, 150 without the bibliography (the limit is 150) |
| `thesis.tex`, `thesis-macros.tex`, `chapters/`, `figures/` | The sources. `thesis-macros.tex` and `figures/` are copies of those in `../thesis` |
| `refs.bib` | A copy of `../thesis/refs.bib` |
| `refs-added.bib` | The 17 sources added on December 7, 2026, not yet in `../thesis/audit/bib_verified.json` |

## The draft PDF

`thesis-cut1.pdf` was built by hand on December 9, 2026 with LuaLaTeX on TeX Live 2023, in the fonts of the
thesis and without tagging, because the workspace it was built in has no newer TeX: a copy of `thesis.tex` was
built without `\DocumentMetadata` and without the heading templates. It is for reading and for counting pages.
The workflow `.github/workflows/build-thesis-defense.yml` builds `../thesis` with LuaLaTeX as a tagged PDF and
does not build this folder. A build on a newer TeX can break a page differently, and no page is left under the
limit, so count the pages again on that build:

    cd thesis-cut1 && latexmk -lualatex thesis.tex
    cd .. && python3 thesis/tools/checkbuild.py thesis-cut1

On the draft, `checkbuild.py` reports 150 pages without the bibliography, no undefined reference or citation
and no overfull line. Its one failure is that the draft is not tagged.

## Changes of December 9, 2026

These changes are the same in `../thesis`, except where the first two say otherwise.

- **Before and after** (section 8.16.2). Figure 8.19 shows each of the eight comparisons of the transport
  experiments before and after on both pairs: the value without the part of this work that the row names, the
  value with it, and the factor between them, which is the speed-up or the loss. It stands where the summary on
  one scale stood, which gave the same factors without the values, so the count is unchanged: 150 pages without
  the bibliography, which is the limit. `../thesis` has both figures, the values as a table (its Table 8.17)
  and a paragraph that reads them. Here one sentence of the lead carries the reading that the summary did not
  show: on the home pair the connector is 1.65 times behind NIXL. The values are model-based and the caption
  says so; the rows of E6 and E8 on the home pair come from the testbed model alone.
- **The two pairs side by side** (section 8.15, one page). One paragraph and Figure 8.18 set one operating
  point of every run on the lab pair beside the same point on the home pair, as the factor between the two.
  `../thesis` has the whole comparison in its section 8.15: the hardware of the two pairs as a table and a
  chart, the table of the operating points, the time to first token on both pairs, and the share of its own
  reference that each pair reaches. Here it is the one figure, because the page it takes is the last one
  under the limit: the thesis has 150 pages without the bibliography. The figures after it moved by one
  (the comparisons before and after are Figure 8.19, the connector path Figure 8.20), and the Discussion is
  section 8.16.
- **The home pair at its slot limit.** The card of server 4 sits in a slot with eight lanes of PCIe 3.0, which
  carries about 60 Gb/s of payload under the 100 Gb/s cable. The testbed model was run again with the slot fixed
  at 60 Gb/s (`../thesis/data/results.json`, key `rerun`). The home pair carries 60.0 Gb/s and 7,500 MB/s where
  the text said 55.3 Gb/s and 6,912 MB/s, and its shared tail in E3 is 1,118 against 18.4 microseconds, a factor
  of 61. Table 8.5 gives the lower bounds at 10 and at 60 Gb/s, Figure 8.11 marks the slot limit, and chapters
  5 and 7 give the credit window (4.5 ms) and the share of the staging copy (38 percent) at 60 Gb/s.
- **No "preview".** A result without a recorded run is called a model-based result, in the text and in its
  caption. The block of `thesis.tex` that took the words "model-based" out of the captions is removed, so a
  caption prints what `../thesis/tools/results.py` writes.
- **Four captions are shorter** (Tables 8.4 and 8.9, Figures 8.16 and 8.20), which kept the page count at 149
  before the comparison of the two pairs was added.

## What differs from `../thesis`

- **Cut.** Appendix A (wire formats) and the list of symbols leave the PDF. Eight proofs of components off the
  serving path are in `chapters/aD-proofs.tex`, which is not in the PDF, and each leaves a paragraph "Idea of
  the proof" in chapter 6. Related work is Section 3.3, so the conclusion is chapter 9. The firmware section
  and Table 7.3 are shorter, the section on what a latency gain is worth is one paragraph, and Algorithm 6.5
  (the read path) is a sentence. `chapters/c09-related.tex`, `chapters/00-symbols.tex`, `chapters/aB-calls.tex`
  and `chapters/aC-wire.tex` stay in the folder and are not input.
- **Added.** Section 2.3 "How a Model Learns and Predicts". Section 2.5.4 "A Timeline of Efficiency" with
  Table 2.3. A paragraph on the hardware lottery in Section 1.1.1. Section 9.2 "Security Scope and Side
  Channels". Training as the fifth direction of future work, and a paragraph on efficiency in the conclusion.
  Two paragraphs in Section 7.4.3 on the checks of the formal statements by computation and in Lean
  (`../proof-validation`).
- **Corrected,** from the audit of the proofs: the two completion queues per class in Section 4.3.2 and
  Algorithm 5.2, the invariant of Proposition 6.14, the density condition and the 50 rounds of Proposition 6.9,
  the definition of the credit time of Proposition 5.4, the key-length precondition of Algorithm 5.3, and the
  bias sentence of the sketch.

## Not changed, and open

- Chapter 8 and the abstract are as in `../thesis`. The link baselines and the experiments E1 to E8 of chapter 8
  are model output, and each of their captions says so ("model-based benchmark results"). Section 8.4 has one
  reference to correct
  (`\cref{ch:shrink}` should be `\cref{sec:tier}`), and Section 8.5 on the Python pool was to be shortened.
- The renames for consistency (laboratory pair, Soft-RoCE, KiB) are not applied.
- The approval page still carries its note for text to be confirmed, and the acknowledgments are to be written.
- `figures/gen` is a copy of December 9, 2026. `../thesis/tools/results.py` writes into `../thesis/figures/gen`,
  so after new results copy that folder here again. `../thesis/tools/wording.py` reads both folders.
