/-!
# Proposition 2.1: the cache is exact

Thesis, Section 2.6: "Let a transformer with a causal mask process a sequence of t tokens, and then the
same sequence extended by one token. For every layer, the keys and values at positions 1 to t are identical
in the two runs."

## The model

* The state of the model before a layer is a function from positions to vectors, `Nat → α`. A position
  beyond the end of the text may hold any value, so a sequence of `t` tokens and the same sequence extended
  by one token are two such functions that agree on the first `t` positions (`AgreeBelow t`).
* A layer maps the vectors of all positions to the vectors of all positions. It is `Causal` when the vector
  it produces at position `i` depends only on its inputs at positions `j ≤ i`. That is what the causal mask
  does to attention; the other parts of a layer work on one position at a time.
* The keys and values of layer `l` at position `i` are a function `kv l` of the input of layer `l` at
  position `i` alone.

Nothing else about a transformer is used, so the statement holds for any stack of causal layers. It says
nothing about floating-point rounding: two runs that execute different instruction sequences can differ in
the last bits, which the thesis states as "up to rounding".
-/

namespace Thesis.CacheExact

/-- Two sequences agree on their first `t` positions. -/
def AgreeBelow {α : Type} (t : Nat) (x y : Nat → α) : Prop :=
  ∀ i, i < t → x i = y i

/-- The output of a layer at position `i` depends only on the inputs at positions up to `i`. -/
def Causal {α : Type} (f : (Nat → α) → (Nat → α)) : Prop :=
  ∀ x y i, (∀ j, j ≤ i → x j = y j) → f x i = f y i

/-- The layers applied in order, the first of the list first. -/
def run {α : Type} : List ((Nat → α) → (Nat → α)) → (Nat → α) → (Nat → α)
  | [], x => x
  | f :: fs, x => run fs (f x)

/-- One causal layer keeps the agreement on the first `t` positions. -/
theorem agree_layer {α : Type} (f : (Nat → α) → (Nat → α)) (hf : Causal f) (t : Nat) (x y : Nat → α)
    (h : AgreeBelow t x y) : AgreeBelow t (f x) (f y) := by
  intro i hi
  apply hf
  intro j hj
  exact h j (by omega)

/-- The induction on the layers. -/
theorem agree_run {α : Type} (layers : List ((Nat → α) → (Nat → α))) (hc : ∀ f, f ∈ layers → Causal f)
    (t : Nat) (x y : Nat → α) (h : AgreeBelow t x y) : AgreeBelow t (run layers x) (run layers y) := by
  induction layers generalizing x y with
  | nil => exact h
  | cons f fs ih =>
    have hf : Causal f := hc f (by simp)
    have hfs : ∀ g, g ∈ fs → Causal g := fun g hg => hc g (by simp [hg])
    exact ih hfs (f x) (f y) (agree_layer f hf t x y h)

/-- **Proposition 2.1.** `x` holds the vectors of a sequence of `t` tokens and `y` those of the same
sequence extended by one token (or by any number of tokens): they agree on the first `t` positions. Then
for every layer `l`, the keys and values at the first `t` positions are the same in the two runs. -/
theorem cache_exact {α β : Type} (layers : List ((Nat → α) → (Nat → α)))
    (hc : ∀ f, f ∈ layers → Causal f) (kv : Nat → α → β) (t : Nat) (x y : Nat → α)
    (hxy : AgreeBelow t x y) (l : Nat) (i : Nat) (hi : i < t) :
    kv l (run (layers.take l) x i) = kv l (run (layers.take l) y i) := by
  have hc' : ∀ f, f ∈ layers.take l → Causal f := fun f hf => hc f (List.mem_of_mem_take hf)
  rw [agree_run (layers.take l) hc' t x y hxy i hi]

/-- The consequence used for split serving: the output of the whole stack at the first `t` positions does
not change either, so a decode step that reuses the cache computes what a full pass would compute. -/
theorem output_exact {α : Type} (layers : List ((Nat → α) → (Nat → α)))
    (hc : ∀ f, f ∈ layers → Causal f) (t : Nat) (x y : Nat → α) (hxy : AgreeBelow t x y) (i : Nat)
    (hi : i < t) : run layers x i = run layers y i :=
  agree_run layers hc t x y hxy i hi

end Thesis.CacheExact
