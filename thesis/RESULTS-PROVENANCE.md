# Results provenance — thesis and defense

Audit of branch `d7c5623` (December 4, 2026). The thesis and presentation must distinguish recorded observations, arithmetic bounds, and analytical estimates. A run identifier is not proof that the run was completed. The checked-in PDF, PPTX and handout precede the latest source edits and must be rebuilt.

## Controlled experiments

| Run | Experiment | Required matching record under benchmarks/results/ | Current source |
|---|---|---|---|
| R0 | Hardware inventory | Host inventory, including server 4 firmware and home host names | Author-supplied hardware details; incomplete inventory |
| R1 | Link baselines | `links/<host>_link_baseline*.json` | Analytical estimates |
| R2 | E1, E2, E4 | `fabric/<host>_libfabric_vs_libibverbs*.json` | Analytical estimates |
| R2 | E3 | `fabric/<host>_hol_blocking*.json` | Analytical estimates |
| R2 | E5 | `fabric/<host>_completion_signaling*.json` | Analytical estimates; instruction counts unavailable |
| R3 | Repeated NVMe sweep | Validated drive identification, repeats | Existing storage sweep is recorded but drive unidentified |
| R4 | Long-prompt quantizer | Real queries and long-prompt result records | Existing short-prompt runs recorded |
| R5 | E6 | `fabric/*.json` with tool blob_bench | Analytical estimates |
| R6 | E7 | `local_gpu/<host>_local_gpu*.json` | Analytical estimates; token agreement unavailable |
| R7 | E8 | `vllm_disagg/<host>_ttft_<setup>*.json` | Analytical estimates |
| R8 | Repaired controller | New controller benchmark following repair | Earlier observed cold-only decisions, no repaired-run record |

The repository tree contained none of the controlled R1/R2/R5/R6/R7 record paths above. The existing numbers for these blocks come from `thesis/data/expected.json`, whose metadata describes medians and 10th/90th percentiles over 200 draws, none of which is a measurement. The nine-step path figure also has no instrumented run. Do not substitute a legacy run for one of these different protocols.

## Recorded evidence and interpretation

| Result | Raw record | Interpretation and limits |
|---|---|---|
| Quantizer on Granite cache | `scuffed_quant_llm.json` | 91.1% mean top-8 overlap for a 58-token prompt; proxy for attention, not end-to-end generation quality. Packed sizes are derived from the format, correcting the source's size-field issue. |
| Across model families | `test_arch/{cerberus,chimera}_*.json` (named architecture sweeps) | Observed short-sequence overlap on the recorded hosts; cannot establish long-context quality. |
| GPU decompression | `test_arch/{cerberus,chimera}_gpu_decompress.json` | 131,072 vectors at 3 bits: 20.76 and 33.58 ms on GPU, 572.30 and 1,026.06 ms on CPU; approximately 27.6x and 30.6x speedups for that workload. |
| Compilation | `test_arch/{cerberus,chimera}_auto_kernel.json` | No consistent benefit over eager mode in the recorded sweep. |
| Storage | `test_arch/chimera_storage_spill.json` | 662.1 to 827.4 MB/s from batch 1 to 50, approximately 25%; one run per point and drive unspecified. |
| Loopback (500 per size) | `aggregate_results.json`, loopback field | 256-byte p99: 17.70, 21.42, 23.18 µs; 1 MiB medians ~2.77 ms. Sequential operations and unchecked completion status preclude E3 claims. |
| Loopback (50 per size) | `dual_qp_benchmark.json` | Small-write p99: 52.31, 52.44, 26.32 µs. Separate run/sample count; do not pool with the aggregate record. |
| Loopback size sweep | `ucx_comparison.json` | 64-byte median 12.59 µs to 1 MiB median 2822.59 µs. UCX timing array is empty: no UCX comparison is supported. |
| Remote alternating transfers | `dual_qp_remote_benchmark.json` | Decode median 8.11, 109.01, 109.06 µs; p99 11.74, 111.26, 109.82 µs. Prefill p99 432.60, 434.41, 114.47 µs. 32 observations per phase and configuration; both dual-queue configurations sent all 64 operations to cold. Controller: 64 cold decisions, zero switches. Negative routing result, not evidence of concurrent hot-queue isolation. Host, exact command and completion success not recorded. |

Paths in this section are relative to `benchmarks/results/`. The development-VM calibration in `benchmarks/expected/profiles/reference.measured.json` is a recorded CPU-only reference profile (nine repeats), not a testbed run. The `benchmarks/expected/` reports are analytical estimates; their derived numbers do not count as E1–E8 measurements. Raw legacy records are preserved unchanged. The per-chart/table run mapping is maintained by `presentation/tools/charts.py` in `presentation/assets/charts/manifest.json`.

## Release checks

1. Supply matching raw run files and host identity; review validation, sample counts, completion status, exact configuration, and missing fields before classifying a comparison as recorded.
2. Run `python3 thesis/tools/results.py --status`; review refusals and missing records. Do not clear the provenance guard merely by changing caption text.
3. Rebuild the thesis and the deck from their documented build commands, including chart generation as appropriate. Verify rendered pages, slide captions, notes, chart alt text, and all 18 animations in Microsoft PowerPoint. The current connector session cannot execute those builds.
4. Keep terminology for language-model token prediction, fitted storage models, queueing models and mathematical expectations where technically appropriate.
