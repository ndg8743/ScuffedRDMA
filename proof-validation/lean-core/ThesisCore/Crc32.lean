/-!
# Proposition 6.15, the facts about the generator of CRC-32

Thesis, Section 6.6: the checksum of the storage tier is the 32-bit cyclic redundancy check with the
generator
x³² + x²⁶ + x²³ + x²² + x¹⁶ + x¹² + x¹¹ + x¹⁰ + x⁸ + x⁷ + x⁵ + x⁴ + x² + x + 1.
The proof of the proposition uses four facts about it: it has degree 32, its constant term is 1, "a direct
computation gives [the order of x modulo G] as 2³² − 1", and it has 15 terms.

This file holds those facts as computations that the kernel of Lean carries out. A polynomial over the
field with two elements is held as a natural number whose bit `i` is the coefficient of `xⁱ`; addition is
exclusive or, and multiplying by `x` is a shift.

The argument that turns these facts into the detection statements is in the other project:
`proof-validation/lean-mathlib/ThesisMath/CrcDetection.lean` for polynomials over the field with two elements,
and `proof-validation/lean-mathlib/ThesisMath/CrcComputation.lean`, which proves that the bit-level functions of
this file (`mulx`, `mulmod`, `powx`, `remainder`, `crc32`) are the arithmetic of polynomials modulo the
generator. That file turns `pow_order` and `pow_proper_divisors` into the order of `x`, and states the
proposition for `crc32` itself. `crc32_check` shows that `crc32` gives the standard check value of CRC-32.
-/

namespace Thesis.Crc32

/-- The generator, with its leading term x³². -/
def G : Nat := 0x104C11DB7

/-- Multiply a polynomial of degree below 32 by `x` and reduce it modulo the generator. -/
def mulx (r : Nat) : Nat :=
  if (r <<< 1).testBit 32 then (r <<< 1) ^^^ G else r <<< 1

/-- The product of two polynomials of degree below 32 modulo the generator: the bits of `b` from the top,
by the scheme of Horner. -/
def mulmod (a b : Nat) : Nat :=
  go 32 0
where
  go : Nat → Nat → Nat
    | 0, acc => acc
    | i + 1, acc => go i (if b.testBit i then mulx acc ^^^ a else mulx acc)

/-- `xᵉ` modulo the generator for an exponent below 2³², by repeated squaring. -/
def powx (e : Nat) : Nat :=
  go 32 1
where
  go : Nat → Nat → Nat
    | 0, acc => acc
    | i + 1, acc => go i (if e.testBit i then mulx (mulmod acc acc) else mulmod acc acc)

/-- The generator has degree 32. -/
theorem degree_32 : G.testBit 32 = true ∧ G < 2 ^ 33 := by decide

/-- The constant term of the generator is 1. -/
theorem constant_term_1 : G.testBit 0 = true := by decide

/-- The generator has 15 terms. A polynomial that is a multiple of `x + 1` has an even number of terms, so
`x + 1` is not a factor of this generator, and the check does not detect every change of an odd number of
bits. -/
theorem fifteen_terms : ((List.range 33).filter (fun i => G.testBit i)).length = 15 := by decide

/-- 2³² − 1 = 3 · 5 · 17 · 257 · 65537, the five Fermat primes. -/
theorem factors : 2 ^ 32 - 1 = 3 * 5 * 17 * 257 * 65537 := by decide

/-- `x` to the power 2³² − 1 is 1 modulo the generator. -/
theorem pow_order : powx (2 ^ 32 - 1) = 1 := by decide +kernel

/-- `x` to the power (2³² − 1)/p is not 1 for each of the five primes p that divide 2³² − 1. With
`pow_order` this is what "the order of x modulo G is 2³² − 1" means. -/
theorem pow_proper_divisors :
    powx ((2 ^ 32 - 1) / 3) ≠ 1 ∧ powx ((2 ^ 32 - 1) / 5) ≠ 1 ∧ powx ((2 ^ 32 - 1) / 17) ≠ 1 ∧
    powx ((2 ^ 32 - 1) / 257) ≠ 1 ∧ powx ((2 ^ 32 - 1) / 65537) ≠ 1 := by decide +kernel

/-! ## A check of the arithmetic against the standard check value -/

/-- The remainder of a message polynomial modulo the generator, the message given as bits, first bit
first: the register is multiplied by `x` and the next bit of the message, times x³², is added. -/
def remainder (bits : List Bool) : Nat → Nat
  | reg => bits.foldl (fun r b => if b then mulx (r ^^^ 0x80000000) else mulx r) reg

/-- The bits of a byte, least significant first, as CRC-32 sends them. -/
def bitsOf (byte : Nat) : List Bool := (List.range 8).map (fun i => byte.testBit i)

/-- The 32 bits of a register in the opposite order. -/
def reflect (r : Nat) : Nat :=
  (List.range 32).foldl (fun acc i => if r.testBit i then acc ||| (1 <<< (31 - i)) else acc) 0

/-- CRC-32 as the tier computes it (the function of zlib): the register starts with all bits set, the
bytes go in least significant bit first, and the result is reflected and inverted. -/
def crc32 (bytes : List Nat) : Nat :=
  reflect (remainder (bytes.flatMap bitsOf) 0xFFFFFFFF) ^^^ 0xFFFFFFFF

/-- The check value of CRC-32: the nine characters "123456789" give CBF43926. -/
theorem crc32_check : crc32 [0x31, 0x32, 0x33, 0x34, 0x35, 0x36, 0x37, 0x38, 0x39] = 0xCBF43926 := by decide +kernel

/-- A single changed bit and two changed bits in a block of eight bytes change the checksum (examples;
the general statements are in the other project). -/
example : crc32 [1, 2, 3, 4, 5, 6, 7, 8] ≠ crc32 [1, 2, 3, 4 ^^^ 16, 5, 6, 7, 8] := by decide +kernel
example : crc32 [1, 2, 3, 4, 5, 6, 7, 8] ≠ crc32 [1 ^^^ 128, 2, 3, 4, 5, 6, 7, 8 ^^^ 1] := by decide +kernel

/-- The remark after Proposition 6.15: a change of an odd number of bits can go unreported. These two blocks
of five bytes differ in 15 bits, placed where the generator has its terms, and have the same checksum. -/
theorem odd_change_unreported :
    (([0x41, 0x06, 0x71, 0xDB, 0x01] : List Nat).flatMap bitsOf).count true = 15 ∧
      crc32 [0, 0, 0, 0, 0] = crc32 [0x41, 0x06, 0x71, 0xDB, 0x01] := by decide +kernel

end Thesis.Crc32
