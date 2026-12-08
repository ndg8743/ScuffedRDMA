/-!
# Proposition 6.1: the static detector never reports decode

Thesis, Section 6.2.1 and Algorithm 6.1 (function `Phase`): "Let L ≥ 2 be the number of layers of the
model, and suppose that transfers arrive layer by layer, with the layer numbers 0, 1, …, L−1 repeating.
Then the phase detector never reports decode."

## The model

`step` is function `Phase` of Algorithm 6.1, line by line. The window holds the last eight layer numbers
and is stored with the most recent number first. The detector starts with an empty window and the phase
"unknown". The traffic is the stream of layer numbers `(a + i) mod L`, which starts at any layer `a`.
-/

namespace Thesis.PhaseDetector

inductive Phase where
  | unknown
  | prefill
  | decode
  deriving DecidableEq, Repr

/-- The state of the detector: the window, most recent layer number first, and the phase reported last. -/
structure Detector where
  window : List Nat
  last : Phase

/-- Before the first transfer. -/
def init : Detector := ⟨[], Phase.unknown⟩

/-- "Every number is one more than the number before it." The list is stored newest first. -/
def risingByOne : List Nat → Bool
  | a :: b :: rest => a == b + 1 && risingByOne (b :: rest)
  | _ => true

/-- "The last three numbers are equal." -/
def lastThreeEqual : List Nat → Bool
  | a :: b :: c :: _ => a == b && b == c
  | _ => false

/-- Function `Phase` of Algorithm 6.1 for one transfer of layer `l`. -/
def step (d : Detector) (l : Nat) : Detector :=
  let w := (l :: d.window).take 8
  let ph :=
    if w.length < 3 then d.last
    else if risingByOne w then Phase.prefill
    else if lastThreeEqual w then Phase.decode
    else Phase.unknown
  ⟨w, ph⟩

/-- The layer number of transfer `i`: the numbers 0, …, L−1 repeating, starting at layer `a`. -/
def layer (L a i : Nat) : Nat := (a + i) % L

/-- The detector after the first `n` transfers of the stream. -/
def after (L a : Nat) : Nat → Detector
  | 0 => init
  | n + 1 => step (after L a n) (layer L a n)

/-- Consecutive layer numbers differ when the model has at least two layers. -/
theorem succ_mod_ne (L m : Nat) (hL : 2 ≤ L) : (m + 1) % L ≠ m % L := by
  intro h
  have hr : m % L < L := Nat.mod_lt _ (by omega)
  have h1 : (m + 1) % L = (m % L + 1) % L := by
    rw [Nat.add_mod, Nat.mod_eq_of_lt (show 1 < L by omega)]
  rw [h1] at h
  by_cases hlt : m % L + 1 < L
  · rw [Nat.mod_eq_of_lt hlt] at h
    omega
  · have hEq : m % L + 1 = L := by omega
    rw [hEq, Nat.mod_self] at h
    omega

theorem layer_succ_ne (L a n : Nat) (hL : 2 ≤ L) : layer L a (n + 1) ≠ layer L a n := by
  unfold layer
  have := succ_mod_ne L (a + n) hL
  rwa [← Nat.add_assoc]

/-- A window whose two most recent numbers differ does not have three equal numbers at its end. -/
theorem lastThreeEqual_false (a b : Nat) (rest : List Nat) (h : a ≠ b) :
    lastThreeEqual (a :: b :: rest) = false := by
  cases rest with
  | nil => rfl
  | cons c rest' =>
    simp [lastThreeEqual, h]

/-- What the induction carries: the last report is not decode, and the most recent number in the window
is the layer number of the last transfer. -/
theorem invariant (L a : Nat) (hL : 2 ≤ L) (n : Nat) :
    (after L a n).last ≠ Phase.decode ∧
    (∀ x rest, (after L a n).window = x :: rest → ∃ m, n = m + 1 ∧ x = layer L a m) := by
  induction n with
  | zero =>
    refine ⟨by simp [after, init], ?_⟩
    intro x rest h
    simp [after, init] at h
  | succ n ih =>
    obtain ⟨hlast, hwin⟩ := ih
    refine ⟨?_, ?_⟩
    · -- the report for transfer n
      show (step (after L a n) (layer L a n)).last ≠ Phase.decode
      unfold step
      simp only
      split
      · exact hlast
      · split
        · simp
        · split
          · -- "the last three are equal" cannot hold
            rename_i h3
            exfalso
            cases hw : (after L a n).window with
            | nil =>
              rw [hw] at h3
              simp [lastThreeEqual] at h3
            | cons x rest =>
              obtain ⟨m, hm, hx⟩ := hwin x rest hw
              rw [hw] at h3
              have hne : layer L a n ≠ x := by
                rw [hx, hm]
                exact layer_succ_ne L a m hL
              have htake : (layer L a n :: x :: rest).take 8 = layer L a n :: x :: rest.take 6 := by
                simp [List.take]
              rw [htake, lastThreeEqual_false _ _ _ hne] at h3
              exact Bool.noConfusion h3
          · simp
    · intro x rest h
      refine ⟨n, rfl, ?_⟩
      have : (step (after L a n) (layer L a n)).window = x :: rest := h
      unfold step at this
      simp [List.take] at this
      exact this.1.symm

/-- **Proposition 6.1.** On layer numbers 0, 1, …, L−1 repeating, with L at least 2 and from any starting
layer, the detector does not report decode after any number of transfers. -/
theorem never_decode (L a : Nat) (hL : 2 ≤ L) (n : Nat) : (after L a n).last ≠ Phase.decode :=
  (invariant L a hL n).1

/-- The statement fails for a model with one layer, which is why the proposition needs `L ≥ 2`: three
transfers of layer 0 are reported as decode. -/
example : (after 1 0 3).last = Phase.decode := by decide

/-- A check of the model against the thesis: with 40 layers the stream is labeled prefill while the window
lies inside one pass, and unknown when it holds the wrap from layer 39 to layer 0. -/
example : (after 40 0 20).last = Phase.prefill := by decide
example : (after 40 0 42).last = Phase.unknown := by decide

end Thesis.PhaseDetector
