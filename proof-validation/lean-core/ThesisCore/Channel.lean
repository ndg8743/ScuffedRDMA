/-!
# Proposition 5.1 and Lemma 5.5: slots and staging slots of the blob channel

Thesis, Section 5.3 and Algorithms 5.3 to 5.5.

* Proposition 5.1: "The sender writes a slot only while holding its credit, so no slot is written while its
  previous contents are still being read."
* Lemma 5.5: "The sender does not rewrite staging slot s until the earlier write that used it as a source
  has completed at the sender."

## The model

One direction of the channel: a sender, a receiver, and any set `σ` of slot numbers (finite or not). The
state holds what the algorithms hold, and two ghost fields that only the statements use.

* `credit s`: the sender holds the credit of receive slot `s`.
* `flying s`: writes to slot `s` that are posted and whose completion the receiver has not yet taken.
* `reading s`: chunks in slot `s` that the receiver is copying out (line 9 of Algorithm 5.5).
* `copied s`: chunks copied out whose credit message is not yet posted (between lines 9 and 10).
* `returning s`: credit messages for `s` that the sender has not yet processed.
* `posted c`, `done c`: operations posted, and completions reported, on the sender's endpoint of class `c`.
* `mark s`: line 9 of Algorithm 5.3, the class and number of the last write that read staging slot `s`.
* `src c k` (ghost): the staging slot that operation `k` of class `c` reads.
* `writes s`, `trips s` (ghost): how many writes to slot `s` have been posted, and how many times the
  sender has taken its credit back. They only count, for the last section of the file.

The steps are the six things that Algorithms 5.3 to 5.5 do to a slot, each with the condition under which
the algorithm does it. They may happen in any order and any number of times: `Reachable` is every state
that any interleaving produces. The counters are natural numbers, so the model does not assume that a slot
holds at most one chunk. That is what is proved.

The last section counts writes and round trips of a credit over any period of a run. It proves the step
that the throughput bound of Proposition 5.4 takes from this protocol: in any period, a slot that is
written `k` times completes at least `k - 1` round trips of its credit inside that period.

## What is assumed

* Completions on one endpoint are reported in the order in which the operations were posted (a reliable
  connection). In the model: operation `k` of class `c` is complete exactly when `k ≤ done c`.
* The transport delivers each write once. A lost or duplicated write is outside the model.

The Python program in `proof-validation/computational` explores a finite model with chunk contents and both directions;
this file proves the two properties for every number of slots and every interleaving.
-/

namespace Thesis.Channel

/-- The two traffic classes. The sender has one endpoint for each. -/
inductive Cls where
  | hot
  | cold
  deriving DecidableEq

/-- The function `f` with its value at `a` replaced by `b`. -/
def upd {α β : Type} [DecidableEq α] (f : α → β) (a : α) (b : β) : α → β :=
  fun x => if x = a then b else f x

@[simp] theorem upd_same {α β : Type} [DecidableEq α] (f : α → β) (a : α) (b : β) : upd f a b a = b := by
  simp [upd]

@[simp] theorem upd_other {α β : Type} [DecidableEq α] (f : α → β) (a x : α) (b : β) (h : x ≠ a) :
    upd f a b x = f x := by
  simp [upd, h]

structure State (σ : Type) where
  credit : σ → Bool
  flying : σ → Nat
  reading : σ → Nat
  copied : σ → Nat
  returning : σ → Nat
  posted : Cls → Nat
  done : Cls → Nat
  mark : σ → Option (Cls × Nat)
  src : Cls → Nat → Option σ
  writes : σ → Nat
  trips : σ → Nat

/-- At the start the sender holds every credit and nothing has been posted. -/
def init {σ : Type} : State σ where
  credit := fun _ => true
  flying := fun _ => 0
  reading := fun _ => 0
  copied := fun _ => 0
  returning := fun _ => 0
  posted := fun _ => 0
  done := fun _ => 0
  mark := fun _ => none
  src := fun _ _ => none
  writes := fun _ => 0
  trips := fun _ => 0

/-- Line 5 of Algorithm 5.4: the earlier write that read staging slot `s`, if there was one, is complete. -/
def StagingFree {σ : Type} (st : State σ) (s : σ) : Prop :=
  ∀ c n, st.mark s = some (c, n) → n ≤ st.done c

/-- One step of the protocol. -/
inductive Step {σ : Type} [DecidableEq σ] : State σ → State σ → Prop where
  /-- Algorithm 5.3, lines 6 to 9: the sender takes the credit of `s`, builds the chunk in staging slot
  `s`, posts the write on the endpoint of class `c`, and records the mark. -/
  | post (st : State σ) (s : σ) (c : Cls) (hcredit : st.credit s = true) (hfree : StagingFree st s) :
      Step st
        { st with
          credit := upd st.credit s false
          flying := upd st.flying s (st.flying s + 1)
          posted := upd st.posted c (st.posted c + 1)
          mark := upd st.mark s (some (c, st.posted c + 1))
          src := upd st.src c (upd (st.src c) (st.posted c + 1) (some s))
          writes := upd st.writes s (st.writes s + 1) }
  /-- The next completion on the sender's endpoint of class `c`, in posting order. -/
  | complete (st : State σ) (c : Cls) (h : st.done c < st.posted c) :
      Step st { st with done := upd st.done c (st.done c + 1) }
  /-- Algorithm 5.5, line 4: the receiver takes the completion of a write to slot `s`. -/
  | land (st : State σ) (s : σ) (h : 0 < st.flying s) :
      Step st
        { st with
          flying := upd st.flying s (st.flying s - 1)
          reading := upd st.reading s (st.reading s + 1) }
  /-- Algorithm 5.5, line 9: the receiver has copied the chunk out of slot `s`. -/
  | copy (st : State σ) (s : σ) (h : 0 < st.reading s) :
      Step st
        { st with
          reading := upd st.reading s (st.reading s - 1)
          copied := upd st.copied s (st.copied s + 1) }
  /-- Algorithm 5.5, line 10: the receiver posts the credit message, after the copy. -/
  | postCredit (st : State σ) (s : σ) (h : 0 < st.copied s) :
      Step st
        { st with
          copied := upd st.copied s (st.copied s - 1)
          returning := upd st.returning s (st.returning s + 1) }
  /-- Algorithm 5.5, line 6: the sender processes the credit message and holds the credit again. -/
  | takeCredit (st : State σ) (s : σ) (h : 0 < st.returning s) :
      Step st
        { st with
          returning := upd st.returning s (st.returning s - 1)
          credit := upd st.credit s true
          trips := upd st.trips s (st.trips s + 1) }

/-- Every state that some interleaving of the steps produces. -/
inductive Reachable {σ : Type} [DecidableEq σ] : State σ → Prop where
  | init : Reachable init
  | step {st st' : State σ} : Reachable st → Step st st' → Reachable st'

/-! ## Proposition 5.1 -/

/-- Conditions (A), (B) and (C) of the proof in the thesis, counted for one slot: the credit at the
sender, chunks on their way or being copied, and credits on their way back. -/
def tokens {σ : Type} (st : State σ) (s : σ) : Nat :=
  (if st.credit s = true then 1 else 0) + st.flying s + st.reading s + st.copied s + st.returning s

/-- "Exactly one of these holds for every slot at every moment." -/
theorem one_token {σ : Type} [DecidableEq σ] {st : State σ} (h : Reachable st) (x : σ) :
    tokens st x = 1 := by
  induction h with
  | init => simp [tokens, init]
  | @step st st' _ hstep ih =>
    cases hstep with
    | post s c hcredit hfree =>
      by_cases hx : x = s
      · subst hx
        simp [tokens, hcredit] at ih
        simp [tokens]
        omega
      · simpa [tokens, hx] using ih
    | complete c h => simpa [tokens] using ih
    | land s h =>
      by_cases hx : x = s
      · subst hx
        simp only [tokens] at ih
        simp only [tokens, upd_same]
        omega
      · simpa [tokens, hx] using ih
    | copy s h =>
      by_cases hx : x = s
      · subst hx
        simp only [tokens] at ih
        simp only [tokens, upd_same]
        omega
      · simpa [tokens, hx] using ih
    | postCredit s h =>
      by_cases hx : x = s
      · subst hx
        simp only [tokens] at ih
        simp only [tokens, upd_same]
        omega
      · simpa [tokens, hx] using ih
    | takeCredit s h =>
      by_cases hx : x = s
      · subst hx
        simp only [tokens] at ih
        simp only [tokens, upd_same]
        split at ih <;> simp <;> omega
      · simpa [tokens, hx] using ih

/-- **Proposition 5.1.** Whenever the sender holds the credit of a slot, which is the only condition under
which it posts a write to that slot, no chunk for that slot is on its way, none is being copied out, and no
credit for it is on its way back. -/
theorem slot_free_when_credit_held {σ : Type} [DecidableEq σ] {st : State σ} (h : Reachable st) (s : σ)
    (hcredit : st.credit s = true) :
    st.flying s = 0 ∧ st.reading s = 0 ∧ st.copied s = 0 ∧ st.returning s = 0 := by
  have := one_token h s
  simp [tokens, hcredit] at this
  omega

/-- The same property read from the side of the receiver: while a chunk in slot `s` is being copied out,
no write to `s` is on its way, so the slot is not overwritten while it is read. A slot holds at most one
chunk at any time. -/
theorem not_overwritten_while_read {σ : Type} [DecidableEq σ] {st : State σ} (h : Reachable st) (s : σ)
    (hread : 0 < st.reading s) : st.flying s = 0 ∧ st.reading s = 1 ∧ st.credit s = false := by
  have := one_token h s
  simp only [tokens] at this
  refine ⟨by omega, by omega, ?_⟩
  cases hc : st.credit s with
  | false => rfl
  | true => simp [hc] at this; omega

/-! ## Lemma 5.5 -/

/-- What the induction carries: an operation that reads a staging slot has a number between 1 and the
number of operations posted on its endpoint, and it is either complete or the one that the mark of its
staging slot names. -/
def StagingInv {σ : Type} (st : State σ) : Prop :=
  ∀ c k s, st.src c k = some s → (1 ≤ k ∧ k ≤ st.posted c) ∧ (k ≤ st.done c ∨ st.mark s = some (c, k))

theorem staging_inv {σ : Type} [DecidableEq σ] {st : State σ} (h : Reachable st) : StagingInv st := by
  induction h with
  | init =>
    intro c k s hsrc
    simp [init] at hsrc
  | @step st st' _ hstep ih =>
    cases hstep with
    | post s c hcredit hfree =>
      intro c' k s' hsrc
      simp only at hsrc ⊢
      by_cases hc : c' = c
      · subst hc
        by_cases hk : k = st.posted c' + 1
        · -- the operation that is posted in this step
          subst hk
          simp at hsrc
          subst hsrc
          refine ⟨by simp, Or.inr ?_⟩
          simp
        · -- an earlier operation of the same class
          simp [hk] at hsrc
          obtain ⟨⟨h1, h2⟩, hdone⟩ := ih c' k s' hsrc
          refine ⟨⟨h1, by simp; omega⟩, ?_⟩
          by_cases hs : s' = s
          · subst hs
            left
            cases hdone with
            | inl hd => simpa using hd
            | inr hm => simpa using hfree c' k hm
          · cases hdone with
            | inl hd => left; simpa using hd
            | inr hm => right; simpa [hs] using hm
      · -- an operation of the other class
        simp [hc] at hsrc
        obtain ⟨⟨h1, h2⟩, hdone⟩ := ih c' k s' hsrc
        refine ⟨⟨h1, by simp [hc]; exact h2⟩, ?_⟩
        by_cases hs : s' = s
        · subst hs
          left
          cases hdone with
          | inl hd => simpa using hd
          | inr hm => simpa using hfree c' k hm
        · cases hdone with
          | inl hd => left; simpa using hd
          | inr hm =>
            right
            simp [hs]
            exact hm
    | complete c hlt =>
      intro c' k s' hsrc
      obtain ⟨hb, hdone⟩ := ih c' k s' hsrc
      refine ⟨hb, ?_⟩
      cases hdone with
      | inl hd =>
        left
        by_cases hc : c' = c
        · subst hc; simp; omega
        · simpa [hc] using hd
      | inr hm => right; exact hm
    | land s h => exact ih
    | copy s h => exact ih
    | postCredit s h => exact ih
    | takeCredit s h => exact ih

/-- **Lemma 5.5.** When the sender is about to build a chunk in staging slot `s`, that is, when the
condition of line 5 of Algorithm 5.4 holds, every earlier operation that reads staging slot `s` has
completed at the sender. The algorithm checks only the last such operation; the lemma covers all of
them. -/
theorem staging_not_reused_early {σ : Type} [DecidableEq σ] {st : State σ} (h : Reachable st) (s : σ)
    (hfree : StagingFree st s) (c : Cls) (k : Nat) (hsrc : st.src c k = some s) : k ≤ st.done c := by
  obtain ⟨_, hdone⟩ := staging_inv h c k s hsrc
  cases hdone with
  | inl hd => exact hd
  | inr hm => exact hfree c k hm

/-! ## Writes and round trips of a credit, for Proposition 5.4 -/

/-- Every write to a slot starts a round trip of its credit, and the round trip ends when the sender takes
the credit back. So the writes to a slot are its completed round trips, plus one while the credit is
away. -/
theorem writes_eq_trips {σ : Type} [DecidableEq σ] {st : State σ} (h : Reachable st) (x : σ) :
    st.writes x = st.trips x + (if st.credit x = true then 0 else 1) := by
  induction h with
  | init => simp [init]
  | @step st st' hreach hstep ih =>
    cases hstep with
    | post s c hcredit hfree =>
      by_cases hx : x = s
      · subst hx
        simp [hcredit] at ih
        simp [ih]
      · simpa [hx] using ih
    | complete c h => simpa using ih
    | land s h => simpa using ih
    | copy s h => simpa using ih
    | postCredit s h => simpa using ih
    | takeCredit s h =>
      by_cases hx : x = s
      · subst hx
        have hfree := one_token hreach x
        simp only [tokens] at hfree
        have hc : st.credit x = false := by
          cases hcx : st.credit x with
          | false => rfl
          | true => simp [hcx] at hfree; omega
        simp [hc] at ih
        simp [ih]
      · simpa [hx] using ih

/-- A part of a run: `Steps st st'` when some steps lead from `st` to `st'`. -/
inductive Steps {σ : Type} [DecidableEq σ] : State σ → State σ → Prop where
  | refl (st : State σ) : Steps st st
  | step {st st' st'' : State σ} : Steps st st' → Step st' st'' → Steps st st''

theorem Steps.reachable {σ : Type} [DecidableEq σ] {st st' : State σ} (h : Reachable st)
    (h' : Steps st st') : Reachable st' := by
  induction h' with
  | refl => exact h
  | step _ hstep ih => exact Reachable.step ih hstep

/-- The two counters do not go down. -/
theorem Steps.mono {σ : Type} [DecidableEq σ] {st st' : State σ} (h' : Steps st st') (x : σ) :
    st.writes x ≤ st'.writes x ∧ st.trips x ≤ st'.trips x := by
  induction h' with
  | refl => exact ⟨Nat.le_refl _, Nat.le_refl _⟩
  | @step st' st'' _ hstep ih =>
    obtain ⟨h1, h2⟩ := ih
    cases hstep with
    | post s c hcredit hfree =>
      refine ⟨?_, h2⟩
      by_cases hx : x = s
      · subst hx; simp; omega
      · simpa [hx] using h1
    | complete c h => exact ⟨h1, h2⟩
    | land s h => exact ⟨h1, h2⟩
    | copy s h => exact ⟨h1, h2⟩
    | postCredit s h => exact ⟨h1, h2⟩
    | takeCredit s h =>
      refine ⟨h1, ?_⟩
      by_cases hx : x = s
      · subst hx; simp; omega
      · simpa [hx] using h2

/-- **The step that Proposition 5.4 takes from the protocol.** Observe any period of a run, from the state
`st` to the state `st'`. Let `k` be the number of writes to slot `x` in the period. The round trips of its
credit that lie inside the period are those that the sender completes in the period, less the one that was
already under way when the period began. Their number is `m`, and `k ≤ m + 1`: between two writes to one
slot lies one complete round trip of its credit. This is the hypothesis `hk` of
`proof-validation/lean-mathlib/ThesisMath/ThroughputBound.lean`. -/
theorem writes_in_period_le {σ : Type} [DecidableEq σ] {st st' : State σ} (h : Reachable st)
    (h' : Steps st st') (x : σ) :
    st'.writes x - st.writes x ≤
      (st'.trips x - st.trips x - (if st.credit x = true then 0 else 1)) + 1 := by
  have e0 := writes_eq_trips h x
  have e1 := writes_eq_trips (Steps.reachable h h') x
  obtain ⟨_, hm⟩ := Steps.mono h' x
  by_cases hc : st.credit x = true <;> by_cases hc' : st'.credit x = true <;>
    simp only [hc, hc', Bool.false_eq_true, ↓reduceIte] at e0 e1 ⊢ <;> omega

end Thesis.Channel
