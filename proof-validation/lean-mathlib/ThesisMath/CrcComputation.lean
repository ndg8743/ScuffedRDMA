import Mathlib
import ThesisCore.Crc32
import ThesisMath.CrcDetection

/-!
# Proposition 6.15 for the checksum function of the tier

Thesis, Section 6.6. The tier's checksum is CRC-32, and the proposition says that it reports a change of
one bit, of two bits in a block shorter than `2³² - 1` bits, and of any bits within four consecutive bytes,
and that fewer than `2⁻³²` of equally likely patterns of changed bits go unreported.

The checksum here is `Thesis.Crc32.crc32` of `lean-core`: the CRC-32 of zlib, computed bit by bit with shift
and exclusive or on natural numbers (`crc32_check` gives its standard check value `CBF43926`). A block is a
list of bytes, and its bits are taken in the order in which CRC-32 reads them (`bitsOf`, least significant
bit first).

## What is proved

* Machine words as polynomials. `toPoly n` is the polynomial over `ZMod 2` whose coefficient of `xⁱ` is
  bit `i` of `n`. Exclusive or is addition (`toPoly_xor`), a shift is multiplication by `x`
  (`toPoly_shiftLeft_one`), and `toPoly G = G32` (`toPoly_G`). Modulo `G32`, the functions `mulx`, `mulmod`
  and `powx` of `lean-core` are multiplication by `x`, multiplication and powers of `x` (`mk_toPoly_mulx`,
  `mulmod_spec`, `powx_spec`).
* The order of `x`. The computed facts `pow_order` and `pow_proper_divisors` of `lean-core` become
  `G32 ∣ x^(2³² - 1) + 1` and the five non-divisibilities, so `order_of_x_crc32` and
  `crc32_two_bits_detected'` hold with no hypothesis.
* The modeling step. `remainder_spec` describes the register after a message, and `crc32_eq_iff` says that
  two blocks of the same length have the same CRC-32 exactly when `G32` divides the polynomial of the bits in
  which they differ.
* The detection cases for `crc32`: `crc32_detects_one_bit`, `crc32_detects_two_bits`,
  `crc32_detects_burst` (all changed bits within 32 consecutive bits) and `crc32_detects_four_bytes`.
* Random changes. Over a block of `n` bits, `random_change_unreported` counts the patterns of changed bits
  that change something and leave the register unchanged, and shows that `2³²` times their number is less
  than `2ⁿ`. `random_change_unreported_probability` says the same as a probability with every pattern
  equally likely, and the two `given_change` versions say it for the `2ⁿ - 1` patterns that change at least
  one bit. `crc32_unreported_iff` says that the checksum is unchanged exactly when the register is.

## The model

A block read back has the same length as the block written (`hlen`). `Differs u v j` says that bit `j`
changed. Nothing else is assumed.
-/

namespace Thesis.CrcComputation

open Polynomial Thesis.Crc32 Thesis.CrcDetection

/-! ## Machine words as polynomials -/

/-- A bit as an element of the field with two elements. -/
def b2 (b : Bool) : ZMod 2 := if b then 1 else 0

theorem b2_xor (a b : Bool) : b2 (a ^^ b) = b2 a + b2 b := by
  cases a <;> cases b <;> decide

theorem b2_injective {a b : Bool} (h : b2 a = b2 b) : a = b := by
  cases a <;> cases b <;> first | rfl | exact absurd h (by decide)

/-- The polynomial whose coefficient of `xⁱ` is bit `i` of the number `n`. -/
noncomputable def toPoly (n : ℕ) : (ZMod 2)[X] :=
  ∑ i ∈ Finset.range n, C (b2 (n.testBit i)) * X ^ i

theorem testBit_ge {n i k : ℕ} (h : n < 2 ^ k) (hi : k ≤ i) : n.testBit i = false :=
  Nat.testBit_lt_two_pow (lt_of_lt_of_le h (Nat.pow_le_pow_right (by norm_num) hi))

theorem coeff_toPoly (n i : ℕ) : (toPoly n).coeff i = b2 (n.testBit i) := by
  unfold toPoly
  rw [finsetSum_coeff]
  simp only [coeff_C_mul_X_pow]
  rw [Finset.sum_ite_eq]
  split
  · rfl
  · rename_i h
    simp only [Finset.mem_range, not_lt] at h
    rw [testBit_ge Nat.lt_two_pow_self h]
    rfl

theorem toPoly_injective {a b : ℕ} (h : toPoly a = toPoly b) : a = b := by
  apply Nat.eq_of_testBit_eq
  intro i
  have := congrArg (fun p => p.coeff i) h
  simp only [coeff_toPoly] at this
  exact b2_injective this

theorem toPoly_xor (a b : ℕ) : toPoly (a ^^^ b) = toPoly a + toPoly b := by
  ext i
  rw [coeff_add, coeff_toPoly, coeff_toPoly, coeff_toPoly, Nat.testBit_xor, b2_xor]

theorem toPoly_shiftLeft_one (a : ℕ) : toPoly (a <<< 1) = X * toPoly a := by
  ext i
  rw [coeff_toPoly, Nat.testBit_shiftLeft]
  cases i with
  | zero => simp [b2]
  | succ j => rw [coeff_X_mul, coeff_toPoly]; simp

theorem toPoly_zero : toPoly 0 = 0 := by
  simp [toPoly]

theorem toPoly_two_pow (k : ℕ) : toPoly (2 ^ k) = X ^ k := by
  ext i
  rw [coeff_toPoly, Nat.testBit_two_pow, coeff_X_pow]
  by_cases h : i = k
  · subst h; simp [b2]
  · have : k ≠ i := fun e => h e.symm
    simp [b2, h, this]

theorem toPoly_one : toPoly 1 = 1 := by
  have := toPoly_two_pow 0
  simpa using this

theorem toPoly_G : toPoly G = G32 := by
  ext i
  rw [coeff_toPoly]
  simp only [G32, coeff_add, coeff_X_pow, coeff_X, coeff_one]
  rcases Nat.lt_or_ge i 33 with h | h
  · interval_cases i <;> decide
  · rw [testBit_ge (show G < 2 ^ 33 by decide) h]
    have h1 : i ≠ 32 := by omega
    have h2 : i ≠ 26 := by omega
    have h3 : i ≠ 23 := by omega
    have h4 : i ≠ 22 := by omega
    have h5 : i ≠ 16 := by omega
    have h6 : i ≠ 12 := by omega
    have h7 : i ≠ 11 := by omega
    have h8 : i ≠ 10 := by omega
    have h9 : i ≠ 8 := by omega
    have h10 : i ≠ 7 := by omega
    have h11 : i ≠ 5 := by omega
    have h12 : i ≠ 4 := by omega
    have h13 : i ≠ 2 := by omega
    have h14 : 1 ≠ i := by omega
    have h15 : i ≠ 0 := by omega
    simp [b2, h1, h2, h3, h4, h5, h6, h7, h8, h9, h10, h11, h12, h13, h14, h15]

theorem degree_toPoly_lt (n k : ℕ) (h : n < 2 ^ k) : (toPoly n).degree < k := by
  rw [degree_lt_iff_coeff_zero]
  intro m hm
  rw [coeff_toPoly, testBit_ge h hm]
  rfl

/-! ## Remainders modulo the generator -/

local notation "φ" => AdjoinRoot.mk G32
local notation "ρ" => AdjoinRoot.root G32

/-- Two words below `2³²` with the same remainder are equal: their difference has degree below 32. -/
theorem mk_toPoly_injective {a b : ℕ} (ha : a < 2 ^ 32) (hb : b < 2 ^ 32)
    (h : φ (toPoly a) = φ (toPoly b)) : a = b := by
  rw [AdjoinRoot.mk_eq_mk] at h
  by_contra hne
  have hd : toPoly a - toPoly b ≠ 0 := fun h0 => hne (toPoly_injective (sub_eq_zero.mp h0))
  have hdeg : (toPoly a - toPoly b).degree < ((32 : ℕ) : WithBot ℕ) := by
    rw [degree_lt_iff_coeff_zero]
    intro m hm
    rw [coeff_sub, coeff_toPoly, coeff_toPoly, testBit_ge ha hm, testBit_ge hb hm, sub_self]
  have h1 := natDegree_le_of_dvd h hd
  rw [G32_natDegree] at h1
  have h2 := (natDegree_lt_iff_degree_lt hd).mpr hdeg
  omega

theorem mk_toPoly_mulx (r : ℕ) : φ (toPoly (mulx r)) = ρ * φ (toPoly r) := by
  unfold mulx
  split
  · rw [toPoly_xor, toPoly_shiftLeft_one, toPoly_G, map_add, AdjoinRoot.mk_self, add_zero, map_mul,
      AdjoinRoot.mk_X]
  · rw [toPoly_shiftLeft_one, map_mul, AdjoinRoot.mk_X]

theorem mulx_lt (r : ℕ) (hr : r < 2 ^ 32) : mulx r < 2 ^ 32 := by
  have h1 : r <<< 1 < 2 ^ 33 := by
    rw [Nat.shiftLeft_eq, show (2 : ℕ) ^ 33 = 2 ^ 32 * 2 ^ 1 by norm_num]
    exact Nat.mul_lt_mul_of_pos_right hr (by norm_num)
  unfold mulx
  split
  · rename_i h32
    apply Nat.lt_pow_two_of_testBit
    intro i hi
    rw [Nat.testBit_xor]
    rcases Nat.lt_or_ge i 33 with h | h
    · obtain rfl : i = 32 := by omega
      rw [h32, degree_32.1]
      rfl
    · rw [testBit_ge h1 h, testBit_ge (show G < 2 ^ 33 by decide) h]
      rfl
  · rename_i h32
    apply Nat.lt_pow_two_of_testBit
    intro i hi
    rcases Nat.lt_or_ge i 33 with h | h
    · obtain rfl : i = 32 := by omega
      simpa using h32
    · exact testBit_ge h1 h

/-- The bits of `b` below `i` as a remainder: the sum of `ρʲ` over the bits that are set. -/
noncomputable def bitsum (b i : ℕ) : AdjoinRoot G32 :=
  ∑ j ∈ Finset.range i, (if b.testBit j then ρ ^ j else 0)

theorem mk_toPoly_eq_bitsum (n k : ℕ) (h : n < 2 ^ k) : φ (toPoly n) = bitsum n k := by
  have e : toPoly n = ∑ j ∈ Finset.range k, C (b2 (n.testBit j)) * X ^ j := by
    ext i
    rw [coeff_toPoly, finsetSum_coeff]
    simp only [coeff_C_mul_X_pow]
    rw [Finset.sum_ite_eq]
    split
    · rfl
    · rename_i hi
      simp only [Finset.mem_range, not_lt] at hi
      rw [testBit_ge h hi]
      rfl
  rw [e, map_sum, bitsum]
  apply Finset.sum_congr rfl
  intro j _
  rw [map_mul, map_pow, AdjoinRoot.mk_X, AdjoinRoot.mk_C]
  cases n.testBit j <;> simp [b2]

theorem mulmod_go (a b : ℕ) : ∀ (i acc : ℕ),
    φ (toPoly (mulmod.go a b i acc)) = φ (toPoly acc) * ρ ^ i + φ (toPoly a) * bitsum b i := by
  intro i
  induction i with
  | zero => intro acc; simp [mulmod.go, bitsum]
  | succ i ih =>
    intro acc
    simp only [mulmod.go]
    rw [ih]
    have hstep : φ (toPoly (if b.testBit i then mulx acc ^^^ a else mulx acc)) =
        ρ * φ (toPoly acc) + (if b.testBit i then φ (toPoly a) else 0) := by
      split
      · rw [toPoly_xor, map_add, mk_toPoly_mulx]
      · rw [mk_toPoly_mulx, add_zero]
    rw [hstep, bitsum, bitsum, Finset.sum_range_succ]
    by_cases hb : b.testBit i <;> simp only [hb, ite_true, ite_false, Bool.false_eq_true] <;> ring

theorem mulmod_spec (a b : ℕ) (hb : b < 2 ^ 32) :
    φ (toPoly (mulmod a b)) = φ (toPoly a) * φ (toPoly b) := by
  rw [mulmod, mulmod_go, mk_toPoly_eq_bitsum b 32 hb, toPoly_zero, map_zero, zero_mul, zero_add]

theorem mulmod_go_lt (a b : ℕ) (ha : a < 2 ^ 32) :
    ∀ (i acc : ℕ), acc < 2 ^ 32 → mulmod.go a b i acc < 2 ^ 32 := by
  intro i
  induction i with
  | zero => intro acc h; simpa [mulmod.go] using h
  | succ i ih =>
    intro acc h
    simp only [mulmod.go]
    apply ih
    split
    · exact Nat.xor_lt_two_pow (mulx_lt acc h) ha
    · exact mulx_lt acc h

theorem mulmod_lt (a b : ℕ) (ha : a < 2 ^ 32) : mulmod a b < 2 ^ 32 :=
  mulmod_go_lt a b ha 32 0 (by norm_num)

theorem powx_go (e : ℕ) : ∀ (i acc : ℕ), acc < 2 ^ 32 →
    φ (toPoly (powx.go e i acc)) = φ (toPoly acc) ^ (2 ^ i) * ρ ^ (e % 2 ^ i) ∧
      powx.go e i acc < 2 ^ 32 := by
  intro i
  induction i with
  | zero => intro acc h; exact ⟨by simp [powx.go, Nat.mod_one], h⟩
  | succ i ih =>
    intro acc h
    simp only [powx.go]
    have hlt : (if e.testBit i then mulx (mulmod acc acc) else mulmod acc acc) < 2 ^ 32 := by
      split
      · exact mulx_lt _ (mulmod_lt acc acc h)
      · exact mulmod_lt acc acc h
    obtain ⟨h1, h2⟩ := ih _ hlt
    refine ⟨?_, h2⟩
    rw [h1]
    have hstep : φ (toPoly (if e.testBit i then mulx (mulmod acc acc) else mulmod acc acc)) =
        φ (toPoly acc) ^ 2 * (if e.testBit i then ρ else 1) := by
      split
      · rw [mk_toPoly_mulx, mulmod_spec acc acc h]; ring
      · rw [mulmod_spec acc acc h]; ring
    rw [hstep, Nat.mod_pow_succ]
    rcases Nat.mod_two_eq_zero_or_one (e / 2 ^ i) with h0 | h0
    · have hb : e.testBit i = false := by
        rw [Nat.testBit_eq_decide_div_mod_eq]; simp [h0]
      simp only [hb, Bool.false_eq_true, ite_false, h0]
      ring
    · have hb : e.testBit i = true := by
        rw [Nat.testBit_eq_decide_div_mod_eq]; simp [h0]
      simp only [hb, ite_true, h0]
      ring

theorem powx_spec (e : ℕ) (he : e < 2 ^ 32) : φ (toPoly (powx e)) = ρ ^ e ∧ powx e < 2 ^ 32 := by
  have := powx_go e 32 1 (by norm_num)
  rw [toPoly_one, map_one, one_pow, one_mul, Nat.mod_eq_of_lt he] at this
  exact this

/-! ## The order of `x`, from the computation -/

/-- `G32` divides `x^(2³² - 1) + 1`: `pow_order` of the computation, read as polynomials. -/
theorem G32_dvd_X_pow_order_add_one : G32 ∣ X ^ (2 ^ 32 - 1) + 1 := by
  rw [dvd_X_pow_add_one_iff]
  have h := (powx_spec (2 ^ 32 - 1) (by norm_num)).1
  rw [pow_order, toPoly_one, map_one] at h
  exact h.symm

/-- `G32` divides none of `x^((2³² - 1)/p) + 1`: `pow_proper_divisors` of the computation, read as
polynomials. -/
theorem G32_not_dvd_proper :
    ∀ p ∈ ({3, 5, 17, 257, 65537} : Finset ℕ), ¬ G32 ∣ X ^ ((2 ^ 32 - 1) / p) + 1 := by
  have key : ∀ e, e < 2 ^ 32 → powx e ≠ 1 → ¬ G32 ∣ X ^ e + 1 := by
    intro e he hne hdvd
    rw [dvd_X_pow_add_one_iff] at hdvd
    obtain ⟨h1, h2⟩ := powx_spec e he
    rw [hdvd, ← map_one (AdjoinRoot.mk G32), ← toPoly_one] at h1
    exact hne (mk_toPoly_injective h2 (by norm_num) h1)
  obtain ⟨h3, h5, h17, h257, h65537⟩ := pow_proper_divisors
  intro p hp
  simp only [Finset.mem_insert, Finset.mem_singleton] at hp
  rcases hp with rfl | rfl | rfl | rfl | rfl
  · exact key _ (by norm_num) h3
  · exact key _ (by norm_num) h5
  · exact key _ (by norm_num) h17
  · exact key _ (by norm_num) h257
  · exact key _ (by norm_num) h65537

/-- The order of `x` modulo the generator of CRC-32 is `2³² - 1`. -/
theorem order_of_x_crc32 : orderOf (AdjoinRoot.root G32) = 2 ^ 32 - 1 :=
  order_of_x G32 G32_dvd_X_pow_order_add_one G32_not_dvd_proper

/-- CRC-32 detects every change of two bits in a block shorter than `2³² - 1` bits, with no hypothesis left. -/
theorem crc32_two_bits_detected' (i k : ℕ) (hk : 0 < k) (hk' : k < 2 ^ 32 - 1) :
    ¬ G32 ∣ X ^ i * (X ^ k + 1) :=
  crc32_two_bits_detected G32_dvd_X_pow_order_add_one G32_not_dvd_proper i k hk hk'

/-! ## The checksum function of the tier -/

/-- The polynomial of a message, its first bit the highest power: a message of `n` bits whose bit `j` is
set has the term `x^(n - 1 - j)`. -/
noncomputable def msg : List Bool → (ZMod 2)[X]
  | [] => 0
  | b :: bs => C (b2 b) * X ^ bs.length + msg bs

/-- One round of the loop of `remainder`. -/
def step (r : ℕ) (b : Bool) : ℕ := if b then mulx (r ^^^ 0x80000000) else mulx r

theorem step_spec (r : ℕ) (b : Bool) :
    φ (toPoly (step r b)) = ρ * φ (toPoly r) + φ (C (b2 b)) * ρ ^ 32 := by
  unfold step
  cases b
  · simp [mk_toPoly_mulx, b2]
  · simp only [ite_true]
    rw [mk_toPoly_mulx, toPoly_xor, show (0x80000000 : ℕ) = 2 ^ 31 by norm_num, toPoly_two_pow]
    simp [b2]
    ring

theorem step_lt (r : ℕ) (b : Bool) (hr : r < 2 ^ 32) : step r b < 2 ^ 32 := by
  unfold step
  split
  · exact mulx_lt _ (Nat.xor_lt_two_pow hr (by norm_num))
  · exact mulx_lt _ hr

theorem remainder_cons (b : Bool) (bs : List Bool) (reg : ℕ) :
    remainder (b :: bs) reg = remainder bs (step reg b) := by
  simp [remainder, step, List.foldl_cons]

/-- The register after a message: `x^n` times the register before it, plus `x³²` times the message, modulo
the generator. -/
theorem remainder_spec (bits : List Bool) : ∀ reg : ℕ,
    φ (toPoly (remainder bits reg)) = ρ ^ bits.length * φ (toPoly reg) + ρ ^ 32 * φ (msg bits) := by
  induction bits with
  | nil => intro reg; simp [remainder, msg]
  | cons b bs ih =>
    intro reg
    rw [remainder_cons, ih, step_spec, msg]
    simp only [List.length_cons, map_add, map_mul, map_pow, AdjoinRoot.mk_X]
    ring

theorem remainder_lt (bits : List Bool) : ∀ reg : ℕ, reg < 2 ^ 32 → remainder bits reg < 2 ^ 32 := by
  induction bits with
  | nil => intro reg h; simpa [remainder] using h
  | cons b bs ih =>
    intro reg h
    rw [remainder_cons]
    exact ih _ (step_lt reg b h)

/-- **The modeling step.** Two messages of the same length leave the same register exactly when the generator
divides the difference of their polynomials, the polynomial of the changed bits. -/
theorem remainder_eq_iff (u v : List Bool) (hlen : u.length = v.length) (reg : ℕ) (hreg : reg < 2 ^ 32) :
    remainder u reg = remainder v reg ↔ G32 ∣ msg u - msg v := by
  constructor
  · intro h
    have h1 := remainder_spec u reg
    have h2 := remainder_spec v reg
    rw [h, h2, hlen] at h1
    have h3 : φ (X ^ 32 * (msg u - msg v)) = 0 := by
      rw [map_mul, map_pow, AdjoinRoot.mk_X, map_sub]
      linear_combination h1.symm
    rw [AdjoinRoot.mk_eq_zero] at h3
    exact (coprime_X_pow G32 G32_coeff_zero 32).dvd_of_dvd_mul_left h3
  · intro h
    apply mk_toPoly_injective (remainder_lt u reg hreg) (remainder_lt v reg hreg)
    rw [remainder_spec, remainder_spec, hlen]
    have : φ (msg u) = φ (msg v) := AdjoinRoot.mk_eq_mk.mpr h
    rw [this]

/-- Bit `j` of the reflected register is bit `31 - j` of the register. -/
theorem reflect_foldl_testBit (r j : ℕ) : ∀ (l : List ℕ) (acc : ℕ),
    (l.foldl (fun acc i => if r.testBit i then acc ||| (1 <<< (31 - i)) else acc) acc).testBit j =
      (acc.testBit j || l.any (fun i => r.testBit i && decide (31 - i = j))) := by
  intro l
  induction l with
  | nil => intro acc; simp
  | cons i l ih =>
    intro acc
    rw [List.foldl_cons, ih, List.any_cons]
    by_cases hr : r.testBit i
    · simp only [hr, ite_true, Nat.testBit_or, Nat.one_shiftLeft, Nat.testBit_two_pow, Bool.true_and]
      cases acc.testBit j <;> simp
    · simp only [hr, Bool.false_eq_true, ite_false, Bool.false_and, Bool.false_or]

theorem reflect_testBit (r j : ℕ) (hj : j < 32) : (Crc32.reflect r).testBit j = r.testBit (31 - j) := by
  unfold Crc32.reflect
  rw [reflect_foldl_testBit, Nat.zero_testBit, Bool.false_or]
  apply Bool.eq_iff_iff.mpr
  rw [List.any_eq_true]
  constructor
  · rintro ⟨i, hi, h⟩
    simp only [Bool.and_eq_true, decide_eq_true_eq] at h
    rw [List.mem_range] at hi
    obtain ⟨h1, h2⟩ := h
    have : i = 31 - j := by omega
    rw [← this]
    exact h1
  · intro h
    refine ⟨31 - j, List.mem_range.mpr (by omega), ?_⟩
    simp only [Bool.and_eq_true, decide_eq_true_eq]
    exact ⟨h, by omega⟩

theorem reflect_injective {a b : ℕ} (ha : a < 2 ^ 32) (hb : b < 2 ^ 32) (h : Crc32.reflect a = Crc32.reflect b) :
    a = b := by
  apply Nat.eq_of_testBit_eq
  intro i
  rcases Nat.lt_or_ge i 32 with hi | hi
  · have h1 := reflect_testBit a (31 - i) (by omega)
    have h2 := reflect_testBit b (31 - i) (by omega)
    rw [show 31 - (31 - i) = i by omega] at h1 h2
    rw [← h1, ← h2, h]
  · rw [testBit_ge ha hi, testBit_ge hb hi]

/-- The checksum of the tier (zlib's CRC-32) of two blocks is the same exactly when the register is. -/
theorem crc32_eq_iff_remainder (a b : List ℕ) :
    crc32 a = crc32 b ↔
      remainder (a.flatMap bitsOf) 0xFFFFFFFF = remainder (b.flatMap bitsOf) 0xFFFFFFFF := by
  constructor
  · intro h
    unfold crc32 at h
    have h' := congrArg (· ^^^ 0xFFFFFFFF) h
    simp only [Nat.xor_assoc, Nat.xor_self, Nat.xor_zero] at h'
    exact reflect_injective (remainder_lt _ _ (by norm_num)) (remainder_lt _ _ (by norm_num)) h'
  · intro h
    unfold crc32
    rw [h]

theorem length_flatMap_bitsOf (a : List ℕ) : (a.flatMap bitsOf).length = 8 * a.length := by
  induction a with
  | nil => simp
  | cons x a ih =>
    simp only [List.flatMap_cons, List.length_append, ih, List.length_cons]
    simp [bitsOf]
    ring

/-- **The modeling step for the checksum of the tier.** Two blocks of the same length have the same CRC-32
exactly when the generator divides the polynomial of the bits in which they differ. -/
theorem crc32_eq_iff (a b : List ℕ) (hlen : a.length = b.length) :
    crc32 a = crc32 b ↔ G32 ∣ msg (a.flatMap bitsOf) - msg (b.flatMap bitsOf) := by
  rw [crc32_eq_iff_remainder]
  exact remainder_eq_iff _ _ (by rw [length_flatMap_bitsOf, length_flatMap_bitsOf, hlen]) _ (by norm_num)


/-! ## Which bits changed -/

/-- Bit `j` of a message, counted from its first bit. -/
def bitAt (u : List Bool) (j : ℕ) : Bool := u.getD j false

theorem coeff_msg (u : List Bool) (k : ℕ) :
    (msg u).coeff k = if k < u.length then b2 (bitAt u (u.length - 1 - k)) else 0 := by
  induction u with
  | nil => simp [msg]
  | cons b bs ih =>
    rw [msg, coeff_add, coeff_C_mul_X_pow, ih]
    simp only [List.length_cons]
    rcases Nat.lt_trichotomy k bs.length with h | h | h
    · have h1 : k ≠ bs.length := by omega
      have h2 : k < bs.length + 1 := by omega
      simp only [h1, ite_false, h, ite_true, h2, zero_add]
      have : bs.length + 1 - 1 - k = (bs.length - 1 - k) + 1 := by omega
      rw [this]
      simp [bitAt]
    · subst h
      simp [bitAt]
    · have h1 : k ≠ bs.length := by omega
      have h2 : ¬ k < bs.length := by omega
      have h3 : ¬ k < bs.length + 1 := by omega
      simp [h1, h2, h3]

theorem degree_msg_lt (u : List Bool) : (msg u).degree < u.length := by
  rw [degree_lt_iff_coeff_zero]
  intro m hm
  rw [coeff_msg, ite_eq_right (by omega)]

/-- Bit `j` changed between `u` and `v`. -/
def Differs (u v : List Bool) (j : ℕ) : Prop := j < u.length ∧ bitAt u j ≠ bitAt v j

instance (u v : List Bool) (j : ℕ) : Decidable (Differs u v j) := by
  unfold Differs
  infer_instance

/-- The polynomial of the changed bits: a term `x^(n - 1 - j)` for every position `j` that changed. -/
theorem coeff_msg_sub (u v : List Bool) (hlen : u.length = v.length) (k : ℕ) :
    (msg u - msg v).coeff k = if k < u.length ∧ Differs u v (u.length - 1 - k) then 1 else 0 := by
  rw [coeff_sub, coeff_msg, coeff_msg, ← hlen]
  by_cases hk : k < u.length
  · have hj : u.length - 1 - k < u.length := by omega
    simp only [hk, ite_true, true_and, Differs, hj]
    cases bitAt u (u.length - 1 - k) <;> cases bitAt v (u.length - 1 - k) <;> decide
  · simp [hk]

theorem one_bit_changed (u v : List Bool) (hlen : u.length = v.length) (j : ℕ) (hj : Differs u v j)
    (honly : ∀ j', Differs u v j' → j' = j) : msg u - msg v = X ^ (u.length - 1 - j) := by
  have hn := hj.1
  ext k
  rw [coeff_msg_sub u v hlen, coeff_X_pow]
  by_cases hk : k = u.length - 1 - j
  · subst hk
    rw [show u.length - 1 - (u.length - 1 - j) = j by omega]
    simp [hj, show u.length - 1 - j < u.length by omega]
  · rw [ite_eq_right hk, ite_eq_right]
    rintro ⟨hk1, hk2⟩
    have := honly (u.length - 1 - k) hk2
    omega

theorem two_bits_changed (u v : List Bool) (hlen : u.length = v.length) (j1 j2 : ℕ) (h12 : j1 < j2)
    (h1 : Differs u v j1) (h2 : Differs u v j2) (honly : ∀ j, Differs u v j → j = j1 ∨ j = j2) :
    msg u - msg v = X ^ (u.length - 1 - j2) * (X ^ (j2 - j1) + 1) := by
  have hn := h2.1
  rw [mul_add, mul_one, ← pow_add, show u.length - 1 - j2 + (j2 - j1) = u.length - 1 - j1 by omega]
  ext k
  rw [coeff_msg_sub u v hlen, coeff_add, coeff_X_pow, coeff_X_pow]
  by_cases hk1 : k = u.length - 1 - j1
  · have hk2 : k ≠ u.length - 1 - j2 := by omega
    subst hk1
    rw [show u.length - 1 - (u.length - 1 - j1) = j1 by omega]
    simp [h1, hk2, show u.length - 1 - j1 < u.length by omega]
  · by_cases hk2 : k = u.length - 1 - j2
    · subst hk2
      rw [show u.length - 1 - (u.length - 1 - j2) = j2 by omega]
      simp [h2, hk1, show u.length - 1 - j2 < u.length by omega]
    · rw [ite_eq_right hk1, ite_eq_right hk2, ite_eq_right, add_zero]
      rintro ⟨hk, hd⟩
      rcases honly (u.length - 1 - k) hd with h | h <;> omega

theorem burst_changed (u v : List Bool) (hlen : u.length = v.length) (s : ℕ)
    (hsome : ∃ j, Differs u v j) (hwin : ∀ j, Differs u v j → s ≤ j ∧ j < s + 32) :
    ¬ G32 ∣ msg u - msg v := by
  have hcoeff := coeff_msg_sub u v hlen
  have hlow : X ^ (u.length - s - 32) ∣ msg u - msg v := by
    rw [X_pow_dvd_iff]
    intro d hd
    rw [hcoeff, ite_eq_right]
    rintro ⟨hk, hdiff⟩
    have := hwin (u.length - 1 - d) hdiff
    omega
  obtain ⟨E', hE'⟩ := hlow
  have hE'0 : E' ≠ 0 := by
    rintro rfl
    obtain ⟨j, hj⟩ := hsome
    have hn := hj.1
    have h0 := hcoeff (u.length - 1 - j)
    rw [hE', mul_zero, coeff_zero, ite_eq_left] at h0
    · exact one_ne_zero h0.symm
    · refine ⟨by omega, ?_⟩
      rw [show u.length - 1 - (u.length - 1 - j) = j by omega]
      exact hj
  have hdeg : E'.natDegree < 32 := by
    rw [natDegree_lt_iff_degree_lt hE'0, degree_lt_iff_coeff_zero]
    intro k hk
    have h := coeff_X_pow_mul E' (u.length - s - 32) k
    rw [← hE', hcoeff] at h
    rw [← h, ite_eq_right]
    rintro ⟨hk1, hdiff⟩
    have := hwin _ hdiff
    omega
  rw [hE']
  exact crc32_burst_detected _ E' hE'0 hdeg

theorem length_bits (a b : List ℕ) (hlen : a.length = b.length) :
    (a.flatMap bitsOf).length = (b.flatMap bitsOf).length := by
  rw [length_flatMap_bitsOf, length_flatMap_bitsOf, hlen]

/-! ## Proposition 6.15 for the checksum of the tier

A block is a list of bytes, and `a.flatMap bitsOf` lists its bits in the order in which CRC-32 takes them.
`Differs (a.flatMap bitsOf) (b.flatMap bitsOf) j` says that bit `j` of the block changed. -/

/-- **Proposition 6.15, one changed bit.** -/
theorem crc32_detects_one_bit (a b : List ℕ) (hlen : a.length = b.length) (j : ℕ)
    (hj : Differs (a.flatMap bitsOf) (b.flatMap bitsOf) j)
    (honly : ∀ j', Differs (a.flatMap bitsOf) (b.flatMap bitsOf) j' → j' = j) :
    crc32 a ≠ crc32 b := by
  rw [Ne, crc32_eq_iff a b hlen, one_bit_changed _ _ (length_bits a b hlen) j hj honly]
  exact crc32_one_bit_detected _

/-- **Proposition 6.15, two changed bits, in a block shorter than `2³² - 1` bits.** -/
theorem crc32_detects_two_bits (a b : List ℕ) (hlen : a.length = b.length)
    (hshort : (a.flatMap bitsOf).length < 2 ^ 32 - 1) (j1 j2 : ℕ) (h12 : j1 < j2)
    (h1 : Differs (a.flatMap bitsOf) (b.flatMap bitsOf) j1)
    (h2 : Differs (a.flatMap bitsOf) (b.flatMap bitsOf) j2)
    (honly : ∀ j, Differs (a.flatMap bitsOf) (b.flatMap bitsOf) j → j = j1 ∨ j = j2) :
    crc32 a ≠ crc32 b := by
  rw [Ne, crc32_eq_iff a b hlen, two_bits_changed _ _ (length_bits a b hlen) j1 j2 h12 h1 h2 honly]
  have hj2 := h2.1
  exact crc32_two_bits_detected' _ _ (by omega) (by omega)

/-- **Proposition 6.15, all changed bits within 32 consecutive bits.** -/
theorem crc32_detects_burst (a b : List ℕ) (hlen : a.length = b.length) (s : ℕ)
    (hsome : ∃ j, Differs (a.flatMap bitsOf) (b.flatMap bitsOf) j)
    (hwin : ∀ j, Differs (a.flatMap bitsOf) (b.flatMap bitsOf) j → s ≤ j ∧ j < s + 32) :
    crc32 a ≠ crc32 b := by
  rw [Ne, crc32_eq_iff a b hlen]
  exact burst_changed _ _ (length_bits a b hlen) s hsome hwin

/-- **Proposition 6.15, all changed bits within four consecutive bytes** (bytes `t` to `t + 3`). -/
theorem crc32_detects_four_bytes (a b : List ℕ) (hlen : a.length = b.length) (t : ℕ)
    (hsome : ∃ j, Differs (a.flatMap bitsOf) (b.flatMap bitsOf) j)
    (hwin : ∀ j, Differs (a.flatMap bitsOf) (b.flatMap bitsOf) j → t ≤ j / 8 ∧ j / 8 < t + 4) :
    crc32 a ≠ crc32 b :=
  crc32_detects_burst a b hlen (8 * t) hsome (fun j hj => by have := hwin j hj; omega)

/-! ## Random changes -/

/-- The block `u` with the bits selected by the pattern `e` changed. -/
def flipBits (u : List Bool) (e : Fin u.length → Bool) : List Bool :=
  List.ofFn (fun j : Fin u.length => u[j] ^^ e j)

theorem bitAt_ofFn {n : ℕ} (f : Fin n → Bool) (j : ℕ) (hj : j < n) : bitAt (List.ofFn f) j = f ⟨j, hj⟩ := by
  simp [bitAt, List.getD_eq_getElem?_getD, hj]

theorem msg_flipBits (u : List Bool) (e : Fin u.length → Bool) :
    msg (flipBits u e) - msg u = msg (List.ofFn e) := by
  ext k
  rw [coeff_sub, coeff_msg, coeff_msg, coeff_msg]
  simp only [flipBits, List.length_ofFn]
  by_cases hk : k < u.length
  · have hj : u.length - 1 - k < u.length := by omega
    simp only [hk, ite_true]
    rw [bitAt_ofFn _ _ hj, bitAt_ofFn _ _ hj]
    have : bitAt u (u.length - 1 - k) = u[u.length - 1 - k] := by simp [bitAt, List.getD_eq_getElem?_getD, hj]
    rw [this]
    simp only [Fin.getElem_fin]
    cases u[u.length - 1 - k] <;> cases e ⟨u.length - 1 - k, hj⟩ <;> decide
  · simp [hk]

theorem msg_ofFn_injective {n : ℕ} {e e' : Fin n → Bool} (h : msg (List.ofFn e) = msg (List.ofFn e')) :
    e = e' := by
  funext j
  have hc := congrArg (fun p => p.coeff (n - 1 - j)) h
  simp only [coeff_msg, List.length_ofFn, show n - 1 - j < n by omega, ite_true,
    show n - 1 - (n - 1 - j) = j.val by omega] at hc
  rw [bitAt_ofFn _ _ j.isLt, bitAt_ofFn _ _ j.isLt] at hc
  exact b2_injective hc

theorem G32_monic : G32.Monic := by
  unfold Monic leadingCoeff
  rw [G32_natDegree]
  simp [G32, coeff_X_pow, coeff_X, coeff_one]

theorem G32_ne_zero : G32 ≠ 0 := G32_monic.ne_zero

open Classical in
/-- At most `2^(n - 32)` patterns of `n` bits have a polynomial that the generator divides. -/
theorem card_divisible_le (n : ℕ) :
    (Finset.univ.filter (fun e : Fin n → Bool => G32 ∣ msg (List.ofFn e))).card ≤ 2 ^ (n - 32) := by
  classical
  have hcard : (Finset.univ : Finset (Fin (n - 32) → ZMod 2)).card = 2 ^ (n - 32) := by
    simp [Finset.card_univ, ZMod.card]
  rw [← hcard]
  apply Finset.card_le_card_of_injOn
    (fun (e : Fin n → Bool) (i : Fin (n - 32)) => (msg (List.ofFn e) /ₘ G32).coeff (i : ℕ))
  · intro e _
    simp
  · intro e he e' he' heq
    simp only [Finset.coe_filter, Finset.mem_univ, true_and, Set.mem_ofPred_eq] at he he'
    have hq : ∀ (f : Fin n → Bool), G32 ∣ msg (List.ofFn f) →
        msg (List.ofFn f) = G32 * (msg (List.ofFn f) /ₘ G32) ∧
        ∀ i, n - 32 ≤ i → (msg (List.ofFn f) /ₘ G32).coeff i = 0 := by
      intro f hf
      have h1 : msg (List.ofFn f) = G32 * (msg (List.ofFn f) /ₘ G32) := by
        have := modByMonic_add_div (msg (List.ofFn f)) G32
        rw [(modByMonic_eq_zero_iff_dvd G32_monic).mpr hf, zero_add] at this
        exact this.symm
      refine ⟨h1, ?_⟩
      intro i hi
      by_cases hq0 : msg (List.ofFn f) /ₘ G32 = 0
      · rw [hq0, coeff_zero]
      · apply coeff_eq_zero_of_natDegree_lt
        have hP0 : msg (List.ofFn f) ≠ 0 := by
          rw [h1]; exact mul_ne_zero G32_ne_zero hq0
        have hdeg := degree_msg_lt (List.ofFn f)
        rw [List.length_ofFn] at hdeg
        have hnat := (natDegree_lt_iff_degree_lt hP0).mpr hdeg
        rw [h1, natDegree_mul G32_ne_zero hq0, G32_natDegree] at hnat
        omega
    obtain ⟨h1, h1'⟩ := hq e he
    obtain ⟨h2, h2'⟩ := hq e' he'
    apply msg_ofFn_injective
    rw [h1, h2]
    congr 1
    ext i
    by_cases hi : i < n - 32
    · exact congrFun heq ⟨i, hi⟩
    · rw [h1' i (by omega), h2' i (by omega)]

open Classical in
/-- The patterns of changed bits over a block of `n` bits that change something and leave the register
unchanged number at most `2^(n - 32) - 1`. -/
theorem card_unreported_le (u : List Bool) (reg : ℕ) (hreg : reg < 2 ^ 32) :
    (Finset.univ.filter (fun e : Fin u.length → Bool =>
        e ≠ (fun _ => false) ∧ remainder (flipBits u e) reg = remainder u reg)).card + 1
      ≤ 2 ^ (u.length - 32) := by
  classical
  have hset : Finset.univ.filter (fun e : Fin u.length → Bool =>
        e ≠ (fun _ => false) ∧ remainder (flipBits u e) reg = remainder u reg) =
      (Finset.univ.filter (fun e : Fin u.length → Bool => G32 ∣ msg (List.ofFn e))).erase (fun _ => false) := by
    ext e
    simp only [Finset.mem_filter, Finset.mem_univ, true_and, Finset.mem_erase]
    rw [remainder_eq_iff _ _ (by simp [flipBits]) reg hreg, msg_flipBits]
  rw [hset]
  have hzero : (fun _ => false : Fin u.length → Bool) ∈
      Finset.univ.filter (fun e : Fin u.length → Bool => G32 ∣ msg (List.ofFn e)) := by
    simp only [Finset.mem_filter, Finset.mem_univ, true_and]
    have : msg (List.ofFn (fun _ => false : Fin u.length → Bool)) = 0 := by
      ext k
      rw [coeff_msg, coeff_zero]
      split
      · rename_i hk
        rw [List.length_ofFn] at hk
        rw [bitAt_ofFn _ _ (by simp at hk ⊢; omega)]
        rfl
      · rfl
    rw [this]
    exact dvd_zero _
  rw [Finset.card_erase_of_mem hzero]
  have hle := card_divisible_le u.length
  have hcard := Finset.card_pos.mpr ⟨_, hzero⟩
  omega

open Classical in
/-- **Proposition 6.15, random changes.** Fewer than one in `2³²` of the patterns of changed bits over a block
leaves the register, and so the checksum, unchanged: the patterns that change something and go unreported,
times `2³²`, are fewer than all `2ⁿ` patterns. -/
theorem random_change_unreported (u : List Bool) (reg : ℕ) (hreg : reg < 2 ^ 32) :
    (Finset.univ.filter (fun e : Fin u.length → Bool =>
        e ≠ (fun _ => false) ∧ remainder (flipBits u e) reg = remainder u reg)).card * 2 ^ 32
      < 2 ^ u.length := by
  have h := card_unreported_le u reg hreg
  have h32 : (2 : ℕ) ^ 32 = 4294967296 := by norm_num
  rcases Nat.lt_or_ge u.length 32 with hlt | hge
  · rw [show u.length - 32 = 0 by omega, pow_zero] at h
    have hpos : 0 < 2 ^ u.length := pow_pos (by norm_num) _
    rw [h32]
    omega
  · have hpow : 2 ^ (u.length - 32) * 2 ^ 32 = 2 ^ u.length := by
      rw [← pow_add, Nat.sub_add_cancel hge]
    rw [h32] at hpow ⊢
    omega

open Classical in
/-- The same count against the `2ⁿ - 1` patterns that change at least one bit: also fewer than one in
`2³²` of them go unreported. -/
theorem random_change_unreported_given_change (u : List Bool) (reg : ℕ) (hreg : reg < 2 ^ 32)
    (hu : 0 < u.length) :
    (Finset.univ.filter (fun e : Fin u.length → Bool =>
        e ≠ (fun _ => false) ∧ remainder (flipBits u e) reg = remainder u reg)).card * 2 ^ 32
      < 2 ^ u.length - 1 := by
  have h := card_unreported_le u reg hreg
  have h32 : (2 : ℕ) ^ 32 = 4294967296 := by norm_num
  rcases Nat.lt_or_ge u.length 32 with hlt | hge
  · rw [show u.length - 32 = 0 by omega, pow_zero] at h
    have h2 : 2 ≤ 2 ^ u.length := by
      calc 2 = 2 ^ 1 := by norm_num
        _ ≤ 2 ^ u.length := Nat.pow_le_pow_right (by norm_num) hu
    rw [h32]
    omega
  · have hpow : 2 ^ (u.length - 32) * 2 ^ 32 = 2 ^ u.length := by
      rw [← pow_add, Nat.sub_add_cancel hge]
    rw [h32] at hpow ⊢
    omega

open Classical in
/-- The same as a probability, every pattern of changed bits equally likely. -/
theorem random_change_unreported_probability (u : List Bool) (reg : ℕ) (hreg : reg < 2 ^ 32) :
    ((Finset.univ.filter (fun e : Fin u.length → Bool =>
        e ≠ (fun _ => false) ∧ remainder (flipBits u e) reg = remainder u reg)).card : ℚ)
      / (Fintype.card (Fin u.length → Bool) : ℚ) < 1 / 2 ^ 32 := by
  have h := random_change_unreported u reg hreg
  have hcard : (Fintype.card (Fin u.length → Bool) : ℚ) = 2 ^ u.length := by
    simp
  rw [hcard, div_lt_div_iff₀ (by positivity) (by positivity), one_mul]
  exact_mod_cast h

open Classical in
/-- The same given that at least one bit changed, every such pattern equally likely. -/
theorem random_change_unreported_probability_given_change (u : List Bool) (reg : ℕ)
    (hreg : reg < 2 ^ 32) (hu : 0 < u.length) :
    ((Finset.univ.filter (fun e : Fin u.length → Bool =>
        e ≠ (fun _ => false) ∧ remainder (flipBits u e) reg = remainder u reg)).card : ℚ)
      / ((Fintype.card (Fin u.length → Bool) : ℚ) - 1) < 1 / 2 ^ 32 := by
  have h := random_change_unreported_given_change u reg hreg hu
  have hcard : (Fintype.card (Fin u.length → Bool) : ℚ) = 2 ^ u.length := by
    simp
  have h1 : 1 ≤ 2 ^ u.length := Nat.one_le_two_pow
  have h2 : (1 : ℚ) < 2 ^ u.length := by
    have : (2 : ℕ) ≤ 2 ^ u.length := by
      calc 2 = 2 ^ 1 := by norm_num
        _ ≤ 2 ^ u.length := Nat.pow_le_pow_right (by norm_num) hu
    exact_mod_cast this
  have hsub : (((2 ^ u.length - 1 : ℕ)) : ℚ) = 2 ^ u.length - 1 := by
    rw [Nat.cast_sub h1]
    simp
  rw [hcard, div_lt_div_iff₀ (by linarith) (by positivity), one_mul, ← hsub]
  exact_mod_cast h

/-- For the checksum of the tier: a change of the block leaves the checksum the same exactly when it leaves the
register the same, so `random_change_unreported` counts the changes that CRC-32 does not report. -/
theorem crc32_unreported_iff (a b : List ℕ) :
    crc32 a = crc32 b ↔
      remainder (a.flatMap bitsOf) 0xFFFFFFFF = remainder (b.flatMap bitsOf) 0xFFFFFFFF :=
  crc32_eq_iff_remainder a b

end Thesis.CrcComputation
