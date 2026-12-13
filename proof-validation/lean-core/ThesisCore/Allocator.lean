/-!
# Propositions 6.13 and 6.14: the extent allocator of the storage tier

Thesis, Section 6.6 and Algorithm 6.5.

* Proposition 6.14: "At all times the free extents are sorted and pairwise disjoint, no two of them are
  adjacent, none overlaps an allocated range, all of them end below the end of the file, and every
  allocated range ends at or below it. Consequently two allocated ranges never overlap."
* Proposition 6.13, the part that concerns the allocator: every offset and every length is a multiple of
  the alignment `A`.

## The model

`allocate` and `release` are the two functions of Algorithm 6.5 on a free list in order of offset and the
end of the file (`stop`; `end` is a keyword of Lean). `State` adds the list of allocated ranges, which the
tier keeps in its index. `Inv` is the invariant of the proposition, and the theorems `allocate_inv`,
`allocateBatch_inv` and `release_inv` show that each operation keeps it.

The tier allocates per batch and releases per block. `allocateBatch` is lines 8 to 13 of Algorithm 6.4:
one call of `Allocate` for the whole run, and one slot per block in the index. A release is of a range
that the index holds, so the slots of one batch are released one by one, in any order, while their
neighbors stay allocated.

## What is assumed and what is not covered

* Every block has at least one byte, so every slot has at least `A` bytes. A block of no bytes has a slot
  of no bytes, which shares space with nothing; the model leaves it out.
* A release is of a range that is allocated. The tier releases only what its index holds.
* The address of the buffer comes from an anonymous memory map, which the operating system places on a
  page boundary. `buffer_address_is_multiple` states what follows from that; the placement itself is a
  fact about the operating system. The file system and the drive below the offsets are outside the model.
-/

namespace Thesis.Allocator

/-- An extent of the backing file: `size` bytes at offset `off`. -/
structure Ext where
  off : Nat
  size : Nat
  deriving DecidableEq, Repr

/-- Two extents share no byte. -/
def Disjoint (a b : Ext) : Prop := a.off + a.size ≤ b.off ∨ b.off + b.size ≤ a.off

/-! ## Algorithm 6.5 -/

/-- First fit: the first free extent of at least `w` bytes gives its front. Returns the offset and the new
free list, or `none` when no extent fits. -/
def takeFirstFit (w : Nat) : List Ext → Option (Nat × List Ext)
  | [] => none
  | e :: rest =>
    if w ≤ e.size then
      some (e.off, if e.size = w then rest else ⟨e.off + w, e.size - w⟩ :: rest)
    else
      match takeFirstFit w rest with
      | none => none
      | some (o, rest') => some (o, e :: rest')

/-- Function `Allocate`: first fit, or the end of the file, which then grows. Returns the offset, the new
free list and the new end. -/
def allocate (w : Nat) (free : List Ext) (stop : Nat) : Nat × List Ext × Nat :=
  match takeFirstFit w free with
  | some (o, free') => (o, free', stop)
  | none => (stop, free, stop + w)

/-- Insert an extent into the free list in order of offset. -/
def insert (x : Ext) : List Ext → List Ext
  | [] => [x]
  | e :: rest => if x.off ≤ e.off then x :: e :: rest else e :: insert x rest

/-- The merging pass with a bound on its number of steps. -/
def mergeAux : Nat → List Ext → List Ext
  | fuel + 1, e1 :: e2 :: rest =>
    if e1.off + e1.size = e2.off then mergeAux fuel (⟨e1.off, e1.size + e2.size⟩ :: rest)
    else e1 :: mergeAux fuel (e2 :: rest)
  | _, l => l

/-- Merge every extent with a neighbor that begins where it ends. Each step shortens the list by one
extent or moves one extent further, so as many steps as the list has extents are enough. -/
def merge (l : List Ext) : List Ext := mergeAux l.length l

/-- If the last extent ends at the end of the file, remove it and set the end to its offset. -/
def trim : List Ext → Nat → List Ext × Nat
  | [], stop => ([], stop)
  | [e], stop => if e.off + e.size = stop then ([], e.off) else ([e], stop)
  | e :: e' :: rest, stop => (e :: (trim (e' :: rest) stop).1, (trim (e' :: rest) stop).2)

/-- Function `Release`. Returns the new free list and the new end. -/
def release (x : Ext) (free : List Ext) (stop : Nat) : List Ext × Nat :=
  trim (merge (insert x free)) stop

/-! ## The invariant -/

/-- A list of extents in order of offset, each of positive size, the first at or after `lo`, and each
beginning at or after the end of the one before it. -/
def WSepFrom : Nat → List Ext → Prop
  | _, [] => True
  | lo, e :: rest => lo ≤ e.off ∧ 0 < e.size ∧ WSepFrom (e.off + e.size) rest

/-- The same with a gap of at least one byte between neighbors: sorted, disjoint and not adjacent. -/
def SepFrom : Nat → List Ext → Prop
  | _, [] => True
  | lo, e :: rest => lo ≤ e.off ∧ 0 < e.size ∧ SepFrom (e.off + e.size + 1) rest

/-- The tier's allocator with the ranges that are allocated. -/
structure State where
  free : List Ext
  stop : Nat
  used : List Ext

/-- The invariant of Proposition 6.14. -/
structure Inv (st : State) : Prop where
  /-- the free extents are sorted, pairwise disjoint and not adjacent -/
  sep : SepFrom 0 st.free
  /-- all of them end below the end of the file -/
  below : ∀ e, e ∈ st.free → e.off + e.size < st.stop
  /-- every allocated range is not empty and ends at or below the end of the file -/
  usedIn : ∀ u, u ∈ st.used → 0 < u.size ∧ u.off + u.size ≤ st.stop
  /-- no free extent overlaps an allocated range -/
  apart : ∀ u, u ∈ st.used → ∀ e, e ∈ st.free → Disjoint u e
  /-- two allocated ranges never overlap -/
  usedApart : st.used.Pairwise Disjoint

/-! ## Facts about separated lists -/

theorem SepFrom.mono {lo lo' : Nat} {l : List Ext} (h : SepFrom lo l) (hle : lo' ≤ lo) : SepFrom lo' l := by
  cases l with
  | nil => trivial
  | cons e rest => exact ⟨by have := h.1; omega, h.2.1, h.2.2⟩

theorem SepFrom.lower {lo : Nat} {l : List Ext} (h : SepFrom lo l) : ∀ e, e ∈ l → lo ≤ e.off ∧ 0 < e.size := by
  induction l generalizing lo with
  | nil => intro e he; simp at he
  | cons d rest ih =>
    intro e he
    rcases List.mem_cons.mp he with h1 | h1
    · subst h1; exact ⟨h.1, h.2.1⟩
    · have := ih h.2.2 e h1
      exact ⟨by have := h.1; omega, this.2⟩

/-- In a separated list every later extent begins after the end of the first. -/
theorem SepFrom.tail_after {lo : Nat} {d : Ext} {rest : List Ext} (h : SepFrom lo (d :: rest)) :
    ∀ e, e ∈ rest → d.off + d.size < e.off := by
  intro e he
  have := (SepFrom.lower h.2.2 e he).1
  omega

/-! ## Allocation -/

/-- What first fit returns: the front of a free extent, and a free list whose extents lie inside the old
ones, stay separated, and are disjoint from the range that was taken. -/
theorem takeFirstFit_spec (w : Nat) (hw : 0 < w) (lo : Nat) (free : List Ext) (hsep : SepFrom lo free)
    (o : Nat) (free' : List Ext) (h : takeFirstFit w free = some (o, free')) :
    (∃ e, e ∈ free ∧ e.off = o ∧ w ≤ e.size) ∧
    SepFrom lo free' ∧
    (∀ e', e' ∈ free' → ∃ e, e ∈ free ∧ e.off ≤ e'.off ∧ e'.off + e'.size ≤ e.off + e.size) ∧
    (∀ e', e' ∈ free' → Disjoint ⟨o, w⟩ e') := by
  induction free generalizing lo o free' with
  | nil => simp [takeFirstFit] at h
  | cons d rest ih =>
    have hd1 := hsep.1
    have hd2 := hsep.2.1
    have hd3 := hsep.2.2
    unfold takeFirstFit at h
    split at h
    · rename_i hfit
      simp only [Option.some.injEq, Prod.mk.injEq] at h
      obtain ⟨ho, hfree⟩ := h
      subst ho
      refine ⟨⟨d, by simp, rfl, hfit⟩, ?_, ?_, ?_⟩
      · split at hfree
        · subst hfree; exact SepFrom.mono hd3 (by omega)
        · subst hfree
          refine ⟨?_, ?_, ?_⟩
          · dsimp only; omega
          · dsimp only; omega
          · dsimp only; exact SepFrom.mono hd3 (by omega)
      · intro e' he'
        split at hfree
        · subst hfree; exact ⟨e', by simp [he'], Nat.le_refl _, Nat.le_refl _⟩
        · subst hfree
          rcases List.mem_cons.mp he' with h1 | h1
          · subst h1
            refine ⟨d, by simp, ?_, ?_⟩
            · dsimp only; omega
            · dsimp only; omega
          · exact ⟨e', by simp [h1], Nat.le_refl _, Nat.le_refl _⟩
      · intro e' he'
        split at hfree
        · subst hfree
          have := SepFrom.tail_after hsep e' he'
          unfold Disjoint; dsimp only; omega
        · subst hfree
          rcases List.mem_cons.mp he' with h1 | h1
          · subst h1
            unfold Disjoint; dsimp only; omega
          · have := SepFrom.tail_after hsep e' h1
            unfold Disjoint; dsimp only; omega
    · rename_i hnofit
      cases hrec : takeFirstFit w rest with
      | none => simp [hrec] at h
      | some p =>
        obtain ⟨o', rest'⟩ := p
        simp only [hrec, Option.some.injEq, Prod.mk.injEq] at h
        obtain ⟨ho, hfree⟩ := h
        subst ho; subst hfree
        obtain ⟨⟨e, he, heo, hew⟩, hsep', hin, hdis⟩ := ih (d.off + d.size + 1) hd3 o' rest' hrec
        refine ⟨⟨e, by simp [he], heo, hew⟩, ⟨hd1, hd2, hsep'⟩, ?_, ?_⟩
        · intro e' he'
          rcases List.mem_cons.mp he' with h1 | h1
          · subst h1; exact ⟨e', by simp, Nat.le_refl _, Nat.le_refl _⟩
          · obtain ⟨e0, he0, h2, h3⟩ := hin e' h1
            exact ⟨e0, by simp [he0], h2, h3⟩
        · intro e' he'
          rcases List.mem_cons.mp he' with h1 | h1
          · subst h1
            have := SepFrom.tail_after hsep e he
            unfold Disjoint; dsimp only; omega
          · exact hdis e' h1

/-- The state after an allocation of `w` bytes, and the offset that was returned. -/
def State.allocate (st : State) (w : Nat) : Nat × State :=
  match takeFirstFit w st.free with
  | some (o, free') => (o, ⟨free', st.stop, ⟨o, w⟩ :: st.used⟩)
  | none => (st.stop, ⟨st.free, st.stop + w, ⟨st.stop, w⟩ :: st.used⟩)

/-- `State.allocate` is function `Allocate` of Algorithm 6.5 with the range recorded as allocated. -/
theorem State.allocate_eq (st : State) (w : Nat) :
    ((st.allocate w).1, (st.allocate w).2.free, (st.allocate w).2.stop) =
      Thesis.Allocator.allocate w st.free st.stop := by
  unfold State.allocate Thesis.Allocator.allocate
  cases takeFirstFit w st.free with
  | none => rfl
  | some p => rfl

/-- **Proposition 6.14, allocation.** An allocation keeps the invariant. In particular the range it
returns overlaps no range that is already allocated. -/
theorem allocate_inv (st : State) (hinv : Inv st) (w : Nat) (hw : 0 < w) : Inv (st.allocate w).2 := by
  unfold State.allocate
  cases hfit : takeFirstFit w st.free with
  | none =>
    -- the file grows
    refine ⟨?_, ?_, ?_, ?_, ?_⟩
    · exact hinv.sep
    · intro e he
      have := hinv.below e he
      dsimp only at he ⊢
      omega
    · intro u hu
      dsimp only at hu ⊢
      rcases List.mem_cons.mp hu with h1 | h1
      · subst h1
        dsimp only
        omega
      · have := hinv.usedIn u h1
        omega
    · intro u hu e he
      dsimp only at hu he
      rcases List.mem_cons.mp hu with h1 | h1
      · subst h1
        have := hinv.below e he
        unfold Disjoint; dsimp only; omega
      · exact hinv.apart u h1 e he
    · dsimp only
      refine List.pairwise_cons.mpr ⟨?_, hinv.usedApart⟩
      intro u hu
      have := hinv.usedIn u hu
      unfold Disjoint; dsimp only; omega
  | some p =>
    obtain ⟨o, free'⟩ := p
    obtain ⟨⟨e, he, heo, hew⟩, hsep', hin, hdis⟩ := takeFirstFit_spec w hw 0 st.free hinv.sep o free' hfit
    refine ⟨?_, ?_, ?_, ?_, ?_⟩
    · exact hsep'
    · intro e' he'
      dsimp only at he' ⊢
      obtain ⟨e0, he0, _, h3⟩ := hin e' he'
      have := hinv.below e0 he0
      omega
    · intro u hu
      dsimp only at hu ⊢
      rcases List.mem_cons.mp hu with h1 | h1
      · subst h1
        have := hinv.below e he
        dsimp only
        omega
      · exact hinv.usedIn u h1
    · intro u hu e' he'
      dsimp only at hu he'
      rcases List.mem_cons.mp hu with h1 | h1
      · subst h1; exact hdis e' he'
      · obtain ⟨e0, he0, h2, h3⟩ := hin e' he'
        have := hinv.apart u h1 e0 he0
        unfold Disjoint at this ⊢
        omega
    · dsimp only
      refine List.pairwise_cons.mpr ⟨?_, hinv.usedApart⟩
      intro u hu
      have := hinv.apart u hu e he
      unfold Disjoint at this ⊢
      dsimp only
      omega

/-! ## Release -/

theorem WSepFrom.mono {lo lo' : Nat} {l : List Ext} (h : WSepFrom lo l) (hle : lo' ≤ lo) : WSepFrom lo' l := by
  cases l with
  | nil => trivial
  | cons e rest => exact ⟨by have := h.1; omega, h.2.1, h.2.2⟩

theorem SepFrom.weaken {lo : Nat} {l : List Ext} (h : SepFrom lo l) : WSepFrom lo l := by
  induction l generalizing lo with
  | nil => trivial
  | cons e rest ih => exact ⟨h.1, h.2.1, (ih h.2.2).mono (by omega)⟩

theorem mem_insert (x e : Ext) (l : List Ext) : e ∈ insert x l ↔ e = x ∨ e ∈ l := by
  induction l with
  | nil => simp [insert]
  | cons d rest ih =>
    unfold insert
    split
    · simp
    · simp only [List.mem_cons, ih]
      constructor
      · rintro (h | h | h)
        · exact Or.inr (Or.inl h)
        · exact Or.inl h
        · exact Or.inr (Or.inr h)
      · rintro (h | h | h)
        · exact Or.inr (Or.inl h)
        · exact Or.inl h
        · exact Or.inr (Or.inr h)

/-- Inserting a range that overlaps no free extent keeps the list in order, with neighbors that may now
touch. -/
theorem insert_wsep (x : Ext) (hx : 0 < x.size) (lo : Nat) (l : List Ext) (h : WSepFrom lo l)
    (hlo : lo ≤ x.off) (hdis : ∀ e, e ∈ l → Disjoint x e) : WSepFrom lo (insert x l) := by
  induction l generalizing lo with
  | nil => exact ⟨hlo, hx, trivial⟩
  | cons d rest ih =>
    have hd1 := h.1
    have hd2 := h.2.1
    have hd3 := h.2.2
    have hxd := hdis d (by simp)
    unfold Disjoint at hxd
    unfold insert
    split
    · exact ⟨hlo, hx, by omega, hd2, hd3⟩
    · exact ⟨hd1, hd2, ih (d.off + d.size) hd3 (by omega) (fun e he => hdis e (by simp [he]))⟩

/-- After merging, neighbors no longer touch. -/
theorem mergeAux_sep (n : Nat) :
    ∀ (l : List Ext), l.length ≤ n → ∀ lo, WSepFrom lo l → SepFrom lo (mergeAux n l) := by
  induction n with
  | zero =>
    intro l hl lo _
    cases l with
    | nil => simp [mergeAux]; trivial
    | cons e rest => simp at hl
  | succ n ih =>
    intro l hl lo h
    match l, hl, h with
    | [], _, _ => simp [mergeAux]; trivial
    | [e], _, h => simp only [mergeAux]; exact ⟨h.1, h.2.1, trivial⟩
    | e1 :: e2 :: rest, hl, h =>
      have h1 := h.1
      have h2 := h.2.1
      have h3 := h.2.2.1
      have h4 := h.2.2.2.1
      have h5 := h.2.2.2.2
      simp only [mergeAux]
      split
      · rename_i heq
        apply ih _ (by simp at hl ⊢; omega) lo
        refine ⟨h1, ?_, ?_⟩
        · dsimp only; omega
        · dsimp only
          have hE : e1.off + (e1.size + e2.size) = e2.off + e2.size := by omega
          rw [hE]
          exact h5
      · rename_i hne
        refine ⟨h1, h2, ?_⟩
        apply ih _ (by simp at hl ⊢; omega)
        exact ⟨by omega, h4, h5⟩

theorem merge_sep (l : List Ext) (lo : Nat) (h : WSepFrom lo l) : SepFrom lo (merge l) :=
  mergeAux_sep l.length l (Nat.le_refl _) lo h

/-- A property of extents that survives the merging of two touching neighbors holds for every extent of
the merged list. -/
theorem mergeAux_all (Q : Ext → Prop)
    (hQ : ∀ e1 e2, Q e1 → Q e2 → e1.off + e1.size = e2.off → Q ⟨e1.off, e1.size + e2.size⟩) (n : Nat) :
    ∀ (l : List Ext), (∀ e, e ∈ l → Q e) → ∀ e, e ∈ mergeAux n l → Q e := by
  induction n with
  | zero =>
    intro l h e he
    simp only [mergeAux] at he
    exact h e he
  | succ n ih =>
    intro l h e he
    match l, h, he with
    | [], _, he => simp [mergeAux] at he
    | [d], h, he =>
      simp only [mergeAux] at he
      exact h e he
    | e1 :: e2 :: rest, h, he =>
      simp only [mergeAux] at he
      split at he
      · rename_i heq
        apply ih (⟨e1.off, e1.size + e2.size⟩ :: rest) _ e he
        intro e' he'
        rcases List.mem_cons.mp he' with h1 | h1
        · subst h1
          exact hQ e1 e2 (h e1 (by simp)) (h e2 (by simp)) heq
        · exact h e' (by simp [h1])
      · rcases List.mem_cons.mp he with h1 | h1
        · subst h1; exact h e (by simp)
        · exact ih (e2 :: rest) (fun e' he' => h e' (by simp [he'])) e h1

theorem merge_all (Q : Ext → Prop)
    (hQ : ∀ e1 e2, Q e1 → Q e2 → e1.off + e1.size = e2.off → Q ⟨e1.off, e1.size + e2.size⟩)
    (l : List Ext) (h : ∀ e, e ∈ l → Q e) : ∀ e, e ∈ merge l → Q e :=
  mergeAux_all Q hQ l.length l h

/-- Dropping a last extent that ends at the end of the file. -/
theorem trim_spec (l : List Ext) (S : Nat) : ∀ lo, SepFrom lo l → (∀ e, e ∈ l → e.off + e.size ≤ S) →
    SepFrom lo (trim l S).1 ∧
    (∀ e, e ∈ (trim l S).1 → e ∈ l) ∧
    (∀ e, e ∈ (trim l S).1 → e.off + e.size < (trim l S).2) ∧
    (trim l S).2 ≤ S ∧
    (l ≠ [] → lo ≤ (trim l S).2) ∧
    ((trim l S).2 = S ∨ ∃ e, e ∈ l ∧ (trim l S).2 = e.off) ∧
    (∀ u : Ext, 0 < u.size → u.off + u.size ≤ S → (∀ e, e ∈ l → Disjoint u e) →
      u.off + u.size ≤ (trim l S).2) := by
  induction l with
  | nil =>
    intro lo _ _
    simp [trim]
    trivial
  | cons e rest ih =>
    intro lo hsep hle
    have he1 := hsep.1
    have he2 := hsep.2.1
    have he3 := hsep.2.2
    have heS := hle e (by simp)
    cases rest with
    | nil =>
      simp only [trim]
      split
      · rename_i heq
        refine ⟨trivial, ?_, ?_, ?_, ?_, ?_, ?_⟩
        · intro e' he'; simp at he'
        · intro e' he'; simp at he'
        · dsimp only; omega
        · intro _; dsimp only; omega
        · exact Or.inr ⟨e, by simp, rfl⟩
        · intro u hu huS hdis
          have := hdis e (by simp)
          unfold Disjoint at this
          dsimp only
          omega
      · rename_i hne
        refine ⟨⟨he1, he2, trivial⟩, ?_, ?_, ?_, ?_, ?_, ?_⟩
        · intro e' he'; exact he'
        · intro e' he'
          simp at he'
          subst he'
          dsimp only
          omega
        · exact Nat.le_refl _
        · intro _; dsimp only; omega
        · exact Or.inl rfl
        · intro u hu huS _; exact huS
    | cons e' rest' =>
      obtain ⟨h1, h2, h3, h4, h5, h6, h7⟩ := ih (e.off + e.size + 1) he3 (fun x hx => hle x (by simp [hx]))
      have hlo' := h5 (by simp)
      simp only [trim]
      refine ⟨⟨he1, he2, h1⟩, ?_, ?_, h4, ?_, ?_, ?_⟩
      · intro x hx
        rcases List.mem_cons.mp hx with hx1 | hx1
        · subst hx1; simp
        · have := h2 x hx1
          simp at this ⊢
          exact Or.inr this
      · intro x hx
        rcases List.mem_cons.mp hx with hx1 | hx1
        · subst hx1; omega
        · exact h3 x hx1
      · intro _; omega
      · rcases h6 with h6 | ⟨x, hx, h6⟩
        · exact Or.inl h6
        · exact Or.inr ⟨x, by simp at hx ⊢; exact Or.inr hx, h6⟩
      · intro u hu huS hdis
        exact h7 u hu huS (fun x hx => hdis x (by simp [hx]))

/-- Two ranges of a pairwise disjoint list are disjoint when one of them is the range that is erased. -/
theorem disjoint_of_mem_erase (l : List Ext) (hp : l.Pairwise Disjoint) (x u : Ext) (hx : x ∈ l)
    (hu : u ∈ l.erase x) : Disjoint u x := by
  induction l with
  | nil => simp at hx
  | cons d rest ih =>
    obtain ⟨hd, hrest⟩ := List.pairwise_cons.mp hp
    by_cases hdx : d = x
    · subst hdx
      simp at hu
      have := hd u hu
      unfold Disjoint at this ⊢
      omega
    · have hx' : x ∈ rest := by
        rcases List.mem_cons.mp hx with h | h
        · exact absurd h.symm hdx
        · exact h
      rw [List.erase_cons_tail (by simpa using hdx)] at hu
      rcases List.mem_cons.mp hu with h | h
      · subst h; exact hd x hx'
      · exact ih hrest hx' h

/-- The state after the release of the allocated range `x`. -/
def State.release (st : State) (x : Ext) : State :=
  ⟨(Thesis.Allocator.release x st.free st.stop).1, (Thesis.Allocator.release x st.free st.stop).2, st.used.erase x⟩

/-- **Proposition 6.14, release.** Releasing an allocated range keeps the invariant. -/
theorem release_inv (st : State) (hinv : Inv st) (x : Ext) (hx : x ∈ st.used) : Inv (st.release x) := by
  have hxin := hinv.usedIn x hx
  -- the free list after the insertion, and after the merge
  have hF1 : WSepFrom 0 (insert x st.free) :=
    insert_wsep x hxin.1 0 st.free hinv.sep.weaken (Nat.zero_le _) (fun e he => hinv.apart x hx e he)
  have hF1S : ∀ e, e ∈ insert x st.free → e.off + e.size ≤ st.stop := by
    intro e he
    rcases (mem_insert x e st.free).mp he with h | h
    · subst h; exact hxin.2
    · have := hinv.below e h; omega
  have hF2 : SepFrom 0 (merge (insert x st.free)) := merge_sep _ 0 hF1
  have hF2S : ∀ e, e ∈ merge (insert x st.free) → e.off + e.size ≤ st.stop :=
    merge_all (fun e => e.off + e.size ≤ st.stop) (fun e1 e2 _ h2 heq => by dsimp only at h2 ⊢; omega) _ hF1S
  -- an allocated range that stays allocated overlaps nothing in the merged free list
  have hother : ∀ u, u ∈ st.used.erase x → ∀ e, e ∈ merge (insert x st.free) → Disjoint u e := by
    intro u hu
    have hu' : u ∈ st.used := List.mem_of_mem_erase hu
    have husz := (hinv.usedIn u hu').1
    apply merge_all (fun e => Disjoint u e)
    · intro e1 e2 h1 h2 heq
      unfold Disjoint at h1 h2 ⊢
      dsimp only
      omega
    · intro e he
      rcases (mem_insert x e st.free).mp he with h | h
      · subst h; exact disjoint_of_mem_erase st.used hinv.usedApart e u hx hu
      · exact hinv.apart u hu' e h
  obtain ⟨t1, t2, t3, t4, _, _, t7⟩ := trim_spec (merge (insert x st.free)) st.stop 0 hF2 hF2S
  unfold State.release Thesis.Allocator.release
  refine ⟨t1, t3, ?_, ?_, ?_⟩
  · intro u hu
    have hu' : u ∈ st.used := List.mem_of_mem_erase hu
    have := hinv.usedIn u hu'
    exact ⟨this.1, t7 u this.1 this.2 (hother u hu)⟩
  · intro u hu e he
    exact hother u hu e (t2 e he)
  · exact hinv.usedApart.sublist (List.erase_sublist)

/-! ## A batch: one allocation, one slot per block (Algorithm 6.4) -/

/-- The slots of a batch: consecutive extents of the sizes `ws`, the first at offset `base`. -/
def slots : Nat → List Nat → List Ext
  | _, [] => []
  | base, w :: ws => ⟨base, w⟩ :: slots (base + w) ws

/-- Lines 8 to 13 of Algorithm 6.4. The tier allocates the whole run with one call of `Allocate` and
records one slot per block in its index. The slots are the allocated ranges from then on: each is released
on its own. -/
def State.allocateBatch (st : State) (ws : List Nat) : Nat × State :=
  match takeFirstFit ws.sum st.free with
  | some (o, free') => (o, ⟨free', st.stop, slots o ws ++ st.used⟩)
  | none => (st.stop, ⟨st.free, st.stop + ws.sum, slots st.stop ws ++ st.used⟩)

/-- A batch is an allocation of the sum of its slots, with the slots recorded in place of the one range. -/
theorem State.allocateBatch_eq (st : State) (ws : List Nat) :
    (st.allocateBatch ws).1 = (st.allocate ws.sum).1 ∧
    (st.allocateBatch ws).2.free = (st.allocate ws.sum).2.free ∧
    (st.allocateBatch ws).2.stop = (st.allocate ws.sum).2.stop ∧
    (st.allocateBatch ws).2.used = slots (st.allocate ws.sum).1 ws ++ st.used ∧
    (st.allocate ws.sum).2.used = ⟨(st.allocate ws.sum).1, ws.sum⟩ :: st.used := by
  unfold State.allocateBatch State.allocate
  cases takeFirstFit ws.sum st.free with
  | none => exact ⟨rfl, rfl, rfl, rfl, rfl⟩
  | some p => exact ⟨rfl, rfl, rfl, rfl, rfl⟩

/-- A batch of one block is a plain allocation. -/
theorem State.allocateBatch_singleton (st : State) (w : Nat) : st.allocateBatch [w] = st.allocate w := by
  unfold State.allocateBatch State.allocate
  simp only [List.sum_cons, List.sum_nil, Nat.add_zero, slots, List.cons_append, List.nil_append]

/-- Every slot of a batch lies inside the run and has the size of its block. -/
theorem slots_mem (ws : List Nat) : ∀ (base : Nat) (p : Ext), p ∈ slots base ws →
    base ≤ p.off ∧ p.off + p.size ≤ base + ws.sum ∧ p.size ∈ ws := by
  induction ws with
  | nil => intro base p hp; simp [slots] at hp
  | cons w rest ih =>
    intro base p hp
    simp only [slots] at hp
    rcases List.mem_cons.mp hp with h | h
    · subst h
      refine ⟨Nat.le_refl _, ?_, by simp⟩
      simp only [List.sum_cons]
      omega
    · obtain ⟨h1, h2, h3⟩ := ih (base + w) p h
      refine ⟨by omega, ?_, by simp [h3]⟩
      simp only [List.sum_cons]
      omega

/-- The slots of a batch do not overlap each other. -/
theorem slots_pairwise (ws : List Nat) : ∀ base : Nat, (slots base ws).Pairwise Disjoint := by
  induction ws with
  | nil => intro base; simp [slots]
  | cons w rest ih =>
    intro base
    simp only [slots]
    refine List.pairwise_cons.mpr ⟨?_, ih (base + w)⟩
    intro p hp
    have := (slots_mem rest (base + w) p hp).1
    unfold Disjoint
    dsimp only
    omega

/-- The sum of a list of positive numbers that is not empty is positive. -/
theorem sum_pos_of_pos (ws : List Nat) (hne : ws ≠ []) (hpos : ∀ w, w ∈ ws → 0 < w) : 0 < ws.sum := by
  cases ws with
  | nil => exact absurd rfl hne
  | cons w rest =>
    have := hpos w (by simp)
    simp only [List.sum_cons]
    omega

/-- Recording an allocated range as several ranges inside it that do not overlap keeps the invariant. -/
theorem Inv.split {free : List Ext} {stop : Nat} {used : List Ext} {x : Ext} {parts : List Ext}
    (hinv : Inv ⟨free, stop, x :: used⟩)
    (hin : ∀ p, p ∈ parts → 0 < p.size ∧ x.off ≤ p.off ∧ p.off + p.size ≤ x.off + x.size)
    (hpw : parts.Pairwise Disjoint) : Inv ⟨free, stop, parts ++ used⟩ := by
  have hx := hinv.usedIn x (by simp)
  obtain ⟨hxu, hused⟩ := List.pairwise_cons.mp hinv.usedApart
  refine ⟨hinv.sep, hinv.below, ?_, ?_, ?_⟩
  · intro u hu
    dsimp only at hu ⊢
    rcases List.mem_append.mp hu with h | h
    · have := hin u h
      dsimp only at hx
      omega
    · exact hinv.usedIn u (by simp [h])
  · intro u hu e he
    dsimp only at hu he
    rcases List.mem_append.mp hu with h | h
    · have h1 := hin u h
      have h2 := hinv.apart x (by simp) e he
      unfold Disjoint at h2 ⊢
      omega
    · exact hinv.apart u (by simp [h]) e he
  · dsimp only
    refine List.pairwise_append.mpr ⟨hpw, hused, ?_⟩
    intro p hp u hu
    have h1 := hin p hp
    have h2 := hxu u hu
    unfold Disjoint at h2 ⊢
    omega

/-- **Proposition 6.14, a batch.** Allocating a batch keeps the invariant. In particular no slot of the
batch overlaps another slot of it or a range that is already allocated. -/
theorem allocateBatch_inv (st : State) (hinv : Inv st) (ws : List Nat) (hne : ws ≠ [])
    (hpos : ∀ w, w ∈ ws → 0 < w) : Inv (st.allocateBatch ws).2 := by
  obtain ⟨_, hfree, hstop, hused, hused'⟩ := State.allocateBatch_eq st ws
  have hone := allocate_inv st hinv ws.sum (sum_pos_of_pos ws hne hpos)
  have hsplit : Inv ⟨(st.allocate ws.sum).2.free, (st.allocate ws.sum).2.stop,
      slots (st.allocate ws.sum).1 ws ++ st.used⟩ := by
    apply Inv.split (x := ⟨(st.allocate ws.sum).1, ws.sum⟩)
    · rw [← hused']
      exact hone
    · intro p hp
      obtain ⟨h1, h2, h3⟩ := slots_mem ws _ p hp
      exact ⟨hpos _ h3, h1, h2⟩
    · exact slots_pairwise ws _
  rw [← hfree, ← hstop, ← hused] at hsplit
  exact hsplit

/-! ## The proposition -/

/-- Every state that the tier produces from the empty file: batches of blocks of at least one byte each
(`batch`), and releases of ranges that are allocated (`free`). A slot of a batch is such a range, so the
slots of one batch are released one by one. `alloc` is the batch of one block. -/
inductive Reachable : State → Prop where
  | init : Reachable ⟨[], 0, []⟩
  | alloc {st : State} (w : Nat) (hw : 0 < w) : Reachable st → Reachable (st.allocate w).2
  | batch {st : State} (ws : List Nat) (hne : ws ≠ []) (hpos : ∀ w, w ∈ ws → 0 < w) :
      Reachable st → Reachable (st.allocateBatch ws).2
  | free {st : State} (x : Ext) (hx : x ∈ st.used) : Reachable st → Reachable (st.release x)

/-- **Proposition 6.14.** The invariant holds at all times. -/
theorem inv_of_reachable {st : State} (h : Reachable st) : Inv st := by
  induction h with
  | init =>
    refine ⟨trivial, ?_, ?_, ?_, List.Pairwise.nil⟩
    · intro e he; simp at he
    · intro u hu; simp at hu
    · intro u hu; simp at hu
  | alloc w hw _ ih => exact allocate_inv _ ih w hw
  | batch ws hne hpos _ ih => exact allocateBatch_inv _ ih ws hne hpos
  | free x hx _ ih => exact release_inv _ ih x hx

/-- "Consequently two allocated ranges never overlap." -/
theorem no_two_blocks_share_space {st : State} (h : Reachable st) : st.used.Pairwise Disjoint :=
  (inv_of_reachable h).usedApart

/-- A check of the model: three blocks, the middle one released and its space given out again. -/
example :
    let s0 : State := ⟨[], 0, []⟩
    let s1 := (s0.allocate 8192).2
    let s2 := (s1.allocate 4096).2
    let s3 := (s2.allocate 4096).2
    let s4 := s3.release ⟨8192, 4096⟩
    let r := s4.allocate 4096
    (r.1, r.2.free, r.2.stop) = (8192, [], 16384) := by decide

/-! ## Proposition 6.13: every offset and length is a multiple of the alignment -/

/-- An extent whose offset and size are multiples of `A`. -/
def Aligned (A : Nat) (e : Ext) : Prop := A ∣ e.off ∧ A ∣ e.size

/-- The slot of a block of `len` bytes: its length rounded up to a multiple of `A` (line 7 of
Algorithm 6.4). -/
def slot (A len : Nat) : Nat := ((len + A - 1) / A) * A

/-- A slot is a multiple of `A`. -/
theorem slot_dvd (A len : Nat) : A ∣ slot A len := Nat.dvd_mul_left _ _

/-- A slot holds its block, and rounding adds less than `A` bytes. -/
theorem le_slot (A len : Nat) (hA : 0 < A) : len ≤ slot A len ∧ slot A len < len + A := by
  unfold slot
  have h1 := Nat.div_add_mod (len + A - 1) A
  have h2 := Nat.mod_lt (len + A - 1) hA
  rw [Nat.mul_comm] at h1
  omega

theorem takeFirstFit_aligned (A w : Nat) (hw : A ∣ w) (free : List Ext) (hfree : ∀ e, e ∈ free → Aligned A e)
    (o : Nat) (free' : List Ext) (h : takeFirstFit w free = some (o, free')) :
    A ∣ o ∧ ∀ e, e ∈ free' → Aligned A e := by
  induction free generalizing o free' with
  | nil => simp [takeFirstFit] at h
  | cons d rest ih =>
    have hd := hfree d (by simp)
    have hrest : ∀ e, e ∈ rest → Aligned A e := fun e he => hfree e (by simp [he])
    unfold takeFirstFit at h
    split at h
    · simp only [Option.some.injEq, Prod.mk.injEq] at h
      obtain ⟨ho, hf⟩ := h
      subst ho
      refine ⟨hd.1, ?_⟩
      intro e he
      split at hf
      · subst hf; exact hrest e he
      · subst hf
        rcases List.mem_cons.mp he with h1 | h1
        · subst h1
          exact ⟨Nat.dvd_add hd.1 hw, Nat.dvd_sub hd.2 hw⟩
        · exact hrest e h1
    · cases hrec : takeFirstFit w rest with
      | none => simp [hrec] at h
      | some p =>
        obtain ⟨o', rest'⟩ := p
        simp only [hrec, Option.some.injEq, Prod.mk.injEq] at h
        obtain ⟨ho, hf⟩ := h
        subst ho; subst hf
        obtain ⟨h1, h2⟩ := ih hrest o' rest' hrec
        refine ⟨h1, ?_⟩
        intro e he
        rcases List.mem_cons.mp he with h3 | h3
        · subst h3; exact hd
        · exact h2 e h3

theorem trim_mem (l : List Ext) (S : Nat) : ∀ e, e ∈ (trim l S).1 → e ∈ l := by
  induction l with
  | nil => intro e he; simp [trim] at he
  | cons d rest ih =>
    cases rest with
    | nil =>
      intro e he
      simp only [trim] at he
      split at he
      · simp at he
      · exact he
    | cons d' rest' =>
      intro e he
      simp only [trim] at he
      rcases List.mem_cons.mp he with h | h
      · subst h; simp
      · have := ih e h
        simp at this ⊢
        exact Or.inr this

theorem trim_stop (l : List Ext) (S : Nat) : (trim l S).2 = S ∨ ∃ e, e ∈ l ∧ (trim l S).2 = e.off := by
  induction l with
  | nil => left; simp [trim]
  | cons d rest ih =>
    cases rest with
    | nil =>
      simp only [trim]
      split
      · right; exact ⟨d, by simp, rfl⟩
      · left; rfl
    | cons d' rest' =>
      simp only [trim]
      rcases ih with h | ⟨e, he, h⟩
      · left; exact h
      · right; exact ⟨e, by simp at he ⊢; exact Or.inr he, h⟩

/-- All offsets and sizes that the allocator holds are multiples of `A`. -/
def AlignedState (A : Nat) (st : State) : Prop :=
  (∀ e, e ∈ st.free → Aligned A e) ∧ A ∣ st.stop ∧ (∀ u, u ∈ st.used → Aligned A u)

theorem allocate_aligned (A : Nat) (st : State) (h : AlignedState A st) (w : Nat) (hw : A ∣ w) :
    A ∣ (st.allocate w).1 ∧ AlignedState A (st.allocate w).2 := by
  obtain ⟨hf, hs, hu⟩ := h
  unfold State.allocate
  cases hfit : takeFirstFit w st.free with
  | none =>
    refine ⟨hs, hf, Nat.dvd_add hs hw, ?_⟩
    intro u hu'
    dsimp only at hu'
    rcases List.mem_cons.mp hu' with h1 | h1
    · subst h1; exact ⟨hs, hw⟩
    · exact hu u h1
  | some p =>
    obtain ⟨o, free'⟩ := p
    obtain ⟨ho, hf'⟩ := takeFirstFit_aligned A w hw st.free hf o free' hfit
    refine ⟨ho, hf', hs, ?_⟩
    intro u hu'
    dsimp only at hu'
    rcases List.mem_cons.mp hu' with h1 | h1
    · subst h1; exact ⟨ho, hw⟩
    · exact hu u h1

theorem release_aligned (A : Nat) (st : State) (h : AlignedState A st) (x : Ext) (hx : x ∈ st.used) :
    AlignedState A (st.release x) := by
  obtain ⟨hf, hs, hu⟩ := h
  have hmerged : ∀ e, e ∈ merge (insert x st.free) → Aligned A e := by
    apply merge_all (Aligned A)
    · intro e1 e2 h1 h2 _
      exact ⟨h1.1, Nat.dvd_add h1.2 h2.2⟩
    · intro e he
      rcases (mem_insert x e st.free).mp he with h1 | h1
      · subst h1; exact hu e hx
      · exact hf e h1
  unfold State.release Thesis.Allocator.release
  refine ⟨?_, ?_, ?_⟩
  · intro e he
    exact hmerged e (trim_mem _ _ e he)
  · rcases trim_stop (merge (insert x st.free)) st.stop with h1 | ⟨e, he, h1⟩
    · dsimp only; rw [h1]; exact hs
    · dsimp only; rw [h1]; exact (hmerged e he).1
  · intro u hu'
    exact hu u (List.mem_of_mem_erase hu')

/-- A sum of multiples of `A` is a multiple of `A`. -/
theorem sum_dvd (A : Nat) (ws : List Nat) (hA : ∀ w, w ∈ ws → A ∣ w) : A ∣ ws.sum := by
  induction ws with
  | nil => exact Nat.dvd_zero A
  | cons w rest ih =>
    simp only [List.sum_cons]
    exact Nat.dvd_add (hA w (by simp)) (ih (fun v hv => hA v (by simp [hv])))

/-- The slots of a batch that begins at a multiple of `A` and whose sizes are multiples of `A` have
offsets and sizes that are multiples of `A`. -/
theorem slots_aligned (A : Nat) (ws : List Nat) : ∀ base : Nat, A ∣ base → (∀ w, w ∈ ws → A ∣ w) →
    ∀ p, p ∈ slots base ws → Aligned A p := by
  induction ws with
  | nil => intro base _ _ p hp; simp [slots] at hp
  | cons w rest ih =>
    intro base hbase hA p hp
    simp only [slots] at hp
    rcases List.mem_cons.mp hp with h | h
    · subst h; exact ⟨hbase, hA w (by simp)⟩
    · exact ih (base + w) (Nat.dvd_add hbase (hA w (by simp))) (fun v hv => hA v (by simp [hv])) p h

theorem allocateBatch_aligned (A : Nat) (st : State) (h : AlignedState A st) (ws : List Nat)
    (hA : ∀ w, w ∈ ws → A ∣ w) :
    A ∣ (st.allocateBatch ws).1 ∧ AlignedState A (st.allocateBatch ws).2 := by
  obtain ⟨hfst, hfree, hstop, hused, _⟩ := State.allocateBatch_eq st ws
  obtain ⟨hbase, hf, hs, _⟩ := allocate_aligned A st h ws.sum (sum_dvd A ws hA)
  refine ⟨by rw [hfst]; exact hbase, ?_, ?_, ?_⟩
  · rw [hfree]; exact hf
  · rw [hstop]; exact hs
  · intro u hu
    rw [hused] at hu
    rcases List.mem_append.mp hu with h1 | h1
    · exact slots_aligned A ws _ hbase hA u h1
    · exact h.2.2 u h1

/-- Every state that the tier produces from the empty file when every allocation is a positive multiple of
`A` bytes: batches of slots (`batch`), single slots (`alloc`), and releases of allocated ranges. The tier
allocates slots, and a slot is a multiple of `A` (`slot_dvd`). -/
inductive ReachableA (A : Nat) : State → Prop where
  | init : ReachableA A ⟨[], 0, []⟩
  | alloc {st : State} (w : Nat) (hw : 0 < w) (hA : A ∣ w) : ReachableA A st → ReachableA A (st.allocate w).2
  | batch {st : State} (ws : List Nat) (hne : ws ≠ []) (hpos : ∀ w, w ∈ ws → 0 < w)
      (hA : ∀ w, w ∈ ws → A ∣ w) : ReachableA A st → ReachableA A (st.allocateBatch ws).2
  | free {st : State} (x : Ext) (hx : x ∈ st.used) : ReachableA A st → ReachableA A (st.release x)

theorem aligned_of_reachable {A : Nat} {st : State} (h : ReachableA A st) : AlignedState A st := by
  induction h with
  | init =>
    refine ⟨?_, Nat.dvd_zero A, ?_⟩
    · intro e he; simp at he
    · intro u hu; simp at hu
  | alloc w hw hA _ ih => exact (allocate_aligned A _ ih w hA).2
  | batch ws hne hpos hA _ ih => exact (allocateBatch_aligned A _ ih ws hA).2
  | free x hx _ ih => exact release_aligned A _ ih x hx

/-- **Proposition 6.13, for the allocator.** The offset that the allocator returns for a batch is a
multiple of `A`, and so are the offset and the size of every free extent and of every allocated range. -/
theorem offsets_are_multiples {A : Nat} {st : State} (h : ReachableA A st) (w : Nat) (hA : A ∣ w) :
    A ∣ (st.allocate w).1 :=
  (allocate_aligned A st (aligned_of_reachable h) w hA).1

/-- Inside a batch the slots follow each other, so the offset of each slot is a multiple of `A` as well. -/
theorem batch_offset_is_multiple (A base : Nat) (hbase : A ∣ base) (lens : List Nat) :
    A ∣ base + (lens.map (slot A)).sum := by
  induction lens generalizing base with
  | nil => simpa using hbase
  | cons len rest ih =>
    simp only [List.map_cons, List.sum_cons]
    have := ih (base + slot A len) (Nat.dvd_add hbase (slot_dvd A len))
    rwa [Nat.add_assoc] at this

/-- **Proposition 6.13, a write.** The tier writes a batch of blocks of the lengths `lens` with one call
(line 11 of Algorithm 6.4). The file offset of that write and its length, the sum of the slots, are
multiples of `A`. -/
theorem write_is_aligned {A : Nat} {st : State} (h : ReachableA A st) (lens : List Nat) :
    A ∣ (st.allocateBatch (lens.map (slot A))).1 ∧ A ∣ (lens.map (slot A)).sum := by
  have hA : ∀ w, w ∈ lens.map (slot A) → A ∣ w := by
    intro w hw
    obtain ⟨len, _, rfl⟩ := List.mem_map.mp hw
    exact slot_dvd A len
  exact ⟨(allocateBatch_aligned A st (aligned_of_reachable h) _ hA).1, sum_dvd A _ hA⟩

/-- **Proposition 6.13, a read.** A read fetches the slot of one block, a range that the index holds. Its
file offset and its length are multiples of `A`. -/
theorem read_is_aligned {A : Nat} {st : State} (h : ReachableA A st) (u : Ext) (hu : u ∈ st.used) :
    A ∣ u.off ∧ A ∣ u.size :=
  (aligned_of_reachable h).2.2 u hu

/-- **Proposition 6.13, the address of the buffer.** What the proposition takes from the operating system
is that a buffer obtained from an anonymous memory map begins on a page boundary (`hpage`). The address is
then a multiple of `A` whenever the page size is, and on the machines of the thesis both are 4,096. That
the operating system places the map on a page boundary is a fact about the system call and is not proved
here. -/
theorem buffer_address_is_multiple (A page addr : Nat) (hpage : page ∣ addr) (hA : A ∣ page) : A ∣ addr :=
  Nat.dvd_trans hA hpage

/-- A reachable state with aligned requests is also reachable in the sense of Proposition 6.14. -/
theorem ReachableA.reachable {A : Nat} {st : State} (h : ReachableA A st) : Reachable st := by
  induction h with
  | init => exact Reachable.init
  | alloc w hw _ _ ih => exact Reachable.alloc w hw ih
  | batch ws hne hpos _ _ ih => exact Reachable.batch ws hne hpos ih
  | free x hx _ ih => exact Reachable.free x hx ih

/-- A check of the model against the tier: a batch of three blocks of 5,000, 100 and 4,096 bytes takes one
run of 16,384 bytes in slots of 8,192, 4,096 and 4,096 bytes. The middle slot is released on its own and
given out again, and the other two stay allocated. -/
example :
    let s0 : State := ⟨[], 0, []⟩
    let s1 := (s0.allocateBatch ([5000, 100, 4096].map (slot 4096))).2
    let s2 := s1.release ⟨8192, 4096⟩
    let r := s2.allocate 4096
    (s1.used, s1.stop, s2.free, r.1, r.2.free, r.2.stop) =
      ([⟨0, 8192⟩, ⟨8192, 4096⟩, ⟨12288, 4096⟩], 16384, [⟨8192, 4096⟩], 8192, [], 16384) := by decide

end Thesis.Allocator
