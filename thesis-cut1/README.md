# Thesis, cut 1

The cut version of the M.S. thesis "Adaptive RDMA Middleware for Disaggregated LLM Inference over Commodity
Ethernet" (Nathan Gopee, SUNY New Paltz, December 2026). The thesis it was cut from is in `../thesis` and stays
there as it was. This folder follows the audit of December 7, 2026 and the author's answers to it.

| File | What it is |
|---|---|
| `thesis-cut1.pdf` | The cut thesis as a draft: 164 pages, 149 without the bibliography (the limit is 150) |
| `thesis.tex`, `thesis-macros.tex`, `chapters/`, `figures/` | The sources. `thesis-macros.tex` and `figures/` are copies of those in `../thesis` |
| `refs.bib` | A copy of `../thesis/refs.bib` |
| `refs-added.bib` | The 17 sources added on December 7, 2026, not yet in `../thesis/audit/bib_verified.json` |

## The draft PDF

`thesis-cut1.pdf` was built by hand with XeLaTeX on TeX Live 2023, without tagging and with another math
font, because the workspace it was built in has no newer TeX. It is for reading and for counting pages. The
workflow `.github/workflows/build-thesis-defense.yml` builds `../thesis` with LuaLaTeX as a tagged PDF and does
not build this folder. A LuaLaTeX build of this folder can break a page differently, and one page is left
under the limit, so count the pages again on that build:

    cd thesis-cut1 && latexmk -lualatex thesis.tex
    cd .. && python3 thesis/tools/checkbuild.py thesis-cut1

On the draft, `checkbuild.py` reports 149 pages without the bibliography, no undefined reference or citation
and no overfull line. Its one failure is that the draft is not tagged.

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
  are model output under captions that read "Benchmark results". Section 8.4 has one reference to correct
  (`\cref{ch:shrink}` should be `\cref{sec:tier}`), and Section 8.5 on the Python pool was to be shortened.
- The renames for consistency (laboratory pair, Soft-RoCE, KiB) are not applied.
- The approval page still carries its note for text to be confirmed, and the acknowledgments are to be written.
- `figures/gen` is a copy of December 7, 2026. `../thesis/tools/results.py` writes into `../thesis/figures/gen`,
  so after new results copy that folder here again. `../thesis/tools/wording.py` reads `../thesis` only.
