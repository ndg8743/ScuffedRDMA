import Mathlib

/-!
# Proposition 6.2: the training objective has one minimum

Thesis, Section 6.2.4 ("Analysis of the Learned Version"). For a transfer `x` whose tensor is in state `s`, the
probability of the next state `s'` is a softmax over the three states (Equation 6.2),

  P(s' | s, x) = exp(W_{s,s'} · φ(x)) / Σ_r exp(W_{s,r} · φ(x)),

and training minimizes (Equation 6.3)

  J(W) = -(1/n) Σᵢ log P(yᵢ | sᵢ, xᵢ) + (η/2) ‖W‖²,   η > 0.

**Proposition 6.2.** `J` is strictly convex in `W` and has exactly one minimizer.

## The model

* The three states are `Fin 3`. A feature vector has `F` components (`Fin F → ℝ`).
* `W s s'` is the weight vector for the current state `s` and the next state `s'`; `W` holds all nine.
* `‖W‖²` is the sum of the squares of all weights (`normSq`).
* The training set is any finite list of examples `(φ(xᵢ), sᵢ, yᵢ)`, `n` of them. For `n = 0` the data term is
  `0` and the statement still holds.

Nothing is assumed beyond `η > 0`. The proof follows the thesis: log-sum-exp is convex (here by the weighted
inequality of arithmetic and geometric means, which gives the same as the argument with second derivatives),
the penalty is strictly convex, `J` is continuous and at least `(η/2) ‖W‖²`.
-/

namespace Thesis.Objective

open Real Finset Filter Topology

/-- All weight vectors together: `W s s'` has `F` components. -/
abbrev Weights (F : ℕ) := Fin 3 → Fin 3 → Fin F → ℝ

/-- The dot product. -/
def dot {F : ℕ} (u v : Fin F → ℝ) : ℝ := ∑ k, u k * v k

/-- The score of next state `r` for features `v` and current state `s`: `W_{s,r} · φ(x)`. -/
def score {F : ℕ} (W : Weights F) (s r : Fin 3) (v : Fin F → ℝ) : ℝ := dot (W s r) v

/-- Equation 6.2: the probability of the next state `s'`. -/
noncomputable def prob {F : ℕ} (W : Weights F) (s s' : Fin 3) (v : Fin F → ℝ) : ℝ :=
  exp (score W s s' v) / ∑ r, exp (score W s r v)

/-- The sum of the squares of all weights. -/
def normSq {F : ℕ} (W : Weights F) : ℝ := ∑ p : Fin 3 × Fin 3 × Fin F, W p.1 p.2.1 p.2.2 ^ 2

/-- One example of the training set: the features `φ(xᵢ)`, the previous state `sᵢ`, the labeled next state `yᵢ`. -/
structure Example (F : ℕ) where
  feat : Fin F → ℝ
  prev : Fin 3
  next : Fin 3

/-- Equation 6.3, the training objective. -/
noncomputable def J {F n : ℕ} (η : ℝ) (data : Fin n → Example F) (W : Weights F) : ℝ :=
  -(1 / (n : ℝ)) * ∑ i, log (prob W (data i).prev (data i).next (data i).feat) + η / 2 * normSq W

/-! ## Log-sum-exp is convex -/

/-- `log Σᵢ exp(zᵢ)` is convex. -/
theorem convexOn_logSumExp {ι : Type*} [Fintype ι] [Nonempty ι] :
    ConvexOn ℝ Set.univ (fun z : ι → ℝ => log (∑ i, exp (z i))) := by
  refine ⟨convex_univ, ?_⟩
  intro x _ y _ a b ha hb hab
  set A := ∑ i, exp (x i) with hAdef
  set B := ∑ i, exp (y i) with hBdef
  have hA : 0 < A := Finset.sum_pos (fun i _ => exp_pos _) Finset.univ_nonempty
  have hB : 0 < B := Finset.sum_pos (fun i _ => exp_pos _) Finset.univ_nonempty
  have hterm : ∀ i, exp ((a • x + b • y) i) =
      A ^ a * B ^ b * ((exp (x i) / A) ^ a * (exp (y i) / B) ^ b) := by
    intro i
    simp only [Pi.add_apply, Pi.smul_apply, smul_eq_mul]
    rw [div_rpow (exp_pos _).le hA.le, div_rpow (exp_pos _).le hB.le, exp_add, mul_comm a, mul_comm b,
      exp_mul, exp_mul]
    have hAa : 0 < A ^ a := rpow_pos_of_pos hA a
    have hBb : 0 < B ^ b := rpow_pos_of_pos hB b
    field_simp
  have key : ∑ i, exp ((a • x + b • y) i) ≤ A ^ a * B ^ b := by
    calc ∑ i, exp ((a • x + b • y) i)
        = A ^ a * B ^ b * ∑ i, (exp (x i) / A) ^ a * (exp (y i) / B) ^ b := by
          rw [Finset.mul_sum]; exact Finset.sum_congr rfl (fun i _ => hterm i)
      _ ≤ A ^ a * B ^ b * ∑ i, (a * (exp (x i) / A) + b * (exp (y i) / B)) := by
          gcongr with i
          exact geom_mean_le_arith_mean2_weighted ha hb (div_nonneg (exp_pos _).le hA.le)
            (div_nonneg (exp_pos _).le hB.le) hab
      _ = A ^ a * B ^ b := by
          rw [Finset.sum_add_distrib, ← Finset.mul_sum, ← Finset.mul_sum, ← Finset.sum_div, ← Finset.sum_div,
            ← hAdef, ← hBdef, div_self hA.ne', div_self hB.ne', mul_one, mul_one, hab, mul_one]
  have hsum : 0 < ∑ i, exp ((a • x + b • y) i) := Finset.sum_pos (fun i _ => exp_pos _) Finset.univ_nonempty
  calc log (∑ i, exp ((a • x + b • y) i)) ≤ log (A ^ a * B ^ b) := log_le_log hsum key
    _ = a • log A + b • log B := by
        rw [log_mul (rpow_pos_of_pos hA a).ne' (rpow_pos_of_pos hB b).ne', log_rpow hA, log_rpow hB]
        rfl

/-! ## The loss of one example -/

theorem sum_exp_pos {F : ℕ} (W : Weights F) (s : Fin 3) (v : Fin F → ℝ) : 0 < ∑ r, exp (score W s r v) :=
  Finset.sum_pos (fun _ _ => exp_pos _) Finset.univ_nonempty

/-- The loss of one example is minus a linear function of `W` plus log-sum-exp of the three scores. -/
theorem neg_log_prob {F : ℕ} (W : Weights F) (s y : Fin 3) (v : Fin F → ℝ) :
    -log (prob W s y v) = -(score W s y v) + log (∑ r, exp (score W s r v)) := by
  unfold prob
  rw [log_div (exp_pos _).ne' (sum_exp_pos W s v).ne', log_exp]
  ring

/-- The probability is at most 1, so the loss of an example is not negative. -/
theorem prob_le_one {F : ℕ} (W : Weights F) (s y : Fin 3) (v : Fin F → ℝ) : prob W s y v ≤ 1 := by
  unfold prob
  rw [div_le_one (sum_exp_pos W s v)]
  exact Finset.single_le_sum (fun r _ => (exp_pos (score W s r v)).le) (Finset.mem_univ y)

theorem prob_pos {F : ℕ} (W : Weights F) (s y : Fin 3) (v : Fin F → ℝ) : 0 < prob W s y v :=
  div_pos (exp_pos _) (sum_exp_pos W s v)

/-- The three scores of an example as a linear function of the weights. -/
def scores {F : ℕ} (s : Fin 3) (v : Fin F → ℝ) : Weights F →ₗ[ℝ] (Fin 3 → ℝ) where
  toFun W r := score W s r v
  map_add' W W' := by
    funext r
    simp only [score, dot, Pi.add_apply, add_mul, Finset.sum_add_distrib]
  map_smul' c W := by
    funext r
    simp only [score, dot, Pi.smul_apply, smul_eq_mul, RingHom.id_apply, Finset.mul_sum, mul_assoc]

/-- The score of one next state as a linear function of the weights. -/
def scoreOf {F : ℕ} (s y : Fin 3) (v : Fin F → ℝ) : Weights F →ₗ[ℝ] ℝ :=
  (LinearMap.proj y).comp (scores s v)

theorem convexOn_loss {F : ℕ} (s y : Fin 3) (v : Fin F → ℝ) :
    ConvexOn ℝ Set.univ (fun W : Weights F => -(score W s y v) + log (∑ r, exp (score W s r v))) := by
  have h1 : ConvexOn ℝ Set.univ (fun W : Weights F => -(score W s y v)) :=
    (-(scoreOf s y v)).convexOn convex_univ
  have h2 := (convexOn_logSumExp (ι := Fin 3)).comp_linearMap (scores s v)
  rw [Set.preimage_univ] at h2
  exact h1.add h2

theorem convexOn_finset_sum {ι E : Type*} [AddCommGroup E] [Module ℝ E] (t : Finset ι) (f : ι → E → ℝ)
    (h : ∀ i ∈ t, ConvexOn ℝ Set.univ (f i)) : ConvexOn ℝ Set.univ (fun x => ∑ i ∈ t, f i x) := by
  classical
  induction t using Finset.induction_on with
  | empty => simpa using convexOn_const (0 : ℝ) (convex_univ : Convex ℝ (Set.univ : Set E))
  | insert a t ha ih =>
    have e : (fun x => ∑ i ∈ insert a t, f i x) = f a + fun x => ∑ i ∈ t, f i x := by
      funext x
      rw [Finset.sum_insert ha]
      rfl
    rw [e]
    exact (h a (Finset.mem_insert_self a t)).add (ih (fun i hi => h i (Finset.mem_insert_of_mem hi)))

/-- The data term of `J`, written with the losses of the examples. -/
theorem dataTerm_eq {F n : ℕ} (data : Fin n → Example F) (W : Weights F) :
    -(1 / (n : ℝ)) * ∑ i, log (prob W (data i).prev (data i).next (data i).feat) =
      (1 / (n : ℝ)) * ∑ i, (-(score W (data i).prev (data i).next (data i).feat) +
        log (∑ r, exp (score W (data i).prev r (data i).feat))) := by
  rw [neg_mul, ← mul_neg, ← Finset.sum_neg_distrib]
  congr 1
  exact Finset.sum_congr rfl (fun i _ => neg_log_prob _ _ _ _)

theorem convexOn_dataTerm {F n : ℕ} (data : Fin n → Example F) :
    ConvexOn ℝ Set.univ (fun W : Weights F =>
      -(1 / (n : ℝ)) * ∑ i, log (prob W (data i).prev (data i).next (data i).feat)) := by
  have e : (fun W : Weights F => -(1 / (n : ℝ)) * ∑ i, log (prob W (data i).prev (data i).next (data i).feat)) =
      fun W => (1 / (n : ℝ)) • ∑ i, (-(score W (data i).prev (data i).next (data i).feat) +
        log (∑ r, exp (score W (data i).prev r (data i).feat))) := by
    funext W
    rw [dataTerm_eq, smul_eq_mul]
  rw [e]
  exact (convexOn_finset_sum _ _ (fun i _ => convexOn_loss _ _ _)).smul (by positivity)

/-! ## The penalty is strictly convex -/

theorem normSq_pos {F : ℕ} {W : Weights F} (h : W ≠ 0) : 0 < normSq W := by
  obtain ⟨s, hs⟩ := Function.ne_iff.mp h
  obtain ⟨s', hs'⟩ := Function.ne_iff.mp hs
  obtain ⟨k, hk⟩ := Function.ne_iff.mp hs'
  have hk' : W s s' k ≠ 0 := by simpa using hk
  apply Finset.sum_pos' (fun p _ => sq_nonneg _)
  exact ⟨(s, s', k), Finset.mem_univ _, by show 0 < W s s' k ^ 2; positivity⟩

theorem strictConvexOn_penalty {F : ℕ} (η : ℝ) (hη : 0 < η) :
    StrictConvexOn ℝ Set.univ (fun W : Weights F => η / 2 * normSq W) := by
  refine ⟨convex_univ, ?_⟩
  intro x _ y _ hxy a b ha hb hab
  have hid : a * normSq x + b * normSq y - normSq (a • x + b • y) = a * b * normSq (x - y) := by
    unfold normSq
    rw [Finset.mul_sum, Finset.mul_sum, Finset.mul_sum, ← Finset.sum_add_distrib, ← Finset.sum_sub_distrib]
    apply Finset.sum_congr rfl
    intro p _
    simp only [Pi.add_apply, Pi.smul_apply, Pi.sub_apply, smul_eq_mul]
    have hb' : b = 1 - a := by linarith
    subst hb'
    ring
  have hpos : 0 < normSq (x - y) := normSq_pos (sub_ne_zero.mpr hxy)
  have hab' : 0 < a * b * normSq (x - y) := by positivity
  simp only [smul_eq_mul]
  nlinarith

/-! ## The proposition -/

/-- **Proposition 6.2, first part.** `J` is strictly convex. -/
theorem J_strictConvexOn {F n : ℕ} (η : ℝ) (hη : 0 < η) (data : Fin n → Example F) :
    StrictConvexOn ℝ Set.univ (J η data) :=
  (convexOn_dataTerm data).add_strictConvexOn (strictConvexOn_penalty η hη)

/-- log-sum-exp is continuous. -/
theorem continuous_logSumExp : Continuous (fun z : Fin 3 → ℝ => log (∑ r, exp (z r))) := by
  apply Continuous.log
  · exact continuous_finsetSum _ (fun r _ => Real.continuous_exp.comp (continuous_apply r))
  · intro z
    exact (Finset.sum_pos (fun r _ => exp_pos (z r)) Finset.univ_nonempty).ne'

theorem continuous_score {F : ℕ} (s r : Fin 3) (v : Fin F → ℝ) :
    Continuous (fun W : Weights F => score W s r v) := by
  unfold score dot
  fun_prop

theorem continuous_normSq {F : ℕ} : Continuous (fun W : Weights F => normSq W) := by
  unfold normSq
  fun_prop

/-- The loss of one example, written as in the proof. -/
noncomputable def loss {F : ℕ} (e : Example F) (W : Weights F) : ℝ :=
  -(score W e.prev e.next e.feat) + log (∑ r, exp (score W e.prev r e.feat))

theorem continuous_loss {F : ℕ} (e : Example F) : Continuous (loss e) := by
  have h2 : Continuous (fun W : Weights F => log (∑ r, exp (score W e.prev r e.feat))) :=
    continuous_logSumExp.comp (scores e.prev e.feat).continuous_of_finiteDimensional
  exact (continuous_score _ _ _).neg.add h2

theorem J_continuous {F n : ℕ} (η : ℝ) (data : Fin n → Example F) : Continuous (J η data) := by
  have hsum : Continuous (fun W : Weights F => ∑ i, loss (data i) W) :=
    continuous_finsetSum Finset.univ (fun i _ => continuous_loss (data i))
  have hdata : Continuous (fun W : Weights F => (1 / (n : ℝ)) * ∑ i, loss (data i) W) :=
    continuous_const.mul hsum
  have hpen : Continuous (fun W : Weights F => η / 2 * normSq W) := continuous_const.mul continuous_normSq
  have e : J η data = fun W => (1 / (n : ℝ)) * ∑ i, loss (data i) W + η / 2 * normSq W := by
    funext W
    unfold J loss
    rw [dataTerm_eq]
  rw [e]
  exact hdata.add hpen

/-- The sup norm of the weights is at most the square root of the sum of their squares. -/
theorem norm_sq_le_normSq {F : ℕ} (W : Weights F) : ‖W‖ ^ 2 ≤ normSq W := by
  have hS : 0 ≤ normSq W := Finset.sum_nonneg (fun p _ => sq_nonneg _)
  have hle : ‖W‖ ≤ √(normSq W) := by
    refine (pi_norm_le_iff_of_nonneg (sqrt_nonneg _)).mpr (fun s => ?_)
    refine (pi_norm_le_iff_of_nonneg (sqrt_nonneg _)).mpr (fun s' => ?_)
    refine (pi_norm_le_iff_of_nonneg (sqrt_nonneg _)).mpr (fun k => ?_)
    rw [Real.norm_eq_abs, ← sqrt_sq_eq_abs]
    apply sqrt_le_sqrt
    exact Finset.single_le_sum (f := fun p : Fin 3 × Fin 3 × Fin F => W p.1 p.2.1 p.2.2 ^ 2)
      (fun p _ => sq_nonneg _) (Finset.mem_univ (s, s', k))
  calc ‖W‖ ^ 2 ≤ (√(normSq W)) ^ 2 := pow_le_pow_left₀ (norm_nonneg _) hle 2
    _ = normSq W := sq_sqrt hS

/-- `J` is at least the penalty, since every loss is the negative logarithm of a probability. -/
theorem penalty_le_J {F n : ℕ} (η : ℝ) (data : Fin n → Example F) (W : Weights F) :
    η / 2 * normSq W ≤ J η data W := by
  unfold J
  have h : 0 ≤ -(1 / (n : ℝ)) * ∑ i, log (prob W (data i).prev (data i).next (data i).feat) := by
    rw [neg_mul, ← mul_neg, ← Finset.sum_neg_distrib]
    apply mul_nonneg (by positivity)
    apply Finset.sum_nonneg
    intro i _
    rw [neg_nonneg]
    exact log_nonpos (prob_pos _ _ _ _).le (prob_le_one _ _ _ _)
  linarith

theorem tendsto_penalty_norm {F : ℕ} (η : ℝ) (hη : 0 < η) :
    Tendsto (fun W : Weights F => η / 2 * ‖W‖ ^ 2) (cocompact (Weights F)) atTop := by
  have hn : Tendsto (fun W : Weights F => ‖W‖) (cocompact (Weights F)) atTop := tendsto_norm_cocompact_atTop
  have hsq : Tendsto (fun W : Weights F => ‖W‖ ^ 2) (cocompact (Weights F)) atTop :=
    (tendsto_pow_atTop (two_ne_zero)).comp hn
  exact hsq.const_mul_atTop (by positivity)

theorem J_tendsto {F n : ℕ} (η : ℝ) (hη : 0 < η) (data : Fin n → Example F) :
    Tendsto (J η data) (cocompact (Weights F)) atTop := by
  refine tendsto_atTop_mono (fun W => ?_) (tendsto_penalty_norm η hη)
  have h1 : η / 2 * ‖W‖ ^ 2 ≤ η / 2 * normSq W :=
    mul_le_mul_of_nonneg_left (norm_sq_le_normSq W) (by positivity)
  exact h1.trans (penalty_le_J η data W)

/-- **Proposition 6.2.** `J` has exactly one minimizer. -/
theorem J_unique_minimizer {F n : ℕ} (η : ℝ) (hη : 0 < η) (data : Fin n → Example F) :
    ∃! W : Weights F, ∀ W', J η data W ≤ J η data W' := by
  obtain ⟨W, hW⟩ := (J_continuous η data).exists_forall_le (J_tendsto η hη data)
  refine ⟨W, hW, ?_⟩
  intro W' hW'
  exact (J_strictConvexOn η hη data).eq_of_isMinOn (fun x _ => hW' x) (fun x _ => hW x)
    (Set.mem_univ _) (Set.mem_univ _)

end Thesis.Objective
