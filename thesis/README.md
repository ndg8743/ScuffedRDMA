# Thesis source

Adaptive RDMA Middleware for Disaggregated LLM Inference over Commodity Ethernet.
Nathan Gopee, M.S. Computer Science, SUNY New Paltz. Version 18 of December 4, 2026, which follows the working
draft of the same day (version 17). "Version 18" below says what changed, how many pages each part has, and what
waits for the author.

## Build

LuaLaTeX with TeX Live 2025 or later.

    latexmk -C
    latexmk -lualatex -file-line-error -halt-on-error -interaction=nonstopmode thesis.tex
    python3 tools/checkbuild.py .     # pages by part, references, labels, overfull lines, retired wording

The workflow `.github/workflows/build-thesis-defense.yml` runs these three commands on every push, on TeX Live
2026 as the build that counts and on two more LaTeX releases as a check ("Version 18" below), and commits
`thesis.pdf` after a push to `main`.

By hand: `lualatex thesis`, `bibtex thesis`, then `lualatex thesis` until the
"Rerun" warning is gone (three more runs on TeX Live 2026, four on TeX Live 2025).

On Overleaf: set the compiler to LuaLaTeX and the TeX Live version to 2025 or
later, with `thesis.tex` as the main document.

The PDF is tagged for accessibility (PDF/UA-2), and tagging makes every run
slow. A build from nothing takes several minutes. While editing, change
`tagging = on` to `tagging = off` near the top of `thesis.tex`, and switch it
back on for any PDF you check or hand in.

Version 18 has 192 pages, of which 23 are the bibliography, 16 the front
matter, 143 the ten chapters and 10 the appendices ("Version 18" below has
the count under each reading of the limit). Version 17 had 178 pages, of
which 20 were the bibliography. The rest of this section describes version
16, the last draft with 150 pages outside the bibliography.

Version 16 has 169 pages, of which 19 are the bibliography, so 150 pages
count against the limit of 150 and no page is spare. Version 13 added
section 5.6 on NUMA (about a page and a half), and the page it cost was
recovered in chapter 6 (see "Page budget" below). Version 14 names AIX in
section 1.1 and makes one sentence of section 6.5.1 precise (see
"Bibliography"); every chapter and section starts on the same page as in
version 13. Version 15 adds Little's law to section 3.2 (stated as Equation
(3.5), used to derive the formula for the mean wait, and named again under
Proposition 5.4), the five types of GPU communication to section 3.3 (with a
pointer from sections 5.5.5 and 7.3), and a talk that compares UCX and
libfabric to sections 4.2.3 and 9.4 (see "Version 15" below). Chapter 3 took
the added lines on its last page, which is now full; sections 3.3 and 3.4
start one page later than in version 14, and every chapter, figure and table
of the main text is on the same page as before. The three new entries add a
page to the bibliography, which is not counted, so the appendices start one
page later. Version 16 uses the course notes of the UCCL developers
("Distributed ML Systems", November 2026) in seven places of sections 5.4,
5.5.5, 7.2, 9.2 and 9.4 and of appendix A (see "Version 16" below). It adds
two lines to chapter 5, five to chapter 7 and five to chapter 9, and four to
a table of appendix A. Three of the five in chapter 7 were recovered there,
and the count is the same: every chapter, section, figure and table starts
on the same page as in version 15, except inside chapter 7, where section
7.4.3 starts one page earlier, its part "Performance Experiments" one page
later, and Tables 7.2 and 7.3 stand one page later. Text that is added from
here on needs a cut of the same length. The list of symbols takes two of the
pages and the Dedication page one, and both can be dropped (see Switches). It
builds with no LaTeX or BibTeX warnings and no overfull lines, every figure
and formula has alt text, and no heading level is skipped.

The count was checked on TeX Live 2026 and on TeX Live 2025, each built from
nothing on December 2, 2026: 169 pages on both, with every chapter and
section starting on the same page. The two releases do not set every line alike, so check the
count again after a change, on the release you hand in with.

### Page budget

Twelve paragraphs carry the mark `\looseness=-1` at the start of their last
source line: nine in chapter 6, two in chapter 7 (new in version 16: the
text after Equation (7.1), which ends "so the assumption can be undone.",
and the paragraph of section 7.4.6 that ends "instead of missing from it.")
and the first paragraph of section 8.15.3.
The nine end "learned classifier trains on.", "in the training set.", "is
strictly convex.", "$\alpha > \beta$.", "that the checksum detects.", "size
and checksum of its block.", "are multiples of $A$." (Proposition 6.13),
"slot or a run of them." and "a time per block:". The mark asks TeX to set
that paragraph one line shorter if it can do so within its normal spacing
limits, and it changes no word. Each of the twelve takes effect in this build.
They can be deleted once a page is spare, and a mark that no longer shortens
its paragraph after an edit does nothing.

One wording was shortened for the same reason, with the meaning kept: the
last sentence of Proposition 6.15 now reads "the probability of a change that
goes unreported is less than 2^-32" (before: "the probability that the block
is changed and the change goes unreported is less than 2^-32").

Three things were needed for TeX Live 2025 to give the same pages as TeX
Live 2026. With tagging on, the older release leaves the paragraph indent
after the word "Proof.", sets the end of the line of a `\label` that follows
`\begin{proposition}` as a space after the head, and puts 3 pt more above a
statement that follows a paragraph. `thesis.tex` takes the first and the
third out (the lines after the `\newtheorem` declarations, which are skipped
on TeX Live 2026), and for the second the `\label` of every proposition,
lemma and definition ends with a percent sign. None of the three changes the
output on TeX Live 2026.

Where there is room today, on both releases: the last pages of chapters 1,
2, 3, 5, 8, 9 and 10 are full and those of chapters 6 and 7 have one free
line, so more than one line added to any of these adds a page. Chapter 9 is
full to the last line. Chapter 4 ends with four free lines, but free lines
at the end of a chapter are not a promise: one line added to section 4.2.3 moved
page breaks further on and gave chapter 4 a seventeenth page, and on TeX
Live 2025 three lines added under Proposition 5.4 gave chapter 5 a
twenty-first page where two did not.

### Version 15

The additions took about nineteen lines in chapter 3, two in chapter 5,
three in chapter 9, where a page had room, and none in chapters 4 and 7. Four wordings were changed to make room, with the meaning
kept:

- Section 3.2: the sentence "Figure 3.1 shows the two arrangements." is gone,
  and the figure is named in the first sentence of the section.
- Section 3.2: the sentence on the second moment now ends the paragraph
  before the derivation, where it fills a line that was free.
- Section 4.2.3: "libfabric and UCX have been compared on a production
  system and discussed by an adapter vendor" now reads "the two have been
  compared in a talk, on a production system and by an adapter vendor", so
  that the new citation adds no line.
- List of symbols: the entry for $k_i$ and $K$ no longer ends "over all
  slots", so that the new entry for $L$ and $W$ of Little's law keeps the
  list on two pages.

One statement was made exact and is not a cut: section 3.2 said that with
the hot queue served first "the hot wait drops to the residual of whatever
is in service". It now gives the result of the same derivation, that
remainder divided by one minus the hot part of the load, which is the value
in the second row of Table 3.2 (0.26 ms).

The letters $L$ and $W$ of Equation (3.5) are those of Little's paper and
are defined for that equation only, because $L$ is the number of layers and
$W$ a wait elsewhere in the chapter. The list of terms has two new entries,
GPUDirect RDMA and Little's law.

### Version 16

The source is "Distributed ML Systems" by Yang Zhou and the UCCL community,
course notes of the UCCL project dated November 2026
(https://uccl-project.github.io/distml/, with the text in the directory
`distml-course` of the repository uccl-project/uccl, read at commit f41952c
of December 1, 2026). Five chapters are written (NVLink, RDMA, GPU-initiated
RDMA, hardware topology, congestion) and were read in full; chapters 6 to 23
are placeholders. Nothing is copied from it. Each statement below is in the
words of the thesis with the citation, and where the thesis has the vendor's
own text for a statement, the statement was checked there and both are cited.

| Where | What the thesis now says | Checked at |
|---|---|---|
| Section 7.2, page 89 | GPU memory has to be registered with the card; the DMA-BUF interface of the kernel does it for the open driver modules and GPUs from the Turing generation on, which leaves a V100 the older peer-memory module | the table of prerequisites in NVIDIA's GPU Operator documentation, version 26.7 (new entry); the course, chapter 2 |
| Section 7.2, pages 89 and 90 | with a GPU-direct path the completion goes to host memory and the data to the GPU, so fact 3 of section 4.1.5 is weaker there, and NCCL forces a read over PCIe first | NVIDIA's GPUDirect RDMA documentation, release 13.5, section "Synchronization and Memory Ordering"; the NCCL source at commit ad2d192 (`src/transport/net.cc`, `src/transport/net_ib/p2p.cc`); the course, chapter 2 |
| Section 5.4, page 54 | the sentinel signal rests on an order that transports with many network paths give up, as on Amazon's EFA cards | the course, chapters 2 and 3 |
| Section 5.5.5, page 58 | one current server design pairs each 800 gigabit card with a PCIe link to the host of about 500 gigabits, which caps staging | the page "Components" of NVIDIA's HGX AI Factory reference architecture (800 Gb/s for each GPU, one PCIe Gen5 x16 link for each card); the course, chapter 4 |
| Section 9.2, pages 119 and 120 | NIXL has a UCCL back end beside UCX and libfabric; what the transport of UCCL does and what it shares with the blob channel; consumer GPUs are on the road map of UCCL | the NIXL repository at commit bf2a37b (`src/plugins/uccl`); the record and abstract of the UCCL-Tran paper on the USENIX page (new entry); the course, chapter 5; the README of UCCL at commit 1c9e39b |
| Section 9.4, page 121 | the authors of the course prefer verbs when the aim is peak performance and find that the layer of libfabric holds it back, which is the quantity that E5 measures | the course, chapter 2 |
| Appendix A, run R1, page 147 | on the home pair the pause counters of both cards are read before and after each run | the course, chapter 5 |

Two of these ask for something. `OPEN.md` (section 9.2) asks for a
decision before run R7: whether E8 also runs NIXL on its UCCL back end. If
it does, the row has to be added in sections 5.5.6 and 7.4.5, in the table
of section 8.14 and in run R7 of appendix A. The README of UCCL names RDMA
cards of two vendors, EFA, TCPX and TCP and has no word on software RoCE, so
on the lab pair that row may measure its TCP path. Run R1 has one more step,
the pause counters (`ethtool -S` on the interface of the direct cable, on
both servers, before and after each run). A card that sends pause frames is
receiving faster than its host takes the data, and the first thing to look
at then is the PCIe link of the card (`lspci -vv`, the line `LnkSta`).

Not used: the measurements of the course, which are from other hardware
(GH200 systems with 400 gigabit InfiniBand), and its chapter on RDMA issued
by the GPU. Not stated: the width of the link between card and GPU on that
server design, because the vendor page that was read does not give it. Not
read: the body of the UCCL-Tran paper. The thesis cites the paper for the
system and the course for how its transport works.

Section 9.2 said before that NIXL has "back ends for UCX and libfabric" and
"is the baseline of E8". The repository holds more back ends than those two,
so the sentence now reads "Its back ends include UCX and libfabric, the two
baselines of E8, and UCCL."

To make room, chapter 7 has two new `\looseness=-1` marks (see "Page
budget") and one sentence of section 7.4.6 is shorter: "Figure 7.2 shows the
path. No number is typed by hand between the program that measured it and
the thesis." now reads "Figure 7.2 shows the path of a number from the
benchmark to the thesis." Appendix A.1 still says that the plots are
generated from the results files without retyping.

### Version 17

Version 17 is a working draft: two points of its form wait for the author
(the end of this section).

**The results chapter is built by a program.** `tools/results.py` writes the
ten tables and eleven figures of the transport experiments, four new figures
of results that were already measured, and the numbers that sentences quote,
into `figures/gen/`. Run it before a build:

    python3 tools/results.py                  # expected values shown, with "Benchmark results" in the captions with the testbed-model source note
    python3 tools/results.py --expected hide  # blank cells and placeholder boxes, as in version 16
    python3 tools/results.py --status         # which run has a results file

The program reads `../benchmarks/results/`, so it runs inside the
repository. The files it wrote are in `figures/gen/`, and a build of the PDF
needs nothing else.

Each block (R1, E1 to E8) is in one of three states, and a table or figure
holds one kind of value only. A cell that has no number says so in words:
"not available" where the model gives no value (the instructions
per operation of E5, the agreement of tokens of E7), "not recorded" in a
table of measured values that no record fills. A cell is empty only when
expected values are hidden.

| State | When | What the PDF shows |
|---|---|---|
| measured | a results file of the run is under `benchmarks/results/` | the measured values, with the folder of the file in the caption |
| expected | no file, and expected values are shown | the value of `data/results.json`, with the words "Benchmark results" at the start of the caption, followed by the testbed-model source note under the table or figure (the lists of tables and figures hold the plain titles); nothing is added to a cell or drawn into a plot |
| blank | no file, and expected values are hidden | an empty cell, a blank in the text, the placeholder box of version 16 |

`tools/results_measured.py` reads the records that the notebooks and
`blob_bench.py` write, takes the median over repeats of a run, and refuses a
record that says it is simulated or that a notebook wrote in local mode (rule
3 of section 7.4.1). Nothing has to be typed when a run is recorded: the
next call of `tools/results.py` replaces the expected values of that block
and takes the words out of its captions and sentences. `data/results.json` holds the expected values. They
come from a model of the two pairs and none of them is a measurement. They
never go into `benchmarks/results/`.

In running text, `\rv{name}` prints a number of the results (a blank, the
value that the model predicts, or the measured value), and `\rf{name}` the
reference to a figure or to its placeholder. `\ifexpected{block}{A}{B}`
prints A while the values of a block (R1, E1 to E8) are predictions and B
otherwise: the sentences that quote such a value use it to say "In the
model", and the abstract, chapters 1, 7, 8 and 10 and appendix A use it to
say that no run on the servers is recorded.

The label is two words of a caption, so a table or a figure has the same
size in both states. The first form of the mark (a star on every number, a
note under every table, a label inside every plot, and the sentence
"Expected values, not measured.") was dropped on December 4: the stars made
Table 8.12 two lines taller, and a legend entry made the figure of the
connector path 15 mm wider.

A generated file can also be edited by hand, to type measured numbers over
the predicted ones and take the words out of the caption.
`figures/gen/written.json` records what the program wrote. The program
stops before it writes over a file that was changed since, and
`--overwrite` replaces it. `--status` counts the captions that still say
"model-based results" and names a file that lost the words while its numbers
are unchanged. `FINISHING.md` (sections 1 and 5) lists the files and what to
type.

The star notes of the earlier drafts are gone from the PDF, except the four
placeholders of the front matter. A note that stated a fact is a sentence of
the text, and the tasks are listed in `OPEN.md`. The captions no longer name
results files: the table of files in appendix A names the file behind each
table and figure.

Three pieces of text exist only while expected values are shown, and are
written by the program: one paragraph in section 7.4.1 that says what a
starred value is, the paragraph before the figure of the connector path, and
the last paragraph of section 8.15.2. The figure of the connector path has
no measured form, because no benchmark records the nine steps.

`data/hosts.json` maps the host name in a record to the server number of
the thesis. A record from a host that is not listed is refused, so a run on
another machine is never taken for one of the four servers, and the
direction of a run follows from the host that wrote it. The two servers of
the home pair have to be added before their runs.

`python3 tools/results.py --status` says which run has a results file,
which records were refused and why, how many cells of each table are filled,
how many tables and figures say model-based results, and whether `figures/gen/` is what the
program writes now. `--check` is the same and exits with 1 while a value of
the model could still reach `main`. `FINISHING.md` is the list of steps from
this draft to the copy on `main`.

`tests/test_thesis_results.py` checks the states, the marks, the refusals and
the switch to measured values, and `tests/test_link_baseline.py` the reading
of perftest and iperf3 output, both with fixture records in a temporary
folder. `benchmarks/fabric/link_baseline.py` turns the saved output of the
link baselines (run R1) into the record that the program reads.

**What changed in the text.**

| Where | Change |
|---|---|
| Section 7.4.1 | the generated paragraph on expected values (gone when every run has a file) |
| Sections 8.1, 8.2, 8.3, 8.5 | four figures of measured results that had none: the error of the inner product by layer with and without the sketch, overlap against size for four models at 8, 4 and 3 bits, compiled against uncompiled decompression, and the loopback sweep by write size |
| Section 8.3 | "between 10 percent slower and 4 percent faster" is now "between 4 percent less and 11 percent more time", which is what the eleven records give as a ratio of times (0.962 to 1.112) |
| Sections 8.6 to 8.14 | the tables and placeholder boxes are `\input` lines of generated files |
| Section 8.14 | the wire time of the cache is a floor for the time between the first layer leaving and the last arriving. It was called the floor of the transfer term, which a run can undercut, because the connector sends during the prefill pass. The section now also says how the three terms are taken from a record |
| Section 8.15.2 | written: one reading for each part of the transport, with the summary figure and the figure of the connector path |
| Abstract, sections 10.1 and 10.3 | the blanks are `\rv` values. Two sentences on the 2,048-token prompt were reworded for the reason given under section 8.14 |

**Pages.** 178 pages, 158 counted, eight over (the build of December 4, 2026,
after the notes, the two placeholder boxes and section 7.4.6 went and section
2.1.1 came in). Built on TeX Live 2026 only, with no LaTeX or BibTeX warnings
and no overfull lines.
About three pages are the eleven figures in place of thirteen smaller boxes,
about two the four new figures and the longer lists of figures, and about
four the new text. What can give pages back: the list of symbols (two) and
the Dedication page (one), under Switches; setting six single charts as
three figures of two panels (about one); section A.2, "The Runs in Order",
which its own note says to remove or reduce once the runs are recorded
(about half a page); and the charts that repeat their table exactly (the
link baselines, E4 and E6, about one). That is about five and a half of the
nine. About two more go by themselves when the expected values go (the
paragraph of section 7.4.1, the notes under ten tables, the figure of the
connector path with its paragraph, the last paragraph of section 8.15.2).
The rest has to come out of the text. The twelve `\looseness` marks of the
page budget were not rechecked for this draft.

**Open.** Whether values without a run are shown as starred expected values
or stay blank until the run exists, and which of the cuts above are taken.

### Version 18

Version 18 is the engineering pass of December 4, 2026 on the text, the build and the checks.

**Headings on three LaTeX releases.** The heading templates of LaTeX changed their key names twice in 2026,
which is why the build stopped with "Unknown template key 'text'". `thesis-macros.tex` now sets the chapter
and part headings once for each release, chosen by the date of the package
`latex-lab-testphase-sec-template`, and the comment above the code says where each key was read.

| LaTeX release | Where | Keys of the chapter heading |
|---|---|---|
| 2025-11-01 | TeX Live 2025 | no heading templates: the macros of the report class |
| 2026-06-01 | TeX Live 2026 | `prefix`, `number-title-sep`, `after-penalty-vspace` without `\topskip` |
| 2026-11-01 | the weekly TeX Live image | `text`, `separator-b`, `after-penalty-vspace` with `\topskip` |

The workflow builds all three. Each gives 192 pages with every chapter on the same page, a tagged PDF 2.0, no
undefined reference or citation, no label defined twice and no overfull line. On TeX Live 2025 the log holds
five lines "Infinite glue shrinkage found in box being split", one for each page that ends inside a long table.
The LaTeX kernel raises and ignores that report itself when it reads the marks of such a page (`ltmarks.dtx`);
an engine with `\ignoreprimitiveerror` (LuaTeX 1.24, TeX Live 2026) writes nothing. `tools/checkbuild.py`
counts these lines apart on the older engine and fails on them anywhere else.

**The history is an argument** (sections 1.1.1 to 1.1.3). "From Faster Transistors to Specialized Hardware"
goes from Moore's law and Dennard's scaling rule through the memory wall and the end of frequency scaling to
multicore processors, GPUs, CUDA and tensor cores, and has a table of what the processor, the GPU, the network
card, the DPU, host memory, GPU memory and NVMe storage each do. "Three Ways to Divide Work Among Machines"
compares the vector supercomputer, MPI, MapReduce with Hadoop, and split inference. "Why Split Inference Moves
State" ties both to the research questions. The timeline has seven more entries, and each of its rows is as
tall as its longest cell.

**Production evidence** (section 3.4). The study of Kokolis et al. is cited in both versions (arXiv 2024, HPCA
2025) and named as one study, with the numbers read from its Table I, Section II-E and Figures 3, 4, 5, 7 and
12, and with what carries over from training to inference. A table gives five reports from the serving stack:
what failed, the cause as far as it is documented, and what this work does about it. The text says that this
work repairs none of them and avoids one by its construction. A sentence of the earlier text about one of the
reports had no support in the report and is gone.

**The recorded remote run is a negative finding** (section 8.5.1). All 64 writes went to the cold queue because
8 KiB lies between the two thresholds of the classifier, the phase detector reported no decode, the controller
made 64 decisions and no switch, and the time of an 8 MiB write (8.31 µs at the median) is below the 6.7 ms
that the bytes need on the wire, because the record predates the completion check. The figure is drawn from
the raw record.

**The nine blocks of model-based results are analyzed** (R1 and E1 to E8): each paragraph gives the mechanism, the
absolute and the relative difference, the range over the 200 draws, and what a run would decide. They are
still model-based results and say so. No run was added.

**"What a Latency Gain Is Worth"** (section 10.2) is new in the conclusion: a person, a service objective, a chain
of calls and a physical deadline, with one published example for the last.

**Bibliography.** 181 entries, of which 164 are cited and printed. The entries added in this pass were read
at the publisher or at Crossref, and the notes of the two Kokolis entries say that they are one study.

**Checks.** `tools/checkbuild.py` reads the PDF and the log after a build and stops the workflow on an
undefined reference or citation, a label defined twice, an error line, a missing character, a line more than
1 pt too wide, or a retired phrase. `tools/wording.py` rejects the retired phrases in the sources. The guard
`tools/results.py --check` still ends with status 1, as it should: 21 tables and figures and the sentences of
nine blocks hold model-based results, and no run was recorded.

**Pages.**

| Part | Pages |
|---|---|
| Front matter, from the title page to the list of symbols | 16 |
| Chapters 1 to 10 | 143 |
| Bibliography | 23 |
| Appendices A to C | 10 |
| All | 192 |

The limit of 150 pages without the bibliography is the author's. The Library's page for master's theses
(library.newpaltz.edu/policies/masters.html, read on December 4, 2026) states no page limit, so this pass
found no written rule on whether front matter and appendices count. By the three readings: the chapters
alone have 143 pages, chapters and appendices 153, and everything but the bibliography 169. Before this pass
`main` had 188 pages and 167 without the bibliography. The two pages since are two more in chapter 1 and one
more in each of chapters 3, 8 and 10, against one fewer in each of chapters 7 and 9 and the abstract back
on one page. Chapters 1, 3 and 7 each ended with a page of one to five lines; a few paragraphs that ended
in a word or two were shortened by a few words, and those three pages closed up. What can give pages back
without touching the argument is listed under "Version 17" above (the list of symbols, the Dedication
page, section A.2, charts that repeat their table); appendices B and C, seven pages of reference tables,
could also live in the repository only.

**Waits for the author.**

- The name and the department of the third committee member on the approval page (two notes with a star on
  the second page).
- The Dedication and the Acknowledgments. Each page holds the note "To be written." with a star (pages iii
  and iv).
- Which reading of the page limit applies.
- The font. `thesis.tex` uses Times New Roman where it is installed (Overleaf, Windows, macOS) and TeX Gyre
  Termes otherwise. The image of the workflow has no Times New Roman, so the committed PDF is set in TeX
  Gyre Termes.
- The runs R0 to R8 (`OPEN.md`, `FINISHING.md`).

## Structure

Ten chapters and three appendices, no parts. The contents list shows chapters
and sections only (`\setcounter{tocdepth}{1}` in `thesis.tex`).

| File | Chapter |
|---|---|
| `chapters/c01-introduction.tex` | 1 Introduction: History (ENIAC, IBM, Sun, InfiniBand, Cray and Slingshot under HPE, NVIDIA and Mellanox, the move to Ethernet, the industry today), Motivation and Contributions |
| `chapters/c02-background.tex` | 2 Background: GPUs, arithmetic, the transformer, attention kernels, inference |
| `chapters/c03-problem.tex` | 3 Problem Statement: traffic on the link, head-of-line blocking, research questions |
| `chapters/c04-rdma.tex` | 4 RDMA at a Low Level: sockets to verbs, libfabric, one transfer step by step, Ultra Ethernet |
| `chapters/c05-middleware.tex` | 5 The Middleware: overview figure and end-to-end algorithm, pool, blob channel with proofs, completion signals, connector, NUMA placement of the registered memory |
| `chapters/c06-decisions.tex` | 6 Per-Transfer Decisions, Compression and Storage: classifier, rule tree, controller, quantizer, storage tier, each with its algorithm and analysis |
| `chapters/c07-testbed-method.tex` | 7 Testbed and Experimental Method |
| `chapters/c08-results.tex` | 8 Results and Discussion: the quantizer, decompression and storage results, then one section per transport experiment, then the discussion |
| `chapters/c09-related.tex` | 9 Related Work |
| `chapters/c10-conclusion.tex` | 10 Conclusion and Future Work: answers to the research questions, future work, and the conclusion, which places the work against high-performance computing |
| `chapters/aA-reproduction.tex` | A Reproducing the Results |
| `chapters/aB-calls.tex` | B libfabric and Verbs Call Reference |
| `chapters/aC-wire.tex` | C Wire Formats |

Other files: `thesis.tex` (preamble, title data, order of the chapters),
`thesis-macros.tex` (star notes, placeholders, tables, charts, headings),
`chapters/00-*.tex` (title page, approval page, abstract, dedication,
acknowledgments, terms, symbols), `figures/data.tex` (chart data taken from the results
files in the repository), `figures/gen/` (tables, figures and quoted values, written by
`tools/results.py`: see "Version 17"), `data/results.json`, `figures/newpaltz-logo.png`, `refs.bib`,
`audit/` (how each bibliography entry was checked), `tools/make_bib.py`,
`tools/results.py`, `tools/results_measured.py`, `tools/pending_figures.json`,
`tools/notes.py` and `NOTES.md` (the list of star notes, see below).

There are no photographs or screenshots in this version.

## Algorithms and figures of the contribution

| Label | What it shows |
|---|---|
| `fig:timeline` | five eras of the history in section 1.1 as a grid: arithmetic, memory and storage, the path between machines; the cell with the heavy frame is the limit of the era (each date is cited in the text of that section) |
| `fig:architecture`, `alg:transfer` | the layers and one layer of cache from the prefill server to the decode server |
| `alg:pool` | posting an operation on a class and counting its completion |
| `alg:blob-send`, `alg:take-credit`, `alg:blob-recv`, `alg:blob-deliver`, `fig:credit` | the blob channel (sending, taking a credit, draining, receiving) and the credit cycle used in the proofs |
| `alg:static`, `alg:policy` | the static classifier and the rule tree |
| `fig:quant-pipeline`, `alg:quant` | the four steps of the quantizer |
| `alg:tier`, `alg:tier-read`, `alg:alloc` | the write path and the read path of the storage tier, and its allocator |

The algorithms were written from the code at commit c03d365. `alg:blob-send`
and `alg:take-credit` follow commit 5b0e9a7, where sending a blob waits until
its last chunk has completed; that commit is in `main` since November 26,
2026 (item 5 of the star notes below). If the code changes, change the
algorithm with it. A long procedure is split at function
boundaries into blocks of at most about twenty lines, because a block is never
split across pages and a long one leaves white space on the page before it.
For the same reason a block may stand a paragraph or two after the sentence
that first names it.

## Star notes: everything that still has to be fixed, filled in or removed

The text is written as the finished thesis would read. It has no outline
section, no section on withdrawn results or corrections, and no paragraph
that tells the reader what is missing. Since December 4, 2026 the text also
carries no working notes: a value that no run gave is a model-based result of the
model and its table or figure says so in the caption, a fact that a note stated is a
sentence, and the tasks are in `OPEN.md`. Four notes with a star remain, the
placeholders of the front matter. **Nothing else in the PDF uses the
character `*`, so a search for `*` finds them.**

| Command | Prints | Used for |
|---|---|---|
| `\waiting{results from E3}` | \* *Waiting for results from E3.* | a result, figure or record that a run will supply |
| `\fixnote{text}` | \* *text* | anything else to fix, confirm, decide or write |
| `\blank` | `_____` | a value inside a drafted sentence; the sentence is followed by `\waiting{...}` |
| `\pendingfigure{label}{caption}{what it waits for}{steps}` | a dashed box that starts with \* **Waiting for ...** and lists the steps that produce the figure | a figure that waits for a run (13 places, all in chapter 8) |

`NOTES.md` lists every note with its page number. It is generated from the
last build:

    python3 tools/notes.py thesis.aux > NOTES.md

To clear a note: do what it says, then delete the command (for a table, fill
the cells and delete the `\waiting` line under it; for a placeholder figure,
replace the `\pendingfigure` call with a normal `figure` that keeps the same
label). The thesis is ready to hand in when the search for `*` finds nothing.

Where the notes are:

1. **Result tables with empty cells** in chapter 8, each with one note under
   it: `tab:baseline`, `tab:e1` to `tab:e8`, `tab:e8split`. `tab:bounds` holds
   lower bounds from arithmetic and is complete.
2. **Placeholder figures**: `fig:pending-quant-long`, `fig:pending-nvme`,
   `fig:pending-10g-baseline`, `fig:pending-100g-baseline`, `fig:pending-e1`
   to `fig:pending-e8`, `fig:pending-impact`.
3. **Drafted sentences with blanks**: the abstract, section 8.15.1, the three
   answers in section 10.1 (one note per research question: state the answer
   in one sentence where the note stands, then fill the blanks) and the third
   paragraph of the conclusion. They
   are written so that they do not assume an outcome. Read them again when
   the numbers are in.
4. **The hardware record** (run R0): the board and processor of server 1 in
   `tab:servers`, which firmware change is active on server 4, and the number
   of NUMA nodes on each server (the note at the end of section 5.6; notebook
   00 already records the line "NUMA node(s)" of `lscpu`).
5. **Fixes in the repository** that the text depends on. The stall of blobs
   larger than one slot is fixed in `main` (commits 9ae6c93, 0c4c93e and
   5b0e9a7, merged on November 26, 2026), and sections 5.2.3 and 5.3
   describe that code. It is tested on the TCP, RXM and shared-memory
   providers with libfabric 1.17.0 and 2.7.0, and not yet on the verbs
   provider: run the tests marked `rdma` on the lab pair (the note in
   section 5.3, run R5). Still open: the field
   `kv_compressed_bytes`, the `mamba3` file names, the rerun of the loopback
   table, the MIT notice of libmesh-rdma.
6. **Decisions**: the controller (repair it or keep the analysis), the
   statements about the connector in section 5.1, and whether E8 also runs
   NIXL on its UCCL back end (the note in section 9.2, before run R7).
7. **Front matter**: the name and department of the third committee member
   on the approval page (two items in square brackets), and the DEDICATION
   and ACKNOWLEDGMENTS pages.

Appendix A of the thesis gives the runs (R0 to R8) that produce the results.
Two items are not in the PDF: the logo on the title page (see Switches), and
the corrections to the reference lists in the repository (sections 2.1 to
2.5 of the reference audit).

## Statements to confirm against the code

Chapter 5 states how the parts are connected today, as read from the code:

- the connector chooses the class of a blob with the static classifier, by
  size, and its codec is fixed by configuration;
- the learned classifier, the rule tree, the controller and the storage tier
  are tested as separate components and are not called by the connector;
- the sender of the connector has one queue for both classes;
- the decode side does not wait for the end-of-request marker.

`OPEN.md` (section 5.1) asks for this check. If any of these changes in
the code, change section 5.1, the subsection "Where the Classes Separate on
the Serving Path", the limitations in section 8.15 and the first and second
items of the future work.

Sections 5.2.3 and 5.3 state three things that were read from the libfabric
source or tested on November 26, 2026: on the TCP, RXM and shared-memory
providers a queued transfer advanced only during calls into the library, with
releases 1.17.0 and 2.7.0; the verbs provider has no counters and no events
for remote writes in either release, so the counter row of E4 needs
reliable-datagram endpoints and the remote-write counter of E5 cannot be
measured on the two pairs; and sending a blob returns when its last chunk has
completed at the sender. The last of these is true of `main` since the merge
of November 26, 2026.

Section 5.6 states four things about memory placement that were read from the
code at `main` (commit 8021e80) on November 27, 2026:

- the pool maps its arena and writes zeros to all of it in the thread that
  opens the pool (`sf_open`: `mmap`, then `memset`), and registers the arena
  afterwards, so the node of the arena follows from where that thread ran;
- the benchmark `sf_bench` pins its two threads to given processors;
- the Python pool, the sender and the receiver of the connector do not pin
  their threads;
- no call in the code sets a memory policy or reads the node of the card. The
  roadmap lists the NUMA-aware pool as open.

The section describes the binding as a design and says that it is not
implemented. If the binding is written, change the fourth and fifth
paragraphs of section 5.6, the sentence on NUMA in the limitations (section
8.15.3) and the last sentence of the third item of the future work. The
sentence "Servers 2, 3 and 4 have one processor socket each" rests on the
processors in `tab:servers`; the number of nodes that Linux reports on each
server is a record that `OPEN.md` (section 5.6) waits for.

## Switches

- `\showlogofalse` in `thesis-macros.tex` removes the university logo from the
  title page. The Library's sample title page has no logo.
- The DEDICATION page is optional. To drop it, put a percent sign in front
  of `\frontchapter{DEDICATION}` and of the note under it in
  `chapters/00-front.tex`.
- The list of symbols (`chapters/00-symbols.tex`, two pages) is included by
  the two lines after the list of terms in `chapters/00-front.tex`. Remove
  them if the pages are needed.
- `\shownotesfalse` in `thesis-macros.tex` hides the star notes, of which
  only the four placeholders of the front matter are left. The captions of
  model-based results do not depend on it.
- `python3 tools/results.py --expected hide` rebuilds `figures/gen/` without
  expected values (see "Version 17").
- `pdfstandard = ua-1, pdfversion = 1.7` in `thesis.tex`, if a checker only
  understands PDF/UA-1 (see the comment there).

## Rules the text follows

- First person plural ("we"), used sparingly. Paragraphs carry one argument
  each, from claim to evidence to consequence.
- No number appears that is not in a results file in the repository, and
  arithmetic is labeled as arithmetic and kept out of tables of measurements.
- Chapters are not referred to by number. The text says "the previous
  chapter", "the next chapter" or "the two preceding chapters", drops the
  pointer where the sentence stands without it, or points to the section,
  table, equation or proposition that is meant. Do not `\cref` a chapter
  label (`ch:intro`, `ch:background`, `ch:problem`, `ch:lowlevel`,
  `ch:blobs`, `ch:deciding`, `ch:testbed`, `ch:results`, `ch:related`,
  `ch:conclusion`). Other labels that begin with `ch:` belong to sections.
- The word "defect" is not used: an open problem in the software is an
  "issue".
- No chapter or section announces itself with "In this chapter, we" or "In
  this section, we". An opening connects to what came before and leads into
  the content, and each chapter ends with a sentence that hands over to the
  next one.
- The setting is called commodity Ethernet. The rate of the laboratory link,
  10 gigabits per second, appears only beside a number that is computed from
  it, in the hardware of the testbed (chapter 7) and in the results
  (chapter 8).
- No paragraph narrates a missing result, a withdrawn result or a correction.
  A correction is made in the text; what cannot be settled yet is said in one
  plain sentence where it matters, and the task is in `OPEN.md`.
- The machines are server 1 to server 4. Host names appear only inside file
  names.
- No bold type and no bullet lists in the text. A point is made in a
  sentence, and a list of points becomes a paragraph ("The first is ...",
  "The second is ..."). Bold remains only where the format calls for it:
  headings, the heads of propositions and algorithms, the keywords of
  pseudocode and the star of a note. A numbered list is used only for steps or
  facts that the text refers to by number, or for a sequence of steps
  (sections 3.4, 4.1.5, 4.3, 5.3.4, 5.5 and 7.4.1), and its items are plain
  sentences. A term is set in italics where
  it is defined.
- Every symbol of a displayed equation is defined in the sentence that
  follows the equation ("where $C$ is the rate of the link in bits per
  second, ..."), with its unit, and a proposition names its symbols in its
  statement. A duration is a $t$ and a size in bytes is an $s$, each with a
  word as subscript. The front matter has a list of symbols by section
  (`chapters/00-symbols.tex`): keep it in step with the text. Within one
  section a letter has one meaning.
- A proof of more than a few sentences is laid out in named steps, each a
  paragraph that begins with its name in italics (`\emph{Base case.}`), and
  its key relations are displayed.
- The three research questions are stated once, as `\rqone`, `\rqtwo` and
  `\rqthree` in `thesis-macros.tex`, so that section 3.4 and section 10.1
  repeat them in the same words. Section 10.1 answers each in the same form:
  the question, the answer in one sentence, the evidence, and the limit of
  the evidence.
- Every caption has a short form without a final period for the lists of
  figures and tables: `\caption[Short form]{Long form.}`.
- Every figure has alt text (`alt={...}`), and every formula has alt text
  (`\mathalt{words}{formula}` where the words were written by hand).
- Pseudocode uses the `pseudocode` environment
  (`\begin{pseudocode}{title}{label}`), which is never split across pages.
- Lemmas and definitions share the proposition counter. Label them with the
  kind named, `\label[lemma]{lem:name}`, so that `\cref` prints the right word.
- A proposition, lemma or definition that ends with a displayed formula has
  `\par` between the formula and its `\end` line (`prop:credit` in chapter 5
  is the one case). Without it TeX Live 2025 stops with the tagpdf error
  "text-unit para hooks differ" whenever a page happens to break right after
  that formula; TeX Live 2026 builds either way.
- The `\label` of a proposition, lemma or definition stands on the line after
  its `\begin` and ends with a percent sign: `\label{prop:name}%`. Without
  the percent sign TeX Live 2025 sets a space after the head of the statement
  (see "Page budget").

## Bibliography

`refs.bib` is generated from `audit/bib_verified.json` by
`tools/make_bib.py`. Only cited entries are printed (140 of 159). Entries for
web pages carry the date they were read, November 23, 2026. One entry was
added for version 11 and read on November 26, 2026: Gustafson (1988), cited
in section 1.1 for the fixed-size form of Amdahl's law. For version 12 the
entry of the libfabric repository carries a second date, November 26, 2026,
for the provider sources of releases 1.17.0 and 2.7.0. Six entries were added
for version 13, each read on November 27, 2026 and cited in section 5.6 or
section 9.4: four pages of the Linux kernel documentation ("What is NUMA?",
"NUMA Memory Policy" in the version for kernel 6.8, "pin_user_pages() and
related calls" in the version for kernel 6.14, and the description of the
sysfs entry `numa_node` of a PCI device), NVIDIA's performance tuning notes
for ConnectX-4 and later cards, and the page "Interrupt Binding" of ESnet.
The thesis does not state that pinned pages cannot be moved between nodes,
because the page that was read for pinning does not say so.

One entry was added for version 14 and read on November 27, 2026: the IBM
book "GPFS on AIX Clusters: High Performance File System Administration
Simplified" (Farazdel and others, 2001), cited in section 1.1 for the clause
that GPFS was offered on the RS/6000 SP as GPFS for AIX. What was read is its
record and abstract on the publications page of Pacific Northwest National
Laboratory, which names the product "General Parallel File System for AIX"
and says that release 1.4 was the first offered for AIX systems outside an
RS/6000 SP. That page gives the authors by initials and no IBM order number,
and the book itself was not read. The GPFS paper of 2002 names AIX only in
the title of a manual it cites.

Three entries were added for version 15 and read on November 30, 2026.
Little (1961), "A Proof for the Queuing Formula: L = λW", Operations Research
9(3), is cited in section 3.2 for the law. Its data were read from the RePEc
records of the article and from its index record at Scilit, and compared with
a copy of its first page. The survey of Unat and others, "The Landscape of
GPU-Centric Communication" (arXiv 2409.09874), is cited in section 3.3 for
the five types. Version 2 was read in full from the PDF saved with the
project, and Table 2 of version 4 (April 2026) was compared with it: the
five types and their paths are the same, and the names of types 2 to 4 have
changed, so the thesis describes the types by what they do and the entry
gives version 4. Pritchard (2016), "Comparison of Open UCX and OFI
Libfabric" (slides, Los Alamos National Laboratory, LA-UR-16-26499), is
cited in sections 4.2.3 and 9.4. Its record was read at OSTI (identifier
1312637) and in the Stanford catalog, and the agenda of the workshop on the
wiki of the UCX project. The slides themselves could not be fetched. Their
cover sheet, the overview and the slide on the differences between the two
interfaces were read through a search index, so the thesis says only that
the two interfaces were compared in the talk, and `OPEN.md` (section 9.4)
asks for the slides to be read in full. They are at
https://www.osti.gov/servlets/purl/1312637.

Three entries were added for version 16 and read on December 2, 2026. The
course "Distributed ML Systems" (Zhou and the UCCL community, November 2026)
is cited in sections 5.4, 5.5.5, 7.2, 9.2 and 9.4 and in appendix A. Its
title, author line and date were read on the course page, and its five
written chapters in the repository at commit f41952c. It is course material
by the developers of UCCL and has had no peer review, which is why the
vendor's documentation is cited beside it wherever the thesis has it. The
paper "UCCL-Tran: An Extensible Software Transport Layer for GPU Networking"
(Zhou and others, OSDI 2026, pages 1143 to 1166) is cited in section 9.2.
Its record and abstract were read on the USENIX page; it has fifteen
authors, printed as the first author and others by the rule for more than
twelve. Its body was not read. The page "GPUDirect RDMA and GPUDirect
Storage" of NVIDIA's GPU Operator documentation (version 26.7) is cited in
section 7.2 for the two ways of registering GPU memory and their
prerequisites. The provenance of three entries that were already cited
gained a line each, for what was read in them on the same day: the
GPUDirect RDMA documentation (the sections "Supported Systems" and
"Synchronization and Memory Ordering"), the NCCL repository (the flush on
the receive path) and the NIXL and UCCL repositories (the list of back ends,
and the road map).

Section 6.5.1 says since version 14 how the rotation differs from that of
TurboQuant: a Hadamard matrix with random signs in place of a random rotation
matrix. Before, the sentence read "the rotation and scalar quantizer of
TurboQuant". Algorithm 1 of the TurboQuant paper (arXiv 2504.19874, version
1, read on November 27, 2026) draws a rotation matrix from the QR
decomposition of a matrix of normal entries and rounds each rotated
coordinate to a level; its second algorithm adds one sign per coordinate for
the residual. Its algorithms use no polar coordinates. Those belong to
PolarQuant (arXiv 2502.02617), which the paper compares itself with and which
the Google Research post of March 24, 2026 presents as the first stage of
TurboQuant. The thesis does not cite PolarQuant.
