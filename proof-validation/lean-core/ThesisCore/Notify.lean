/-!
# Proposition 5.2: a notification never precedes its data

Thesis, Section 5.3.3: "The receiver learns of a chunk only from the completion of the write with immediate
data, and by fact 3 of Section 4.1.6, that completion follows the placement of every byte of the write."

## The model

Writes are named by any type `ω`, and write `w` has `len w` bytes. The state holds three things.

* `placed w i`: byte `i` of write `w` is in place in the memory of the receiver.
* `completed w`: the completion of `w`, which carries the immediate value, is in the completion queue of
  the receiver.
* `known w`: the receiver has learned of the chunk that `w` carries.

The steps are the three things that can happen, in any order and for any writes at once.

* `place`: the transport places one byte. Bytes are placed in any order (fact 2 of Section 4.1.6), and the
  bytes of different writes interleave.
* `complete`: the transport delivers the completion of `w`. It does so only when every byte of `w` is in
  place.
* `learn`: Algorithm 5.5, line 4. The receiver learns of a chunk by taking the completion of its write
  from the completion queue, and in no other way.

## What is assumed

The condition of the step `complete` is fact 3 of Section 4.1.6: "When the target receives the completion
of a write with immediate data, all bytes of that write are in place." It is the guarantee of a reliable
connection and is taken from the specification of the transport. It is the hypothesis of the proposition
and is not proved here. What is proved is that the design adds nothing that could break it: the receiver
has no second source of knowledge about a chunk.

## The control

The second half of the file models the design that the thesis rules out after the proof, a separate
"done" message on another endpoint. Nothing orders the arrival of that message after the placement of the
data, and `separate_message_can_precede_data` exhibits a run in which the receiver knows of a chunk whose
bytes are not in place.
-/

namespace Thesis.Notify

structure State (ω : Type) where
  placed : ω → Nat → Bool
  completed : ω → Bool
  known : ω → Bool

/-- Before anything is sent. -/
def init {ω : Type} : State ω where
  placed := fun _ _ => false
  completed := fun _ => false
  known := fun _ => false

/-- Every byte of write `w` is in place. -/
def AllPlaced {ω : Type} (len : ω → Nat) (st : State ω) (w : ω) : Prop :=
  ∀ i, i < len w → st.placed w i = true

/-- One step of the transport or of the receiver. -/
inductive Step {ω : Type} [DecidableEq ω] (len : ω → Nat) : State ω → State ω → Prop where
  /-- The transport places byte `i` of write `w`. -/
  | place (st : State ω) (w : ω) (i : Nat) (hi : i < len w) :
      Step len st { st with placed := fun w' j => if w' = w ∧ j = i then true else st.placed w' j }
  /-- The transport delivers the completion of `w`. The condition `fact3` is fact 3 of Section 4.1.6. -/
  | complete (st : State ω) (w : ω) (fact3 : AllPlaced len st w) :
      Step len st { st with completed := fun w' => if w' = w then true else st.completed w' }
  /-- Algorithm 5.5, line 4: the receiver takes the completion of `w` and so learns of its chunk. -/
  | learn (st : State ω) (w : ω) (h : st.completed w = true) :
      Step len st { st with known := fun w' => if w' = w then true else st.known w' }

/-- Every state that some interleaving of the steps produces. -/
inductive Reachable {ω : Type} [DecidableEq ω] (len : ω → Nat) : State ω → Prop where
  | init : Reachable len init
  | step {st st' : State ω} : Reachable len st → Step len st st' → Reachable len st'

/-- What the induction carries: a completion that was delivered belongs to a write whose bytes are all in
place, and the receiver knows only of chunks whose completion was delivered. -/
theorem invariant {ω : Type} [DecidableEq ω] {len : ω → Nat} {st : State ω} (h : Reachable len st) :
    (∀ w, st.completed w = true → AllPlaced len st w) ∧ (∀ w, st.known w = true → st.completed w = true) := by
  induction h with
  | init =>
    refine ⟨?_, ?_⟩
    · intro w hw; simp [init] at hw
    · intro w hw; simp [init] at hw
  | @step st st' _ hstep ih =>
    obtain ⟨hc, hk⟩ := ih
    cases hstep with
    | place w i hi =>
      refine ⟨?_, hk⟩
      intro w' hw' j hj
      have := hc w' hw' j hj
      simp only
      split
      · rfl
      · exact this
    | complete w fact3 =>
      refine ⟨?_, ?_⟩
      · intro w' hw'
        simp only at hw'
        by_cases hww : w' = w
        · subst hww; exact fact3
        · simp [hww] at hw'
          exact hc w' hw'
      · intro w' hw'
        have := hk w' hw'
        simp only
        split
        · rfl
        · exact this
    | learn w hcomp =>
      refine ⟨hc, ?_⟩
      intro w' hw'
      simp only at hw'
      by_cases hww : w' = w
      · subst hww; exact hcomp
      · simp [hww] at hw'
        exact hk w' hw'

/-- **Proposition 5.2.** Whenever the receiver knows of a chunk, every byte of the write that carried it is
in place. The notification does not precede the data. -/
theorem notification_follows_data {ω : Type} [DecidableEq ω] {len : ω → Nat} {st : State ω}
    (h : Reachable len st) (w : ω) (hknown : st.known w = true) : AllPlaced len st w :=
  (invariant h).1 w ((invariant h).2 w hknown)

/-- The receiver learns of a chunk only from the completion of its write. -/
theorem known_only_from_completion {ω : Type} [DecidableEq ω] {len : ω → Nat} {st : State ω}
    (h : Reachable len st) (w : ω) (hknown : st.known w = true) : st.completed w = true :=
  (invariant h).2 w hknown

/-! ## The control: a separate "done" message on another endpoint -/

/-- The design that sends the data in one write and a separate "done" message on another endpoint. Here
`completed w` stands for the arrival of the "done" message of `w`. No guarantee orders it after the
placement of the data, which travels on a different endpoint, so the step has no condition. -/
inductive StepSeparate {ω : Type} [DecidableEq ω] (len : ω → Nat) : State ω → State ω → Prop where
  | place (st : State ω) (w : ω) (i : Nat) (hi : i < len w) :
      StepSeparate len st { st with placed := fun w' j => if w' = w ∧ j = i then true else st.placed w' j }
  | doneArrives (st : State ω) (w : ω) :
      StepSeparate len st { st with completed := fun w' => if w' = w then true else st.completed w' }
  | learn (st : State ω) (w : ω) (h : st.completed w = true) :
      StepSeparate len st { st with known := fun w' => if w' = w then true else st.known w' }

inductive ReachableSeparate {ω : Type} [DecidableEq ω] (len : ω → Nat) : State ω → Prop where
  | init : ReachableSeparate len init
  | step {st st' : State ω} : ReachableSeparate len st → StepSeparate len st st' → ReachableSeparate len st'

/-- With a separate "done" message the property fails: for every write of at least one byte there is a
run in which the receiver knows of the chunk and its bytes are not in place. -/
theorem separate_message_can_precede_data {ω : Type} [DecidableEq ω] (len : ω → Nat) (w : ω)
    (hlen : 0 < len w) : ∃ st, ReachableSeparate len st ∧ st.known w = true ∧ ¬ AllPlaced len st w := by
  let s1 : State ω := { (init : State ω) with completed := fun w' => if w' = w then true else init.completed w' }
  let s2 : State ω := { s1 with known := fun w' => if w' = w then true else s1.known w' }
  have h1 : ReachableSeparate len s1 := ReachableSeparate.step ReachableSeparate.init (StepSeparate.doneArrives init w)
  have h2 : ReachableSeparate len s2 := ReachableSeparate.step h1 (StepSeparate.learn s1 w (by simp [s1]))
  refine ⟨s2, h2, by simp [s2], ?_⟩
  intro hall
  have := hall 0 hlen
  simp [s2, s1, init] at this

end Thesis.Notify
