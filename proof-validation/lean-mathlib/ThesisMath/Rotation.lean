import Mathlib

/-!
# Lemmas 6.7 and 6.8, the randomized Hadamard rotation

Thesis, Section 6.5.2 (the rotation) and Section 6.5.5 (the two lemmas). The Hadamard matrices are built
by doubling, `H_1 = (1)` and `H_2n = [[H_n, H_n], [H_n, -H_n]]`, `D` is a diagonal matrix of signs
`δ_1, ..., δ_d`, and the rotation is `R = (1 / √d) H_d D` for `d` a power of two.

* Lemma 6.7: `R Rᵀ = I`, hence `Rᵀ R = I`, `⟨R u, R v⟩ = ⟨u, v⟩` and `‖R u‖ = ‖u‖`.
* Lemma 6.8: for a unit vector `u` and signs that are independent and equally likely to be `+1` or `-1`,
  every coordinate of `R u` has mean 0 and variance `1 / d`.

## The model

The matrix of size `2^k` is indexed by a type that doubles at each step (`ι ⊕ ι`), which is the block form
of the thesis. `sylvester k` packs the index type with the matrix. "Independent and equally likely signs" is
the uniform choice among all `2^d` sign patterns, so a mean is the average over all patterns `ε : ι → Bool`,
with `δ_j = sgn (ε j)`.

The remark after Lemma 6.8, that a coordinate is close to a normal variable, is a statement about a limit
and is not formalized.
-/

namespace Thesis.Rotation

open Matrix Finset

/-! ## The Hadamard matrix -/

/-- The step of the induction: if `A Aᵀ = c I` then the doubled matrix `B = [[A, A], [A, -A]]` has
`B Bᵀ = 2 c I`. -/
theorem double_mul_transpose {n : Type} [Fintype n] [DecidableEq n] (A : Matrix n n ℝ) (c : ℝ)
    (h : A * Aᵀ = c • (1 : Matrix n n ℝ)) :
    fromBlocks A A A (-A) * (fromBlocks A A A (-A))ᵀ = (2 * c) • (1 : Matrix (n ⊕ n) (n ⊕ n) ℝ) := by
  rw [fromBlocks_transpose, fromBlocks_multiply]
  simp only [transpose_neg, Matrix.mul_neg, Matrix.neg_mul, neg_neg, h]
  rw [← fromBlocks_one, fromBlocks_smul]
  congr 1
  · rw [← add_smul]; congr 1; ring
  · simp
  · simp
  · rw [← add_smul]; congr 1; ring

/-- An index type with a square matrix over it. -/
structure Sq where
  ι : Type
  fintype : Fintype ι
  decEq : DecidableEq ι
  H : Matrix ι ι ℝ

attribute [instance] Sq.fintype Sq.decEq

/-- Doubling: `[[H, H], [H, -H]]`. -/
def Sq.double (S : Sq) : Sq where
  ι := S.ι ⊕ S.ι
  fintype := inferInstance
  decEq := inferInstance
  H := fromBlocks S.H S.H S.H (-S.H)

/-- The Hadamard matrix with `2^k` rows, by doubling `k` times from the matrix `(1)`. -/
def sylvester : ℕ → Sq
  | 0 => ⟨Unit, inferInstance, inferInstance, 1⟩
  | k + 1 => (sylvester k).double

/-- The matrix has `2^k` rows. -/
theorem card_sylvester (k : ℕ) : Fintype.card (sylvester k).ι = 2 ^ k := by
  induction k with
  | zero => rfl
  | succ k ih =>
    show Fintype.card ((sylvester k).ι ⊕ (sylvester k).ι) = 2 ^ (k + 1)
    rw [Fintype.card_sum, ih]
    ring

/-- Doubling keeps every entry `+1` or `-1`. -/
theorem fromBlocks_signs {n : Type} (A : Matrix n n ℝ) (h : ∀ i j, A i j = 1 ∨ A i j = -1) :
    ∀ i j : n ⊕ n, fromBlocks A A A (-A) i j = 1 ∨ fromBlocks A A A (-A) i j = -1 := by
  intro i j
  rcases i with i | i <;> rcases j with j | j
  · simpa using h i j
  · simpa using h i j
  · simpa using h i j
  · rcases h i j with h' | h'
    · right
      simp [h']
    · left
      simp [h']

theorem one_signs : ∀ i j : Unit, (1 : Matrix Unit Unit ℝ) i j = 1 ∨ (1 : Matrix Unit Unit ℝ) i j = -1 :=
  fun i j => Or.inl (by simp)

/-- Every entry is `+1` or `-1`. -/
theorem entry_sylvester : (k : ℕ) → ∀ i j : (sylvester k).ι,
    (sylvester k).H i j = 1 ∨ (sylvester k).H i j = -1
  | 0 => one_signs
  | k + 1 => fromBlocks_signs (sylvester k).H (entry_sylvester k)

/-- The first step of the proof of Lemma 6.7: `H_d H_dᵀ = d I`. -/
theorem sylvester_mul_transpose (k : ℕ) :
    (sylvester k).H * (sylvester k).Hᵀ = (2 ^ k : ℝ) • (1 : Matrix (sylvester k).ι (sylvester k).ι ℝ) := by
  induction k with
  | zero =>
    show (1 : Matrix Unit Unit ℝ) * (1 : Matrix Unit Unit ℝ)ᵀ = (2 ^ 0 : ℝ) • (1 : Matrix Unit Unit ℝ)
    simp
  | succ k ih =>
    have h := double_mul_transpose (sylvester k).H (2 ^ k) ih
    rw [pow_succ, mul_comm]
    exact h

/-! ## Lemma 6.7 -/

/-- The rotation `R = (1 / √d) H_d D` with `d = 2^k` and the signs `δ` on the diagonal of `D`. -/
noncomputable def R (k : ℕ) (δ : (sylvester k).ι → ℝ) : Matrix (sylvester k).ι (sylvester k).ι ℝ :=
  (1 / Real.sqrt (2 ^ k)) • ((sylvester k).H * diagonal δ)

/-- Lemma 6.7: `R Rᵀ = I`. -/
theorem R_mul_transpose (k : ℕ) (δ : (sylvester k).ι → ℝ) (hδ : ∀ j, δ j = 1 ∨ δ j = -1) :
    R k δ * (R k δ)ᵀ = 1 := by
  -- the sign matrix: D Dᵀ = I
  have hD : diagonal δ * (diagonal δ)ᵀ = (1 : Matrix (sylvester k).ι (sylvester k).ι ℝ) := by
    rw [diagonal_transpose, diagonal_mul_diagonal, ← diagonal_one]
    congr 1
    funext j
    rcases hδ j with h | h <;> rw [h] <;> norm_num
  have hd : (0 : ℝ) < 2 ^ k := by positivity
  have hs : (1 / Real.sqrt (2 ^ k)) * (1 / Real.sqrt (2 ^ k)) * (2 ^ k : ℝ) = 1 := by
    have := Real.mul_self_sqrt hd.le
    have hne : Real.sqrt (2 ^ k) ≠ 0 := (Real.sqrt_pos.mpr hd).ne'
    field_simp
    linarith
  -- the product
  unfold R
  rw [transpose_smul, transpose_mul, Matrix.smul_mul, Matrix.mul_smul, smul_smul,
    Matrix.mul_assoc, ← Matrix.mul_assoc (diagonal δ), hD, Matrix.one_mul, sylvester_mul_transpose,
    smul_smul, hs, one_smul]

/-- `Rᵀ` undoes `R`. -/
theorem R_transpose_mul (k : ℕ) (δ : (sylvester k).ι → ℝ) (hδ : ∀ j, δ j = 1 ∨ δ j = -1) :
    (R k δ)ᵀ * R k δ = 1 :=
  mul_eq_one_comm.mp (R_mul_transpose k δ hδ)

/-- The rotation keeps inner products: `⟨R u, R v⟩ = ⟨u, v⟩`. -/
theorem R_inner (k : ℕ) (δ : (sylvester k).ι → ℝ) (hδ : ∀ j, δ j = 1 ∨ δ j = -1)
    (u v : (sylvester k).ι → ℝ) :
    (R k δ *ᵥ u) ⬝ᵥ (R k δ *ᵥ v) = u ⬝ᵥ v := by
  rw [dotProduct_mulVec, ← mulVec_transpose, mulVec_mulVec, R_transpose_mul k δ hδ, one_mulVec]

/-- The rotation keeps lengths: `‖R u‖² = ‖u‖²`, the case `v = u`. -/
theorem R_norm_sq (k : ℕ) (δ : (sylvester k).ι → ℝ) (hδ : ∀ j, δ j = 1 ∨ δ j = -1)
    (u : (sylvester k).ι → ℝ) :
    (R k δ *ᵥ u) ⬝ᵥ (R k δ *ᵥ u) = u ⬝ᵥ u :=
  R_inner k δ hδ u u

/-! ## Lemma 6.8 -/

/-- The sign of a pattern at one position. -/
def sgn (b : Bool) : ℝ := if b then 1 else -1

theorem sgn_mul_self (b : Bool) : sgn b * sgn b = 1 := by
  cases b <;> simp [sgn]

theorem sgn_not (b : Bool) : sgn (!b) = -sgn b := by
  cases b <;> simp [sgn]

section Moments

variable {ι : Type} [Fintype ι] [DecidableEq ι]

/-- Changing the sign at position `j` in every pattern, as a rearrangement of the patterns. -/
def flip (j : ι) : (ι → Bool) ≃ (ι → Bool) where
  toFun ε := Function.update ε j (!ε j)
  invFun ε := Function.update ε j (!ε j)
  left_inv ε := by
    funext i
    by_cases h : i = j
    · subst h; simp
    · simp [Function.update_of_ne h]
  right_inv ε := by
    funext i
    by_cases h : i = j
    · subst h; simp
    · simp [Function.update_of_ne h]

/-- The mean of one sign is 0 (written as a sum over all patterns). -/
theorem sum_sgn (j : ι) : ∑ ε : ι → Bool, sgn (ε j) = 0 := by
  have h := Equiv.sum_comp (flip j) (fun ε : ι → Bool => sgn (ε j))
  have h2 : ∀ ε : ι → Bool, sgn ((flip j) ε j) = -sgn (ε j) := by
    intro ε
    show sgn (Function.update ε j (!ε j) j) = -sgn (ε j)
    rw [Function.update_self, sgn_not]
  simp only [h2, Finset.sum_neg_distrib] at h
  linarith

/-- The mean of a product of two signs is 1 for the same position and 0 for two positions. -/
theorem sum_sgn_mul_sgn (j l : ι) :
    ∑ ε : ι → Bool, sgn (ε j) * sgn (ε l) = if j = l then (2 : ℝ) ^ Fintype.card ι else 0 := by
  by_cases hjl : j = l
  · subst hjl
    simp [sgn_mul_self]
  · simp only [hjl, ↓reduceIte]
    have h := Equiv.sum_comp (flip j) (fun ε : ι → Bool => sgn (ε j) * sgn (ε l))
    have h2 : ∀ ε : ι → Bool, sgn ((flip j) ε j) * sgn ((flip j) ε l) = -(sgn (ε j) * sgn (ε l)) := by
      intro ε
      show sgn (Function.update ε j (!ε j) j) * sgn (Function.update ε j (!ε j) l) = -(sgn (ε j) * sgn (ε l))
      rw [Function.update_self, Function.update_of_ne (Ne.symm hjl), sgn_not]
      ring
    simp only [h2, Finset.sum_neg_distrib] at h
    linarith

/-- The sum over all sign patterns of a signed combination is 0. -/
theorem sum_combination (a : ι → ℝ) : ∑ ε : ι → Bool, ∑ j, a j * sgn (ε j) = 0 := by
  rw [Finset.sum_comm]
  simp only [← Finset.mul_sum, sum_sgn, mul_zero, Finset.sum_const_zero]

/-- The sum over all sign patterns of the square of a signed combination is `2^d` times the sum of the
squares of the coefficients. -/
theorem sum_combination_sq (a : ι → ℝ) :
    ∑ ε : ι → Bool, (∑ j, a j * sgn (ε j)) ^ 2 = (2 : ℝ) ^ Fintype.card ι * ∑ j, a j ^ 2 := by
  have expand : ∀ ε : ι → Bool, (∑ j, a j * sgn (ε j)) ^ 2
      = ∑ j, ∑ l, (a j * a l) * (sgn (ε j) * sgn (ε l)) := by
    intro ε
    rw [sq, Finset.sum_mul_sum]
    refine Finset.sum_congr rfl (fun j _ => Finset.sum_congr rfl (fun l _ => ?_))
    ring
  simp only [expand]
  rw [Finset.sum_comm]
  have inner : ∀ j, ∑ ε : ι → Bool, ∑ l, (a j * a l) * (sgn (ε j) * sgn (ε l))
      = (2 : ℝ) ^ Fintype.card ι * a j ^ 2 := by
    intro j
    rw [Finset.sum_comm]
    simp only [← Finset.mul_sum, sum_sgn_mul_sgn, mul_ite, mul_zero, Finset.sum_ite_eq, Finset.mem_univ,
      ↓reduceIte]
    ring
  simp only [inner, ← Finset.mul_sum]

end Moments

/-- The mean of a quantity over all sign patterns, each equally likely. -/
noncomputable def mean {ι : Type} [Fintype ι] [DecidableEq ι] (f : (ι → Bool) → ℝ) : ℝ :=
  (∑ ε, f ε) / (2 : ℝ) ^ Fintype.card ι

/-- Coordinate `i` of `R u` is `(1 / √d) Σ_j H_ij δ_j u_j`, the first equation of the proof of Lemma 6.8. -/
theorem R_mulVec_apply (k : ℕ) (δ u : (sylvester k).ι → ℝ) (i : (sylvester k).ι) :
    (R k δ *ᵥ u) i = (1 / Real.sqrt (2 ^ k)) * ∑ j, ((sylvester k).H i j * u j) * δ j := by
  unfold R
  rw [smul_mulVec, Pi.smul_apply, smul_eq_mul]
  congr 1
  simp only [mulVec, dotProduct, mul_diagonal]
  refine Finset.sum_congr rfl (fun j _ => ?_)
  ring

/-- Lemma 6.8: for a unit vector `u`, every coordinate of `R u` has mean 0 and second moment `1 / d` over
the sign patterns, with `d = 2^k`. The mean being 0, the second moment is the variance. -/
theorem rotated_coordinate_moments (k : ℕ) (u : (sylvester k).ι → ℝ) (hu : ∑ j, u j ^ 2 = 1)
    (i : (sylvester k).ι) :
    mean (fun ε => (R k (fun j => sgn (ε j)) *ᵥ u) i) = 0 ∧
    mean (fun ε => ((R k (fun j => sgn (ε j)) *ᵥ u) i) ^ 2) = 1 / (2 : ℝ) ^ k := by
  have hd : (0 : ℝ) < 2 ^ k := by positivity
  have hcard : (0 : ℝ) < (2 : ℝ) ^ Fintype.card (sylvester k).ι := by positivity
  have hsq : ∀ j, ((sylvester k).H i j * u j) ^ 2 = u j ^ 2 := by
    intro j
    rcases entry_sylvester k i j with h | h <;> rw [h] <;> ring
  have key : ∀ ε : (sylvester k).ι → Bool, (R k (fun j => sgn (ε j)) *ᵥ u) i
      = (1 / Real.sqrt (2 ^ k)) * ∑ j, ((sylvester k).H i j * u j) * sgn (ε j) := by
    intro ε
    rw [R_mulVec_apply]
  have hs : (1 / Real.sqrt (2 ^ k)) ^ 2 = 1 / (2 : ℝ) ^ k := by
    rw [div_pow, one_pow, Real.sq_sqrt hd.le]
  constructor
  · unfold mean
    simp only [key]
    rw [← Finset.mul_sum, sum_combination (ι := (sylvester k).ι), mul_zero, zero_div]
  · unfold mean
    simp only [key, mul_pow]
    rw [← Finset.mul_sum, sum_combination_sq (ι := (sylvester k).ι)]
    simp only [hsq, hu, mul_one, hs]
    field_simp

end Thesis.Rotation
