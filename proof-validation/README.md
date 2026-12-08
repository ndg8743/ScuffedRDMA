# Proof validation

The thesis "Adaptive RDMA Middleware for Disaggregated LLM Inference over Commodity Ethernet" makes 21 formal
statements: 17 propositions and 4 lemmas. Each has a proof on paper in the thesis. This folder holds two more
checks of them, and the record of running both on December 7, 2026.

| Folder | What it is |
|---|---|
| `computational/` | One Python program that tests the statements by computation. It is written from the statements and the pseudocode of the thesis alone and imports nothing from the middleware |
| `lean-core/` | Proofs in Lean 4 that need only the core of Lean: the cache, the channel, the phase detector, the rule tree, the allocator, and the computed facts about the generator of CRC-32 |
| `lean-mathlib/` | Proofs in Lean 4 that use the library Mathlib: the throughput bound, the cut-off, the rotation, and the detection cases of the checksum |
| `results/` | What every check printed in the recorded run |
| `run.sh` | Runs all of it and writes `results/` |

## The result of the recorded run

`results/summary.txt` reads "ALL CHECKS PASSED".

- **By computation:** 18 of 18 checks pass (`results/computational.txt`). They cover 20 of the 21 statements.
  Proposition 5.2 is the ordering guarantee of the transport and is taken as given.
- **In Lean:** both projects build (`results/lean-core-build.txt`, `results/lean-mathlib-build.txt`). 15 of the
  21 statements have a theorem, two of them in part (6.13 and 6.15). The 36 theorems that state the results
  depend on the three standard axioms of Lean and on nothing else (`results/lean-core-axioms.txt`,
  `results/lean-mathlib-axioms.txt`). No file contains `sorry`, `native_decide` or a declared axiom, and `run.sh`
  fails if one does.
- **Versions:** Lean 4.36.0, Mathlib `v4.36.0`, Python 3.13 with numpy and scipy (`results/versions.txt`).

## How to run it

    ./run.sh

It needs Python 3 with numpy and scipy, and `elan`, the version manager of Lean (https://lean-lang.org). The
first run fetches Lean 4.36.0 and the compiled Mathlib, about 10 GB on disk in all. After that a run takes about four
minutes: three for the Python program, which uses about 3 GB of memory, and one for the Lean builds. The parts
run on their own too:

    python3 computational/validate_proofs.py
    cd lean-core    && lake build && lake env lean Axioms.lean
    cd lean-mathlib && lake exe cache get && lake build && lake env lean Axioms.lean

Lake prints a warning for each file of `lean-mathlib` that it "imports Mathlib ... which is designed for use
with the module system". It concerns how the files are packaged and not what they prove.

## What each kind of check shows

A check by computation is evidence. Where the statement is finite it is exact for the cases named, as for the
rotation up to dimension 1,024 or the phase detector up to 128 layers. For the channel it visits every state of
a small model. Elsewhere it draws random inputs or integrates numerically, with the tolerance printed.

A Lean theorem is a proof, checked by the kernel of Lean, of the statement written in the Lean file. That
statement is about a model, which is written in the same file from the statement and the pseudocode of the
thesis. The comment at the head of each file says what the model is, what it assumes and what it leaves out.
Lean checks the proof. It does not check that the model says what the thesis says. That is a matter of reading
the file beside the thesis, and the files are short enough for it.

Neither kind of check shows that the C and Python code of the middleware implement the pseudocode.

## Statement by statement

The numbers are those of the thesis and are the same in `thesis/` and `thesis-cut1/`. Theorem names are given
without the prefix `Thesis.`.

| No. | Statement | By computation | In Lean | What the Lean proof assumes or leaves out |
|---|---|---|---|---|
| 2.1 | The cache is exact | A small transformer in 64-bit arithmetic, 40 prompts, with a control without the mask | `lean-core`: `CacheExact.cache_exact`, `output_exact` | Holds for any stack of causal layers. Exact arithmetic, so it says nothing about rounding |
| 5.1 | Slots are not overwritten in use | Model of the channel explored in full, 1,107,065 states, with a control | `lean-core`: `Channel.one_token`, `slot_free_when_credit_held`, `not_overwritten_while_read` | Any number of slots and any interleaving. Completions on one endpoint come in posting order, and each write is delivered once |
| 5.2 | A notification does not precede its data | Taken as given | none | It is the ordering guarantee of the transport |
| 5.3 | Reassembly is independent of arrival order | The same model | `lean-core`: `Reassembly.reassembly_any_order`, `reassembly_with_repeats` | Every chunk arrives |
| 5.4 | Throughput bound | 4,000 random traces, and the bound is reached within 1.4 percent | `lean-mathlib`: `Throughput.writes_bound`, `throughput_bound`, `throughput_bound_long_period` | "Between two writes to one slot lies a complete round trip of its credit" enters as a hypothesis. It is what 5.1 gives |
| 5.5 | Staging slots are not reused early | The same model, with a control | `lean-core`: `Channel.staging_not_reused_early` | As 5.1 |
| 6.1 | The static detector does not report decode | Exact for 2 to 128 layers from every starting layer | `lean-core`: `PhaseDetector.never_decode` | Every number of layers from 2 and every starting layer |
| 6.2 | The training objective has one minimum | Second derivatives and four starts, numerically | none | Not in Lean |
| 6.3 | A size cut-off per phase is representable | 200 random cut-offs, slopes and standardizations | `lean-mathlib`: `Cutoff.cutoff_representable` | Any number of other features, with any values |
| 6.4 | Each field belongs to one rule | 30,000 random decisions over 6,000 random policies | `lean-core`: `RuleTree.each_field_belongs_to_one_rule` | A leaf has one value during one decision. The memo table that provides this is not modeled |
| 6.5 | Stopping early does not change the decision | The same runs | `lean-core`: `RuleTree.run_eq_runFull` | As 6.4 |
| 6.6 | Linear cost | The same runs | `lean-core`: `RuleTree.cost_le_policySize` | Counts evaluated nodes |
| 6.7 | The rotation is orthogonal | Exact in integers for dimensions 1 to 1,024 | `lean-mathlib`: `Rotation.sylvester_mul_transpose`, `R_mul_transpose`, `R_transpose_mul`, `R_inner`, `R_norm_sq` | Every power of two. Real numbers, not floating point |
| 6.8 | Each rotated coordinate has mean 0 and variance 1/d | Exact over all sign patterns up to dimension 16 | `lean-mathlib`: `Rotation.rotated_coordinate_moments` | The mean is the average over all sign patterns |
| 6.9 | Conditions of Lloyd and Max | The eight levels reproduced | none | Not in Lean |
| 6.10 | The mean of a sign times a normal variable | Numerical integration | none | Not in Lean |
| 6.11 | The estimate is unbiased for normal projections | 20,000 sketches | none | Not in Lean |
| 6.12 | Standard deviation of the estimate | The same sketches | none | Not in Lean |
| 6.13 | Every transfer meets the conditions of direct I/O | 160,000 random allocations and releases | `lean-core`: `Allocator.offsets_are_multiples`, `batch_offset_is_multiple` | In part: offsets and lengths. The address of the buffer comes from the operating system and is outside the model |
| 6.14 | No two blocks share space | The same runs | `lean-core`: `Allocator.no_two_blocks_share_space` | A release is of a range that is allocated |
| 6.15 | What the checksum detects | Order of x computed, and all one-bit and two-bit changes of a 64-byte block | `lean-core`: `Crc32.pow_order`, `pow_proper_divisors`, `crc32_check`. `lean-mathlib`: `CrcDetection.crc32_one_bit_detected`, `crc32_burst_detected`, `crc32_two_bits_detected` | In part, see below |

### Proposition 6.15 in detail

The cases of one changed bit and of changes within four consecutive bytes are proved for the generator of
CRC-32 with no hypothesis left. The case of two changed bits needs the order of x modulo the generator. Lean
computes it in `lean-core`, with shift and exclusive or on machine words, and `lean-mathlib` proves the case
from the two computed facts as hypotheses. That the arithmetic on machine words is the arithmetic of
polynomials is read off the code and is not proved in Lean, so the two halves are not joined. The last
sentence of the proposition, that less than 2^-32 of equally likely changes go unreported, rests on the proof
in the thesis alone.

### The six statements without a Lean proof

5.2 is an assumption about the transport. 6.2 needs the convexity of the logarithm of a sum of exponentials,
6.9 is calculus on the error of a quantizer, and 6.10 to 6.12 are statements about normal variables. Mathlib
probably has what they need. They were left out because each takes far more library work than the statements
about protocols and data structures, where a machine-checked proof adds the most.

## What the work found in the thesis

Reading the proofs and running the checks found no false statement. It did find six places where a statement
or an algorithm needed tighter wording, and those are corrected in `thesis-cut1/`: the two completion queues per class, the invariant
of Proposition 6.14, the density condition and the number of rounds of the quantizer, the definition of the
credit time of Proposition 5.4, the key-length precondition of Algorithm 5.3, and the bias sentence of the
sketch.
