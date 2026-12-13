# Proof validation

The thesis "Adaptive RDMA Middleware for Disaggregated LLM Inference over Commodity Ethernet" (`thesis/` on
`main`) makes 21 formal statements: 17 propositions and 4 lemmas. Each has a proof on paper in the thesis.
This folder holds two more checks of them, and the record of running both on December 13, 2026.

| Folder | What it is |
|---|---|
| `computational/` | One Python program that tests the statements by computation. It is written from the statements and the pseudocode of the thesis alone and imports nothing from the middleware |
| `lean-core/` | Proofs in Lean 4 that need only the core of Lean: the cache, the channel and its notifications, reassembly and delivery, the phase detector, the rule tree, the allocator, and the computed facts about the generator of CRC-32 |
| `lean-mathlib/` | Proofs in Lean 4 that use the library Mathlib: the throughput bound, the training objective, the cut-off, the rotation, the quantizer's conditions, the sketch, and the checksum. It uses `lean-core` as a dependency |
| `results/` | What every check printed in the recorded run |
| `run.sh` | Runs all of it and writes `results/` |

## The result of the recorded run

`results/summary.txt` reads "ALL CHECKS PASSED".

- **In Lean:** all 21 statements are proved, each for a model written in its Lean file from the statement and
  the pseudocode. Both projects build after their compiled files are deleted (`results/lean-core-build.txt`,
  `results/lean-mathlib-build.txt`). The 36 theorems listed in `lean-core/Axioms.lean` and the 40 in
  `lean-mathlib/Axioms.lean` depend on the three standard axioms of Lean (`propext`, `Classical.choice`,
  `Quot.sound`) or fewer, and on nothing else (`results/lean-core-axioms.txt`,
  `results/lean-mathlib-axioms.txt`). No file contains `sorry`, `native_decide` or a declared axiom, and
  `run.sh` fails if one does.
- **What Lean cannot check:** where a statement rests on a fact about the hardware, the operating system or
  the code outside the model, the fact is a stated hypothesis of the theorem. The table below names it for
  each statement. The main ones are the ordering guarantees of the transport (5.1 to 5.3, 5.5), the page
  alignment of the buffers that the operating system returns (6.13), and the memo table of the rule tree
  (6.4 to 6.6).
- **By computation:** 18 of 18 checks pass (`results/computational.txt`). They cover 20 of the 21 statements.
  Proposition 5.2 rests on a guarantee of the transport, which a computation cannot test, and is not computed.
- **Versions:** Lean 4.36.0, Mathlib `v4.36.0`, Python 3.13 with numpy and scipy (`results/versions.txt`).

## How to run it

    ./run.sh

It needs Python 3 with numpy and scipy, and `elan`, the version manager of Lean (https://lean-lang.org). The
first run fetches Lean 4.36.0 and the compiled Mathlib, about 10 GB on disk in all. After that a run takes
about three and a half minutes: two and a half for the Python program, which uses about 3 GB of memory, and one
for the Lean builds. Where the compiled Mathlib cannot be fetched, `lake build` compiles Mathlib from source.
For the recorded run the download host could not be reached, so Mathlib was compiled from source, which took
about two hours on four cores and 14 GB on disk, and the run was `NO_MATHLIB_DOWNLOAD=1 ./run.sh`, which skips
the download. Without that setting, the download tool tries each of its 9,117 files in turn, for hours. The
parts run on their own too:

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
the file beside the thesis, and the table below gives the result of that reading for each statement.

Neither kind of check shows that the C and Python code of the middleware implement the pseudocode. Two models
are closer to the code than to the pseudocode: the allocator follows the batch allocation of the tier's code,
and the checksum is CRC-32 as zlib computes it, bit by bit.

## Statement by statement

Theorem names are given without the prefix `Thesis.`. "Proved" means that the Lean theorem states what the
thesis states, for the model described in the file, with the hypotheses in the last column.

| No. | Statement | By computation | In Lean | Hypotheses of the Lean theorem beyond the statement |
|---|---|---|---|---|
| 2.1 | The cache is exact | A small transformer in 64-bit arithmetic, 40 prompts, with a control without the mask | Proved. `lean-core`: `CacheExact.cache_exact`, `output_exact` | None. Any stack of causal layers, exact arithmetic |
| 5.1 | Slots are never overwritten in use | Model of the channel explored in full, 1,107,065 states, with a control | Proved. `lean-core`: `Channel.one_token`, `slot_free_when_credit_held`, `not_overwritten_while_read` | Completions on one endpoint come in posting order, and each write is delivered once (a reliable connection) |
| 5.2 | Notification never precedes data | Not computed | Proved. `lean-core`: `Notify.notification_follows_data`, `known_only_from_completion`; the control `separate_message_can_precede_data` | Fact 3 of Section 4.1.6, the completion of a write follows the placement of its bytes. It is the guarantee of the transport, as in the thesis |
| 5.3 | Reassembly is independent of arrival order | The same model | Proved. `lean-core`: `Reassembly.reassembly_any_order`, `reassembly_with_repeats`, and for several blobs at once `reassembly_and_delivery_any_order`, `blob_delivered_once`, `blob_not_delivered_early`, `only_sent_blobs_delivered` | Every chunk arrives once, in any order and interleaved with other blobs. Blob identifiers are distinct |
| 5.4 | Throughput bound | 4,000 random traces, and the bound is reached within 1.4 percent | Proved. `lean-mathlib`: `Throughput.writes_bound`, `throughput_bound`, `throughput_bound_long_period`, and `throughput_bound_long_period_of_run` with `lean-core`: `Channel.writes_in_period_le` | The durations of the round trips fit in the period and `t_credit` is their mean, which is the definition in the statement. Each write carries at most `B` bytes |
| 5.5 | Staging slots are not reused early | The same model, with a control | Proved. `lean-core`: `Channel.staging_not_reused_early` | As 5.1 |
| 6.1 | The static detector never reports decode | Exact for 2 to 128 layers from every starting layer | Proved. `lean-core`: `PhaseDetector.never_decode` | None. Every number of layers from 2 and every starting layer |
| 6.2 | The training objective has one minimum | Second derivatives and four starts, numerically | Proved. `lean-mathlib`: `Objective.J_strictConvexOn`, `J_unique_minimizer` | None beyond `η > 0`. Any training set, any number of features |
| 6.3 | A size cut-off per phase is representable | 200 random cut-offs, slopes and standardizations | Proved. `lean-mathlib`: `Cutoff.cutoff_representable` | None. Any number of other features, with any values |
| 6.4 | Each field belongs to one rule | 30,000 random decisions over 6,000 random policies | Proved. `lean-core`: `RuleTree.each_field_belongs_to_one_rule` | A leaf has one value during one decision. The memo table that provides this is not modeled |
| 6.5 | Stopping early does not change the decision | The same runs | Proved. `lean-core`: `RuleTree.run_eq_runFull` | As 6.4 |
| 6.6 | Linear cost | The same runs | Proved. `lean-core`: `RuleTree.cost_le_policySize` | As 6.4. Counts evaluated nodes |
| 6.7 | The rotation is orthogonal | Exact in integers for dimensions 1 to 1,024 | Proved. `lean-mathlib`: `Rotation.sylvester_mul_transpose`, `R_mul_transpose`, `R_transpose_mul`, `R_inner`, `R_norm_sq` | None. Every power of two. Real numbers, not floating point |
| 6.8 | Every rotated coordinate has mean 0 and variance 1/d | Exact over all sign patterns up to dimension 16 | Proved. `lean-mathlib`: `Rotation.rotated_coordinate_moments` | None. The mean is over all sign patterns, each equally likely |
| 6.9 | Conditions for a minimum (Lloyd and Max) | The eight levels reproduced | Proved. `lean-mathlib`: `LloydMax.thresholds_at_midpoints`, `levels_at_means`, `conditions_for_minimum` | At least two levels (`b` at least 1). The density has finite variance and is positive on an interval that contains the levels, as the thesis says |
| 6.10 | The mean of a sign times a normal variable | Numerical integration | Proved. `lean-mathlib`: `Sketch.sign_mean` | None. Jointly normal is Mathlib's Gaussian law of the pair, which allows a degenerate pair |
| 6.11 | The estimate is unbiased for normal projections | 20,000 sketches | Proved. `lean-mathlib`: `Sketch.unbiased`, and `Sketch.memLp_estimate`, which shows that the mean exists | At least one sign bit. The independence of the vectors from one another is not needed |
| 6.12 | Standard deviation of the estimate | The same sketches | Proved. `lean-mathlib`: `Sketch.std_le`, and `Sketch.memLp_estimate`, which shows that the variance exists | At least one sign bit. The entries have finite variance, which "variance 1" says |
| 6.13 | Every transfer meets the conditions of direct I/O | 160,000 random allocations and releases | Proved. `lean-core`: `Allocator.write_is_aligned`, `read_is_aligned`, `buffer_address_is_multiple`, `offsets_are_multiples`, `batch_offset_is_multiple` | The operating system places an anonymous memory map on a page boundary, and `A` divides the page size. Every block has at least one byte |
| 6.14 | No two blocks share space | The same runs | Proved. `lean-core`: `Allocator.no_two_blocks_share_space`, `allocateBatch_inv` | A release is of a range that is allocated. Every block has at least one byte |
| 6.15 | What the checksum detects | Order of x computed, and all one-bit and two-bit changes of a 64-byte block | Proved. `lean-core`: `Crc32.pow_order`, `pow_proper_divisors`, `crc32_check`, `odd_change_unreported`. `lean-mathlib`: `CrcComputation.crc32_detects_one_bit`, `crc32_detects_two_bits`, `crc32_detects_four_bytes`, `random_change_unreported_probability`, and the steps in `CrcDetection` and `CrcComputation` | None. The block read back has the length of the block written |

## What was rerun and redone on December 13, 2026

The question was whether the Lean proofs validate every statement of the thesis. Before this run, 15 of the
21 statements had a Lean theorem, two of them in part. The last recorded run was that of December 8, before
the thesis on `main` was reworked for the Library. Now:

- **Rerun from a clean state.** Both projects were built after deleting every compiled file, and Mathlib
  itself was compiled from source, because its compiled copy could not be downloaded here.
- **Proposition 5.2** is proved from fact 3 of Section 4.1.6 as the hypothesis, in a model in which the
  receiver learns of a chunk only from the completion of its write. A control model with a separate "done"
  message exhibits a run in which the receiver learns of a chunk before its bytes are in place.
- **Proposition 5.3** was proved for the chunks of one blob. It is now also proved for many blobs at once,
  their chunks interleaved in any order: every blob is delivered exactly once, with its bytes, and nothing
  else is delivered.
- **Proposition 5.4** took "between two writes to one slot lies a complete round trip of its credit" as a
  hypothesis. That step is now proved from the protocol model of 5.1 and joined to the bound.
- **Propositions 6.13 and 6.14** had a model that allocated one block at a time. The tier allocates one run
  per batch and records one slot per block (Algorithm 6.4, `storage_tier.py`), so the model now does the same,
  and the reads are covered as well as the writes. The thesis was right; the earlier model was not the one in
  the code.
- **Proposition 6.15** was proved in part: the arithmetic on machine words was not proved equal to the
  arithmetic of polynomials, and the sentence on random changes rested on the paper proof alone. Both are now
  proved, and the statement is proved for the CRC-32 function itself, including the step from "the checksum
  is unchanged" to "the generator divides the polynomial of the changed bits".
- **Propositions 6.2, 6.9, 6.11 and 6.12 and Lemma 6.10** had no Lean proof. Each has one now.

## What the work found in the thesis

Reading the proofs and running the checks found no false statement. On December 7 it found six places where a
statement or an algorithm needed tighter wording, and those are corrected in the thesis: the two completion
queues per class, the invariant of Proposition 6.14, the density condition and the number of rounds of the
quantizer, the definition of the credit time of Proposition 5.4, the key-length precondition of Algorithm 5.3,
and the bias sentence of the sketch.

The work of December 13 found the following. None of it changes a statement, and the first two are corrected
in the thesis.

- **The paragraph on the checks in Section 7.4.3** said that fifteen statements are proved in Lean, two of them
  in part, and that the training objective and the four statements about the levels and the sketch are not.
  It now says that all 21 are proved, and names the facts that are hypotheses.
- **The proof of Proposition 6.12** said that the terms of the estimate are independent and identically
  distributed. The hypotheses give independent terms but not identically distributed ones, since each vector
  may have its own distribution. The proof needs only independence, and it now says only that, as the Lean
  proof uses only that.
- **The arithmetic check** of the computational program compared values that the thesis no longer states
  (100 Gb/s, and a copy rate of 20 GB/s). It now checks the values of the thesis on `main`: the columns at
  10 Gb/s and 60 Gb/s of the table of lower bounds and the credit window at both rates.
