# Consolidated test results

`results.json` preserves the full JSON payloads of all 24 archived records from `benchmarks/results/` as of the initial consolidation, with Git blob identifiers, the four-server hardware inventory and a controlled-run coverage map. The original reference cells remain available for draft figures; they are model-derived, not measured hardware values. Archived legacy and stack-draft records are not pooled or treated as controlled E1–E8 records.

Refresh after collecting new hardware output:

```bash
python3 thesis/tools/refresh_results_archive.py
python3 thesis/tools/results.py --status
```

The existing results importer reads the source benchmark files, validates their run mode and host mapping, and populates only matching blocks. The refresh utility mirrors those imported values into the archive. Unavailable measurements stay absent. Home hostnames must be added to `hosts.json` before importing those controlled records. For hardware-only figures use `python3 thesis/tools/results.py --expected hide` (review hand-edit guards before regenerating).

## The home pair at 60 Gb/s (December 9, 2026)

The reference cells of the home pair that depend on the link rate were computed again with the testbed model of
December 4, 2026 (seed 20261203, 200 draws), with one change: the eight-lane PCIe 3.0 slot under the card of
server 4 is fixed at 60 Gb/s of payload (`pcie.efficiency` = 60/63). Before, the efficiency was drawn between
0.82 and 0.95 and the median link rate was 55.3 Gb/s. 933 of the 1,562 home cells changed. The lab cells did
not, and 14 cells of E7 on one GPU, which are timed on the machine that runs the model, keep their values. The
key `rerun` of `results.json` records this. The cells are model output as before, not measurements.

## The hardware of the two pairs (December 9, 2026)

`hardware.json` holds the four servers as installed (processor, memory, GPUs, network card) and the link of
each pair: its cable, its nominal rate, and for the home pair the payload rate that the eight-lane PCIe 3.0
slot of server 4 allows. `thesis/tools/results.py` reads it for Table 8.15 and Figure 8.18 of the thesis and for
the wire times in the comparison of the two pairs (section 8.15). It is a separate file because it is no
result: it stays when `results.json` is removed, and a table or chart drawn from it carries no words about the
model. The usable payload rate is arithmetic, the cable less 82 bytes of overhead on each packet of 4,096
bytes, or the slot where the slot carries less. While both files are in the tree, a test checks that they name
the same hardware (`tests/test_thesis_results.py`).
