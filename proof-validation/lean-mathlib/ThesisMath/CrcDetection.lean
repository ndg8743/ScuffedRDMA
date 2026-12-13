import Mathlib

/-!
# Proposition 6.15, what the checksum detects

Thesis, Section 6.6. A block is a polynomial over the field with two elements, and a change goes unreported
exactly when the generator `G` divides the polynomial `E` of the changed bits. This file proves the three
detection cases for polynomials over `ZMod 2`.

* One changed bit: `E = xⁱ`. `one_bit_detected`.
* All changed bits within four consecutive bytes: `E = xⁱ E'` with `E'` of degree at most 31.
  `burst_detected`.
* Two changed bits in a block shorter than `2³² - 1` bits: `E = xⁱ (xᵏ + 1)` with `0 < k < 2³² - 1`.
  `two_bits_detected`.

The first two use only that `G` has degree 32 and constant term 1, and both facts are proved here for the
generator of CRC-32 (`G32`), so `crc32_one_bit_detected` and `crc32_burst_detected` have no hypothesis left.

## The rest of the proposition

The case of two bits needs the order of `x` modulo `G`, which the thesis takes from "a direct computation".
Here it enters as two hypotheses: `G` divides `x^(2³² - 1) + 1`, and `G` does not divide `x^((2³² - 1)/p) + 1`
for the five primes `p` that divide `2³² - 1`. From them `order_of_x` derives that the order is `2³² - 1`
and `two_bits_detected` that no smaller `k` works. The two hypotheses are computed in
`proof-validation/lean-core/ThesisCore/Crc32.lean` (`pow_order`, `pow_proper_divisors`) with shift and
exclusive or on machine words.

`CrcComputation.lean` proves that this bit arithmetic is the arithmetic of `ZMod 2` polynomials modulo `G32`,
so the two computed facts discharge the hypotheses there (`order_of_x_crc32`, `crc32_two_bits_detected'`).
It also proves the modeling step, that the checksum of the tier changes exactly when `G` does not divide
`E`, states the detection cases for the function `crc32` of the tier, and proves the last sentence of the
proposition, that under equally likely patterns fewer than one in `2³²` of the changes go unreported.
-/

namespace Thesis.CrcDetection

open Polynomial

/-- A polynomial with constant term 1 has no factor in common with a power of `x`. -/
theorem coprime_X_pow (G : (ZMod 2)[X]) (hc : G.coeff 0 = 1) (i : ℕ) : IsCoprime G (X ^ i) := by
  apply IsCoprime.pow_right
  have h := divX_mul_X_add G
  rw [hc, map_one] at h
  exact ⟨1, -(divX G), by linear_combination (-1 : (ZMod 2)[X]) * h⟩

/-- Changes within a window of 32 bits are detected: `G` does not divide `xⁱ E'` when `E'` is not zero and
has degree at most 31. -/
theorem burst_detected (G : (ZMod 2)[X]) (hdeg : G.natDegree = 32) (hc : G.coeff 0 = 1) (i : ℕ)
    (E' : (ZMod 2)[X]) (hE : E' ≠ 0) (hlen : E'.natDegree < 32) : ¬ G ∣ X ^ i * E' := by
  intro h
  have h2 : G ∣ E' := (coprime_X_pow G hc i).dvd_of_dvd_mul_left h
  have h3 := natDegree_le_of_dvd h2 hE
  omega

/-- One changed bit is detected: `G` does not divide `xⁱ`. -/
theorem one_bit_detected (G : (ZMod 2)[X]) (hdeg : G.natDegree = 32) (hc : G.coeff 0 = 1) (i : ℕ) :
    ¬ G ∣ X ^ i := by
  have h := burst_detected G hdeg hc i 1 one_ne_zero (by simp)
  simpa using h

/-- `G` divides `xⁿ + 1` exactly when `x` to the power `n` is 1 among the remainders modulo `G`. -/
theorem dvd_X_pow_add_one_iff (G : (ZMod 2)[X]) (n : ℕ) :
    G ∣ X ^ n + 1 ↔ (AdjoinRoot.root G) ^ n = 1 := by
  have e : (X ^ n + 1 : (ZMod 2)[X]) = X ^ n - 1 := (CharTwo.sub_eq_add _ _).symm
  rw [e, ← AdjoinRoot.mk_eq_zero, map_sub, map_pow, AdjoinRoot.mk_X, map_one, sub_eq_zero]

/-- The primes that divide `2³² - 1` are 3, 5, 17, 257 and 65537. -/
theorem prime_factors (p : ℕ) (hp : p.Prime) (hpd : p ∣ 2 ^ 32 - 1) :
    p ∈ ({3, 5, 17, 257, 65537} : Finset ℕ) := by
  have hfac : (2 ^ 32 - 1 : ℕ) = 3 * 5 * 17 * 257 * 65537 := by norm_num
  rw [hfac] at hpd
  rcases (Nat.Prime.dvd_mul hp).mp hpd with h | h
  · rcases (Nat.Prime.dvd_mul hp).mp h with h | h
    · rcases (Nat.Prime.dvd_mul hp).mp h with h | h
      · rcases (Nat.Prime.dvd_mul hp).mp h with h | h
        · have := (Nat.prime_dvd_prime_iff_eq hp (by norm_num)).mp h
          simp [this]
        · have := (Nat.prime_dvd_prime_iff_eq hp (by norm_num)).mp h
          simp [this]
      · have := (Nat.prime_dvd_prime_iff_eq hp (by norm_num)).mp h
        simp [this]
    · have := (Nat.prime_dvd_prime_iff_eq hp (by norm_num)).mp h
      simp [this]
  · have := (Nat.prime_dvd_prime_iff_eq hp (by norm_num)).mp h
    simp [this]

/-- The order of `x` modulo `G` is `2³² - 1`, from the two computed facts. -/
theorem order_of_x (G : (ZMod 2)[X])
    (h1 : G ∣ X ^ (2 ^ 32 - 1) + 1)
    (h2 : ∀ p ∈ ({3, 5, 17, 257, 65537} : Finset ℕ), ¬ G ∣ X ^ ((2 ^ 32 - 1) / p) + 1) :
    orderOf (AdjoinRoot.root G) = 2 ^ 32 - 1 := by
  apply orderOf_eq_of_pow_and_pow_div_prime ((dvd_X_pow_add_one_iff G _).mp h1)
  intro p hp hpd hpow
  exact h2 p (prime_factors p hp hpd) ((dvd_X_pow_add_one_iff G _).mpr hpow)

/-- Two changed bits are detected in a block shorter than `2³² - 1` bits: `G` does not divide
`xⁱ (xᵏ + 1)` for `0 < k < 2³² - 1`. -/
theorem two_bits_detected (G : (ZMod 2)[X]) (hc : G.coeff 0 = 1)
    (h1 : G ∣ X ^ (2 ^ 32 - 1) + 1)
    (h2 : ∀ p ∈ ({3, 5, 17, 257, 65537} : Finset ℕ), ¬ G ∣ X ^ ((2 ^ 32 - 1) / p) + 1)
    (i k : ℕ) (hk : 0 < k) (hk' : k < 2 ^ 32 - 1) :
    ¬ G ∣ X ^ i * (X ^ k + 1) := by
  intro h
  have hdiv : G ∣ X ^ k + 1 := (coprime_X_pow G hc i).dvd_of_dvd_mul_left h
  have hord := order_of_x G h1 h2
  have hne : (AdjoinRoot.root G) ^ k ≠ 1 :=
    pow_ne_one_of_lt_orderOf hk.ne' (by rw [hord]; exact hk')
  exact hne ((dvd_X_pow_add_one_iff G k).mp hdiv)

/-! ## The generator of CRC-32 -/

/-- The generator of CRC-32 (IEEE 802.3, the one of zlib). -/
noncomputable def G32 : (ZMod 2)[X] :=
  X ^ 32 + X ^ 26 + X ^ 23 + X ^ 22 + X ^ 16 + X ^ 12 + X ^ 11 + X ^ 10 + X ^ 8 + X ^ 7 + X ^ 5 + X ^ 4
    + X ^ 2 + X + 1

theorem G32_natDegree : G32.natDegree = 32 := by
  unfold G32
  compute_degree!

theorem G32_coeff_zero : G32.coeff 0 = 1 := by
  simp [G32, coeff_X]

/-- CRC-32 detects every change of one bit. -/
theorem crc32_one_bit_detected (i : ℕ) : ¬ G32 ∣ X ^ i :=
  one_bit_detected G32 G32_natDegree G32_coeff_zero i

/-- CRC-32 detects every change that lies within 32 consecutive bits, which covers four consecutive bytes. -/
theorem crc32_burst_detected (i : ℕ) (E' : (ZMod 2)[X]) (hE : E' ≠ 0) (hlen : E'.natDegree < 32) :
    ¬ G32 ∣ X ^ i * E' :=
  burst_detected G32 G32_natDegree G32_coeff_zero i E' hE hlen

/-- CRC-32 detects every change of two bits in a block shorter than `2³² - 1` bits, given the two computed
facts about the order of `x`. -/
theorem crc32_two_bits_detected
    (h1 : G32 ∣ X ^ (2 ^ 32 - 1) + 1)
    (h2 : ∀ p ∈ ({3, 5, 17, 257, 65537} : Finset ℕ), ¬ G32 ∣ X ^ ((2 ^ 32 - 1) / p) + 1)
    (i k : ℕ) (hk : 0 < k) (hk' : k < 2 ^ 32 - 1) :
    ¬ G32 ∣ X ^ i * (X ^ k + 1) :=
  two_bits_detected G32 G32_coeff_zero h1 h2 i k hk hk'

end Thesis.CrcDetection
