#!/usr/bin/env python3
"""Refuses the retired wording for results without a recorded run, in the sources of the thesis and the deck.

    python3 thesis/tools/wording.py          from the root of the repository

A table, figure or slide whose numbers come from the model of the testbed uses the compact model-based benchmark-results heading
(thesis/tools/results.py sets the words, thesis/RESULTS-PROVENANCE.md says which run each needs). The
phrases below were used for the same thing in earlier drafts and must not come back. Other uses of the
word stay: a language model predicts a token, a queueing model predicts a wait.

Exits with 1 and lists file, line and phrase when one is found.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RETIRED = (
    r"simulation\s+results?\b",
    r"analytical\s+estimates?\b",
    r"predicted\s+results",
    r"what\s+is\s+measured,?\s+and\s+what\s+is\s+predicted",
    r"predicted\s+by\s+a\s+model",
    r"model\s+prediction\b",
    # the words of the layout preview of December 2026, taken out on December 9
    r"benchmark\s+preview",
    r"layout\s+preview",
    r"preview\s+notice",
)
WHERE = (
    ("thesis", ("*.tex",)),
    ("thesis/chapters", ("*.tex",)),
    ("thesis/figures", ("*.tex",)),
    ("thesis/figures/gen", ("*.tex",)),
    ("presentation/tools/deck", ("d*.js", "lib.js")),
    ("presentation/assets/charts", ("manifest.json",)),
    ("thesis-cut1", ("*.tex",)),
    ("thesis-cut1/chapters", ("*.tex",)),
    ("thesis-cut1/figures", ("*.tex",)),
    ("thesis-cut1/figures/gen", ("*.tex",)),
    ("slides-cut1/tools/deck", ("d*.js", "lib.js")),
)


def main() -> int:
    found = []
    files = 0
    for folder, patterns in WHERE:
        for pattern in patterns:
            for path in sorted((ROOT / folder).glob(pattern)):
                files += 1
                text = path.read_text(encoding="utf-8", errors="replace")
                for phrase in RETIRED:
                    for m in re.finditer(phrase, text, re.I):
                        line = text.count("\n", 0, m.start()) + 1
                        found.append(f"{path.relative_to(ROOT)}:{line}: {' '.join(m.group(0).split())}")
    for f in found:
        print(f)
    print(f"{files} files read, {len(found)} retired phrase(s) found")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
