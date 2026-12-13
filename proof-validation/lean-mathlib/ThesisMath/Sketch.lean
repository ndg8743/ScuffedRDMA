import Mathlib

/-!
# Lemma 6.10 and Propositions 6.11 and 6.12: the sign sketch (Section 6.5.5)

The thesis stores, for the residual `r` of a vector, the signs
`z j = sign ⟨s j, r / ‖r‖⟩` of `m` random projections and estimates the inner product
of a query `q` with `r` by

  `‖r‖ * (√(π/2) / m) * ∑ j, z j * ⟨s j, q⟩`.

* `sign_mean` (Lemma 6.10): for jointly normal `X`, `Y` with mean `0`, `Var X = σ ^ 2`,
  `σ > 0`, `E[sign X * Y] = √(2/π) * cov(X, Y) / σ`. "Jointly normal" is Mathlib's
  `HasGaussianLaw (fun ω => (X ω, Y ω)) P`, which allows a degenerate pair.
* `unbiased` (Proposition 6.11): if the entries of each `s j` are independent standard normal
  variables, the mean of the estimate is `⟨q, r⟩`. The vectors need not be independent of one
  another for this, so the theorem covers the statement in the thesis, which assumes that too.
* `std_le` (Proposition 6.12): if the vectors `s j` are independent and the entries of each have
  mean `0`, variance `1` and are pairwise uncorrelated, the standard deviation of the estimate is
  at most `√(π / (2 m)) * ‖r‖ * ‖q‖`.
* `memLp_estimate`: the estimate has a finite second moment whenever the entries do. So the mean
  and the variance in 6.11 and 6.12 are those of a square-integrable variable, and not the value
  `0` that Lean gives to the integral of a function that is not integrable.

Vectors are `Fin d → ℝ`, with `⟨a, b⟩ = ∑ i, a i * b i` (`dot`) and the Euclidean length
`‖a‖ = √(∑ i, a i ^ 2)` (`len`); Lean's own norm on `Fin d → ℝ` is the largest entry, so it is
not used. `sign x` is `1` for positive `x` and `-1` otherwise, as in the thesis. The number of
sign bits `m` is at least `1`, as the formula `√(π/(2m))` needs. For `r = 0` the thesis's `r / ‖r‖`
is undefined; the estimate is `0` then, because of the factor `‖r‖`, and both propositions still hold.

A remark on the paper proof of 6.12: it says the terms `z j * ⟨s j, q⟩` are "independent and
identically distributed". The hypotheses give independent terms but not identically distributed
ones (each vector may have its own distribution). Only independence is needed: the variance of
the sum is the sum of the variances, and each is at most `‖q‖ ^ 2`. The proof below uses no more.
-/

open MeasureTheory ProbabilityTheory Real Set Filter Topology
open scoped ENNReal NNReal

namespace Thesis.Sketch

/-! ## The sign and one Gaussian integral -/

/-- `sign x` of the thesis: `1` if `x` is positive and `-1` otherwise. -/
noncomputable def sgn (x : ℝ) : ℝ := if 0 < x then 1 else -1

lemma measurable_sgn : Measurable sgn :=
  Measurable.ite (measurableSet_Ioi : MeasurableSet (Ioi (0 : ℝ))) measurable_const
    measurable_const

lemma sgn_sq (x : ℝ) : sgn x ^ 2 = 1 := by
  unfold sgn; split_ifs <;> norm_num

lemma abs_sgn (x : ℝ) : |sgn x| = 1 := by
  unfold sgn; split_ifs <;> norm_num

lemma sgn_mul_self (x : ℝ) : sgn x * x = |x| := by
  unfold sgn
  split_ifs with h
  · rw [one_mul, abs_of_pos h]
  · rw [abs_of_nonpos (not_lt.mp h)]; ring

/-- `∫₀^∞ x e^(-b x²) dx = 1 / (2 b)`. -/
lemma integral_Ioi_mul_exp_neg_mul_sq {b : ℝ} (hb : 0 < b) :
    ∫ x in Ioi (0 : ℝ), x * exp (-b * x ^ 2) = (2 * b)⁻¹ := by
  have A : ∀ x ∈ Ici (0 : ℝ), HasDerivAt (fun x => -(2 * b)⁻¹ * exp (-b * x ^ 2))
      (x * exp (-b * x ^ 2)) x := by
    intro x _
    have h := ((hasDerivAt_pow 2 x).const_mul (-b)).exp.const_mul (-(2 * b)⁻¹)
    convert h using 1
    field_simp
    ring
  have B : Tendsto (fun y : ℝ => -(2 * b)⁻¹ * exp (-b * y ^ 2)) atTop
      (𝓝 (-(2 * b)⁻¹ * 0)) :=
    Tendsto.const_mul _ (tendsto_exp_atBot.comp
      ((tendsto_pow_atTop two_ne_zero).const_mul_atTop_of_neg (neg_lt_zero.2 hb)))
  rw [integral_Ioi_of_hasDerivAt_of_tendsto' A (integrable_mul_exp_neg_mul_sq hb).integrableOn B]
  simp

/-- The mean of `|X|` for `X` normal with mean `0` and variance `v ≠ 0`:
`2 / √(2 π v) * v`. -/
lemma integral_abs_gaussianReal {v : ℝ≥0} (hv : v ≠ 0) :
    ∫ x, |x| ∂(gaussianReal 0 v) = 2 * (√(2 * π * v))⁻¹ * v := by
  have hv' : (0 : ℝ) < v := by
    have := pos_iff_ne_zero.mpr hv
    exact_mod_cast this
  rw [integral_gaussianReal_eq_integral_smul hv]
  have h1 : (fun x => gaussianPDFReal 0 v x • |x|) =
      fun x => (√(2 * π * v))⁻¹ * (|x| * exp (-(2 * (v : ℝ))⁻¹ * |x| ^ 2)) := by
    funext x
    simp only [gaussianPDFReal, smul_eq_mul, sub_zero]
    rw [show -x ^ 2 / (2 * (v : ℝ)) = -(2 * (v : ℝ))⁻¹ * |x| ^ 2 by rw [sq_abs]; ring]
    ring
  have h2 : ∫ x, (√(2 * π * v))⁻¹ * (|x| * exp (-(2 * (v : ℝ))⁻¹ * |x| ^ 2))
      = 2 * ∫ x in Ioi 0, (√(2 * π * v))⁻¹ * (x * exp (-(2 * (v : ℝ))⁻¹ * x ^ 2)) :=
    integral_comp_abs (f := fun t => (√(2 * π * v))⁻¹ * (t * exp (-(2 * (v : ℝ))⁻¹ * t ^ 2)))
  rw [h1, h2, integral_const_mul, integral_Ioi_mul_exp_neg_mul_sq (by positivity)]
  field_simp

lemma sqrt_algebra {σ : ℝ} (hσ : 0 < σ) :
    2 * (√(2 * π * σ ^ 2))⁻¹ * σ ^ 2 = σ * √(2 / π) := by
  have h2 : (0 : ℝ) < √2 := by positivity
  have hπ : (0 : ℝ) < √π := Real.sqrt_pos.mpr Real.pi_pos
  rw [Real.sqrt_mul (by positivity) (σ ^ 2), Real.sqrt_sq hσ.le,
    Real.sqrt_mul (by norm_num) π, Real.sqrt_div (by norm_num) π]
  field_simp
  rw [Real.sq_sqrt (by norm_num : (0 : ℝ) ≤ 2)]

/-! ## Lemma 6.10 -/

section Lemma610

variable {Ω : Type*} {mΩ : MeasurableSpace Ω} {P : Measure Ω}

/-- **Lemma 6.10.** For jointly normal `X` and `Y` with mean `0` and `Var X = σ ^ 2 > 0`,
`E[sign X * Y] = √(2/π) * cov(X, Y) / σ`. -/
theorem sign_mean {X Y : Ω → ℝ} (hXY : HasGaussianLaw (fun ω => (X ω, Y ω)) P)
    (hX0 : P[X] = 0) (hY0 : P[Y] = 0) {σ : ℝ} (hσ : 0 < σ) (hvar : Var[X; P] = σ ^ 2) :
    ∫ ω, sgn (X ω) * Y ω ∂P = √(2 / π) * cov[X, Y; P] / σ := by
  have hP := hXY.isProbabilityMeasure
  have hX : HasGaussianLaw X P := hXY.fst
  have hY : HasGaussianLaw Y P := hXY.snd
  have hX2 : MemLp X 2 P := hX.memLp_two
  have hY2 : MemLp Y 2 P := hY.memLp_two
  obtain ⟨a, ha⟩ : ∃ a : ℝ, a = cov[X, Y; P] / σ ^ 2 := ⟨_, rfl⟩
  -- Splitting `Y`: `V = Y - a X` is jointly normal with `X` and uncorrelated with it.
  have hV2 : MemLp (fun ω => Y ω - a * X ω) 2 P := hY2.sub (hX2.const_mul a)
  let L : ℝ × ℝ →L[ℝ] ℝ × ℝ :=
    (ContinuousLinearMap.fst ℝ ℝ ℝ).prod
      (ContinuousLinearMap.snd ℝ ℝ ℝ - a • ContinuousLinearMap.fst ℝ ℝ ℝ)
  have hXV : HasGaussianLaw (fun ω => (X ω, Y ω - a * X ω)) P := by
    have h := hXY.map_fun L
    have e : (fun ω => L (X ω, Y ω)) = fun ω => (X ω, Y ω - a * X ω) := by
      funext ω
      simp [L, smul_eq_mul]
    rwa [e] at h
  have hcov : cov[X, fun ω => Y ω - a * X ω; P] = 0 := by
    rw [covariance_fun_sub_right hX2 hY2 (hX2.const_mul a), covariance_const_mul_right,
      covariance_self hX2.aemeasurable, hvar, ha, div_mul_cancel₀ _ (by positivity), sub_self]
  have hind : IndepFun X (fun ω => Y ω - a * X ω) P :=
    hXV.indepFun_of_covariance_eq_zero hcov
  have hind' : IndepFun (fun ω => sgn (X ω)) (fun ω => Y ω - a * X ω) P :=
    hind.comp measurable_sgn measurable_id
  have hsgnm : AEStronglyMeasurable (fun ω => sgn (X ω)) P :=
    (measurable_sgn.comp_aemeasurable hX.aemeasurable).aestronglyMeasurable
  have hVint : Integrable (fun ω => Y ω - a * X ω) P := hV2.integrable one_le_two
  have hVmean : ∫ ω, (Y ω - a * X ω) ∂P = 0 := by
    rw [integral_sub hY.integrable (hX.integrable.const_mul a), integral_const_mul]
    simp only [hX0, hY0]
    ring
  have hsV : ∫ ω, sgn (X ω) * (Y ω - a * X ω) ∂P = 0 := by
    rw [hind'.integral_fun_mul_eq_mul_integral hsgnm hV2.aestronglyMeasurable, hVmean, mul_zero]
  have hint1 : Integrable (fun ω => sgn (X ω) * (Y ω - a * X ω)) P := by
    refine hVint.mono (hsgnm.mul hV2.aestronglyMeasurable) (ae_of_all _ fun ω => ?_)
    rw [norm_mul, Real.norm_eq_abs (sgn _), abs_sgn, one_mul]
  have hint2 : Integrable (fun ω => a * |X ω|) P := hX.integrable.abs.const_mul a
  -- The mean of `|X|`.
  have habs : ∫ ω, |X ω| ∂P = σ * √(2 / π) := by
    have hmap : P.map X = gaussianReal 0 (σ ^ 2).toNNReal := by
      rw [hX.map_eq_gaussianReal, hX0, hvar]
    have hv : (σ ^ 2).toNNReal ≠ 0 := by
      rw [Ne, Real.toNNReal_eq_zero, not_le]
      positivity
    have h := integral_map (μ := P) (f := fun y : ℝ => |y|) hX.aemeasurable
      continuous_abs.aestronglyMeasurable
    rw [← h, hmap, integral_abs_gaussianReal hv, Real.coe_toNNReal _ (by positivity)]
    exact sqrt_algebra hσ
  calc ∫ ω, sgn (X ω) * Y ω ∂P
      = ∫ ω, (sgn (X ω) * (Y ω - a * X ω) + a * |X ω|) ∂P := by
        congr 1
        funext ω
        rw [← sgn_mul_self]
        ring
    _ = a * (σ * √(2 / π)) := by
        rw [integral_add hint1 hint2, hsV, integral_const_mul, habs, zero_add]
    _ = √(2 / π) * cov[X, Y; P] / σ := by
        rw [ha]
        field_simp

end Lemma610

/-! ## The estimate -/

variable {d m : ℕ}

/-- The inner product `⟨a, b⟩ = ∑ i, a i * b i`. -/
def dot (a b : Fin d → ℝ) : ℝ := ∑ i, a i * b i

/-- The Euclidean length `‖a‖ = √(∑ i, a i ^ 2)`. -/
noncomputable def len (a : Fin d → ℝ) : ℝ := √(∑ i, a i ^ 2)

/-- The unit vector `r / ‖r‖` (zero when `r = 0`). -/
noncomputable def unit (r : Fin d → ℝ) : Fin d → ℝ := fun i => r i / len r

/-- The estimate of `⟨q, r⟩` from the `m` sign bits `sign ⟨s j, r / ‖r‖⟩`:
`‖r‖ * (√(π/2) / m) * ∑ j, sign ⟨s j, r / ‖r‖⟩ * ⟨s j, q⟩`. -/
noncomputable def estimate (r q : Fin d → ℝ) (s : Fin m → Fin d → ℝ) : ℝ :=
  len r * (√(π / 2) / m) * ∑ j, sgn (dot (s j) (unit r)) * dot (s j) q

lemma dot_comm (a b : Fin d → ℝ) : dot a b = dot b a := by
  unfold dot; exact Finset.sum_congr rfl fun i _ => mul_comm _ _

lemma len_nonneg (a : Fin d → ℝ) : 0 ≤ len a := Real.sqrt_nonneg _

lemma sum_sq_nonneg (a : Fin d → ℝ) : 0 ≤ ∑ i, a i ^ 2 :=
  Finset.sum_nonneg fun _ _ => sq_nonneg _

lemma eq_zero_of_len_eq_zero {a : Fin d → ℝ} (h : len a = 0) (i : Fin d) : a i = 0 := by
  unfold len at h
  rw [Real.sqrt_eq_zero (sum_sq_nonneg a)] at h
  have := (Finset.sum_eq_zero_iff_of_nonneg fun i _ => sq_nonneg (a i)).mp h i
    (Finset.mem_univ _)
  exact pow_eq_zero_iff (two_ne_zero) |>.mp this

lemma dot_unit_self {r : Fin d → ℝ} (h : len r ≠ 0) : dot (unit r) (unit r) = 1 := by
  have hsq : len r ^ 2 = ∑ i, r i ^ 2 := Real.sq_sqrt (sum_sq_nonneg r)
  unfold dot unit
  calc ∑ i, r i / len r * (r i / len r) = (∑ i, r i ^ 2) / len r ^ 2 := by
        rw [Finset.sum_div]
        exact Finset.sum_congr rfl fun i _ => by ring
    _ = 1 := by rw [← hsq]; field_simp

lemma len_mul_dot_unit {r : Fin d → ℝ} (h : len r ≠ 0) (q : Fin d → ℝ) :
    len r * dot (unit r) q = dot q r := by
  unfold dot unit
  rw [Finset.mul_sum]
  exact Finset.sum_congr rfl fun i _ => by field_simp

lemma measurable_dot (a : Fin d → ℝ) : Measurable fun v : Fin d → ℝ => dot v a := by
  unfold dot
  exact Finset.measurable_sum _ fun i _ => (measurable_pi_apply i).mul_const _

/-! ## Moments of projections -/

section Moments

variable {Ω : Type*} {mΩ : MeasurableSpace Ω} {P : Measure Ω}

/-- For a random vector `e` whose entries have finite variance and covariances
`cov(e i, e k) = 1` if `i = k` and `0` otherwise, `cov(⟨e, a⟩, ⟨e, b⟩) = ⟨a, b⟩`. -/
lemma cov_dot [IsFiniteMeasure P] {e : Ω → Fin d → ℝ} (h2 : ∀ i, MemLp (fun ω => e ω i) 2 P)
    (hcov : ∀ i k, cov[fun ω => e ω i, fun ω => e ω k; P] = if i = k then 1 else 0)
    (a b : Fin d → ℝ) :
    cov[fun ω => dot (e ω) a, fun ω => dot (e ω) b; P] = dot a b := by
  unfold dot
  rw [covariance_fun_sum_fun_sum (fun i => (h2 i).mul_const (a i))
    (fun k => (h2 k).mul_const (b k))]
  simp_rw [covariance_mul_const_left, covariance_mul_const_right, hcov]
  simp only [ite_mul, one_mul, zero_mul, Finset.sum_ite_eq, Finset.mem_univ, ite_true]
  exact Finset.sum_congr rfl fun i _ => by ring

lemma memLp_dot {e : Ω → Fin d → ℝ} (h2 : ∀ i, MemLp (fun ω => e ω i) 2 P) (a : Fin d → ℝ) :
    MemLp (fun ω => dot (e ω) a) 2 P := by
  unfold dot
  exact memLp_finsetSum _ fun i _ => (h2 i).mul_const (a i)

lemma integral_dot [IsFiniteMeasure P] {e : Ω → Fin d → ℝ}
    (h2 : ∀ i, MemLp (fun ω => e ω i) 2 P) (hmean : ∀ i, P[fun ω => e ω i] = 0)
    (a : Fin d → ℝ) : ∫ ω, dot (e ω) a ∂P = 0 := by
  unfold dot
  rw [integral_finsetSum _ fun i _ => ((h2 i).integrable one_le_two).mul_const (a i)]
  refine Finset.sum_eq_zero fun i _ => ?_
  rw [integral_mul_const, hmean i, zero_mul]

lemma aemeasurable_vec {e : Ω → Fin d → ℝ} (h2 : ∀ i, MemLp (fun ω => e ω i) 2 P) :
    AEMeasurable e P :=
  AEMeasurable.of_eval fun i => (h2 i).aestronglyMeasurable.aemeasurable

/-- The covariances of entries with mean `0`, variance `1`, pairwise uncorrelated. -/
lemma cov_entries {e : Ω → Fin d → ℝ} (h2 : ∀ i, MemLp (fun ω => e ω i) 2 P)
    (hvar : ∀ i, Var[fun ω => e ω i; P] = 1)
    (hunc : ∀ i k, i ≠ k → cov[fun ω => e ω i, fun ω => e ω k; P] = 0) (i k : Fin d) :
    cov[fun ω => e ω i, fun ω => e ω k; P] = if i = k then 1 else 0 := by
  split_ifs with hik
  · subst hik
    rw [covariance_self (h2 i).aestronglyMeasurable.aemeasurable, hvar i]
  · exact hunc i k hik

end Moments

/-! ## Proposition 6.11 -/

section Prop611

variable {Ω : Type*} {mΩ : MeasurableSpace Ω} {P : Measure Ω} [IsProbabilityMeasure P]

/-- The projection `v ↦ ⟨v, a⟩` as a continuous linear map. -/
noncomputable def dotL (a : Fin d → ℝ) : (Fin d → ℝ) →L[ℝ] ℝ :=
  ∑ i, a i • ContinuousLinearMap.proj (R := ℝ) (φ := fun _ : Fin d => ℝ) i

lemma dotL_apply (a v : Fin d → ℝ) : dotL a v = dot v a := by
  unfold dotL dot
  simp [smul_eq_mul, mul_comm]

/-- **Proposition 6.11.** If the entries of each `s j` are independent standard normal
variables, the mean of the estimate is `⟨q, r⟩`. (Independence of the vectors from one another,
which the thesis also assumes, is not needed for the mean.) -/
theorem unbiased {s : Fin m → Ω → Fin d → ℝ}
    (hlaw : ∀ j i, HasLaw (fun ω => s j ω i) (gaussianReal 0 1) P)
    (hind : ∀ j, iIndepFun (fun i ω => s j ω i) P)
    (hm : 0 < m) (r q : Fin d → ℝ) :
    ∫ ω, estimate r q (fun j => s j ω) ∂P = dot q r := by
  -- Moments of the entries.
  have h2 : ∀ j i, MemLp (fun ω => s j ω i) 2 P := fun j i =>
    (hlaw j i).memLp (memLp_id_gaussianReal' 2 (by norm_num))
  have hmean : ∀ j i, P[fun ω => s j ω i] = 0 := fun j i => by
    rw [(hlaw j i).integral_eq, integral_id_gaussianReal]
  have hvar : ∀ j i, Var[fun ω => s j ω i; P] = 1 := fun j i => by
    rw [(hlaw j i).variance_eq, variance_id_gaussianReal]
    simp
  have hunc : ∀ j i k, i ≠ k → cov[fun ω => s j ω i, fun ω => s j ω k; P] = 0 :=
    fun j i k hik => ((hind j).indepFun hik).covariance_eq_zero (h2 j i) (h2 j k)
  have hcov := fun j => cov_entries (h2 j) (hvar j) (hunc j)
  -- The case `r = 0`.
  by_cases hr : len r = 0
  · have : dot q r = 0 := by
      unfold dot
      exact Finset.sum_eq_zero fun i _ => by rw [eq_zero_of_len_eq_zero hr i, mul_zero]
    simp [estimate, hr, this]
  -- One term: Lemma 6.10 with `σ = 1`.
  have hterm : ∀ j, ∫ ω, sgn (dot (s j ω) (unit r)) * dot (s j ω) q ∂P
      = √(2 / π) * dot (unit r) q := by
    intro j
    have hg : HasGaussianLaw (s j) P :=
      (hind j).hasGaussianLaw fun i => (hlaw j i).hasGaussianLaw
    have hXY : HasGaussianLaw (fun ω => (dot (s j ω) (unit r), dot (s j ω) q)) P := by
      have h := hg.map_fun ((dotL (unit r)).prod (dotL q))
      simpa [dotL_apply] using h
    have hvX : Var[fun ω => dot (s j ω) (unit r); P] = 1 ^ 2 := by
      rw [← covariance_self (memLp_dot (h2 j) _).aestronglyMeasurable.aemeasurable,
        cov_dot (h2 j) (hcov j), dot_unit_self hr, one_pow]
    rw [sign_mean hXY (integral_dot (h2 j) (hmean j) _) (integral_dot (h2 j) (hmean j) _)
      one_pos hvX, cov_dot (h2 j) (hcov j), div_one]
  have hint : ∀ j, Integrable (fun ω => sgn (dot (s j ω) (unit r)) * dot (s j ω) q) P := by
    intro j
    have hY := (memLp_dot (h2 j) q).integrable one_le_two
    have hm' : AEStronglyMeasurable (fun ω => sgn (dot (s j ω) (unit r))) P :=
      ((measurable_sgn.comp (measurable_dot (unit r))).comp_aemeasurable
        (aemeasurable_vec (h2 j))).aestronglyMeasurable
    refine hY.mono (hm'.mul hY.aestronglyMeasurable) (ae_of_all _ fun ω => ?_)
    rw [norm_mul, Real.norm_eq_abs (sgn _), abs_sgn, one_mul]
  simp only [estimate]
  rw [integral_const_mul, integral_finsetSum _ fun j _ => hint j]
  simp_rw [hterm]
  rw [Finset.sum_const, Finset.card_univ, Fintype.card_fin, nsmul_eq_mul,
    ← len_mul_dot_unit hr q]
  have hm' : (m : ℝ) ≠ 0 := by exact_mod_cast hm.ne'
  have hs : √(π / 2) * √(2 / π) = 1 := by
    rw [← Real.sqrt_mul (by positivity : (0 : ℝ) ≤ π / 2), div_mul_div_comm, mul_comm π 2,
      div_self (by positivity : (2 : ℝ) * π ≠ 0), Real.sqrt_one]
  calc len r * (√(π / 2) / m) * (m * (√(2 / π) * dot (unit r) q))
      = len r * dot (unit r) q * (√(π / 2) * √(2 / π)) * (m / m) := by ring
    _ = len r * dot (unit r) q := by rw [hs, div_self hm', mul_one, mul_one]

end Prop611

/-! ## Proposition 6.12 -/

section Prop612

variable {Ω : Type*} {mΩ : MeasurableSpace Ω} {P : Measure Ω} [IsProbabilityMeasure P]

/-- **Proposition 6.12.** If the vectors `s j` are independent and the entries of each have
mean `0` and variance `1` and are pairwise uncorrelated, the standard deviation of the
estimate is at most `√(π / (2 m)) * ‖r‖ * ‖q‖`. -/
theorem std_le {s : Fin m → Ω → Fin d → ℝ} (hindep : iIndepFun s P)
    (h2 : ∀ j i, MemLp (fun ω => s j ω i) 2 P)
    (hmean : ∀ j i, P[fun ω => s j ω i] = 0)
    (hvar : ∀ j i, Var[fun ω => s j ω i; P] = 1)
    (hunc : ∀ j i k, i ≠ k → cov[fun ω => s j ω i, fun ω => s j ω k; P] = 0)
    (hm : 0 < m) (r q : Fin d → ℝ) :
    √(Var[fun ω => estimate r q (fun j => s j ω); P]) ≤ √(π / (2 * m)) * len r * len q := by
  have hcov := fun j => cov_entries (h2 j) (hvar j) (hunc j)
  set g : (Fin d → ℝ) → ℝ := fun v => sgn (dot v (unit r)) * dot v q with hg
  have hgm : Measurable g :=
    (measurable_sgn.comp (measurable_dot (unit r))).mul (measurable_dot q)
  set T : Fin m → Ω → ℝ := fun j => g ∘ s j with hT
  have hTm : ∀ j, AEStronglyMeasurable (T j) P := fun j =>
    (hgm.comp_aemeasurable (aemeasurable_vec (h2 j))).aestronglyMeasurable
  have hT2 : ∀ j, MemLp (T j) 2 P := by
    intro j
    refine (memLp_dot (h2 j) q).of_le (hTm j) (ae_of_all _ fun ω => ?_)
    simp only [hT, hg, Function.comp_apply]
    rw [norm_mul, Real.norm_eq_abs (sgn _), abs_sgn, one_mul]
  have hpair : Set.Pairwise ↑(Finset.univ : Finset (Fin m)) fun i j => T i ⟂ᵢ[P] T j :=
    fun i _ j _ hij => (hindep.indepFun hij).comp hgm hgm
  -- One term: `Var (T j) ≤ E[(T j) ^ 2] = E[⟨s j, q⟩ ^ 2] = ‖q‖ ^ 2`.
  have hone : ∀ j, Var[T j; P] ≤ len q ^ 2 := by
    intro j
    refine (variance_le_expectation_sq (hTm j)).trans (le_of_eq ?_)
    have hY := memLp_dot (h2 j) q
    have e1 : P[T j ^ 2] = P[(fun ω => dot (s j ω) q) ^ 2] := by
      congr 1
      funext ω
      simp only [hT, hg, Pi.pow_apply, Function.comp_apply]
      rw [mul_pow, sgn_sq, one_mul]
    rw [e1]
    have e2 := variance_eq_sub hY
    rw [← covariance_self hY.aestronglyMeasurable.aemeasurable, cov_dot (h2 j) (hcov j),
      integral_dot (h2 j) (hmean j)] at e2
    have hq : dot q q = len q ^ 2 := by
      unfold dot len
      rw [Real.sq_sqrt (sum_sq_nonneg q)]
      exact Finset.sum_congr rfl fun i _ => by ring
    linarith
  -- The estimate is a constant times the sum of the terms.
  have hest : (fun ω => estimate r q (fun j => s j ω))
      = fun ω => (len r * (√(π / 2) / m)) * (∑ j, T j) ω := by
    funext ω
    simp only [estimate, Finset.sum_apply, hT, hg, Function.comp_apply]
  have hvsum : Var[∑ j, T j; P] ≤ m * len q ^ 2 := by
    rw [IndepFun.variance_sum (fun j _ => hT2 j) hpair]
    calc ∑ j, Var[T j; P] ≤ ∑ _j : Fin m, len q ^ 2 := Finset.sum_le_sum fun j _ => hone j
      _ = m * len q ^ 2 := by simp
  have hm' : (0 : ℝ) < m := by exact_mod_cast hm
  have hvar_est : Var[fun ω => estimate r q (fun j => s j ω); P]
      ≤ π / (2 * m) * len r ^ 2 * len q ^ 2 := by
    rw [hest, variance_const_mul]
    calc (len r * (√(π / 2) / m)) ^ 2 * Var[∑ j, T j; P]
        ≤ (len r * (√(π / 2) / m)) ^ 2 * (m * len q ^ 2) :=
          mul_le_mul_of_nonneg_left hvsum (sq_nonneg _)
      _ = π / (2 * m) * len r ^ 2 * len q ^ 2 := by
          rw [mul_pow, div_pow, Real.sq_sqrt (by positivity)]
          field_simp
  calc √(Var[fun ω => estimate r q (fun j => s j ω); P])
      ≤ √(π / (2 * m) * len r ^ 2 * len q ^ 2) := Real.sqrt_le_sqrt hvar_est
    _ = √(π / (2 * m)) * len r * len q := by
        rw [Real.sqrt_mul (by positivity), Real.sqrt_mul (by positivity),
          Real.sqrt_sq (len_nonneg r), Real.sqrt_sq (len_nonneg q)]

omit [IsProbabilityMeasure P] in
/-- The estimate has a finite second moment whenever the entries of the vectors do. So the mean in
Proposition 6.11 and the variance in Proposition 6.12 are those of a square-integrable variable,
and not the value `0` that Lean gives to the integral of a function that is not integrable. -/
theorem memLp_estimate {s : Fin m → Ω → Fin d → ℝ}
    (h2 : ∀ j i, MemLp (fun ω => s j ω i) 2 P) (r q : Fin d → ℝ) :
    MemLp (fun ω => estimate r q (fun j => s j ω)) 2 P := by
  have hT2 : ∀ j, MemLp (fun ω => sgn (dot (s j ω) (unit r)) * dot (s j ω) q) 2 P := by
    intro j
    have hm' : AEStronglyMeasurable
        (fun ω => sgn (dot (s j ω) (unit r)) * dot (s j ω) q) P :=
      (((measurable_sgn.comp (measurable_dot (unit r))).mul
        (measurable_dot q)).comp_aemeasurable (aemeasurable_vec (h2 j))).aestronglyMeasurable
    refine (memLp_dot (h2 j) q).of_le hm' (ae_of_all _ fun ω => ?_)
    rw [norm_mul, Real.norm_eq_abs (sgn _), abs_sgn, one_mul]
  have hsum := memLp_finsetSum (Finset.univ : Finset (Fin m))
    (f := fun j ω => sgn (dot (s j ω) (unit r)) * dot (s j ω) q) fun j _ => hT2 j
  exact hsum.const_mul (len r * (√(π / 2) / m))

end Prop612

end Thesis.Sketch
