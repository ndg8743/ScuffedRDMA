# Thesis, cut 1

The cut version of the M.S. thesis "Adaptive RDMA Middleware for Disaggregated LLM Inference over Commodity
Ethernet" (Nathan Gopee, SUNY New Paltz, December 2026). The thesis it was cut from is in `../thesis` and stays
there as it was. This folder follows the audit of December 7, 2026 and the author's answers to it. Since
December 11, 2026 it is the version that is edited for the submission to the Library.

Since December 12, 2026, `main` holds this folder as it stands on the branch `ci/library-submission`. The rest of
`main` is older than this folder: `../thesis`, the decks, and `../thesis/tools/results.py` there do not have the
home pair at 60 Gb/s, the comparison figures, or the chart styles with which `figures/gen` here was written.
Until that branch is merged, `figures/gen` is regenerated only on the branch.

| File | What it is |
|---|---|
| `thesis-cut1.pdf` | The cut thesis as a tagged PDF (PDF/UA-2): 165 pages, 150 without the bibliography (the limit is 150) |
| `thesis.tex`, `thesis-macros.tex`, `chapters/`, `figures/` | The sources. `figures/` is a copy of the folder in `../thesis`; `thesis-macros.tex` differs from the one there in the research questions and in the block "Lines of the charts" |
| `refs.bib` | A copy of `../thesis/refs.bib` |
| `refs-added.bib` | The 17 sources added on December 7, 2026, not yet in `../thesis/audit/bib_verified.json` |

## The PDF

`thesis-cut1.pdf` was built on December 12, 2026 with LuaLaTeX on TeX Live 2026 (LaTeX 2026-11-01, LuaHBTeX
1.24.0) from this folder as it is, with tagging on:

    cd thesis-cut1 && latexmk -lualatex thesis.tex
    cd .. && python3 thesis/tools/checkbuild.py thesis-cut1

On that build, `checkbuild.py` reports 165 pages, 150 without the bibliography, no undefined reference or
citation, and no overfull line. veraPDF 1.28.2 reports PASS for PDF/UA-2. Every one of the 33 figures has
alternative text, and every one of the 34 tables has header cells. One star note is printed, on PDF page 4:
the text of the Acknowledgments.

Two things to know before building it somewhere else:

- **The font.** `thesis.tex` sets the text in Times New Roman where that font is installed (Overleaf, Windows,
  macOS) and otherwise in TeX Gyre Termes, the Times look-alike of TeX Live. The machine that built this PDF
  has no Times New Roman, so the PDF is in TeX Gyre Termes.
- **The pages.** No page is left under the limit, and chapters 1, 3, 6, and 8 have at most a line to spare.
  Another font or another TeX can break a line differently and push a chapter onto one more page, so count
  the pages again on that build. The workflow `.github/workflows/build-thesis-defense.yml` builds `../thesis`
  and does not build this folder.

## The rules of the Library

Read on December 11, 2026 at <https://library.newpaltz.edu/policies/masters.html>. The thesis is one PDF that
includes the title page and the approval page, with 1 inch margins on all sides, in Times New Roman, Calibri,
or Arial at 12 points, double spaced, with every page numbered. The names of the committee are typed on the
approval page; the signatures go on the SOAR Thesis Release Form, which is sent as a separate PDF. The PDF has
to meet accessibility standards. For the fall of 2026, the thesis and the form are due at the Library by noon
on December 18, 2026, by email to thesis@library.newpaltz.edu. The Library sets no page limit; the 150 pages
are the author's own limit.

Measured on `thesis-cut1.pdf`: letter paper, text block 1 inch from every edge, 12 point text at a line
distance of 23.9 points, a page number at the foot of every page from the abstract on (the title page and the
approval page carry none, as in the form of the department).

## Changes for the Library submission (December 11 and 12, 2026)

These changes are in this folder only, except where an entry names `../thesis`.

- **The base.** The folder starts from the branch `ci/pcie3-60g-charts` (the home pair at 60 Gb/s, the
  model-based wording, the two comparison figures), which is described under "Changes of December 9, 2026".
- **Sentences.** Every chapter and the abstract were reworked for grammar and for run-on sentences: a sentence
  that chained three or more clauses or ran past about 35 words is split, an introductory phrase is followed by
  a comma, lists take the serial comma (also in alternative texts, table cells, pseudocode, and the titles of
  chapters 5 and 6), and a cause is given with "because". The ten chapter files had 1,590 sentences with a mean
  of 24 words, 333 of them of 35 words or more; they have 1,996 with a mean of 19 words, 92 of them of 35 words
  or more, which are definitions, statements of propositions, and lists. Numbers, citations, cross-references,
  and formulas were compared before and after each chapter and are unchanged.
- **The advisor's rewrites.** The opening of chapter 1, the second sentence of Section 1.1, and the research
  questions RQ1 and RQ3 are in the advisor's wording, and RQ2 follows the form of the other two. The research
  questions therefore read differently from those of `../thesis`.
- **Acknowledgments.** The page is back in the front matter with its heading and a star note in place of the
  text (`chapters/00-front.tex`).
- **Approval page.** Ashley Suchy and Wafi Danesh are the co-advisors, and Chirakkal Easwaran of the
  Department of Computer Science is the committee member. The page carries no star note any more.
- **Abstract.** It is shorter: 268 words where it had 352. It follows the abstract of the defense
  announcement and keeps the blob channel and the sentence on what the serving path does not use. Left out:
  the packed wire format, the proof about size thresholds, the analysis of the switching rule, the recorded
  run with the routing failure, and the closing sentence on pseudocode and method. All of these stay in the
  chapters.
- **Lines of the charts.** Every line of a chart has its own color, its own dash pattern, and its own mark, and
  filled marks alternate with hollow ones, so that two lines that run together both show. The colors were
  checked for contrast on white and under simulated color blindness. `../thesis/tools/results.py` writes names
  of styles only; the look is set in the block "Lines of the charts" of `thesis-macros.tex`, and `../thesis`
  keeps its earlier look in its own copy of that block. Bar charts are unchanged.
- **Shared with `../thesis`.** Both theses take their generated figures from `results.py`, so `../thesis`
  received the serial comma and a comma after "In the model" in generated captions and readings, the note of
  the chart of four models, which now names the marks of each server, and the caption of the E2 chart, which
  names the reference lines by their look. Its chapters are unchanged.
- **Pages.** The rework added lines and the Acknowledgments a page, which made 155 pages without the
  bibliography. The count is 150 again: the three lists of the front matter are set at a line spacing of 1.1
  (the list of tables ends on its first page), Tables 1.1 and 1.2 have a wider column, seven paragraphs carry
  `\looseness=-1`, and three sentences are a few words shorter (the evidence in Section 3.4, the lead of
  Section 8.16, and the sentence on NUMA placement in Section 8.16.3).
- **One reference corrected.** Section 8.4 refers to the storage tier (Section 6.6) where it referred to the
  quantizer (Section 6.5). `../thesis` still has the earlier reference.
- **No file names in the text.** The text and the captions name no file or folder of the repository any more.
  Eight names are gone: the header of the pool (Section 5.2.1), the two chapter files that are not in the PDF
  (the wire formats in Section 5.3.1 and the full proofs at the start of chapter 6), the three result files and
  the script of Sections 8.5 and 8.5.1 with the caption of Figure 8.8, and the folder of the proof checks in
  chapter 7. The citation of the repository stays in each place. The sentence on the slot header now refers to
  Figure 5.2, which lists the fields. `figures/remote-observations.tex` therefore differs from the copy in
  `../thesis` in its caption.
- **The copy rate.** The four places that called the copy rate of 20 GB/s an assumption (Section 5.5.5, the
  paragraph on staging in chapter 7, Section 8.16.1, and the answer to the third research question) now state
  the rate without that word (the author's correction: the rate is accurate).
- **A reader's two notes.** The rework had already met both: no sentence starts with "And" (three did), and
  the sentence on the origin of the OpenFabrics stack no longer joins two verbs with a comma. Three steps of
  pseudocode (Algorithms 5.2, 6.4, and 6.5) and two alternative texts (Figures 5.3 and 8.6) that joined two
  verbs with a comma and "then" now read "and then", a list, or two sentences.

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
- **Reworded,** since December 11, 2026: the sentences of every chapter and of the abstract, the research
  questions, the titles of chapters 5 and 6, and the lines of the charts (see "Changes for the Library
  submission").

## Not changed, and open

- The link baselines and the experiments E1 to E8 of chapter 8 are model output, and each of their captions
  says so ("model-based benchmark results"). The rework of the sentences kept that wording. Section 8.5 on the
  Python pool was to be shortened.
- The renames for consistency (laboratory pair, Soft-RoCE, KiB) are not applied.
- The Acknowledgments are to be written, and the page prints a star note until then.
- `figures/gen` is a copy of December 12, 2026. `../thesis/tools/results.py` writes into `../thesis/figures/gen`,
  so after new results copy that folder here again. `../thesis/tools/wording.py` reads both folders.
