# Open points that are no longer printed in the PDF

Until December 4, 2026 these were notes with a star in the text of the thesis. A note that stated a fact is a
plain sentence of the thesis now. The notes below were tasks for the author. They are kept here so that none
is lost. `python3 thesis/tools/results.py --status` says which runs have a record.

## Waiting for a run or a record

- **The transport experiments (runs R1, R2, R5, R6, R7).** The current tables and figures identify model-based results wherever matching observations are absent. `RESULTS-PROVENANCE.md` maps each block to the required record and documents the separate recorded benchmarks; `FINISHING.md` gives the import and build procedure.
- **Section 1.2** (`c01-introduction.tex`): add the two headline numbers of E3 and E8 when they are measured.
- **Section 5.2, Differences Between Providers** (`c05-middleware.tex`): state whether the difference in
  ordering occurs on the verbs provider (E1 to E5 on that provider). The text says it has not been measured.
- **Section 5.3, the blob channel** (`c05-middleware.tex`): run the test of the stall on the verbs provider
  and on RXM over verbs (run R5). The text says it has not been run there.
- **Section 5.6, the end of the part on NUMA** (`c05-middleware.tex`): the number of NUMA nodes on each
  server, from the hardware record (run R0).
- **Table 7.1:** server 1 board, CPU and RAM have been supplied by the author; confirm against the R0 hardware record.
- **Section 7.2** (`c07-testbed-method.tex`): which of the two firmware changes is active on server 4, and
  that the board starts with both V100 cards installed (run R0).
- **Section 7.4.3** (`c07-testbed-method.tex`): the hash check of the connector across the lab pair, with E8.
  The text says it has not been run there.
- **Section 8.15, the two pairs side by side** (`c08-results.tex`): the comparison shows a run as measured
  only when it is recorded on both pairs, and the paragraph before each figure leaves with the model-based
  values, so write the reading of the measured comparison. The protocol specifies E6 and E8 on the lab pair,
  and `tools/results_measured.py` refuses their records from servers 3 and 4: either run them on the home
  pair as well and let the reader accept them, or their rows stay out of the measured comparison.
- **Sections 8.16.1 and 8.16.2** (`c08-results.tex`): check each reading against the measured values, and
  write the paragraph that reads them together. The table and the figure of the comparisons before and after
  (Table 8.17, Figure 8.22) draw a comparison as measured only when both of its values are recorded, and the
  paragraph that reads them leaves with the model-based values, so write the reading of the measured ones. Their
  rows of E6 and E8 on the home pair stay out of the measured form for the reason given under section 8.15.
- **Section 9.9, Position of This Work** (`c09-related.tex`): one sentence that places the measured result
  among the related systems.
- **Section 10.1** (`c10-conclusion.tex`): one sentence with the answer to each of the three research
  questions. **Section 10.3**: the opening of the paragraph on performance, and a closing sentence on what the
  software network card allowed.
- **Table 8.3 and the figure of the loopback sweep** (`c08-results.tex`): rerun at the current commit. The
  values were taken before the benchmark checked the status of every completion, and the text says so.

## Two measurements that sections 8.1 and 8.4 name as future work

The two placeholder boxes are gone. Their steps were:

Quantizer on long prompts with real queries (run R4):

1. Run notebook 05_scuffedquant in cluster mode on server 2, or notebook 08_local_gpu on one GPU machine, with prompts of 512, 2048 and 4096 tokens
2. Use the query vectors of the next tokens, not the last key, and keep the cache in bfloat16
3. Add one output measure: the fraction of greedy tokens that match the uncompressed run over 256 generated tokens
4. Repeat over at least 20 prompts and report the spread
5. Results go to benchmarks/results/scuffedquant/ and the figure replaces this box

Storage sweep on the NVMe drive with repeats (run R3):

1. Run notebook 07_storage_tier in cluster mode on server 2 with SPILL_DIR set to a directory on the NVMe drive, for example /mnt/nvme/scuffed-spill
2. Record the drive model, file system and mount options in the result (lsblk, findmnt)
3. Sweep batch sizes 1, 2, 5, 10, 20, 50 for each block size, five runs per point, once with direct I/O and once without
4. Plot the median with the range, and refit the two-parameter model
5. Results go to benchmarks/results/storage_tier/

## To decide, confirm or write

- **Section 5.1** (`c05-middleware.tex`, the paragraph before "The Dual-Endpoint Pool"): confirm against the
  connector at the commit used for the runs that the decision components are outside the serving path, that
  the sender has a single send queue, and that the decode side does not wait for the marker. If the decision
  components are connected to the serving path first, rewrite that paragraph and the dashed box of the
  architecture figure.
- **Section 6.4, the controller** (`c06-decisions.tex`): apply one of the two repairs in the code and measure
  it (run R8), or keep the section as the analysis of the rule as implemented.
- **Section 9.2** (`c09-related.tex`): decide before run R7 whether E8 also runs NIXL on its UCCL back end.
- **Section 9.4** (`c09-related.tex`): read the slides of Pritchard's talk in full. So far only the cover, the
  overview and the slide on the differences between the two interfaces have been read.
- **Appendix A.2** (`aA-reproduction.tex`): reduce the table of runs to the commands of each run when the runs
  are complete. R0 to R4 need no change to the code. R5 begins with the tests marked rdma on both servers,
  built from one commit.
- **Front matter** (`00-front.tex`): confirm the third committee member's name and department, and approve the draft dedication and acknowledgments. `NOTES.md` lists the two remaining placeholders.

## Fixed in the repository on December 4, 2026

- The MIT notice of libmesh-rdma is back: `middleware/LICENSE-THIRD-PARTY` and the two header lines of
  `rdma_bootstrap.py`, `rdma_gid_discovery.py` and `rdma_qp_state_machine.py`, as they were before the commit
  "cleanup" of April 16, 2026.
- `benchmarks/benchmark_scuffed_quant_llm.py` computes `kv_compressed_bytes` from the 32-bit size. The results
  file of the earlier run still holds half the true value in that field. The thesis does not use the field,
  and the table of files in appendix A says so.

## Left as it is

- The files `benchmarks/results/test_arch/*_mamba3.json` keep their names and their label. The model that ran
  was `state-spaces/mamba-130m-hf`, and the table of files in appendix A says so.
