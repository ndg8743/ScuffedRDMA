# benchmarks

Benchmark scripts for libscuffedrdma (dual QP pool, WFA classifier, PMP controller), scuffedQuant (PolarQuant + QJL KV cache compression), and UCX comparison runs used in the thesis updates.

Most scripts write JSON into `results/`. `aggregate_results.py` reads that directory and emits LaTeX tables for the thesis appendix.

## Dual QP pool

- `benchmark_dual_qp.py` - Loopback on a single rxe0 device, two `DualQPPool`s in-process. Records operation latency for alternating 256 B and 1 MiB traffic with WFA and PMP enabled. The archived sequential run does not test concurrent head-of-line blocking.
  ```
  python benchmark_dual_qp.py --iterations 1000 --output results/dual_qp_benchmark.json
  ```
- `benchmark_dual_qp_remote.py` - Cross-node version (chimera <-> cerberus over 10GbE). Runs an alternating synthetic 32-layer KV-cache-shaped transfer workload; the archived timings are observations, not the controlled E3 protocol. The documented host pair describes the intended setup, but the archived JSON does not record the actual hosts or checked completion status.
  ```
  # cerberus
  python benchmark_dual_qp_remote.py --role server --port 19877
  # chimera
  python benchmark_dual_qp_remote.py --role client --host 192.168.1.242 --port 19877
  ```

## UCX comparison

- `benchmark_ucx_comparison.py` - Drives `ucx_perftest` across eager/RNDV boundaries and compares against the dual QP pool. The checked-in file contains dual-pool timings but no UCX timing rows, so it cannot establish a UCX comparison. References UCX issues #10552, #10486, #10532, #11091.
  ```
  python benchmark_ucx_comparison.py --output results/ucx_comparison.json
  ```

## Per-architecture (test_arch/)

- `test_arch/` - per-architecture scuffedQuant benchmarks for Update 5-2 (Transformer, Mamba-3, Granite 4 hybrid, Granite 4 MoE). See [`test_arch/README.md`](test_arch/README.md) for cross-node usage. `aggregate_results.py --results-dir results/test_arch` emits `test_arch_comparison.tex`.

## scuffedQuant

- `benchmark_scuffed_quant.py` - Synthetic KV vectors, measures inner-product preservation and throughput at various bit widths.
  ```
  python benchmark_scuffed_quant.py --bits 3 --heads 32 --dim 128
  ```
- `benchmark_scuffed_quant_llm.py` - Loads Granite 3.3-2B in the ScuffedRDMA venv, runs prefill, compresses the real KV cache, and checks attention score agreement.
  ```
  python benchmarks/benchmark_scuffed_quant_llm.py
  ```
- `benchmark_scuffed_quant_mlx.py` - Same quantizer on Apple Silicon via MLX, loads `mlx-community/granite-3.3-2b-instruct-4bit`.
  ```
  python benchmark_scuffed_quant_mlx.py
  ```

## Aggregation

- `aggregate_results.py` - Reads every JSON in `results/` and emits LaTeX tables (summary, dual QP, UCX) for the thesis updates.
  ```
  python aggregate_results.py --results-dir results --output results/
  ```

## results/

JSON output plus generated `.tex` fragments. See [`thesis/RESULTS-PROVENANCE.md`](../thesis/RESULTS-PROVENANCE.md) for per-run evidence and interpretation; do not combine the 50-operation and 500-operation-per-size loopback records. Most recent runs are `dual_qp_remote_benchmark.json` (Apr 3), `scuffed_quant_llm.json` (Apr 3), `scuffed_quant_benchmark.json` (Apr 2). The UCX comparison output (`ucx_comparison.json`) and aggregate tables are from Mar 30. `infra_report.json` at the top level is from the same Mar 30 run.

