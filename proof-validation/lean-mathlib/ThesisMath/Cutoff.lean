import Mathlib

/-!
# Proposition 6.3, a size cut-off per phase is representable

Thesis, Section 6.2.3. The feature vector `φ(x)` of a transfer holds standardized features, among them the
two phase indicators `p` (prefill) and `e` (decode) and the products `t p` and `t e` with the logarithm `t`
of the size, and a last component that is the constant 1. The score of a next state is the dot product of
its weight vector with `φ(x)`.

The proposition: for two cut-offs `τ_P`, `τ_D` and two positive slopes `γ_P`, `γ_D` there are weights for
which the score of `s'` minus the score of `s''` is `-γ_P (t - τ_P)` for every prefill transfer and
`-γ_D (t - τ_D)` for every decode transfer, so that the model prefers `s'` exactly when `t < τ_P` in prefill
and exactly when `t < τ_D` in decode.

## The model

Standardizing a feature subtracts a constant `μ` and divides by a positive constant `σ`. The feature vector
is indexed by `(Fin 4 ⊕ Unit) ⊕ κ`: the four standardized features `t p`, `t e`, `p`, `e`, then the constant
1, then the other features of the transfer (any finite number `κ` of them, with any values `o`). A prefill
transfer has `p = 1` and `e = 0`, a decode transfer has `p = 0` and `e = 1`.

The weights of the proof are written out in `weights`, and `W_{s,s''}` is the zero vector.
-/

namespace Thesis.Cutoff

/-- The constants of the standardization of the four features the proposition uses. -/
structure Standardization where
  μ : Fin 4 → ℝ
  σ : Fin 4 → ℝ
  σ_pos : ∀ k, 0 < σ k

/-- The raw features `t p`, `t e`, `p`, `e`. -/
def raw (t p e : ℝ) : Fin 4 → ℝ := ![t * p, t * e, p, e]

/-- The feature vector: four standardized features, the constant 1, and the other features `o`. -/
noncomputable def φ {κ : Type} (S : Standardization) (t p e : ℝ) (o : κ → ℝ) : (Fin 4 ⊕ Unit) ⊕ κ → ℝ
  | Sum.inl (Sum.inl k) => (raw t p e k - S.μ k) / S.σ k
  | Sum.inl (Sum.inr _) => 1
  | Sum.inr j => o j

/-- The coefficients of the raw features in the difference of scores to be produced. -/
def coeffs (γP γD τP τD : ℝ) : Fin 4 → ℝ := ![-γP, -γD, γP * τP, γD * τD]

/-- The weight vector `W_{s,s'}` of the proof. -/
noncomputable def weights {κ : Type} (S : Standardization) (γP γD τP τD : ℝ) : (Fin 4 ⊕ Unit) ⊕ κ → ℝ
  | Sum.inl (Sum.inl k) => coeffs γP γD τP τD k * S.σ k
  | Sum.inl (Sum.inr _) => ∑ k, coeffs γP γD τP τD k * S.μ k
  | Sum.inr _ => 0

/-- The score of a weight vector on a feature vector: the dot product. -/
def score {ι : Type} [Fintype ι] (w f : ι → ℝ) : ℝ := ∑ i, w i * f i

/-- With the weights of the proof, the score is the linear combination of the raw features. -/
theorem score_weights {κ : Type} [Fintype κ] (S : Standardization) (γP γD τP τD t p e : ℝ) (o : κ → ℝ) :
    score (weights S γP γD τP τD) (φ S t p e o) = -γP * (t * p - τP * p) - γD * (t * e - τD * e) := by
  have key : ∀ k, coeffs γP γD τP τD k * S.σ k * ((raw t p e k - S.μ k) / S.σ k)
      = coeffs γP γD τP τD k * raw t p e k - coeffs γP γD τP τD k * S.μ k := by
    intro k
    have := (S.σ_pos k).ne'
    field_simp
  unfold score
  rw [Fintype.sum_sum_type, Fintype.sum_sum_type]
  simp only [weights, φ, key, Finset.sum_sub_distrib, zero_mul, Finset.sum_const_zero, mul_one,
    Finset.univ_unique, Finset.sum_singleton, add_zero]
  simp only [Fin.sum_univ_four, coeffs, raw]
  simp
  ring

/-- Proposition 6.3. -/
theorem cutoff_representable {κ : Type} [Fintype κ] (S : Standardization) (γP γD τP τD : ℝ)
    (hP : 0 < γP) (hD : 0 < γD) :
    ∃ W' W'' : (Fin 4 ⊕ Unit) ⊕ κ → ℝ,
      -- prefill transfers, p = 1 and e = 0
      (∀ t o, score W' (φ S t 1 0 o) - score W'' (φ S t 1 0 o) = -γP * (t - τP)) ∧
      -- decode transfers, p = 0 and e = 1
      (∀ t o, score W' (φ S t 0 1 o) - score W'' (φ S t 0 1 o) = -γD * (t - τD)) ∧
      -- the model prefers s' to s'' exactly below the cut-off of the phase
      (∀ t o, score W'' (φ S t 1 0 o) < score W' (φ S t 1 0 o) ↔ t < τP) ∧
      (∀ t o, score W'' (φ S t 0 1 o) < score W' (φ S t 0 1 o) ↔ t < τD) := by
  have zero : ∀ f : (Fin 4 ⊕ Unit) ⊕ κ → ℝ, score (fun _ => (0 : ℝ)) f = 0 := by
    intro f
    simp [score]
  have hpre : ∀ t (o : κ → ℝ), score (weights S γP γD τP τD) (φ S t 1 0 o) = -γP * (t - τP) := by
    intro t o
    rw [score_weights]
    ring
  have hdec : ∀ t (o : κ → ℝ), score (weights S γP γD τP τD) (φ S t 0 1 o) = -γD * (t - τD) := by
    intro t o
    rw [score_weights]
    ring
  refine ⟨weights S γP γD τP τD, fun _ => 0, ?_, ?_, ?_, ?_⟩
  · intro t o
    rw [zero, hpre, sub_zero]
  · intro t o
    rw [zero, hdec, sub_zero]
  · intro t o
    rw [zero, hpre]
    constructor
    · intro h
      nlinarith
    · intro h
      nlinarith
  · intro t o
    rw [zero, hdec]
    constructor
    · intro h
      nlinarith
    · intro h
      nlinarith

end Thesis.Cutoff
