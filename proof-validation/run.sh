#!/usr/bin/env bash
# Runs every check of this folder and writes what each one printed to results/.
# Needs: python3 with numpy and scipy, and elan (the Lean version manager), which fetches Lean 4.36.0.
# The first run downloads the compiled Mathlib (about 5 GB on disk); later runs take a few minutes. Where the
# download is not possible, `lake build` compiles Mathlib from source instead, which takes one to two hours.
# Where the download host cannot be reached, run `NO_MATHLIB_DOWNLOAD=1 ./run.sh`: the download tool would
# otherwise try each of its 9,117 files in turn, for hours.
set -u
cd "$(dirname "$0")"
export PATH="$HOME/.elan/bin:$PATH"
mkdir -p results
status=0

{
  echo "date (UTC): $(date -u +%Y-%m-%dT%H:%MZ)"
  python3 --version
  python3 -c 'import numpy, scipy; print("numpy", numpy.__version__, "| scipy", scipy.__version__)'
  (cd lean-core && lean --version)
  (cd lean-core && lake --version)
  python3 -c 'import json; m = json.load(open("lean-mathlib/lake-manifest.json")); p = [x for x in m["packages"] if x["name"] == "mathlib"][0]; print("mathlib", p["inputRev"], "commit", p["rev"])'
} > results/versions.txt 2>&1

echo "== computational checks (about three minutes)"
python3 computational/validate_proofs.py --json results/computational.json > results/computational.txt 2>&1 || status=1
tail -n 1 results/computational.txt

for p in lean-core lean-mathlib; do
  echo "== $p"
  if [ "$p" = lean-mathlib ]; then
    # The compiled Mathlib only saves time: without it, lake build compiles Mathlib, and the checks are the same.
    if [ "${NO_MATHLIB_DOWNLOAD:-0}" = 1 ]; then
      echo "note: no download of the compiled Mathlib (NO_MATHLIB_DOWNLOAD=1), so lake build uses the Mathlib" \
        "compiled here, or compiles it from source" | tee results/$p-cache.txt
    else
      (cd $p && lake exe cache get) > results/$p-cache.txt 2>&1 \
        || echo "note: the compiled Mathlib could not be fetched, so lake build compiles it from source" \
          | tee -a results/$p-cache.txt
    fi
  fi
  (cd $p && lake build) > results/$p-build.txt 2>&1 || status=1
  (cd $p && lake env lean Axioms.lean) > results/$p-axioms.txt 2>&1 || status=1
  tail -n 1 results/$p-build.txt
  echo "theorems listed: $(grep -c 'depends on axioms\|does not depend on any axioms' results/$p-axioms.txt)"
done

# A theorem may depend on the three axioms of Lean's logic and on nothing else. `sorryAx` or any other name fails.
# Lean breaks a long list of axioms over several lines, so each list is read whole.
other=$(python3 -c '
import re, sys
names = set()
for f in sys.argv[1:]:
    for m in re.finditer(r"depends on axioms: \[([^]]*)\]", open(f).read()):
        names.update(x.strip() for x in m.group(1).split(","))
print(" ".join(sorted(names - {"propext", "Classical.choice", "Quot.sound"})))
' results/lean-core-axioms.txt results/lean-mathlib-axioms.txt)
if [ -n "$other" ]; then echo "FAIL: an axiom outside propext, Classical.choice, Quot.sound: $other"; status=1; fi
if grep -rn "sorry\|native_decide\|^axiom " lean-core/ThesisCore lean-mathlib/ThesisMath > /dev/null; then
  echo "FAIL: sorry, native_decide or a declared axiom in the sources"; status=1; fi

if [ $status -eq 0 ]; then echo "ALL CHECKS PASSED"; else echo "SOME CHECK FAILED"; fi | tee results/summary.txt
exit $status
