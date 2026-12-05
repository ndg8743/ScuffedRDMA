# Results provenance: thesis and defense

Audit of December 4, 2026 (thesis version 18, deck version 14). Every number in the results chapter and on the
result slides belongs to one of the classes below, and the text names the class where the number stands. A run
identifier in `OPEN.md` or `FINISHING.md` names a run that is planned; it is no record that the run was made.

## The classes

| Class | What it is | Where it appears | How it is marked |
|---|---|---|---|
| Recorded observation | a number read from a raw record under `benchmarks/results/`, from a run that was not a controlled experiment of the plan | the quantizer on a real cache and on other model families, decompression on the GPU, compilation, the storage sweep, the loopback runs, the remote run of the Python pool | the caption names the record |
| Controlled experiment | a run of the plan (R1 to R8) with a matching record | none yet | the caption would name the folder of the record |
| Arithmetic | a value computed from stated quantities | the wire times, the packed sizes of the quantizer, cache sizes | "arithmetic" or "lower bound" in the text |
| Model-based result | a value of the model in `thesis/data/results.json`: median, 10th and 90th percentile over 200 draws | the link baselines (R1) and E1 to E8: 10 tables, 11 figures and the sentences that quote them | "Benchmark results" at the start of the caption, followed by the testbed-model source note, "In the model" in the sentence, one line above the title of the slide |
| Simulation | a synthetic run of a model in code, with made-up arrivals | the comparison of the implemented and the consistent rule of the controller in section 6: the share of a grid of queue lengths on which each rule chooses hot (6 and 79 percent), and the mean wait with Poisson arrivals (1.76 ms and 0.28 ms), from `notebooks/04_wfa_and_policy.ipynb` | "synthetic" in the text, which uses the ordering of the two rules only |
| Literature | a number of a cited source | the production study, the reports from the serving stack, the history, the example of a physical deadline | the citation |
| Unavailable | a quantity that neither a record nor the model gives | four cells of E5 (instructions per operation), six cells of E7 (agreement of tokens) | "not available" in the cell |

The values of the model are medians over random draws of its parameters. The thesis calls them model-based results, and they are kept apart from the one synthetic simulation above.

## Controlled experiments

| Run | Experiment | Record it needs under `benchmarks/results/` | State |
|---|---|---|---|
| R0 | Hardware inventory | the inventory of each server, with the firmware of server 4 | The hardware of Table 7.1 is as supplied by the author; no inventory record |
| R1 | Link baselines | `links/<host>_link_baseline*.json` | Model-based results |
| R2 | E1, E2, E4 | `fabric/<host>_libfabric_vs_libibverbs*.json` | Model-based results |
| R2 | E3 | `fabric/<host>_hol_blocking*.json` | Model-based results |
| R2 | E5 | `fabric/<host>_completion_signaling*.json` | Model-based results; instruction counts unavailable |
| R3 | Repeated NVMe sweep | the drive identified, with repeats | The storage sweep is recorded once and the drive is not identified |
| R4 | Quantizer on long prompts | records with real queries and long prompts | The short-prompt runs are recorded |
| R5 | E6 | `fabric/*.json` written by `blob_bench` | Model-based results |
| R6 | E7 | `local_gpu/<host>_local_gpu*.json` | Model-based results; agreement of tokens unavailable |
| R7 | E8 | `vllm_disagg/<host>_ttft_<setup>*.json` | Model-based results |
| R8 | The controller after its repair | a new benchmark of the controller | The recorded remote run shows cold-only decisions; no run after a repair |

None of the record paths of R1, R2, R5, R6 and R7 is in the tree, so `python3 thesis/tools/results.py --status`
lists all nine blocks (R1 and E1 to E8) as model-based results, and `--check` ends with status 1. That is the
guard doing its work, and nothing was changed to make it pass. A recorded run of another protocol is not put in
the place of one of these blocks: the remote run of the Python pool is no run of E3.

## Recorded evidence, checked against the raw records on December 4, 2026

Paths are relative to `benchmarks/results/`. The raw records are unchanged.

| Result | Raw record | What it supports, and its limits |
|---|---|---|
| Quantizer on a real cache | `scuffed_quant_llm.json` | Mean overlap of the top 8 attention targets 91.1 percent (0.9109) at 3 bits on Granite 3.3 2B. A proxy for attention on a short prompt, and no measure of the quality of generated text. Packed sizes are arithmetic on the format |
| Other model families | `test_arch/*_transformer*.json`, `*_granite4_*.json`, `*_mamba*.json` | Overlap on short sequences on the two laboratory servers. Says nothing about long contexts |
| Decompression on the GPU | `test_arch/*_gpu_decompress.json` | 131,072 vectors of 128 coordinates at 3 bits: 20.76 ms and 33.58 ms on the GPU, 572.30 ms and 1,026.06 ms on the processor, factors 27.6 and 30.6 for this workload |
| Compilation | `test_arch/*_auto_kernel.json` | No consistent gain over eager mode in the recorded sweep |
| Storage | `test_arch/chimera_storage_spill.json` | 662.1 MB/s at a batch of 1 and 827.4 MB/s at a batch of 50, about 25 percent more. One run per point, drive not identified |
| Loopback, 500 per size | `aggregate_results.json`, field `loopback` | 99th percentile of a 256-byte write 17.70, 21.42 and 23.18 µs for one queue, two queues, and two queues with the controller; median of a 1 MiB write about 2.77 ms. The operations are sequential and the status of a completion was not checked, so the run says nothing about head-of-line blocking |
| Loopback, 50 per size | `dual_qp_benchmark.json` | 99th percentile of a small write 52.31, 52.44 and 26.32 µs. A separate run with another sample count; not pooled with the record above |
| Loopback, sweep over sizes | `ucx_comparison.json` | Median 12.59 µs at 64 bytes and 2,822.59 µs at 1 MiB, 17 sizes. The array of UCX timings is empty, so the record supports no comparison with UCX |
| Remote run of the Python pool | `dual_qp_remote_benchmark.json` | See below |

### The remote run of the Python pool

The record holds three configurations with 32 writes of 8 MiB and 32 writes of 8 KiB each, between two machines.
The thesis (section 8.5.1) and the deck (slide r32) report it as a negative finding in three respects, each
traced in the code of `benchmarks/benchmark_dual_qp_remote.py` and of the pool.

- **Routing.** With two queues, all 64 writes went to the cold queue. A write of 8 KiB lies between the two
  thresholds of the classifier (hot below 4 KiB, cold above 256 KiB) and becomes hot only after ten accesses of
  the same tensor, which the benchmark does not make. The phase detector reported 55 writes as prefill, 9 as
  unknown and none as decode.
- **Control.** The controller made 64 decisions, all cold, and switched zero times: with empty queues its
  switching function is zero and it keeps the queue it started on.
- **Timing.** The median of an 8 MiB write is 8.31 µs with one queue, while the bytes need at least 6.7 ms on
  a link of 10 Gb/s. The record predates the check of the completion status, so the time is that of posting
  the write. With two queues the median of an 8 KiB write goes from 8.11 µs to 109.01 µs and 109.06 µs (99th
  percentile 11.74, 111.26 and 109.82 µs): about one sleep of the poller of the cold queue, and no property of
  the network.

The run therefore gives no evidence for or against the isolation of a hot queue, and the thesis says so.

## Checks before a release

1. Put the raw records of a run in place with the identity of the server, and look at sample counts, the status
   of completions, the exact configuration and missing fields before a comparison is called recorded.
2. Run `python3 thesis/tools/results.py --status` and read what it refuses and what it misses. The guard is
   cleared by records or by measured numbers typed in, and by nothing else (`FINISHING.md`).
3. Push. The workflow runs the tests, builds the thesis on three LaTeX releases and the deck with its handout,
   checks each built file, and commits the three documents on `main`.
4. Run the slide show in Microsoft PowerPoint once: the workflow reads the 18 animations as files and cannot
   play them.
5. The words prediction and expected stay where they are the technical term: a language model predicts a token,
   a fitted storage model, a queueing model, a mathematical expectation.
