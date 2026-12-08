#!/usr/bin/env bash
# Runs every check of this folder and writes what each one printed to results/.
# Needs: python3 with numpy and scipy, and elan (the Lean version manager), which fetches Lean 4.36.0.
# The first run downloads the compiled Mathlib (about 5 GB on disk); later runs take a few minutes.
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
  if [ "$p" = lean-mathlib ]; then (cd $p && lake exe cache get) > results/$p-cache.txt 2>&1 || status=1; fi
  (cd $p && lake build) > results/$p-build.txt 2>&1 || status=1
  (cd $p && lake env lean Axioms.lean) > results/$p-axioms.txt 2>&1 || status=1
  tail -n 1 results/$p-build.txt
  echo "theorems listed: $(grep -c 'depends on axioms\|does not depend on any axioms' results/$p-axioms.txt)"
done

# A theorem may depend on the three axioms of Lean's logic and on nothing else. `sorryAx` or any other name fails.
other=$(grep -h "depends on axioms" results/lean-core-axioms.txt results/lean-mathlib-axioms.txt \
  | sed -E 's/.*depends on axioms: \[//; s/\]//; s/propext|Classical\.choice|Quot\.sound//g; s/[, ]//g' | grep -v '^$' || true)
if [ -n "$other" ]; then echo "FAIL: an axiom outside propext, Classical.choice, Quot.sound: $other"; status=1; fi
if grep -rn "sorry\|native_decide\|^axiom " lean-core/ThesisCore lean-mathlib/ThesisMath > /dev/null; then
  echo "FAIL: sorry, native_decide or a declared axiom in the sources"; status=1; fi

if [ $status -eq 0 ]; then echo "ALL CHECKS PASSED"; else echo "SOME CHECK FAILED"; fi | tee results/summary.txt
exit $status
