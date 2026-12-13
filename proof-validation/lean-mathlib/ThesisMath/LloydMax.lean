import Mathlib

/-!
# Proposition 6.9: conditions for a minimum of the quantizer's error

Thesis, Section 6.5.5 ("The Scalar Quantizer"). Let `Y` be a random coordinate with finite variance and a
density `f` that is positive on an interval that contains the levels. A quantizer has `K` levels
`c₁ < ⋯ < c_K` and thresholds `θ₀ = -∞ < θ₁ < ⋯ < θ_{K-1} < θ_K = ∞`, and replaces a value in cell `k`, the
interval from `θ_{k-1}` to `θ_k`, by `c_k`. Its mean squared error is (Equation 6.25)

  MSE = Σₖ ∫_{θ_{k-1}}^{θ_k} (y - c_k)² f(y) dy.

**Proposition 6.9.** If the levels and thresholds minimize the mean squared error, then each threshold is
midway between its two levels, `θ_k = (c_k + c_{k+1})/2`, and each level is the mean of `Y` over its cell,
`c_k = E[Y | θ_{k-1} < Y ≤ θ_k]`.

## The model

* `K = m + 1` levels `c : Fin (m + 1) → ℝ` and `m` thresholds `θ : Fin m → ℝ`, both strictly increasing.
  Indices count from 0, so `θ i` lies between the levels `c i` and `c (i + 1)`.
* `cell θ y` is the number of thresholds below `y`; it is `k` exactly when `θ_{k-1} < y ≤ θ_k` (with the
  conventions `θ₋₁ = -∞` and `θ_m = ∞`), so the cells are those of the thesis. `level c θ y` is the level of
  the cell of `y`.
* `mse f c θ = ∫ (y - level c θ y)² f(y) dy`, the integral of Equation 6.25 written over the whole line.
* The density `f` is measurable, not negative and integrable, `y² f(y)` is integrable (finite variance), and
  `f` is positive on `[c₀, c_m]`, the smallest interval that contains the levels.
* The mean of `Y` over a cell `A` is `(∫_A y f(y) dy) / (∫_A f(y) dy)`, the conditional mean.
* `K ≥ 2` (`0 < m`), as `K = 2^b` with `b ≥ 1` in the thesis.

The minimum is over all quantizers, that is over all strictly increasing levels and thresholds.

## The proof

As in the thesis. For the thresholds, the quantizer is compared with the one that has the same levels and
every threshold at its midpoint, which sends every value to a nearest level. Where a threshold is off its
midpoint, an interval of values, on which `f` is positive, goes to a level that is not nearest, so the error
is larger. For the levels, the error is a quadratic function of one level when the others and the thresholds
are fixed, and its derivative at a minimum is zero. The cell of each level has positive probability, because
it contains an interval around the level on which `f` is positive.
-/

namespace Thesis.LloydMax

open MeasureTheory Set Filter Topology

variable {m : ℕ}

/-! ## Cells and levels -/

/-- The number of thresholds below `y`. -/
noncomputable def cell (θ : Fin m → ℝ) (y : ℝ) : ℕ := (Finset.univ.filter (fun i => θ i < y)).card

theorem cell_le (θ : Fin m → ℝ) (y : ℝ) : cell θ y ≤ m := by
  unfold cell
  calc _ ≤ (Finset.univ : Finset (Fin m)).card := Finset.card_filter_le _ _
    _ = m := by simp

/-- The level that replaces `y`. -/
noncomputable def level (c : Fin (m + 1) → ℝ) (θ : Fin m → ℝ) (y : ℝ) : ℝ :=
  c ⟨cell θ y, Nat.lt_succ_of_le (cell_le θ y)⟩

/-- Equation 6.25: the mean squared error of the quantizer for the density `f`. -/
noncomputable def mse (f : ℝ → ℝ) (c : Fin (m + 1) → ℝ) (θ : Fin m → ℝ) : ℝ :=
  ∫ y, (y - level c θ y) ^ 2 * f y

/-- Cell `k`: the values with `k` thresholds below them, `θ_{k-1} < y ≤ θ_k`. -/
def cellSet (θ : Fin m → ℝ) (k : Fin (m + 1)) : Set ℝ := {y | cell θ y = k.val}

/-- The mean of `Y` over a set of values, for the density `f`. -/
noncomputable def condMean (f : ℝ → ℝ) (A : Set ℝ) : ℝ := (∫ y in A, y * f y) / (∫ y in A, f y)

/-- The thresholds midway between the levels. -/
noncomputable def mid (c : Fin (m + 1) → ℝ) (i : Fin m) : ℝ := (c i.castSucc + c i.succ) / 2

/-- For increasing thresholds, threshold `i` is below `y` exactly when `i` is below the cell of `y`. -/
theorem lt_iff_lt_cell (θ : Fin m → ℝ) (hθ : StrictMono θ) (y : ℝ) (i : Fin m) :
    θ i < y ↔ i.val < cell θ y := by
  constructor
  · intro h
    have hsub : Finset.Iic i ⊆ Finset.univ.filter (fun j => θ j < y) := by
      intro j hj
      rw [Finset.mem_Iic] at hj
      simp only [Finset.mem_filter, Finset.mem_univ, true_and]
      exact lt_of_le_of_lt (hθ.monotone hj) h
    have := Finset.card_le_card hsub
    rw [Fin.card_Iic] at this
    unfold cell
    omega
  · intro h
    by_contra hn
    have hsub : Finset.univ.filter (fun j => θ j < y) ⊆ Finset.Iio i := by
      intro j hj
      simp only [Finset.mem_filter, Finset.mem_univ, true_and] at hj
      rw [Finset.mem_Iio]
      by_contra hji
      exact hn (lt_of_le_of_lt (hθ.monotone (not_lt.mp hji)) hj)
    have := Finset.card_le_card hsub
    rw [Fin.card_Iio] at this
    unfold cell at h
    omega

theorem mid_strictMono (c : Fin (m + 1) → ℝ) (hc : StrictMono c) : StrictMono (mid c) := by
  intro i j hij
  unfold mid
  have h1 : c i.castSucc < c j.castSucc := hc (Fin.castSucc_lt_castSucc_iff.mpr hij)
  have h2 : c i.succ < c j.succ := hc (Fin.succ_lt_succ_iff.mpr hij)
  linarith

theorem c_lt (c : Fin (m + 1) → ℝ) (hc : StrictMono c) {a b : ℕ} (ha : a < m + 1) (hb : b < m + 1) (h : a < b) :
    c ⟨a, ha⟩ < c ⟨b, hb⟩ := hc (Fin.mk_lt_mk.mpr h)

theorem c_le (c : Fin (m + 1) → ℝ) (hc : StrictMono c) {a b : ℕ} (ha : a < m + 1) (hb : b < m + 1) (h : a ≤ b) :
    c ⟨a, ha⟩ ≤ c ⟨b, hb⟩ := hc.monotone (Fin.mk_le_mk.mpr h)

theorem mid_mk (c : Fin (m + 1) → ℝ) (i : ℕ) (hi : i < m) :
    mid c ⟨i, hi⟩ = (c ⟨i, by omega⟩ + c ⟨i + 1, by omega⟩) / 2 := rfl

/-- With the thresholds at the midpoints, every value goes to a nearest level. -/
theorem nearest (c : Fin (m + 1) → ℝ) (hc : StrictMono c) (y : ℝ) (j : Fin (m + 1)) :
    (y - level c (mid c) y) ^ 2 ≤ (y - c j) ^ 2 := by
  have hkm : cell (mid c) y ≤ m := cell_le _ _
  unfold level
  set k := cell (mid c) y with hk
  rcases lt_trichotomy j.val k with hjk | hjk | hjk
  · -- a level below: the midpoint between levels k - 1 and k is below y
    have hbelow : mid c ⟨k - 1, by omega⟩ < y :=
      (lt_iff_lt_cell (mid c) (mid_strictMono c hc) y _).mpr (by simp only; omega)
    rw [mid_mk c (k - 1) (by omega)] at hbelow
    have e : k - 1 + 1 = k := by omega
    have hck : c ⟨k - 1, by omega⟩ < c ⟨k - 1 + 1, by omega⟩ := c_lt c hc _ _ (by omega)
    have hcj : c j ≤ c ⟨k - 1, by omega⟩ := c_le c hc j.isLt _ (by omega)
    simp only [e] at hbelow hck
    have h1 : 0 < c ⟨k, by omega⟩ - c j := by linarith
    have h2 : 0 < 2 * y - c j - c ⟨k, by omega⟩ := by linarith
    nlinarith [mul_pos h1 h2]
  · have : j = ⟨k, by omega⟩ := Fin.ext hjk
    rw [this]
  · -- a level above: y is at most the midpoint between levels k and k + 1
    have hkm' : k < m := by omega
    have habove : y ≤ mid c ⟨k, hkm'⟩ := by
      by_contra h
      have := (lt_iff_lt_cell (mid c) (mid_strictMono c hc) y ⟨k, hkm'⟩).mp (not_le.mp h)
      simp only at this
      omega
    rw [mid_mk c k hkm'] at habove
    have hck : c ⟨k, by omega⟩ < c ⟨k + 1, by omega⟩ := c_lt c hc _ _ (by omega)
    have hcj : c ⟨k + 1, by omega⟩ ≤ c j := c_le c hc _ j.isLt (by omega)
    have h1 : 0 < c j - c ⟨k, by omega⟩ := by linarith
    have h2 : 0 ≤ c j + c ⟨k, by omega⟩ - 2 * y := by linarith
    nlinarith [mul_nonneg h1.le h2]

/-! ## Measurability and integrability -/

theorem cell_eq_sum (θ : Fin m → ℝ) (y : ℝ) : cell θ y = ∑ i, if θ i < y then 1 else 0 := by
  unfold cell
  rw [Finset.card_filter]

theorem measurable_cell (θ : Fin m → ℝ) : Measurable (cell θ) := by
  have e : cell θ = fun y => ∑ i, if θ i < y then 1 else 0 := funext (cell_eq_sum θ)
  rw [e]
  apply Finset.measurable_sum
  intro i _
  exact Measurable.ite measurableSet_Ioi measurable_const measurable_const

theorem measurable_level (c : Fin (m + 1) → ℝ) (θ : Fin m → ℝ) : Measurable (level c θ) := by
  have e : level c θ = (fun n : ℕ => if h : n < m + 1 then c ⟨n, h⟩ else 0) ∘ cell θ := by
    funext y
    simp only [Function.comp, level, Nat.lt_succ_of_le (cell_le θ y), dite_true]
  rw [e]
  exact measurable_from_nat.comp (measurable_cell θ)

theorem measurableSet_cellSet (θ : Fin m → ℝ) (k : Fin (m + 1)) : MeasurableSet (cellSet θ k) :=
  measurable_cell θ (measurableSet_singleton k.val)

/-- The assumptions on the density. -/
structure Density (f : ℝ → ℝ) : Prop where
  meas : Measurable f
  nonneg : ∀ y, 0 ≤ f y
  int : Integrable f
  sq : Integrable (fun y => y ^ 2 * f y)

theorem Density.mul_id {f : ℝ → ℝ} (hf : Density f) : Integrable (fun y => y * f y) := by
  apply Integrable.mono' (hf.int.add hf.sq)
  · exact (measurable_id.mul hf.meas).aestronglyMeasurable
  · refine Eventually.of_forall (fun y => ?_)
    rw [Real.norm_eq_abs, abs_mul, abs_of_nonneg (hf.nonneg y)]
    have h1 : |y| ≤ 1 + y ^ 2 := by
      rcases le_total 0 y with h | h
      · rw [abs_of_nonneg h]; nlinarith
      · rw [abs_of_nonpos h]; nlinarith
    calc |y| * f y ≤ (1 + y ^ 2) * f y := mul_le_mul_of_nonneg_right h1 (hf.nonneg y)
      _ = f y + y ^ 2 * f y := by ring

theorem integrable_err {f : ℝ → ℝ} (hf : Density f) (c : Fin (m + 1) → ℝ) (θ : Fin m → ℝ) :
    Integrable (fun y => (y - level c θ y) ^ 2 * f y) := by
  set L := ∑ k, |c k| with hL
  have hbound : ∀ y, |level c θ y| ≤ L := fun y =>
    Finset.single_le_sum (f := fun k => |c k|) (fun k _ => abs_nonneg _) (Finset.mem_univ _)
  apply Integrable.mono' ((hf.sq.const_mul 2).add (hf.int.const_mul (2 * L ^ 2)))
  · exact (((measurable_id.sub (measurable_level c θ)).pow_const 2).mul hf.meas).aestronglyMeasurable
  · refine Eventually.of_forall (fun y => ?_)
    rw [Real.norm_eq_abs, abs_mul, abs_of_nonneg (sq_nonneg _), abs_of_nonneg (hf.nonneg y)]
    have hl : level c θ y ^ 2 ≤ L ^ 2 := by
      have := hbound y
      nlinarith [abs_nonneg (level c θ y), sq_abs (level c θ y)]
    have h1 : (y - level c θ y) ^ 2 ≤ 2 * y ^ 2 + 2 * L ^ 2 := by nlinarith [sq_nonneg (y + level c θ y)]
    calc (y - level c θ y) ^ 2 * f y ≤ (2 * y ^ 2 + 2 * L ^ 2) * f y :=
          mul_le_mul_of_nonneg_right h1 (hf.nonneg y)
      _ = 2 * (y ^ 2 * f y) + 2 * L ^ 2 * f y := by ring

/-! ## The thresholds -/

/-- Where a threshold is off its midpoint, an interval of values inside `[c₀, c_m]` is sent to a level that is
not nearest. -/
theorem off_midpoint (c : Fin (m + 1) → ℝ) (hc : StrictMono c) (θ : Fin m → ℝ) (hθ : StrictMono θ)
    (i : Fin m) (hi : θ i ≠ mid c i) :
    ∃ a b, a < b ∧ Ioo a b ⊆ Icc (c 0) (c (Fin.last m)) ∧
      ∀ y ∈ Ioo a b, (y - level c (mid c) y) ^ 2 < (y - level c θ y) ^ 2 := by
  have hci : c i.castSucc < c i.succ := hc Fin.castSucc_lt_succ
  have hmid1 : c i.castSucc < mid c i := by unfold mid; linarith
  have hmid2 : mid c i < c i.succ := by unfold mid; linarith
  have h0 : c 0 ≤ c i.castSucc := hc.monotone (Fin.zero_le _)
  have hl : c i.succ ≤ c (Fin.last m) := hc.monotone (Fin.le_last _)
  rcases lt_or_gt_of_ne hi with hlt | hgt
  · -- the threshold is below its midpoint: values just below the midpoint go to a level above
    refine ⟨max (θ i) (c i.castSucc), mid c i, max_lt hlt hmid1, ?_, ?_⟩
    · intro y hy
      exact ⟨by linarith [le_max_right (θ i) (c i.castSucc), hy.1], by linarith [hy.2]⟩
    · intro y hy
      have hy1 : θ i < y := lt_of_le_of_lt (le_max_left _ _) hy.1
      have hy2 : c i.castSucc < y := lt_of_le_of_lt (le_max_right _ _) hy.1
      have hy3 : y < mid c i := hy.2
      have hcell : i.val < cell θ y := (lt_iff_lt_cell θ hθ y i).mp hy1
      have hj : c i.succ ≤ level c θ y := by
        unfold level
        exact hc.monotone (Fin.le_iff_val_le_val.mpr (by simp only [Fin.val_succ]; omega))
      have hnear := nearest c hc y i.castSucc
      unfold mid at hy3
      have e1 : 0 < c i.succ - c i.castSucc := by linarith
      have e2 : 0 < c i.castSucc + c i.succ - 2 * y := by linarith
      have e3 : 0 ≤ level c θ y - c i.succ := by linarith
      have e4 : 0 < c i.succ - y := by linarith
      nlinarith [mul_pos e1 e2, mul_nonneg e3 e4.le]
  · -- the threshold is above its midpoint: values just above the midpoint go to a level below
    refine ⟨mid c i, min (θ i) (c i.succ), lt_min hgt hmid2, ?_, ?_⟩
    · intro y hy
      exact ⟨by linarith [hy.1], by linarith [min_le_right (θ i) (c i.succ), hy.2]⟩
    · intro y hy
      have hy1 : y < θ i := lt_of_lt_of_le hy.2 (min_le_left _ _)
      have hy2 : y < c i.succ := lt_of_lt_of_le hy.2 (min_le_right _ _)
      have hy3 : mid c i < y := hy.1
      have hcell : cell θ y ≤ i.val := by
        by_contra h
        have := (lt_iff_lt_cell θ hθ y i).mpr (not_le.mp h)
        linarith
      have hj : level c θ y ≤ c i.castSucc := by
        unfold level
        exact hc.monotone (Fin.le_iff_val_le_val.mpr (by simp only [Fin.val_castSucc]; omega))
      have hnear := nearest c hc y i.succ
      unfold mid at hy3
      have e1 : 0 < c i.succ - c i.castSucc := by linarith
      have e2 : 0 < 2 * y - c i.castSucc - c i.succ := by linarith
      have e3 : 0 ≤ c i.castSucc - level c θ y := by linarith
      have e4 : 0 < y - c i.castSucc := by linarith
      nlinarith [mul_pos e1 e2, mul_nonneg e3 e4.le]

/-- **Proposition 6.9, the thresholds.** At a minimum of the error, every threshold is midway between its two
levels. -/
theorem thresholds_at_midpoints {f : ℝ → ℝ} (hf : Density f) (c : Fin (m + 1) → ℝ) (hc : StrictMono c)
    (θ : Fin m → ℝ) (hθ : StrictMono θ) (hpos : ∀ y ∈ Icc (c 0) (c (Fin.last m)), 0 < f y)
    (hmin : ∀ (c' : Fin (m + 1) → ℝ) (θ' : Fin m → ℝ), StrictMono c' → StrictMono θ' →
      mse f c θ ≤ mse f c' θ') :
    ∀ i, θ i = (c i.castSucc + c i.succ) / 2 := by
  intro i
  by_contra hi
  obtain ⟨a, b, hab, hsub, hlt⟩ := off_midpoint c hc θ hθ i hi
  set D : ℝ → ℝ := fun y => ((y - level c θ y) ^ 2 - (y - level c (mid c) y) ^ 2) * f y with hD
  have hD_nonneg : 0 ≤ D := by
    intro y
    have := nearest c hc y ⟨cell θ y, Nat.lt_succ_of_le (cell_le θ y)⟩
    exact mul_nonneg (by unfold level at this ⊢; linarith) (hf.nonneg y)
  have hD_int : Integrable D := by
    have := (integrable_err hf c θ).sub (integrable_err hf c (mid c))
    refine this.congr (Eventually.of_forall (fun y => ?_))
    simp only [hD, Pi.sub_apply]
    ring
  have hpos_int : 0 < ∫ y, D y := by
    rw [integral_pos_iff_support_of_nonneg hD_nonneg hD_int]
    have hsupp : Ioo a b ⊆ Function.support D := by
      intro y hy
      have hfy := hpos y (hsub hy)
      have := hlt y hy
      simp only [Function.mem_support, hD]
      exact (mul_pos (by linarith) hfy).ne'
    calc (0 : ENNReal) < volume (Ioo a b) := by rw [Real.volume_Ioo]; simp [hab]
      _ ≤ volume (Function.support D) := measure_mono hsupp
  have hsplit : ∫ y, D y = mse f c θ - mse f c (mid c) := by
    unfold mse
    rw [← integral_sub (integrable_err hf c θ) (integrable_err hf c (mid c))]
    congr 1
    funext y
    simp only [hD]
    ring
  have := hmin c (mid c) hc (mid_strictMono c hc)
  linarith

/-! ## The levels -/

/-- Changing one level changes the error by a quadratic in the change. -/
theorem mse_update {f : ℝ → ℝ} (hf : Density f) (c : Fin (m + 1) → ℝ) (θ : Fin m → ℝ) (k : Fin (m + 1))
    (t : ℝ) :
    mse f (Function.update c k (c k + t)) θ = mse f c θ + t ^ 2 * (∫ y in cellSet θ k, f y)
      - 2 * t * ((∫ y in cellSet θ k, y * f y) - c k * ∫ y in cellSet θ k, f y) := by
  have hs := measurableSet_cellSet θ k
  have hlev_in : ∀ y, y ∈ cellSet θ k → level (Function.update c k (c k + t)) θ y = c k + t := by
    intro y hy
    unfold level
    have : (⟨cell θ y, Nat.lt_succ_of_le (cell_le θ y)⟩ : Fin (m + 1)) = k := Fin.ext hy
    rw [this, Function.update_self]
  have hlev_out : ∀ y, y ∉ cellSet θ k → level (Function.update c k (c k + t)) θ y = level c θ y := by
    intro y hy
    unfold level
    have : (⟨cell θ y, Nat.lt_succ_of_le (cell_le θ y)⟩ : Fin (m + 1)) ≠ k := fun h => hy (by
      show cell θ y = k.val
      rw [← h])
    rw [Function.update_of_ne this]
  have hdiff : (fun y => (y - level (Function.update c k (c k + t)) θ y) ^ 2 * f y
      - (y - level c θ y) ^ 2 * f y) =
      (cellSet θ k).indicator (fun y => t ^ 2 * f y - 2 * t * (y * f y - c k * f y)) := by
    funext y
    by_cases hy : y ∈ cellSet θ k
    · have hl : level c θ y = c k := by
        unfold level
        congr 1
        exact Fin.ext hy
      rw [hlev_in y hy, Set.indicator_of_mem hy, hl]
      ring
    · rw [hlev_out y hy, Set.indicator_of_notMem hy]
      ring
  have hint := integrable_err hf (Function.update c k (c k + t)) θ
  have h1 : mse f (Function.update c k (c k + t)) θ - mse f c θ =
      ∫ y in cellSet θ k, (t ^ 2 * f y - 2 * t * (y * f y - c k * f y)) := by
    unfold mse
    rw [← integral_sub hint (integrable_err hf c θ), hdiff, integral_indicator hs]
  have hfi : IntegrableOn f (cellSet θ k) := hf.int.integrableOn
  have hyf : IntegrableOn (fun y => y * f y) (cellSet θ k) := hf.mul_id.integrableOn
  have h2 : ∫ y in cellSet θ k, (t ^ 2 * f y - 2 * t * (y * f y - c k * f y)) =
      t ^ 2 * (∫ y in cellSet θ k, f y)
        - 2 * t * ((∫ y in cellSet θ k, y * f y) - c k * ∫ y in cellSet θ k, f y) := by
    have i1 : IntegrableOn (fun y => t ^ 2 * f y) (cellSet θ k) := hfi.const_mul _
    have i2 : IntegrableOn (fun y => c k * f y) (cellSet θ k) := hfi.const_mul _
    have i3 : IntegrableOn (fun y => y * f y - c k * f y) (cellSet θ k) := hyf.sub i2
    have i4 : IntegrableOn (fun y => 2 * t * (y * f y - c k * f y)) (cellSet θ k) := i3.const_mul _
    rw [integral_sub i1 i4, integral_const_mul, integral_const_mul, integral_sub hyf i2, integral_const_mul]
  linarith

/-- Moving one level a little keeps the levels increasing. -/
theorem eventually_strictMono_update (c : Fin (m + 1) → ℝ) (hc : StrictMono c) (k : Fin (m + 1)) :
    ∀ᶠ t in 𝓝 (0 : ℝ), StrictMono (Function.update c k (c k + t)) := by
  have hpair : ∀ i j : Fin (m + 1), ∀ᶠ t in 𝓝 (0 : ℝ),
      i < j → Function.update c k (c k + t) i < Function.update c k (c k + t) j := by
    intro i j
    by_cases hij : i < j
    · have hcont : ∀ l : Fin (m + 1), Continuous (fun t : ℝ => Function.update c k (c k + t) l) := by
        intro l
        by_cases hl : l = k
        · subst hl
          simp only [Function.update_self]
          exact continuous_const.add continuous_id
        · simp only [Function.update_of_ne hl]
          exact continuous_const
      have h0 : Function.update c k (c k + 0) i < Function.update c k (c k + 0) j := by
        simp only [add_zero, Function.update_eq_self]
        exact hc hij
      have hev := (hcont i).continuousAt.eventually_lt (hcont j).continuousAt h0
      exact hev.mono (fun t ht _ => ht)
    · exact Eventually.of_forall (fun t h => absurd h hij)
  have hall : ∀ᶠ t in 𝓝 (0 : ℝ), ∀ i j : Fin (m + 1),
      i < j → Function.update c k (c k + t) i < Function.update c k (c k + t) j := by
    rw [eventually_all]
    intro i
    rw [eventually_all]
    exact hpair i
  exact hall.mono (fun t ht i j hij => ht i j hij)

/-- The cell of a level holds an interval of values inside `[c₀, c_m]` when the thresholds are at the
midpoints. -/
theorem cell_has_interval (c : Fin (m + 1) → ℝ) (hc : StrictMono c) (hm : 0 < m) (k : Fin (m + 1)) :
    ∃ a b, a < b ∧ Ioo a b ⊆ Icc (c 0) (c (Fin.last m)) ∧ Ioo a b ⊆ cellSet (mid c) k := by
  have hcellk : ∀ y, (∀ i : Fin m, (mid c i < y ↔ i.val < k.val)) → y ∈ cellSet (mid c) k := by
    intro y h
    show cell (mid c) y = k.val
    have hle := cell_le (mid c) y
    have hk := k.isLt
    by_contra hne
    rcases lt_or_gt_of_ne hne with hlt | hgt
    · have hi : cell (mid c) y < m := by omega
      have h1 := (h ⟨cell (mid c) y, hi⟩).mpr (by simp only; omega)
      have h2 := (lt_iff_lt_cell (mid c) (mid_strictMono c hc) y ⟨cell (mid c) y, hi⟩).mp h1
      simp only at h2
      omega
    · have hi : k.val < m := by omega
      have h1 := (lt_iff_lt_cell (mid c) (mid_strictMono c hc) y ⟨k.val, hi⟩).mpr (by simp only; omega)
      have h2 := (h ⟨k.val, hi⟩).mp h1
      simp only at h2
      omega
  by_cases hkm : k.val < m
  · -- the values between the level and the next midpoint
    refine ⟨c k, mid c ⟨k.val, hkm⟩, ?_, ?_, ?_⟩
    · rw [mid_mk c k.val hkm]
      have := c_lt c hc (a := k.val) (b := k.val + 1) (by omega) (by omega) (by omega)
      have e : c k = c ⟨k.val, by omega⟩ := rfl
      linarith
    · intro y hy
      have h1 : c 0 ≤ c k := hc.monotone (Fin.zero_le _)
      have h2 := c_le c hc (a := k.val + 1) (b := m) (by omega) (by omega) (by omega)
      have h3 := hy.2
      rw [mid_mk c k.val hkm] at h3
      have h4 := c_lt c hc (a := k.val) (b := k.val + 1) (by omega) (by omega) (by omega)
      have e : c k = c ⟨k.val, by omega⟩ := rfl
      have e2 : c (Fin.last m) = c ⟨m, by omega⟩ := rfl
      exact ⟨by linarith [hy.1], by linarith⟩
    · intro y hy
      apply hcellk
      intro i
      constructor
      · intro hiy
        by_contra hik
        have hik' : k.val ≤ i.val := not_lt.mp hik
        have := (mid_strictMono c hc).monotone (show (⟨k.val, hkm⟩ : Fin m) ≤ i from Fin.le_iff_val_le_val.mpr hik')
        linarith [hy.2]
      · intro hik
        have h1 : mid c i < c ⟨i.val + 1, by omega⟩ := by
          rw [show mid c i = mid c ⟨i.val, i.isLt⟩ from rfl, mid_mk c i.val i.isLt]
          have := c_lt c hc (a := i.val) (b := i.val + 1) (by omega) (by omega) (by omega)
          linarith
        have h2 : c ⟨i.val + 1, by omega⟩ ≤ c k := c_le c hc _ k.isLt (by omega)
        linarith [hy.1]
  · -- the last level: the values between the last midpoint and the level
    have hkm' : k.val = m := by omega
    refine ⟨mid c ⟨m - 1, by omega⟩, c k, ?_, ?_, ?_⟩
    · rw [mid_mk c (m - 1) (by omega)]
      have := c_lt c hc (a := m - 1) (b := m - 1 + 1) (by omega) (by omega) (by omega)
      have e : c k = c ⟨m - 1 + 1, by omega⟩ := by congr 1; ext; simp only; omega
      linarith
    · intro y hy
      have h1 := hy.1
      rw [mid_mk c (m - 1) (by omega)] at h1
      have h2 : c 0 ≤ c ⟨m - 1, by omega⟩ := hc.monotone (Fin.zero_le _)
      have h3 := c_lt c hc (a := m - 1) (b := m - 1 + 1) (by omega) (by omega) (by omega)
      have e : c (Fin.last m) = c k := by congr 1; ext; simp only [Fin.val_last]; omega
      exact ⟨by linarith, by linarith [hy.2]⟩
    · intro y hy
      apply hcellk
      intro i
      constructor
      · intro _
        rw [hkm']
        exact i.isLt
      · intro _
        have := (mid_strictMono c hc).monotone (show i ≤ (⟨m - 1, by omega⟩ : Fin m) from
          Fin.mk_le_mk.mpr (by omega))
        linarith [hy.1]

/-- **Proposition 6.9, the levels.** At a minimum of the error, every cell has positive probability and every
level is the mean of `Y` over its cell. -/
theorem levels_at_means {f : ℝ → ℝ} (hf : Density f) (hm : 0 < m) (c : Fin (m + 1) → ℝ) (hc : StrictMono c)
    (θ : Fin m → ℝ) (hθ : StrictMono θ) (hpos : ∀ y ∈ Icc (c 0) (c (Fin.last m)), 0 < f y)
    (hmin : ∀ (c' : Fin (m + 1) → ℝ) (θ' : Fin m → ℝ), StrictMono c' → StrictMono θ' →
      mse f c θ ≤ mse f c' θ') (k : Fin (m + 1)) :
    0 < ∫ y in cellSet θ k, f y ∧ c k = condMean f (cellSet θ k) := by
  -- the thresholds are the midpoints
  have hθmid : θ = mid c := funext (thresholds_at_midpoints hf c hc θ hθ hpos hmin)
  -- the cell has positive probability
  have hP : 0 < ∫ y in cellSet θ k, f y := by
    obtain ⟨a, b, hab, hsub1, hsub2⟩ := cell_has_interval c hc hm k
    rw [← hθmid] at hsub2
    rw [setIntegral_pos_iff_support_of_nonneg_ae (Eventually.of_forall hf.nonneg) hf.int.integrableOn]
    have hsupp : Ioo a b ⊆ Function.support f ∩ cellSet θ k := by
      intro y hy
      exact ⟨(hpos y (hsub1 hy)).ne', hsub2 hy⟩
    calc (0 : ENNReal) < volume (Ioo a b) := by rw [Real.volume_Ioo]; simp [hab]
      _ ≤ volume (Function.support f ∩ cellSet θ k) := measure_mono hsupp
  refine ⟨hP, ?_⟩
  -- the derivative of the error in the level is zero at a minimum
  set P := ∫ y in cellSet θ k, f y
  set M := ∫ y in cellSet θ k, y * f y
  have hloc : IsLocalMin (fun t => mse f (Function.update c k (c k + t)) θ) 0 := by
    have h0 : mse f (Function.update c k (c k + 0)) θ = mse f c θ := by
      simp only [add_zero, Function.update_eq_self]
    filter_upwards [eventually_strictMono_update c hc k] with t ht
    show mse f (Function.update c k (c k + 0)) θ ≤ mse f (Function.update c k (c k + t)) θ
    rw [h0]
    exact hmin _ θ ht hθ
  have hderiv : HasDerivAt (fun t => mse f (Function.update c k (c k + t)) θ) (-2 * (M - c k * P)) 0 := by
    have e : (fun t => mse f (Function.update c k (c k + t)) θ) =
        fun t => mse f c θ + t ^ 2 * P - 2 * t * (M - c k * P) := by
      funext t
      exact mse_update hf c θ k t
    rw [e]
    have h1 : HasDerivAt (fun t : ℝ => t ^ 2 * P) (2 * 0 * P) 0 := by
      have := (hasDerivAt_pow 2 (0 : ℝ)).mul_const P
      simpa using this
    have h2 : HasDerivAt (fun t : ℝ => 2 * t * (M - c k * P)) (2 * (M - c k * P)) 0 := by
      have := ((hasDerivAt_id (0 : ℝ)).const_mul 2).mul_const (M - c k * P)
      simpa using this
    have := ((hasDerivAt_const (0 : ℝ) (mse f c θ)).add h1).sub h2
    convert this using 1
    ring
  have hzero := hloc.hasDerivAt_eq_zero hderiv
  unfold condMean
  rw [eq_div_iff hP.ne']
  linarith

/-- **Proposition 6.9.** If the levels and thresholds minimize the mean squared error, then each threshold is
midway between its two levels and each level is the mean of `Y` over its cell. -/
theorem conditions_for_minimum {f : ℝ → ℝ} (hf : Density f) (hm : 0 < m) (c : Fin (m + 1) → ℝ)
    (hc : StrictMono c) (θ : Fin m → ℝ) (hθ : StrictMono θ)
    (hpos : ∀ y ∈ Icc (c 0) (c (Fin.last m)), 0 < f y)
    (hmin : ∀ (c' : Fin (m + 1) → ℝ) (θ' : Fin m → ℝ), StrictMono c' → StrictMono θ' →
      mse f c θ ≤ mse f c' θ') :
    (∀ i, θ i = (c i.castSucc + c i.succ) / 2) ∧ (∀ k, c k = condMean f (cellSet θ k)) :=
  ⟨thresholds_at_midpoints hf c hc θ hθ hpos hmin,
   fun k => (levels_at_means hf hm c hc θ hθ hpos hmin k).2⟩

end Thesis.LloydMax
