# From model-based results to measured values

This file was written for the branch `thesis-v17-draft`, which was merged into `main` on December 4, 2026, so
`main` now holds what the file describes: every table of the transport experiments is filled and every chart
is drawn, a table or figure whose values have no run behind them says "model-based results" in the first
words of its caption, and a sentence that quotes such a value says "In the model". This file is the list of
steps that replaces those values with measured ones and cleans up. Section 8 describes the merge that has
been made and is kept for the record. Delete the file when the last run is recorded.

## 1. The one rule

A table or figure either holds measured values, or its caption starts with the name of the block and the words
model-based results ("E3, model-based results: ..."). Nothing else marks it: there are no stars on the numbers, no notes
under the tables and no labels inside the plots, so a table or a figure has the same size in both states. The
words leave a caption when the numbers under it are numbers you measured. There are two ways to get there, and
you can use one for some tables and the other for the rest.

**The program writes it.** The record of the run is in `benchmarks/results/`, and

    python3 thesis/tools/results.py

writes `thesis/figures/gen/` from the records (tables, figures, and the numbers that sentences quote). The
measured values take the place of the estimates of that experiment, its captions lose the words, and the
sentences that quote it lose "In the model". Sections 3 and 4 follow this way.

**You type it.** In the file under `thesis/figures/gen/` you type the measured numbers over the estimates
and take the words "model-based results" out of the caption. Section 5 starts with the list of files. Once you
have edited a generated file, the program leaves it as it is: it stops before it writes anything and names the
file.

A value that no run gave is taken away with `--expected hide`, or by removing `thesis/data/results.json`:
the cell is then blank and the figure a placeholder box, as in draft 16.

To see where things stand at any time:

    python3 thesis/tools/results.py --status

It lists, for every run, whether a record exists, which records were refused and why, how many tables and
figures still say model-based results, which files you edited by hand, and at the end whether the branch
is ready to merge.

## 2. Once, before the runs

On every server and on the machine where you build the PDF:

    git fetch origin && git checkout thesis-v17-draft && git pull

Then:

1. **Name the servers.** `thesis/data/hosts.json` maps the host name that a record carries to the server
   number of the thesis. Servers 1 and 2 are in it. Add one line each for servers 3 and 4 (`hostname` on each
   gives the name):

       "<host name of server 3>": 3,
       "<host name of server 4>": 4

   A record from a host that is not listed is refused, so a run on a desktop is never taken for a server.
2. **Build and test on both servers of a pair, from one commit:**

       make -C middleware/libscuffedfabric clean all && make -C middleware/libscuffedverbs clean all
       python3 -m pytest -q

3. **The client side decides the direction.** The tables of the lab pair show server 1 as the client and
   those of the home pair server 3. Run the notebooks there, with the other server as `PEER`.

## 3. The runs

After every run: commit the record and push, so that the machine with TeX can pull it.

    git add benchmarks/results/<folder>/ && git commit -m "results: <run> on server <n>" && git push origin thesis-v17-draft

A repeat of a notebook run keeps the earlier file and writes a second one with the time in its name. The
program takes the median over the repeats, so five repeats are five files.

| Run | Where | How | Record that appears | Fills |
|---|---|---|---|---|
| R0 | all four servers | notebook `00_environment_check`, `MODE = "cluster"` | `benchmarks/results/env/<host>_environment.json` | Table 7.1 and three notes, by hand (section 5) |
| R1 | both pairs | perftest and iperf3 by hand, then `link_baseline.py` (below) | `benchmarks/results/links/<host>_link_baseline.json` | Table 8.4, the figure of the link baselines, two rows of the summary figure |
| R2 | lab pair, then home pair | notebooks `03`, `01`, `02` in cluster mode (below) | `benchmarks/results/fabric/<host>_libfabric_vs_libibverbs.json`, `_hol_blocking.json`, `_completion_signaling.json` | E1, E2, E4 (notebook 03), E3 (01), E5 (02) |
| R5 | lab pair | the tests marked `rdma`, then `blob_bench.py` (below) | `benchmarks/results/fabric/<host>_blob_<transport>_<n>.json` | E6 |
| R6 | server 1 | notebook `08_local_gpu`, `MODE = "gpu"` | `benchmarks/results/local_gpu/<host>_local_gpu.json` | E7 |
| R7 | lab pair, from server 1 | notebook `06_vllm_disagg_ttft`, `MODE = "cluster"` | `benchmarks/results/vllm_disagg/<host>_ttft_<setup>.json`, one per setup | E8, the summary figure |
| R3, R4 | server 2; one GPU | notebooks `07` and `05` (or `08`) | `benchmarks/results/storage_tier/`, `scuffedquant/` | two charts that sections 8.1 and 8.4 name as future work (section 6) |

### R1: link baselines

The links are measured with the stock tools and the output of every run is saved. Put all of it in
`benchmarks/results/links/raw/`. The file names tell the program what a file is:

    <link>_bw_<n>.txt     ib_write_bw       <link> is rxe1500 or rxe9000 on the lab pair (the MTU of the
    <link>_lat_<n>.txt    ib_write_lat      interface under rxe0) and 3to4 or 4to3 on the home pair
    tcp_iperf_<n>.json    iperf3 -J         (client to server). <n> counts the repeats: 1 to 5.

On the lab pair, with the server side started first on server 2 (same options, without the address), on
server 1:

    mkdir -p benchmarks/results/links/raw && cd benchmarks/results/links/raw
    ( echo '$ ib_write_bw -d rxe0 -D 10 --cpu_util --report_gbits <address of server 2>'
      ib_write_bw -d rxe0 -D 10 --cpu_util --report_gbits <address of server 2> ) | tee rxe9000_bw_1.txt
    ( echo '$ ib_write_lat -d rxe0 -s 64 -n 100000 <address of server 2>'
      ib_write_lat -d rxe0 -s 64 -n 100000 <address of server 2> ) | tee rxe9000_lat_1.txt
    iperf3 -c <address of server 2> -t 10 -J > tcp_iperf_1.json        # iperf3 -s on server 2

`-D 10 --cpu_util` gives the processor load of the sender, which the table has a column for. The latency run
has no `-D`: perftest prints the percentiles only for a run of a fixed number of iterations. Save the output
of the client. Repeat at MTU 1500 (`rxe1500_...`), and on the home pair with the ConnectX device in both
directions (`3to4_...` from server 3, `4to3_...` from server 4). Other saved output (ethtool, lspci, the pause
counters) can lie in the same folder under any other name.

Then, from the root of the repository on the server that holds the folder:

    python3 benchmarks/fabric/link_baseline.py benchmarks/results/links/raw
    git add benchmarks/results/links && git commit -m "results: link baselines (R1)" && git push origin thesis-v17-draft

It prints one line per link and names every file it could not read.

### R2: E1 to E5

In the first code cell of notebooks `03_libfabric_vs_libibverbs`, `01_hol_blocking` and
`02_completion_signaling` set:

    MODE = "cluster"
    PEER = "<ssh name of the other server>"
    PEER_IP = "<its address on the direct cable>"
    DOMAIN = "rxe0"                 # home pair: the ConnectX device, see ibv_devinfo
    HOT_CPU = <a core away from the network interrupts>
    COLD_CPU = <another core>       # notebook 01

and run all cells. For E5 the performance counters must be open to the user
(`sudo sysctl kernel.perf_event_paranoid=1`), or the column of instructions per operation stays empty. In
notebook 01 the rows with one endpoint are the slow ones; `ONE_EP_ITERS = 2000` shortens them. A pair of
benchmark processes may take an hour before the notebook gives up (`RUN_TIMEOUT_S`).

### R5: E6

Both servers on this commit, libraries rebuilt (section 2), then on either server:

    python3 -m pytest -q -m rdma
    python3 benchmarks/fabric/blob_multichunk_check.py --provider verbs --addr <address> --repeat 5

If both pass, three transports, five repeats each. Server 2 first, then server 1:

    # server 2                                                  # server 1
    python3 benchmarks/fabric/blob_bench.py --role server \     python3 benchmarks/fabric/blob_bench.py --role client --host <address of server 2> \
        --transport fabric --provider verbs --port 31700            --transport fabric --provider verbs --port 31700 \
                                                                    --out benchmarks/results/fabric/$(hostname)_blob_verbs_1.json

and the same with `--transport fabric --provider tcp` (`..._blob_fabric-tcp_1.json`) and with
`--transport tcp` (`..._blob_tcp_1.json`). The program tells the three apart by what the record says, so the
file name is free. If the verbs provider does not pick the device by itself, add `--domain rxe0` on both sides.

### R6: E7

On server 1: `bash scripts/local_gpu/setup_gpu_env.sh` (with `--nixl` for the row of the engine's connector),
then notebook `08_local_gpu` with `MODE = "gpu"` (and `NIXL_BACKENDS = "UCX"` for that row). The table and the figure show server 1.
To show another server, change `E7_SERVER` in `thesis/tools/results.py`.

### R7: E8

On server 1, notebook `06_vllm_disagg_ttft` with `MODE = "cluster"`. It prints the commands that start each
setup; start the decode side on server 2 first. The sweep writes one record per setup: `single`,
`scuffed-fabric-verbs`, `scuffed-tcp`, `nixl`, `nixl-libfabric`. A setup that does not start leaves its row
empty, and the table then says so.

## 4. After each run, on the machine with TeX

    git pull
    python3 thesis/tools/results.py              # rewrites thesis/figures/gen from the records
    python3 thesis/tools/results.py --status     # the run shows "measured"; nothing refused
    ( cd thesis && latexmk -lualatex thesis.tex && python3 tools/notes.py thesis.aux > NOTES.md )
    git add -A thesis && git commit -m "thesis: results of <run>" && git push origin thesis-v17-draft

The program needs the repository (it reads `../benchmarks/results/`). If you write on Overleaf, run it in the
clone and upload `thesis/figures/gen/` afterwards.

Then read the section of that run in the PDF. If `--status` lists a record as refused, the reason is beside
it: a record written in local mode is a smoke test, a host is missing in `hosts.json`, or the run was made on
the wrong pair. If a table of a recorded run has empty cells, the note under the table names the rows or the
columns that no record fills.

## 5. Where the values are, and what you write by hand

### Typing the measured numbers yourself: which file holds which number

Nothing in this part needs the program.

| In the PDF | File under `thesis/figures/gen/` |
|---|---|
| Table 8.4 (link baselines) | `tab-baseline.tex` |
| Tables 8.6 to 8.10 (E1 to E5) | `tab-e1.tex` to `tab-e5.tex` |
| Table 8.11 (E6) and Table 8.12 (E7) | `tab-e6.tex`, `tab-e7.tex` |
| Tables 8.13 and 8.14 (E8) | `tab-e8.tex`, `tab-e8split.tex` |
| Figure 8.9 (link baselines) | `fig-baseline.tex` |
| Figures 8.10 to 8.16 (E1 to E7) | `fig-e1.tex` to `fig-e7.tex` |
| Figure 8.17 (E8) | `fig-e8pair.tex` |
| Table 8.15 and Figure 8.18 (the hardware of the two pairs; no run fills them) | `tab-pairhw.tex`, `fig-pairhw.tex` |
| Table 8.16 and Figures 8.19 to 8.21 (the two pairs side by side) | `tab-pairs.tex`, `fig-pairs.tex`, `fig-pairttft.tex`, `fig-paireff.tex` |
| The paragraph before each of Figures 8.19 to 8.21 | `read-pairs.tex`, `read-pairttft.tex`, `read-paireff.tex` |
| Table 8.17 and Figure 8.22 (each comparison before and after, on both pairs) | `tab-speedup.tex`, `fig-speedup.tex` |
| The paragraph that reads Table 8.17 and Figure 8.22 | `read-speedup.tex` |
| Figure 8.23 (summary) and Figure 8.24 (connector path) | `fig-summary.tex`, `fig-path.tex` |
| Numbers in sentences (abstract, sections 8.16, 10.1 and 10.3) | `values.tex`, one line for each number |
| The paragraph after Figure 8.24 | `impact-reading.tex` |

`fig-e8.tex` and `fig-e8terms.tex` are drawn for the slides and are not part of the thesis.

A table. In each row, type the measured number over the estimate. A thousands separator is written
`1{,}225`. Where a cell says `not available`, type the number over the words. When every number of the table
is measured, take the words out of the line that starts with `\caption[`: `E3, model-based results:` becomes
`E3:` in the braces. The square brackets hold the entry of the list of tables, which has no such words.

A chart. Each line or group of bars is one `\addplot` line with a list `coordinates {(x,y) (x,y) ...}`. Type
the measured value in place of the value of each point (the second entry for a line chart, the first for a
chart with horizontal bars). A bar chart also prints the number beside the bar, in square brackets behind the
point, as in `(274,{On the wire}) [274]`: change both. Make the same change in the numbers of the
`alt={...}` text at the top of the file, which a screen reader reads in place of the chart. When every value
of the chart is measured, take the words out of the `\caption[` line in both places, and delete the sentence
`All values in this chart are model-based results from the testbed model, not measurements.` at the end of the alt
text.

A number in a sentence. In `values.tex` each number has a line such as
`\expandafter\def\csname rv@e3-two\endcsname{77.3}% E3`. The letters behind the percent sign name the block
of the value. Type the number. Some of these lines hold a number that follows from others (a factor, a
percentage, a difference), and the summary figure plots ratios of the same kind: work them out from your
numbers. When every number of a block is measured, change the line of that block that ends in `\rvpickfirst`
(for E3: `\expandafter\let\csname rvif@E3\endcsname\rvpickfirst`) to end in `\rvpicksecond`. The
sentences that quote the block then no longer say "In the model", and the status sentences of the abstract and
of chapters 1, 7, 8 and 10 that belong to it are gone.

Rule 1 of section 7.4.1 of the thesis says that a number has a results file in the repository, written by the
program that measured it. A number you type still needs that: commit the file of the run under
`benchmarks/results/` with it, and add a row for it to the table of files in `chapters/aA-reproduction.tex`.
With the file committed the program can also fill the table for you, and it writes that row itself.

What moves and what stays. The label is two words of a caption, so taking it out leaves the table or the plot
as it is; a caption can become one line shorter. A measured number with more digits than the estimate can
wrap in a narrow column, like any other text.

What is left:

    grep -l -i 'model-based results' thesis/figures/gen/*.tex   # tables and figures whose caption still says so
    grep 'rvpickfirst' thesis/figures/gen/values.tex          # blocks whose sentences still say "In the model"
    python3 thesis/tools/results.py --status                  # both, and the files you edited

The status also names a file that you edited whose caption no longer says "model-based results" while its rows
or plot lines are unchanged. A caption that lost its words without the numbers being replaced shows up there.
A measured number can equal the estimate, and then there is nothing to do.

The program and your edits. `python3 thesis/tools/results.py` stops without writing when a file of
`figures/gen` was edited by hand, and names it. With `--overwrite` it writes every file again from the records
and the expected values, and what you typed is gone, so commit before you use it.

### Written by the program (nothing to do)

| Place | Source | Changes with |
|---|---|---|
| Tables 8.4 and 8.6 to 8.14 | `figures/gen/tab-*.tex` | the run of each table |
| Figures of sections 8.6 to 8.15 | `figures/gen/fig-*.tex` | the run of each figure |
| Table 8.17 and Figure 8.22 in section 8.16.2 (before and after) | `figures/gen/tab-speedup.tex`, `fig-speedup.tex` | the runs of a comparison: both of its values have to be recorded before its row is drawn as measured |
| Abstract, three numbers (`chapters/00-abstract.tex`, lines 25 to 27) | `\rv{e3-two}`, `\rv{e3-one}`, `\rv{e8m-share}` | E3, E8 |
| Section 8.16.1, finding on order (`c08-results.tex`, lines 680 and 681) | `\rv{e3-one}`, `\rv{e3-two}`, `\rv{e3-none}` | E3 |
| Section 8.16.2 (`c08-results.tex`, lines 701 to 755) | `\rv{...}` for E1, E3, E6, E8 | those runs |
| Section 10.1 (`c10-conclusion.tex`, lines 24 to 26, 38, 39, 49) | `\rv{...}` | E3; E1 and E2; E8 |
| Section 10.3 (`c10-conclusion.tex`, lines 126 to 129) | `\rv{e3-two}`, `\rv{e3-one}`, `\rv{e8m-verbs}` | E3, E8 |
| The words "In the model" and the sentences that say no run is recorded (abstract, sections 1.2, 7.4.5, 8, 8.16, 10.1, 10.3, A.2) | `\ifexpected{block}{...}{...}` | gone when the block is measured |
| The paragraph on expected values at the end of section 7.4.1 | `figures/gen/expected-note.tex` | gone when every run is recorded |
| The last paragraph of section 8.16.2 ("Read together, the model-based results ...") | `figures/gen/impact-reading.tex` | gone with the first measured row of the summary figure |
| The paragraph before each of Figures 8.19 to 8.21 in section 8.15 | `figures/gen/read-pairs.tex`, `read-pairttft.tex`, `read-paireff.tex` | gone with the first measured value of its figure |
| The paragraph that reads Table 8.17 and Figure 8.22 in section 8.16.2 | `figures/gen/read-speedup.tex` | gone with the first measured row of the figure |

The numbers behind `\rv{name}` are listed in `figures/gen/values.tex`. To quote another number in a
sentence, add a line to the list `want` in the function `values` of `tools/results.py`.

### Written by you, once the numbers are in

The notes that draft 17 printed with a star are no longer in the PDF. Those that stated a fact are plain
sentences of the text now, and those that were tasks are in `thesis/OPEN.md`, with the file and the place of
each. `NOTES.md` lists what is still printed with a star: the four placeholders of the front matter
(committee member, department, dedication, acknowledgments).

## 6. What no run fills yet

- **The figure of the connector path** (nine steps, section 8.16.2). No benchmark records the steps, so it has
  no measured form. It leaves with the expected values in section 7, together with its paragraph. To keep it,
  the connector has to record the time of each step, and a reader for that record has to be added.
- **Table 8.7, column "Processor load"** (E2). The benchmark does not record it in its bandwidth mode. Add it
  to the benchmark, or remove the column.
- **Table 8.12** (E7): the row of the quantizer codec and the column "Copy and codec per layer". Notebook 08 runs
  the raw codec only and does not record the copies. Add them to the notebook, or remove the row and the column.
- **E6 and E8 on the home pair.** The thesis runs both on the lab pair only. Nothing to do unless you add them.
- **R3 and R4** (storage sweep with repeats, quantizer on long prompts). The two placeholder boxes are gone:
  sections 8.1 and 8.4 name both as future work, and section 10.2 lists them. When the records exist, the two
  charts are a small addition to `tools/results.py`.

- **The models behind Table 8.2.** Since December 4 the scripts under `benchmarks/test_arch/` start other models
  by default (the commit "update 5-2" changed `--model` of `bench_granite4_hybrid.py` and `bench_granite4_moe.py`
  to `ibm-granite/granite-4.0-h-small`, and `--fallback` of `bench_mamba3.py` to `state-spaces/mamba-2.8b-slimpj`).
  The files that section 8.2 draws from were measured with `ibm-granite/granite-4.0-h-micro`,
  `ibm-granite/granite-4.0-h-tiny` and `state-spaces/mamba-130m-hf`. To repeat those runs, pass these names with
  `--model` and `--fallback`. A run with the new defaults is a new result, and Table 8.2 changes with it.

A table of a recorded run says in a note which rows or columns no record fills, and prints "not recorded" in
those cells, so none of these can pass unseen. In a table of expected values a cell that the model has no value
for reads "not available" (four cells of E5, six of E7): only the run fills those.

## 7. Clean-up before the merge

1. **No value of the model left.** When every run that you will make is recorded:

       git rm thesis/data/results.json
       python3 thesis/tools/results.py
       python3 thesis/tools/results.py --check        # ends with "Ready to merge into main ...: yes"

   What was a model-based result and still has no run is blank after this, and its figure is a placeholder box. Decide for
   each such section whether its run is still made or the section is cut. The tests that need the file skip
   themselves once it is gone.
2. **Notes.** `python3 thesis/tools/notes.py thesis/thesis.aux` after a build: no note that begins with
   "Waiting for", and the rest resolved or decided. A search for `*` in the PDF finds nothing.
3. **Appendix A.** Section A.2 lists the outstanding runs: remove it or reduce it to the commands of each
   run, as its own note says.
3a. **`benchmarks/expected/`.** The estimate tool of November 29 came in with the merge of
   `feat/expected-results` on December 4. It holds values of a model, labeled, outside `benchmarks/results/`.
   You kept it off `main` on November 30: `git rm -r benchmarks/expected` before the merge, or decide to keep it.
4. **Pages.** The limit is 150 without the bibliography. This draft has 178 pages, 159 counted. About two go
   by themselves in step 1. For the rest, in the order of least loss:
   - the list of symbols, 2 pages: the two lines after the list of terms in `chapters/00-front.tex`;
   - the Dedication page, 1 page: a percent sign in front of `\frontchapter{DEDICATION}` and of the note under it;
   - section A.2, about half a page (step 3);
   - six single charts as three figures of two panels, about 1 page (a change in `tools/results.py`);
   - the three charts that repeat their table, for the link baselines, E4 and E6, about 1 page: delete the
     line `\input{figures/gen/fig-<name>}` in `c08-results.tex`;
   - what is still missing comes out of the text.
5. **Checks.**

       python3 -m pytest -q
       ( cd thesis && latexmk -lualatex -file-line-error -halt-on-error -interaction=nonstopmode thesis.tex \
         && python3 tools/checkbuild.py . )             # pages by part, references, labels, overfull lines, wording

   The workflow runs the same on a push, on three LaTeX releases, and commits `thesis.pdf` on `main`.

6. **Files.** `thesis/thesis.pdf` is the build. `thesis/NOTES.md` is regenerated. In `thesis/README.md` the
   first lines name the version and the page count. Delete this file:

       git rm thesis/FINISHING.md

## 8. The merge (made on December 4, 2026; kept for the record)

    git checkout thesis-v17-draft && git pull
    python3 thesis/tools/results.py --check && python3 -m pytest -q
    git checkout main && git pull
    git merge --no-ff thesis-v17-draft -m "thesis: version 17 with the results of the runs"
    git push origin main
    git push origin --delete thesis-v17-draft        # when nothing else needs the branch

`--check` exits with an error while a table, a figure or a sentence still holds a model-based result of the model,
while `thesis/data/results.json` is in the tree, while a record is refused, or while a file of
`thesis/figures/gen/` is stale. A file that you edited by hand is listed and is no error. If you want `main` to move before the runs are complete, hide the expected values first
(`python3 thesis/tools/results.py --expected hide`, then step 1 of section 7): `main` then gets blank cells for
the missing runs, as it had in draft 16, and no value of the model.

The slides follow the thesis: the deck on `main` is version 14, and its slides of transport results say
"Model-based results" above the title until the record of the run is in `benchmarks/results/`.
