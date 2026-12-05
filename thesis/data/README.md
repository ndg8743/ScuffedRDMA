# Consolidated test results

`results.json` preserves the full JSON payloads of all 24 archived records from `benchmarks/results/` as of the initial consolidation, with Git blob identifiers, the four-server hardware inventory and a controlled-run coverage map. The original reference cells remain available for draft figures; they are model-derived, not measured hardware values. Archived legacy and stack-draft records are not pooled or treated as controlled E1–E8 records.

Refresh after collecting new hardware output:

```bash
python3 thesis/tools/refresh_results_archive.py
python3 thesis/tools/results.py --status
```

The existing results importer reads the source benchmark files, validates their run mode and host mapping, and populates only matching blocks. The refresh utility mirrors those imported values into the archive. Unavailable measurements stay absent. Home hostnames must be added to `hosts.json` before importing those controlled records. For hardware-only figures use `python3 thesis/tools/results.py --expected hide` (review hand-edit guards before regenerating).
