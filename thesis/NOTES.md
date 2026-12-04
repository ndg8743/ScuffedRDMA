# Star notes in the thesis

Every note below is printed in the PDF with a star (*) in front of it. The only other use of that character is on an expected value that waits for a run, so a search for * finds every open point. Page numbers are those printed on the pages of the last build (roman numbers are the front matter).

54 notes: 39 wait for a result or a record, 15 are things to fix, confirm or write.

## Waiting for results

- p. ii: Waiting for results from E3 and E8.
- p. 7: Waiting for results from E3 and E8: add the two headline numbers here.
- p. 46: Waiting for results from E1 to E5 on the verbs provider: state whether the ordering difference occurs there.
- p. 50: Waiting for run R5: this test on the verbs provider and on RXM over verbs.
- p. 59: Waiting for the hardware record (run R0): the number of nodes on each server.
- p. 87: Waiting for the hardware record of server 1 (run R0): board and processor.
- p. 89: Waiting for the hardware record of server 4 (run R0): state which of the two changes is active, and confirm that the board starts with both V100 cards installed.
- p. 96: Waiting for the same check across the lab pair (with E8).
- p. 103: Waiting for results from the quantizer on long prompts (run R4). (placeholder figure: Quantizer on long prompts with real queries)
- p. 107: Waiting for results from the storage sweep on the NVMe drive with repeats (run R3). (placeholder figure: Storage tier sweep on the NVMe drive with repeats)
- p. 109: Waiting for results from the link baselines (run R1). The values shown are expected values from a model of the testbed, not measurements.
- p. 109: Waiting for results from the link baselines (run R1). (figure with expected values: Link baselines of both pairs)
- p. 111: Waiting for results from E1 (run R2). The values shown are expected values from a model of the testbed, not measurements.
- p. 111: Waiting for results from E1 (run R2). (figure with expected values: E1: Latency against message size for each stack)
- p. 112: Waiting for results from E2 (run R2). The values shown are expected values from a model of the testbed, not measurements.
- p. 112: Waiting for results from E2 (run R2). (figure with expected values: E2: Bandwidth of bulk writes against write size)
- p. 113: Waiting for results from E3 (run R2). The values shown are expected values from a model of the testbed, not measurements.
- p. 113: Waiting for results from E3 (run R2). (figure with expected values: E3: Hot tail latency with one and two endpoints)
- p. 114: Waiting for results from E4 (run R2). The values shown are expected values from a model of the testbed, not measurements.
- p. 114: Waiting for results from E4 (run R2). (figure with expected values: E4: Hot tail latency under load for six libfabric configurations)
- p. 115: Waiting for results from E5 (run R2). The values shown are expected values from a model of the testbed, not measurements. The instructions per operation have no expected value.
- p. 115: Waiting for results from E5 (run R2). (figure with expected values: E5: Latency for four completion signals)
- p. 116: Waiting for results from E6 (run R5). The values shown are expected values from a model of the testbed, not measurements.
- p. 116: Waiting for results from E6 (run R5). (figure with expected values: E6: Time to move one blob over the blob channel and over TCP)
- p. 117: Waiting for results from E7 (run R6). The values shown are expected values from a model of the testbed, not measurements. Whether the tokens agree has no expected value.
- p. 117: Waiting for results from E7 (run R6). (figure with expected values: E7: Split serving on a single GPU against a single instance)
- p. 118: Waiting for results from E8 (run R7). The values shown are expected values from a model of the testbed, not measurements.
- p. 118: Waiting for results from E8 (run R7). The values shown are expected values from a model of the testbed, not measurements.
- p. 119: Waiting for results from E8 (run R7). (figure with expected values: E8: Time to first token by setup, and its three terms)
- p. 120: Waiting for results from E3.
- p. 120: Waiting for results from E3 and E8: check each reading of this subsection against the measured values.
- p. 121: Waiting for results from the link baselines and E1, E2, E3, E6 and E8 (runs R1, R2, R5 and R7). (figure with expected values: What each part of the middleware changes, on one scale)
- p. 122: Waiting for results from a record of the time in each step of the connector (no benchmark writes one yet). (figure with expected values: Time in each step of the connector path)
- p. 128: Waiting for results from E3 and E8: add one sentence that places the measured result among these systems.
- p. 129: Waiting for results from E3 and E4: state the answer for each stack in one sentence; the numbers of this paragraph come from the results files.
- p. 130: Waiting for results from E1, E2 and E5: state the answer in one sentence; the numbers of this paragraph come from the results files.
- p. 130: Waiting for results from E8: state the answer to the first half; the numbers of this paragraph come from the results files.
- p. 132: Waiting for results from E3 and E8: keep the opening sentence of this paragraph only if the measured values support it.
- p. 133: Waiting for results from E3: close with what the software network card allowed.

## To fix, confirm or write

- approval page: fill in [Name]
- approval page: fill in [Department]
- p. iv: To be written.
- p. v: To be written.
- p. 43: Confirm against the connector at the commit used for the runs: the two statements above, the single send queue of the sender, and the marker that the decode side does not wait for ([sec:connector]). If the decision components are connected to the serving path first, rewrite this paragraph and the dashed box of [fig:architecture].
- p. 71: Decide before submission: apply one of the two repairs in the code and measure it (run R8), or keep this section as the analysis of the rule as implemented.
- p. 93: This paragraph is removed with the last expected value.
- p. 94: Fix in the repository: restore the MIT notice of libmesh-rdma in the three ported files.
- p. 102: Fix in the repository: `benchmark_scuffed_quant_llm.py` divides the 16-bit size by the ratio against 32-bit, so the field `kv_compressed_bytes` of `scuffed_quant_llm.json` is half the true value. The sizes in [tab:quant] are computed from the packed format.
- p. 104: Fix in the repository: the files behind the last row are named `mamba3` and carry that architecture label, although the model that ran was `state-spaces/mamba-130m-hf`.
- p. 106: The sweep above wrote to a temporary directory and did not record the drive or the file system, so it is not certain that the writes reached the NVMe drive. Run R3 replaces it; remove this note with the old figure.
- p. 108: Rerun at the current commit and replace this table: these values were taken before the benchmark checked the status of every completion ([sec:rules]).
- p. 125: Decide before run R7 whether E8 also runs NIXL on its UCCL back end.
- p. 127: Read the slides of Pritchard's talk in full before submission: so far only the cover, the overview and the slide on the differences between the two interfaces have been read.
- p. 153: This section lists the outstanding runs: remove it, or reduce it to the commands of each run, when they are complete. R0 to R4 need no change to the code. R5 begins with the tests marked rdma on both servers, built from one commit. If R5 is not completed, the evaluation rests on E1 to E5 with R3 and R4, and under E8 the blob channel has been tested on the software providers alone.
