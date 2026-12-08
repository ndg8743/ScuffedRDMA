/-!
# Proposition 5.3: reassembly is independent of arrival order

Thesis, Section 5.3: "Each chunk carries its blob identifier, the total length, its own offset and its
length, so a receiver reconstructs the blob from chunks received in any order."

## The model

* A blob is a list of bytes (any type `α` of elements).
* `cut cap blob` is what the sender does in Algorithm 5.3: consecutive chunks of at most `cap` elements,
  each with its offset. `cap` is the payload room of a slot; a key that leaves no room is refused, so
  `0 < cap`.
* `place` is line 9 of Algorithm 5.5: the receiver copies the payload of a chunk to its offset in the
  buffer of the blob. `reassemble cs` is the buffer after the chunks arrived in the order of the list `cs`.

The theorem covers every order in which the chunks can arrive (`List.Perm`), and also chunks that arrive
more than once: a chunk written twice writes the same bytes.

## What is assumed

Every chunk arrives. The thesis says the same after its proof: a transfer in which one does not is a fault
of the implementation or of the provider.
-/

namespace Thesis.Reassembly

/-- A chunk as the receiver reads it from a slot: its offset in the blob and its payload. -/
structure Chunk (α : Type) where
  off : Nat
  data : List α

/-- What has been copied so far at each offset of the buffer of one blob. -/
abbrev Buffer (α : Type) := Nat → Option α

/-- Line 9 of Algorithm 5.5: copy the payload of a chunk to its offset. -/
def place {α : Type} (buf : Buffer α) (c : Chunk α) : Buffer α :=
  fun i => if c.off ≤ i ∧ i < c.off + c.data.length then c.data[i - c.off]? else buf i

/-- The buffer after the chunks of the list arrived, the first of the list first. -/
def reassemble {α : Type} (cs : List (Chunk α)) : Buffer α :=
  cs.foldl place (fun _ => none)

/-- The loop of Algorithm 5.3 with a bound on the number of rounds. -/
def cutAux {α : Type} (cap : Nat) : Nat → Nat → List α → List (Chunk α)
  | 0, _, _ => []
  | fuel + 1, off, data =>
    if data.length = 0 then []
    else ⟨off, data.take cap⟩ :: cutAux cap fuel (off + cap) (data.drop cap)

/-- Algorithm 5.3, lines 4 to 11: the chunks of a blob, in the order in which the sender posts them. -/
def cut {α : Type} (cap : Nat) (blob : List α) : List (Chunk α) :=
  cutAux cap blob.length 0 blob

/-- A chunk holds the bytes of the blob at its offset and lies inside the blob. -/
def Consistent {α : Type} (blob : List α) (c : Chunk α) : Prop :=
  c.off + c.data.length ≤ blob.length ∧ ∀ j, j < c.data.length → c.data[j]? = blob[c.off + j]?

/-- A chunk covers offset `i`. -/
def Covers {α : Type} (c : Chunk α) (i : Nat) : Prop :=
  c.off ≤ i ∧ i < c.off + c.data.length

/-! ## The receiver -/

/-- Copying a consistent chunk keeps a buffer that is correct wherever it is filled. -/
theorem place_agree {α : Type} (blob : List α) (buf : Buffer α) (c : Chunk α) (hc : Consistent blob c)
    (h : ∀ i, buf i = none ∨ buf i = blob[i]?) : ∀ i, place buf c i = none ∨ place buf c i = blob[i]? := by
  intro i
  unfold place
  split
  · rename_i hcov
    right
    have := hc.2 (i - c.off) (by omega)
    rw [this]
    congr 1
    omega
  · exact h i

theorem foldl_agree {α : Type} (blob : List α) (cs : List (Chunk α)) (hcs : ∀ c, c ∈ cs → Consistent blob c)
    (buf : Buffer α) (h : ∀ i, buf i = none ∨ buf i = blob[i]?) :
    ∀ i, cs.foldl place buf i = none ∨ cs.foldl place buf i = blob[i]? := by
  induction cs generalizing buf with
  | nil => exact h
  | cons d rest ih =>
    simp only [List.foldl_cons]
    exact ih (fun c hc => hcs c (by simp [hc])) (place buf d) (place_agree blob buf d (hcs d (by simp)) h)

/-- An offset that is filled correctly stays filled correctly, whatever arrives later. -/
theorem foldl_keep {α : Type} (blob : List α) (cs : List (Chunk α)) (hcs : ∀ c, c ∈ cs → Consistent blob c)
    (buf : Buffer α) (i : Nat) (h : buf i = blob[i]?) : cs.foldl place buf i = blob[i]? := by
  induction cs generalizing buf with
  | nil => exact h
  | cons d rest ih =>
    simp only [List.foldl_cons]
    apply ih (fun c hc => hcs c (by simp [hc]))
    unfold place
    split
    · rename_i hcov
      have := (hcs d (by simp)).2 (i - d.off) (by omega)
      rw [this]
      congr 1
      omega
    · exact h

/-- An offset that some chunk of the list covers is filled correctly at the end. -/
theorem foldl_covered {α : Type} (blob : List α) (cs : List (Chunk α)) (hcs : ∀ c, c ∈ cs → Consistent blob c)
    (buf : Buffer α) (i : Nat) (hcov : ∃ c, c ∈ cs ∧ Covers c i) : cs.foldl place buf i = blob[i]? := by
  induction cs generalizing buf with
  | nil =>
    obtain ⟨c, hc, _⟩ := hcov
    simp at hc
  | cons d rest ih =>
    simp only [List.foldl_cons]
    have hrest : ∀ c, c ∈ rest → Consistent blob c := fun c hc => hcs c (by simp [hc])
    obtain ⟨c, hc, hci⟩ := hcov
    rcases List.mem_cons.mp hc with hcd | hcr
    · -- the first chunk covers the offset
      subst hcd
      apply foldl_keep blob rest hrest
      have hci' : c.off ≤ i ∧ i < c.off + c.data.length := hci
      unfold place
      split
      · have := (hcs c (by simp)).2 (i - c.off) (by omega)
        rw [this]
        congr 1
        omega
      · rename_i hn
        exact absurd hci' hn
    · exact ih hrest (place buf d) ⟨c, hcr, hci⟩

/-- The receiver's side of the proposition: chunks that are consistent with the blob and cover it give the
blob, in whatever order the list has them. -/
theorem reassemble_eq {α : Type} (blob : List α) (cs : List (Chunk α))
    (hcs : ∀ c, c ∈ cs → Consistent blob c)
    (hcov : ∀ i, i < blob.length → ∃ c, c ∈ cs ∧ Covers c i) : ∀ i, reassemble cs i = blob[i]? := by
  intro i
  unfold reassemble
  by_cases hi : i < blob.length
  · exact foldl_covered blob cs hcs _ i (hcov i hi)
  · have hnone : blob[i]? = none := by simp; omega
    rcases foldl_agree blob cs hcs (fun _ => none) (fun _ => Or.inl rfl) i with h | h
    · rw [h, hnone]
    · exact h

/-! ## The sender -/

theorem cutAux_consistent {α : Type} (cap : Nat) (blob : List α) (fuel off : Nat) :
    ∀ c, c ∈ cutAux cap fuel off (blob.drop off) → Consistent blob c := by
  induction fuel generalizing off with
  | zero => intro c hc; simp [cutAux] at hc
  | succ fuel ih =>
    intro c hc
    unfold cutAux at hc
    split at hc
    · simp at hc
    · rename_i hne
      have hlen : (blob.drop off).length = blob.length - off := by simp
      rcases List.mem_cons.mp hc with h | h
      · subst h
        refine ⟨?_, ?_⟩
        · simp only [List.length_take]
          omega
        · intro j hj
          simp only [List.length_take] at hj
          simp only
          rw [List.getElem?_take]
          simp only [List.getElem?_drop]
          split
          · rfl
          · omega
      · have hdrop : (blob.drop off).drop cap = blob.drop (off + cap) := by
          simp [List.drop_drop]
        rw [hdrop] at h
        exact ih (off + cap) c h

theorem cutAux_covers {α : Type} (cap : Nat) (hcap : 0 < cap) (fuel off : Nat) (data : List α)
    (hfuel : data.length ≤ fuel) (i : Nat) (hi : i < data.length) :
    ∃ c, c ∈ cutAux cap fuel off data ∧ Covers c (off + i) := by
  induction fuel generalizing off data i with
  | zero => omega
  | succ fuel ih =>
    unfold cutAux
    split
    · omega
    · by_cases hic : i < cap
      · refine ⟨⟨off, data.take cap⟩, by simp, ?_⟩
        unfold Covers
        simp only [List.length_take]
        omega
      · have hlen : (data.drop cap).length = data.length - cap := by simp
        obtain ⟨c, hc, hcov⟩ := ih (off + cap) (data.drop cap) (by omega) (i - cap) (by omega)
        refine ⟨c, by simp [hc], ?_⟩
        unfold Covers at hcov ⊢
        omega

/-- Every chunk that the sender cuts holds the bytes of the blob at its offset. -/
theorem cut_consistent {α : Type} (cap : Nat) (blob : List α) : ∀ c, c ∈ cut cap blob → Consistent blob c := by
  intro c hc
  have := cutAux_consistent cap blob blob.length 0 c
  simp only [List.drop_zero] at this
  exact this hc

/-- The chunks cover the blob, since every chunk advances when the slot has room for payload. -/
theorem cut_covers {α : Type} (cap : Nat) (hcap : 0 < cap) (blob : List α) (i : Nat) (hi : i < blob.length) :
    ∃ c, c ∈ cut cap blob ∧ Covers c i := by
  unfold cut
  have := cutAux_covers cap hcap blob.length 0 blob (Nat.le_refl _) i hi
  simpa using this

/-! ## The proposition -/

/-- **Proposition 5.3.** Let the chunks of a blob arrive in any order (`cs` is a permutation of what the
sender cut). The buffer of the receiver then holds the blob: byte `i` of the blob at every offset `i`
inside it, and nothing beyond its end. -/
theorem reassembly_any_order {α : Type} (cap : Nat) (hcap : 0 < cap) (blob : List α) (cs : List (Chunk α))
    (hperm : cs.Perm (cut cap blob)) : ∀ i, reassemble cs i = blob[i]? := by
  apply reassemble_eq blob cs
  · intro c hc
    exact cut_consistent cap blob c (hperm.mem_iff.mp hc)
  · intro i hi
    obtain ⟨c, hc, hcov⟩ := cut_covers cap hcap blob i hi
    exact ⟨c, hperm.mem_iff.mpr hc, hcov⟩

/-- The same when some chunks arrive twice: any list that holds every chunk of the blob and no other
chunk gives the blob. -/
theorem reassembly_with_repeats {α : Type} (cap : Nat) (hcap : 0 < cap) (blob : List α) (cs : List (Chunk α))
    (hall : ∀ c, c ∈ cut cap blob → c ∈ cs) (honly : ∀ c, c ∈ cs → c ∈ cut cap blob) :
    ∀ i, reassemble cs i = blob[i]? := by
  apply reassemble_eq blob cs
  · intro c hc
    exact cut_consistent cap blob c (honly c hc)
  · intro i hi
    obtain ⟨c, hc, hcov⟩ := cut_covers cap hcap blob i hi
    exact ⟨c, hall c hc, hcov⟩

/-- A check of the model: a blob of seven bytes in chunks of three, arriving last chunk first. -/
example : (List.range 8).map (reassemble (cut 3 [10, 11, 12, 13, 14, 15, 16]).reverse)
    = [some 10, some 11, some 12, some 13, some 14, some 15, some 16, none] := by decide

end Thesis.Reassembly
