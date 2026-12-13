import Mathlib
import ThesisCore.Channel

/-!
# Proposition 5.4, the throughput bound of the blob channel

Thesis, Section 5.3.3: with `N` receive slots of `B` bytes, and `t_credit` the mean duration of the round trip
of a credit over the round trips completed in the period observed, the throughput `X` over a long period
satisfies `X ≤ N B / t_credit`.

The proof in the thesis counts over a finite period of length `t_obs` and needs no steady state. This file
follows it step by step, over the real numbers.

## The model

* `k i` is the number of writes to slot `i` in the period, and `m i` the number of round trips of the credit
  of slot `i` that are completed inside the period, with the durations `dur i j`.
* `hk`: between two consecutive writes to the same slot lies one complete round trip of its credit, so
  `k i ≤ m i + 1`. It follows from the protocol (a slot is written only while its credit is held,
  Proposition 5.1). The first three theorems take it as a hypothesis; `throughput_bound_long_period_of_run`
  takes `k` and `m` from a run of the channel model of `lean-core`, where
  `Thesis.Channel.writes_in_period_le` proves it.
* `hfit`: the round trips of one slot follow each other inside the period, so their durations add up to at
  most `t_obs`.
* `hmean`: `t_credit` is the mean of all these durations.
* `hbytes`: each write carries at most `B` bytes.

## What is proved

`writes_bound` is the first displayed inequality of the proof, `(K - N) t_credit ≤ N t_obs`.
`throughput_bound` is the second, `X ≤ N B / t_obs + N B / t_credit`, for every period.
`throughput_bound_long_period` is the statement of the proposition: the first term is below any `ε > 0` once
the period is long enough. `throughput_bound_long_period_of_run` is the same for a period of a run of the
channel model, with `hk` proved.
-/

namespace Thesis.Throughput

open Finset

variable {N : ℕ}

/-- `(K - N) t_credit ≤ N t_obs`, where `K` is the number of all writes in the period. -/
theorem writes_bound (tobs tcredit : ℝ) (k m : Fin N → ℕ) (dur : (i : Fin N) → Fin (m i) → ℝ)
    (htc : 0 < tcredit)
    (hk : ∀ i, k i ≤ m i + 1)
    (hfit : ∀ i, ∑ j, dur i j ≤ tobs)
    (hmean : tcredit * ∑ i, (m i : ℝ) = ∑ i, ∑ j, dur i j) :
    ((∑ i, (k i : ℝ)) - N) * tcredit ≤ N * tobs := by
  -- at least K - N round trips are complete
  have h1 : ∑ i, (k i : ℝ) ≤ ∑ i, ((m i : ℝ) + 1) := by
    apply Finset.sum_le_sum
    intro i _
    exact_mod_cast hk i
  have h2 : ∑ i : Fin N, ((m i : ℝ) + 1) = (∑ i, (m i : ℝ)) + N := by
    rw [Finset.sum_add_distrib]
    simp
  -- their durations add up to at most N t_obs
  have h3 : ∑ i, ∑ j, dur i j ≤ N * tobs := by
    calc ∑ i, ∑ j, dur i j ≤ ∑ _i : Fin N, tobs := Finset.sum_le_sum (fun i _ => hfit i)
      _ = N * tobs := by simp
  have h4 : ((∑ i, (k i : ℝ)) - N) * tcredit ≤ (∑ i, (m i : ℝ)) * tcredit := by
    apply mul_le_mul_of_nonneg_right _ htc.le
    linarith
  linarith [mul_comm tcredit (∑ i, (m i : ℝ))]

/-- The bound for a period of any length: `X ≤ N B / t_obs + N B / t_credit`. -/
theorem throughput_bound (B tobs tcredit bytes : ℝ) (k m : Fin N → ℕ) (dur : (i : Fin N) → Fin (m i) → ℝ)
    (hB : 0 ≤ B) (htobs : 0 < tobs) (htc : 0 < tcredit)
    (hk : ∀ i, k i ≤ m i + 1)
    (hfit : ∀ i, ∑ j, dur i j ≤ tobs)
    (hmean : tcredit * ∑ i, (m i : ℝ) = ∑ i, ∑ j, dur i j)
    (hbytes : bytes ≤ B * ∑ i, (k i : ℝ)) :
    bytes / tobs ≤ N * B / tobs + N * B / tcredit := by
  have hw := writes_bound tobs tcredit k m dur htc hk hfit hmean
  have hK : ∑ i, (k i : ℝ) ≤ N + N * tobs / tcredit := by
    have : (∑ i, (k i : ℝ)) - N ≤ N * tobs / tcredit := by
      rw [le_div_iff₀ htc]
      exact hw
    linarith
  have h5 : bytes ≤ B * (N + N * tobs / tcredit) := le_trans hbytes (mul_le_mul_of_nonneg_left hK hB)
  have e : N * B / tobs + N * B / tcredit = B * (N + N * tobs / tcredit) / tobs := by
    field_simp
  rw [e]
  exact div_le_div_of_nonneg_right h5 htobs.le

/-- Proposition 5.4: over a long period the throughput is at most `N B / t_credit`. For every `ε > 0`, a
period of at least `N B / ε` seconds brings the throughput below `N B / t_credit + ε`. -/
theorem throughput_bound_long_period (B tobs tcredit bytes : ℝ) (k m : Fin N → ℕ)
    (dur : (i : Fin N) → Fin (m i) → ℝ)
    (hB : 0 ≤ B) (htobs : 0 < tobs) (htc : 0 < tcredit)
    (hk : ∀ i, k i ≤ m i + 1)
    (hfit : ∀ i, ∑ j, dur i j ≤ tobs)
    (hmean : tcredit * ∑ i, (m i : ℝ) = ∑ i, ∑ j, dur i j)
    (hbytes : bytes ≤ B * ∑ i, (k i : ℝ))
    (ε : ℝ) (hε : 0 < ε) (hlong : N * B / ε ≤ tobs) :
    bytes / tobs ≤ N * B / tcredit + ε := by
  have h := throughput_bound B tobs tcredit bytes k m dur hB htobs htc hk hfit hmean hbytes
  have h6 : N * B / tobs ≤ ε := by
    rw [div_le_iff₀ htobs]
    have := (div_le_iff₀ hε).mp hlong
    linarith [mul_comm tobs ε]
  linarith

/-! ## The bound for a run of the channel model

The model of the blob channel in `lean-core` (`ThesisCore/Channel.lean`) counts, for every slot, the writes
posted to it and the round trips of its credit that the sender has completed. Over a period of a run, from the
state `st` to the state `st'`, `writesIn` is the number of writes to a slot and `tripsIn` the number of round
trips of its credit that lie inside the period. `Thesis.Channel.writes_in_period_le` proves
`writesIn ≤ tripsIn + 1` from the protocol, so here `hk` is no longer a hypothesis. The durations of the round
trips and the bytes per write are outside the model of the protocol and stay hypotheses. -/

section Run

open Thesis.Channel

variable {σ : Type} [DecidableEq σ]

/-- The writes to slot `x` in the period from `st` to `st'`. -/
def writesIn (st st' : State σ) (x : σ) : ℕ := st'.writes x - st.writes x

/-- The round trips of the credit of slot `x` that lie inside the period from `st` to `st'`: those completed
in the period, less the one that was already under way when the period began. -/
def tripsIn (st st' : State σ) (x : σ) : ℕ :=
  st'.trips x - st.trips x - (if st.credit x = true then 0 else 1)

/-- Proposition 5.4 for any period of a run of the channel model, with `N` slots `slot i`. -/
theorem throughput_bound_long_period_of_run {st st' : State σ} (h : Reachable st) (h' : Steps st st')
    (slot : Fin N → σ) (B tobs tcredit bytes : ℝ) (dur : (i : Fin N) → Fin (tripsIn st st' (slot i)) → ℝ)
    (hB : 0 ≤ B) (htobs : 0 < tobs) (htc : 0 < tcredit)
    (hfit : ∀ i, ∑ j, dur i j ≤ tobs)
    (hmean : tcredit * ∑ i, (tripsIn st st' (slot i) : ℝ) = ∑ i, ∑ j, dur i j)
    (hbytes : bytes ≤ B * ∑ i, (writesIn st st' (slot i) : ℝ))
    (ε : ℝ) (hε : 0 < ε) (hlong : N * B / ε ≤ tobs) :
    bytes / tobs ≤ N * B / tcredit + ε :=
  throughput_bound_long_period B tobs tcredit bytes (fun i => writesIn st st' (slot i))
    (fun i => tripsIn st st' (slot i)) dur hB htobs htc
    (fun i => writes_in_period_le h h' (slot i)) hfit hmean hbytes ε hε hlong

end Run

end Thesis.Throughput
