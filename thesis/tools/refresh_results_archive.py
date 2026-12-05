#!/usr/bin/env python3
"""Refresh the archived raw test results and validated controlled-run coverage."""
import hashlib
import json
from pathlib import Path

from results import Source, RUN_OF

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "thesis/data/results.json"
RAW = ROOT / "benchmarks/results"


def main():
    doc = json.loads(DATA.read_text(encoding="utf-8"))
    archive = {}
    for path in sorted(RAW.rglob("*.json")):
        raw = path.read_bytes()
        sha = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        archive[path.relative_to(ROOT).as_posix()] = {
            "git_blob_sha": sha,
            "record": json.loads(raw),
        }
    source = Source(show_expected=False)
    for block in RUN_OF:
        row = doc["controlled_run_coverage"][block]
        row["matched_records"] = source.files.get(block, [])
        row["status"] = (
            "matching records imported; inspect missing cells and validation"
            if source.has(block) else "no matching controlled record"
        )
        row["measured_cells"] = {
            pair: {key: value for key, value in cells.items() if key.startswith(block + "|")}
            for pair, cells in source.measured.items()
        }
    doc["recorded_benchmarks"] = archive
    doc["archive_metadata"]["record_count"] = len(archive)
    doc["archive_metadata"].pop("source_commit", None)
    doc["archive_metadata"]["import_refusals"] = source.refused
    DATA.write_text(json.dumps(doc, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    print(f"Archived {len(archive)} JSON records; {sum(source.has(b) for b in RUN_OF)}/{len(RUN_OF)} controlled blocks have matching records.")


if __name__ == "__main__":
    main()
