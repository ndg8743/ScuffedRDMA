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

The last part of the file adds delivery with several blobs in flight, lines 8 to 13 of Algorithm 5.5. Each
chunk arrives as a packet that carries its blob identifier and the total length. The receiver keeps a buffer
and a count of the bytes copied for each identifier, and delivers a blob when the count reaches its total.
`reassembly_and_delivery_any_order` shows that, whatever the order of arrival and however the blobs
interleave, every blob is delivered exactly once, with its own bytes, and nothing else is delivered.

## What is assumed

Every chunk arrives. The thesis says the same after its proof: a transfer in which one does not is a fault
of the implementation or of the provider. For delivery, every chunk arrives once (the transport delivers
each write once), and the blobs in flight have distinct identifiers.
-/

namespace Thesis.Reassembly

/-- A chunk as the receiver reads it from a slot: its offset in the blob and its payload. -/
structure Chunk (α : Type) where
  off : Nat
  data : List α
  deriving DecidableEq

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

/-! ## Delivery, with several blobs in flight (Algorithm 5.5, lines 8 to 13) -/

section Delivery

/-- Lines 4 to 11 of Algorithm 5.3 as a list. The loop runs at least once, so a blob of no bytes is sent as
one chunk of no bytes. Every other blob is cut as `cut` does. -/
def chunks {α : Type} (cap : Nat) (blob : List α) : List (Chunk α) :=
  if blob.length = 0 then [⟨0, []⟩] else cut cap blob

/-- A chunk as it arrives in a slot, with the two fields of its header that the receiver needs besides
the offset and the length: the blob identifier and the total length of the blob. -/
structure Packet (α : Type) where
  id : Nat
  total : Nat
  chunk : Chunk α
  deriving DecidableEq

/-- What the sender posts for the blob `blob` under the identifier `id`. -/
def packets {α : Type} (cap id : Nat) (blob : List α) : List (Packet α) :=
  (chunks cap blob).map (fun c => ⟨id, blob.length, c⟩)

/-- What the receiver holds. `part id` is the buffer of blob `id` with the number of bytes copied into it
so far; it is `none` before the first chunk of the blob and after its delivery. `ready` is the ready list:
each entry is a blob identifier with the buffer that was delivered, `total` positions long. -/
structure Recv (α : Type) where
  part : Nat → Option (Buffer α × Nat)
  ready : List (Nat × List (Option α))

/-- Before the first arrival. -/
def Recv.init {α : Type} : Recv α := ⟨fun _ => none, []⟩

/-- Lines 8 to 13 of Algorithm 5.5 for one arrival: copy the payload to its offset in the buffer of its
blob, add its length to the count of bytes copied, and deliver the blob when the count has reached the
total. The credit of line 10 belongs to `Channel.lean`. -/
def consume {α : Type} (r : Recv α) (p : Packet α) : Recv α :=
  let cur : Buffer α × Nat := (r.part p.id).getD (fun _ => none, 0)
  let buf := place cur.1 p.chunk
  let got := cur.2 + p.chunk.data.length
  if p.total ≤ got then
    { part := fun i => if i = p.id then none else r.part i
      ready := r.ready ++ [(p.id, (List.range p.total).map buf)] }
  else
    { part := fun i => if i = p.id then some (buf, got) else r.part i
      ready := r.ready }

/-- The receiver after the arrivals of the list, the first of the list first. -/
def receive {α : Type} (ps : List (Packet α)) : Recv α := ps.foldl consume Recv.init

/-! ### The chunks of one blob -/

theorem chunks_consistent {α : Type} (cap : Nat) (blob : List α) : ∀ c, c ∈ chunks cap blob → Consistent blob c := by
  intro c hc
  unfold chunks at hc
  split at hc
  · rename_i h0
    simp at hc
    subst hc
    exact ⟨by simp, by intro j hj; simp at hj⟩
  · exact cut_consistent cap blob c hc

theorem chunks_covers {α : Type} (cap : Nat) (hcap : 0 < cap) (blob : List α) (i : Nat) (hi : i < blob.length) :
    ∃ c, c ∈ chunks cap blob ∧ Covers c i := by
  unfold chunks
  split
  · omega
  · exact cut_covers cap hcap blob i hi

/-- Every chunk that `cutAux` produces begins at or after the offset it was given. -/
theorem cutAux_off_ge {α : Type} (cap fuel : Nat) : ∀ (off : Nat) (data : List α) (c : Chunk α),
    c ∈ cutAux cap fuel off data → off ≤ c.off := by
  induction fuel with
  | zero => intro off data c hc; simp [cutAux] at hc
  | succ fuel ih =>
    intro off data c hc
    unfold cutAux at hc
    split at hc
    · simp at hc
    · rcases List.mem_cons.mp hc with h | h
      · subst h; exact Nat.le_refl _
      · have := ih (off + cap) (data.drop cap) c h
        omega

/-- The chunks of a blob are distinct: their offsets differ. -/
theorem cutAux_nodup {α : Type} (cap : Nat) (hcap : 0 < cap) (fuel : Nat) : ∀ (off : Nat) (data : List α),
    (cutAux cap fuel off data).Nodup := by
  induction fuel with
  | zero => intro off data; simp [cutAux]
  | succ fuel ih =>
    intro off data
    unfold cutAux
    split
    · simp
    · refine List.nodup_cons.mpr ⟨?_, ih (off + cap) (data.drop cap)⟩
      intro hmem
      have := cutAux_off_ge cap fuel (off + cap) (data.drop cap) _ hmem
      dsimp only at this
      omega

/-- The lengths of the chunks add up to the length of the blob. -/
theorem cutAux_sum {α : Type} (cap : Nat) (hcap : 0 < cap) (fuel : Nat) : ∀ (off : Nat) (data : List α),
    data.length ≤ fuel → ((cutAux cap fuel off data).map (fun c => c.data.length)).sum = data.length := by
  induction fuel with
  | zero =>
    intro off data h
    have : data.length = 0 := by omega
    simp [cutAux, this]
  | succ fuel ih =>
    intro off data h
    unfold cutAux
    split
    · rename_i h0
      simp [h0]
    · have hlen : (data.drop cap).length = data.length - cap := by simp
      have := ih (off + cap) (data.drop cap) (by omega)
      simp only [List.map_cons, List.sum_cons, List.length_take, this, hlen]
      omega

/-- Every chunk of a blob that is not empty carries at least one byte. -/
theorem cutAux_pos {α : Type} (cap : Nat) (hcap : 0 < cap) (fuel : Nat) : ∀ (off : Nat) (data : List α) (c : Chunk α),
    c ∈ cutAux cap fuel off data → 0 < c.data.length := by
  induction fuel with
  | zero => intro off data c hc; simp [cutAux] at hc
  | succ fuel ih =>
    intro off data c hc
    unfold cutAux at hc
    split at hc
    · simp at hc
    · rcases List.mem_cons.mp hc with h | h
      · subst h
        simp only [List.length_take]
        omega
      · exact ih (off + cap) (data.drop cap) c h

theorem chunks_nodup {α : Type} (cap : Nat) (hcap : 0 < cap) (blob : List α) : (chunks cap blob).Nodup := by
  unfold chunks
  split
  · simp
  · exact cutAux_nodup cap hcap _ _ _

theorem chunks_sum {α : Type} (cap : Nat) (hcap : 0 < cap) (blob : List α) :
    ((chunks cap blob).map (fun c => c.data.length)).sum = blob.length := by
  unfold chunks
  split
  · rename_i h0
    simp [h0]
  · exact cutAux_sum cap hcap _ _ _ (Nat.le_refl _)

theorem chunks_pos {α : Type} (cap : Nat) (hcap : 0 < cap) (blob : List α) (hne : blob.length ≠ 0) :
    ∀ c, c ∈ chunks cap blob → 0 < c.data.length := by
  intro c hc
  unfold chunks at hc
  split at hc
  · contradiction
  · exact cutAux_pos cap hcap _ _ _ c hc

/-! ### Sums over the members of a list that have arrived -/

/-- The sum of `f` over the members of `P` that are in `D`. -/
def sumIn {β : Type} [DecidableEq β] (f : β → Nat) (P D : List β) : Nat :=
  ((P.filter (fun x => decide (x ∈ D))).map f).sum

theorem sumIn_cons {β : Type} [DecidableEq β] (f : β → Nat) (a : β) (P D : List β) :
    sumIn f (a :: P) D = (if a ∈ D then f a else 0) + sumIn f P D := by
  unfold sumIn
  by_cases h : a ∈ D <;> simp [h]

theorem sumIn_all {β : Type} [DecidableEq β] (f : β → Nat) (P D : List β) (h : ∀ x, x ∈ P → x ∈ D) :
    sumIn f P D = (P.map f).sum := by
  induction P with
  | nil => simp [sumIn]
  | cons a P ih =>
    rw [sumIn_cons, ih (fun x hx => h x (by simp [hx]))]
    simp [h a (by simp)]

theorem sumIn_none {β : Type} [DecidableEq β] (f : β → Nat) (P D : List β) (h : ∀ x, x ∈ P → x ∉ D) :
    sumIn f P D = 0 := by
  induction P with
  | nil => simp [sumIn]
  | cons a P ih =>
    rw [sumIn_cons, ih (fun x hx => h x (by simp [hx]))]
    simp [h a (by simp)]

/-- A member that has not arrived is missing from the sum. -/
theorem sumIn_add_le {β : Type} [DecidableEq β] (f : β → Nat) (P D : List β) (x : β) (hx : x ∈ P)
    (hD : x ∉ D) : sumIn f P D + f x ≤ (P.map f).sum := by
  induction P with
  | nil => simp at hx
  | cons a P ih =>
    rw [sumIn_cons]
    simp only [List.map_cons, List.sum_cons]
    have hle : sumIn f P D ≤ (P.map f).sum := by
      clear ih hx
      induction P with
      | nil => simp [sumIn]
      | cons b P ih2 =>
        rw [sumIn_cons]
        simp only [List.map_cons, List.sum_cons]
        split <;> omega
    rcases List.mem_cons.mp hx with h | h
    · subst h
      simp [hD]
      omega
    · have := ih h
      split <;> omega

theorem sumIn_snoc_of_not_mem {β : Type} [DecidableEq β] (f : β → Nat) (P D : List β) (x : β)
    (hx : x ∉ P) : sumIn f P (D ++ [x]) = sumIn f P D := by
  induction P with
  | nil => simp [sumIn]
  | cons a P ih =>
    have hax : a ≠ x := fun h => hx (by simp [h])
    rw [sumIn_cons, sumIn_cons, ih (fun h => hx (by simp [h]))]
    simp [hax]

/-- One more arrival adds its own term, once. -/
theorem sumIn_snoc {β : Type} [DecidableEq β] (f : β → Nat) (P D : List β) (x : β) (hP : P.Nodup)
    (hx : x ∈ P) (hD : x ∉ D) : sumIn f P (D ++ [x]) = sumIn f P D + f x := by
  induction P with
  | nil => simp at hx
  | cons a P ih =>
    obtain ⟨haP, hP'⟩ := List.nodup_cons.mp hP
    rw [sumIn_cons, sumIn_cons]
    rcases List.mem_cons.mp hx with h | h
    · subst h
      rw [sumIn_snoc_of_not_mem f P D x haP]
      simp [hD]
      omega
    · have hax : a ≠ x := fun e => haP (e ▸ h)
      rw [ih hP' h]
      simp [hax]
      omega

/-! ### The packets of one blob -/

theorem mem_packets {α : Type} (cap id : Nat) (blob : List α) (p : Packet α) :
    p ∈ packets cap id blob ↔ p.id = id ∧ p.total = blob.length ∧ p.chunk ∈ chunks cap blob := by
  unfold packets
  constructor
  · intro h
    obtain ⟨c, hc, rfl⟩ := List.mem_map.mp h
    exact ⟨rfl, rfl, hc⟩
  · rintro ⟨h1, h2, h3⟩
    refine List.mem_map.mpr ⟨p.chunk, h3, ?_⟩
    cases p
    simp_all

theorem packets_nodup {α : Type} (cap : Nat) (hcap : 0 < cap) (id : Nat) (blob : List α) :
    (packets cap id blob).Nodup := by
  unfold packets
  refine List.pairwise_map.mpr ?_
  refine List.Pairwise.imp ?_ (chunks_nodup cap hcap blob)
  intro a b hab h
  exact hab (by injection h)

theorem packets_sum {α : Type} (cap : Nat) (hcap : 0 < cap) (id : Nat) (blob : List α) :
    ((packets cap id blob).map (fun p => p.chunk.data.length)).sum = blob.length := by
  unfold packets
  rw [List.map_map]
  exact chunks_sum cap hcap blob

/-! ### The receiver -/

theorem place_covered {α : Type} (blob : List α) (buf : Buffer α) (c : Chunk α) (hc : Consistent blob c)
    (i : Nat) (hi : Covers c i) : place buf c i = blob[i]? := by
  have hi' : c.off ≤ i ∧ i < c.off + c.data.length := hi
  unfold place
  simp only [hi', and_self, ↓reduceIte]
  have := hc.2 (i - c.off) (by omega)
  rw [this]
  congr 1
  omega

theorem place_not_covered {α : Type} (buf : Buffer α) (c : Chunk α) (i : Nat) (hi : ¬ Covers c i) :
    place buf c i = buf i := by
  have hi' : ¬ (c.off ≤ i ∧ i < c.off + c.data.length) := hi
  unfold place
  simp only [hi', ↓reduceIte]

/-- A buffer that holds the blob at every offset gives the blob when it is read out. -/
theorem range_map_eq {α : Type} (blob : List α) (buf : Buffer α) (h : ∀ i, i < blob.length → buf i = blob[i]?) :
    (List.range blob.length).map buf = blob.map some := by
  apply List.ext_getElem
  · simp
  · intro i h1 h2
    simp only [List.length_map, List.length_range] at h1
    simp [h i h1, List.getElem?_eq_getElem h1]

/-- Every packet of blob `b` is among the arrivals `D`. -/
def AllArrived {α : Type} (cap : Nat) (D : List (Packet α)) (b : Nat × List α) : Prop :=
  ∀ p, p ∈ packets cap b.1 b.2 → p ∈ D

/-- The bytes of blob `b` that have arrived: the sum of the lengths of its packets among `D`. -/
def gotLen {α : Type} [DecidableEq α] (cap : Nat) (D : List (Packet α)) (b : Nat × List α) : Nat :=
  sumIn (fun p : Packet α => p.chunk.data.length) (packets cap b.1 b.2) D

/-- What the induction over the arrivals carries. `blobs` are the blobs in flight, each with its
identifier, `D` the packets that have arrived, and `r` the state of the receiver. -/
structure Good {α : Type} [DecidableEq α] (cap : Nat) (blobs : List (Nat × List α)) (D : List (Packet α))
    (r : Recv α) : Prop where
  /-- the ready list holds only blobs that were sent -/
  known : ∀ e, e ∈ r.ready → ∃ b, b ∈ blobs ∧ e.1 = b.1
  /-- a blob whose packets have all arrived is in the ready list once, with its bytes -/
  delivered : ∀ b, b ∈ blobs → AllArrived cap D b →
    r.part b.1 = none ∧ r.ready.filter (fun e => decide (e.1 = b.1)) = [(b.1, b.2.map some)]
  /-- a blob with a packet still missing is not in the ready list -/
  notYet : ∀ b, b ∈ blobs → ¬ AllArrived cap D b → r.ready.filter (fun e => decide (e.1 = b.1)) = []
  /-- a blob of which nothing has arrived has no buffer -/
  untouched : ∀ b, b ∈ blobs → (∀ p, p ∈ packets cap b.1 b.2 → p ∉ D) → r.part b.1 = none
  /-- a blob that has begun to arrive has a buffer that is correct wherever a packet has been copied, with
  the count of the bytes that have arrived -/
  inProgress : ∀ b, b ∈ blobs → ¬ AllArrived cap D b → (∃ p, p ∈ packets cap b.1 b.2 ∧ p ∈ D) →
    ∃ buf, r.part b.1 = some (buf, gotLen cap D b) ∧ (∀ i, buf i = none ∨ buf i = b.2[i]?) ∧
      (∀ p, p ∈ packets cap b.1 b.2 → p ∈ D → ∀ i, Covers p.chunk i → buf i = b.2[i]?)

/-- The identifiers of the blobs in flight are distinct. -/
def DistinctIds {α : Type} (blobs : List (Nat × List α)) : Prop :=
  ∀ b, b ∈ blobs → ∀ b', b' ∈ blobs → b.1 = b'.1 → b = b'

/-- Every blob is sent as at least one packet. -/
theorem exists_packet {α : Type} (cap : Nat) (hcap : 0 < cap) (id : Nat) (blob : List α) :
    ∃ p, p ∈ packets cap id blob := by
  by_cases h0 : blob.length = 0
  · exact ⟨⟨id, blob.length, ⟨0, []⟩⟩, (mem_packets cap id blob _).mpr ⟨rfl, rfl, by simp [chunks, h0]⟩⟩
  · obtain ⟨c, hc, _⟩ := chunks_covers cap hcap blob 0 (by omega)
    exact ⟨⟨id, blob.length, c⟩, (mem_packets cap id blob _).mpr ⟨rfl, rfl, hc⟩⟩

/-- A blob of no bytes is sent as one packet. -/
theorem packets_of_empty {α : Type} (cap id : Nat) (blob : List α) (h0 : blob.length = 0) (x y : Packet α)
    (hx : x ∈ packets cap id blob) (hy : y ∈ packets cap id blob) : x = y := by
  unfold packets chunks at hx hy
  simp only [h0, ↓reduceIte, List.map_cons, List.map_nil, List.mem_singleton] at hx hy
  rw [hx, hy]

/-- The count of line 11 reaches the total exactly when the last packet of the blob arrives. -/
theorem total_le_iff {α : Type} [DecidableEq α] (cap : Nat) (hcap : 0 < cap) (D : List (Packet α))
    (b : Nat × List α) (p : Packet α) (hp : p ∈ packets cap b.1 b.2) (hpD : p ∉ D) :
    p.total ≤ gotLen cap D b + p.chunk.data.length ↔ AllArrived cap (D ++ [p]) b := by
  obtain ⟨_, hptot, _⟩ := (mem_packets cap b.1 b.2 p).mp hp
  have hgot : gotLen cap (D ++ [p]) b = gotLen cap D b + p.chunk.data.length :=
    sumIn_snoc _ _ _ _ (packets_nodup cap hcap b.1 b.2) hp hpD
  have hsum := packets_sum cap hcap b.1 b.2
  constructor
  · intro hle
    apply Classical.byContradiction
    intro hnot
    obtain ⟨x, hx⟩ := Classical.not_forall.mp hnot
    obtain ⟨hxP, hxD⟩ := Classical.not_imp.mp hx
    have hadd := sumIn_add_le (fun q : Packet α => q.chunk.data.length) (packets cap b.1 b.2) (D ++ [p]) x hxP hxD
    have hgot' : sumIn (fun q : Packet α => q.chunk.data.length) (packets cap b.1 b.2) (D ++ [p])
        = gotLen cap D b + p.chunk.data.length := hgot
    rw [hgot', hsum] at hadd
    by_cases h0 : b.2.length = 0
    · exact hxD (by rw [packets_of_empty cap b.1 b.2 h0 x p hxP hp]; simp)
    · have hpos := chunks_pos cap hcap b.2 h0 x.chunk ((mem_packets cap b.1 b.2 x).mp hxP).2.2
      omega
  · intro hall
    have h := sumIn_all (fun q : Packet α => q.chunk.data.length) (packets cap b.1 b.2) (D ++ [p]) hall
    have hgot' : sumIn (fun q : Packet α => q.chunk.data.length) (packets cap b.1 b.2) (D ++ [p])
        = gotLen cap D b + p.chunk.data.length := hgot
    rw [hgot', hsum] at h
    omega

/-- The buffer and the count that line 8 of Algorithm 5.5 finds for a blob that is not yet complete. -/
theorem Good.current {α : Type} [DecidableEq α] {cap : Nat} {blobs : List (Nat × List α)}
    {D : List (Packet α)} {r : Recv α} (g : Good cap blobs D r) (b : Nat × List α) (hb : b ∈ blobs)
    (hnot : ¬ AllArrived cap D b) :
    ∃ buf, (r.part b.1).getD (fun _ => none, 0) = (buf, gotLen cap D b) ∧
      (∀ i, buf i = none ∨ buf i = b.2[i]?) ∧
      (∀ q, q ∈ packets cap b.1 b.2 → q ∈ D → ∀ i, Covers q.chunk i → buf i = b.2[i]?) := by
  by_cases hany : ∃ q, q ∈ packets cap b.1 b.2 ∧ q ∈ D
  · obtain ⟨buf, h1, h2, h3⟩ := g.inProgress b hb hnot hany
    exact ⟨buf, by rw [h1]; rfl, h2, h3⟩
  · have hnone : ∀ q, q ∈ packets cap b.1 b.2 → q ∉ D := fun q hq hD => hany ⟨q, hq, hD⟩
    refine ⟨fun _ => none, ?_, fun _ => Or.inl rfl, fun q hq hD => absurd hD (hnone q hq)⟩
    rw [g.untouched b hb hnone]
    unfold gotLen
    rw [sumIn_none _ _ _ hnone]
    rfl

/-- `consume` with the buffer and the count of the blob written out. -/
theorem consume_eq {α : Type} (r : Recv α) (p : Packet α) (buf : Buffer α) (n : Nat)
    (h : (r.part p.id).getD (fun _ => none, 0) = (buf, n)) :
    consume r p =
      if p.total ≤ n + p.chunk.data.length then
        { part := fun i => if i = p.id then none else r.part i
          ready := r.ready ++ [(p.id, (List.range p.total).map (place buf p.chunk))] }
      else
        { part := fun i => if i = p.id then some (place buf p.chunk, n + p.chunk.data.length) else r.part i
          ready := r.ready } := by
  unfold consume
  simp only [h]

theorem filter_snoc_same {β : Type} (l : List (Nat × β)) (e : Nat × β) (k : Nat) (h : e.1 = k) :
    (l ++ [e]).filter (fun x => decide (x.1 = k)) = l.filter (fun x => decide (x.1 = k)) ++ [e] := by
  simp [List.filter_append, h]

theorem filter_snoc_other {β : Type} (l : List (Nat × β)) (e : Nat × β) (k : Nat) (h : e.1 ≠ k) :
    (l ++ [e]).filter (fun x => decide (x.1 = k)) = l.filter (fun x => decide (x.1 = k)) := by
  simp [List.filter_append, h]

/-- One arrival keeps what the induction carries. The packet belongs to a blob in flight and has not
arrived before. -/
theorem consume_good {α : Type} [DecidableEq α] (cap : Nat) (hcap : 0 < cap) (blobs : List (Nat × List α))
    (hids : DistinctIds blobs) (D : List (Packet α)) (r : Recv α) (g : Good cap blobs D r)
    (b0 : Nat × List α) (hb0 : b0 ∈ blobs) (p : Packet α) (hp : p ∈ packets cap b0.1 b0.2) (hpD : p ∉ D) :
    Good cap blobs (D ++ [p]) (consume r p) := by
  obtain ⟨hpid, hptot, hpchunk⟩ := (mem_packets cap b0.1 b0.2 p).mp hp
  have hnot : ¬ AllArrived cap D b0 := fun h => hpD (h p hp)
  obtain ⟨buf, hcur, hagree, hcov⟩ := g.current b0 hb0 hnot
  have hcons : Consistent b0.2 p.chunk := chunks_consistent cap b0.2 p.chunk hpchunk
  have hgot : gotLen cap (D ++ [p]) b0 = gotLen cap D b0 + p.chunk.data.length :=
    sumIn_snoc _ _ _ _ (packets_nodup cap hcap b0.1 b0.2) hp hpD
  -- the buffer of the blob after this arrival
  have hagree' : ∀ i, place buf p.chunk i = none ∨ place buf p.chunk i = b0.2[i]? :=
    place_agree b0.2 buf p.chunk hcons hagree
  have hcov' : ∀ q, q ∈ packets cap b0.1 b0.2 → q ∈ D ++ [p] → ∀ i, Covers q.chunk i →
      place buf p.chunk i = b0.2[i]? := by
    intro q hq hqD i hi
    by_cases hpi : Covers p.chunk i
    · exact place_covered b0.2 buf p.chunk hcons i hpi
    · rw [place_not_covered buf p.chunk i hpi]
      rcases List.mem_append.mp hqD with h | h
      · exact hcov q hq h i hi
      · have hqp : q = p := by simpa using h
        subst hqp
        exact absurd hi hpi
  -- the other blobs are not touched
  have hother : ∀ b : Nat × List α, b.1 ≠ b0.1 → p ∉ packets cap b.1 b.2 := by
    intro b hne hmem
    have h1 := ((mem_packets cap b.1 b.2 p).mp hmem).1
    exact hne (h1.symm.trans hpid)
  have hmem_other : ∀ b : Nat × List α, b.1 ≠ b0.1 → ∀ q, q ∈ packets cap b.1 b.2 → q ∈ D ++ [p] → q ∈ D := by
    intro b hne q hq hqD
    rcases List.mem_append.mp hqD with h | h
    · exact h
    · have hqp : q = p := by simpa using h
      subst hqp
      exact absurd hq (hother b hne)
  have hall_other : ∀ b : Nat × List α, b.1 ≠ b0.1 → (AllArrived cap (D ++ [p]) b ↔ AllArrived cap D b) := by
    intro b hne
    constructor
    · intro h q hq
      exact hmem_other b hne q hq (h q hq)
    · intro h q hq
      exact List.mem_append.mpr (Or.inl (h q hq))
  have hgot_other : ∀ b : Nat × List α, b.1 ≠ b0.1 → gotLen cap (D ++ [p]) b = gotLen cap D b := by
    intro b hne
    exact sumIn_snoc_of_not_mem _ _ _ _ (hother b hne)
  have hmono : ∀ b : Nat × List α, AllArrived cap D b → AllArrived cap (D ++ [p]) b :=
    fun b h q hq => List.mem_append.mpr (Or.inl (h q hq))
  have hkey := total_le_iff cap hcap D b0 p hp hpD
  have hcur' : (r.part p.id).getD (fun _ => none, 0) = (buf, gotLen cap D b0) := by rw [hpid]; exact hcur
  rw [consume_eq r p buf _ hcur']
  by_cases hd : p.total ≤ gotLen cap D b0 + p.chunk.data.length
  · -- this arrival completes the blob
    have hall0 : AllArrived cap (D ++ [p]) b0 := hkey.mp hd
    have hbytes : (List.range p.total).map (place buf p.chunk) = b0.2.map some := by
      rw [hptot]
      apply range_map_eq
      intro i hi
      obtain ⟨c, hc, hci⟩ := chunks_covers cap hcap b0.2 i hi
      have hq : (⟨b0.1, b0.2.length, c⟩ : Packet α) ∈ packets cap b0.1 b0.2 :=
        (mem_packets cap b0.1 b0.2 _).mpr ⟨rfl, rfl, hc⟩
      exact hcov' _ hq (hall0 _ hq) i hci
    simp only [hd, ↓reduceIte]
    refine ⟨?_, ?_, ?_, ?_, ?_⟩
    · intro e he
      rcases List.mem_append.mp he with h | h
      · exact g.known e h
      · have : e = (p.id, (List.range p.total).map (place buf p.chunk)) := by simpa using h
        exact ⟨b0, hb0, by rw [this]; exact hpid⟩
    · intro b hb hall
      by_cases hbe : b.1 = b0.1
      · have hbb : b = b0 := hids b hb b0 hb0 hbe
        subst hbb
        refine ⟨by simp [hpid], ?_⟩
        rw [filter_snoc_same _ _ _ hpid, g.notYet b hb hnot, hbytes, hpid]
        rfl
      · have hpne : b.1 ≠ p.id := fun h => hbe (h.trans hpid)
        obtain ⟨h1, h2⟩ := g.delivered b hb ((hall_other b hbe).mp hall)
        refine ⟨by simp [hpne, h1], ?_⟩
        rw [filter_snoc_other _ _ _ (fun h => hpne h.symm), h2]
    · intro b hb hnall
      have hbe : b.1 ≠ b0.1 := by
        intro hbe
        have hbb : b = b0 := hids b hb b0 hb0 hbe
        subst hbb
        exact hnall hall0
      have hpne : b.1 ≠ p.id := fun h => hbe (h.trans hpid)
      rw [filter_snoc_other _ _ _ (fun h => hpne h.symm)]
      exact g.notYet b hb (fun h => hnall (hmono b h))
    · intro b hb hnone
      have hbe : b.1 ≠ b0.1 := by
        intro hbe
        have hbb : b = b0 := hids b hb b0 hb0 hbe
        subst hbb
        exact hnone p hp (by simp)
      have hpne : b.1 ≠ p.id := fun h => hbe (h.trans hpid)
      have := g.untouched b hb (fun q hq hD => hnone q hq (List.mem_append.mpr (Or.inl hD)))
      simp [hpne, this]
    · intro b hb hnall hsome
      have hbe : b.1 ≠ b0.1 := by
        intro hbe
        have hbb : b = b0 := hids b hb b0 hb0 hbe
        subst hbb
        exact hnall hall0
      have hpne : b.1 ≠ p.id := fun h => hbe (h.trans hpid)
      obtain ⟨q, hq, hqD⟩ := hsome
      obtain ⟨bufb, h1, h2, h3⟩ := g.inProgress b hb (fun h => hnall (hmono b h))
        ⟨q, hq, hmem_other b hbe q hq hqD⟩
      refine ⟨bufb, ?_, h2, fun q' hq' hq'D => h3 q' hq' (hmem_other b hbe q' hq' hq'D)⟩
      rw [hgot_other b hbe]
      simp [hpne, h1]
  · -- the blob is still incomplete
    have hnall0 : ¬ AllArrived cap (D ++ [p]) b0 := fun h => hd (hkey.mpr h)
    simp only [hd, ↓reduceIte]
    refine ⟨g.known, ?_, ?_, ?_, ?_⟩
    · intro b hb hall
      have hbe : b.1 ≠ b0.1 := by
        intro hbe
        have hbb : b = b0 := hids b hb b0 hb0 hbe
        subst hbb
        exact hnall0 hall
      have hpne : b.1 ≠ p.id := fun h => hbe (h.trans hpid)
      obtain ⟨h1, h2⟩ := g.delivered b hb ((hall_other b hbe).mp hall)
      exact ⟨by simp [hpne, h1], h2⟩
    · intro b hb hnall
      exact g.notYet b hb (fun h => hnall (hmono b h))
    · intro b hb hnone
      have hbe : b.1 ≠ b0.1 := by
        intro hbe
        have hbb : b = b0 := hids b hb b0 hb0 hbe
        subst hbb
        exact hnone p hp (by simp)
      have hpne : b.1 ≠ p.id := fun h => hbe (h.trans hpid)
      have := g.untouched b hb (fun q hq hD => hnone q hq (List.mem_append.mpr (Or.inl hD)))
      simp [hpne, this]
    · intro b hb hnall hsome
      by_cases hbe : b.1 = b0.1
      · have hbb : b = b0 := hids b hb b0 hb0 hbe
        subst hbb
        refine ⟨place buf p.chunk, ?_, hagree', hcov'⟩
        rw [hgot]
        simp [hpid]
      · have hpne : b.1 ≠ p.id := fun h => hbe (h.trans hpid)
        obtain ⟨q, hq, hqD⟩ := hsome
        obtain ⟨bufb, h1, h2, h3⟩ := g.inProgress b hb (fun h => hnall (hmono b h))
          ⟨q, hq, hmem_other b hbe q hq hqD⟩
        refine ⟨bufb, ?_, h2, fun q' hq' hq'D => h3 q' hq' (hmem_other b hbe q' hq' hq'D)⟩
        rw [hgot_other b hbe]
        simp [hpne, h1]

/-- Before the first arrival. -/
theorem init_good {α : Type} [DecidableEq α] (cap : Nat) (hcap : 0 < cap) (blobs : List (Nat × List α)) :
    Good cap blobs [] (Recv.init : Recv α) := by
  refine ⟨?_, ?_, ?_, ?_, ?_⟩
  · intro e he
    simp [Recv.init] at he
  · intro b _ hall
    obtain ⟨p, hp⟩ := exists_packet cap hcap b.1 b.2
    have := hall p hp
    simp at this
  · intro b _ _
    simp [Recv.init]
  · intro b _ _
    rfl
  · intro b _ _ hsome
    obtain ⟨q, _, hq⟩ := hsome
    simp at hq

/-- The arrivals of a list, one after the other. -/
theorem foldl_good {α : Type} [DecidableEq α] (cap : Nat) (hcap : 0 < cap) (blobs : List (Nat × List α))
    (hids : DistinctIds blobs) : ∀ (rest D : List (Packet α)) (r : Recv α), Good cap blobs D r →
      (D ++ rest).Nodup → (∀ p, p ∈ rest → ∃ b, b ∈ blobs ∧ p ∈ packets cap b.1 b.2) →
      Good cap blobs (D ++ rest) (rest.foldl consume r) := by
  intro rest
  induction rest with
  | nil =>
    intro D r g _ _
    simpa using g
  | cons p rest ih =>
    intro D r g hnd hsent
    obtain ⟨b0, hb0, hp⟩ := hsent p (by simp)
    have hpD : p ∉ D := by
      intro h
      exact (List.nodup_append.mp hnd).2.2 p h p (by simp) rfl
    have g' := consume_good cap hcap blobs hids D r g b0 hb0 p hp hpD
    have hnd' : ((D ++ [p]) ++ rest).Nodup := by simpa [List.append_assoc] using hnd
    have := ih (D ++ [p]) (consume r p) g' hnd' (fun q hq => hsent q (by simp [hq]))
    simpa [List.append_assoc] using this

/-- The state of the receiver after any arrivals `ps`: packets of the blobs in flight, each at most once,
in any order. -/
theorem receive_good {α : Type} [DecidableEq α] (cap : Nat) (hcap : 0 < cap) (blobs : List (Nat × List α))
    (hids : DistinctIds blobs) (ps : List (Packet α)) (hnodup : ps.Nodup)
    (hsent : ∀ p, p ∈ ps → ∃ b, b ∈ blobs ∧ p ∈ packets cap b.1 b.2) :
    Good cap blobs ps (receive ps) := by
  have := foldl_good cap hcap blobs hids ps [] Recv.init (init_good cap hcap blobs) (by simpa using hnodup) hsent
  simpa [receive] using this

/-! ### The proposition, with the delivery

`ps` is what has arrived so far, in the order of arrival: packets of the blobs in flight, each at most once.
The order is not restricted in any way, so packets of several blobs may be interleaved and the packets of
one blob may arrive in any order. -/

/-- **Proposition 5.3, the delivery.** A blob whose packets have all arrived is in the ready list exactly
once, with its bytes. -/
theorem blob_delivered_once {α : Type} [DecidableEq α] (cap : Nat) (hcap : 0 < cap) (blobs : List (Nat × List α))
    (hids : DistinctIds blobs) (ps : List (Packet α)) (hnodup : ps.Nodup)
    (hsent : ∀ p, p ∈ ps → ∃ b, b ∈ blobs ∧ p ∈ packets cap b.1 b.2)
    (b : Nat × List α) (hb : b ∈ blobs) (hall : AllArrived cap ps b) :
    (receive ps).ready.filter (fun e => decide (e.1 = b.1)) = [(b.1, b.2.map some)] :=
  ((receive_good cap hcap blobs hids ps hnodup hsent).delivered b hb hall).2

/-- **Proposition 5.3, the delivery.** A blob of which a packet is still missing is not in the ready list:
the count of bytes reaches the total only with the last packet. -/
theorem blob_not_delivered_early {α : Type} [DecidableEq α] (cap : Nat) (hcap : 0 < cap)
    (blobs : List (Nat × List α)) (hids : DistinctIds blobs) (ps : List (Packet α)) (hnodup : ps.Nodup)
    (hsent : ∀ p, p ∈ ps → ∃ b, b ∈ blobs ∧ p ∈ packets cap b.1 b.2)
    (b : Nat × List α) (hb : b ∈ blobs) (hmissing : ¬ AllArrived cap ps b) :
    (receive ps).ready.filter (fun e => decide (e.1 = b.1)) = [] :=
  (receive_good cap hcap blobs hids ps hnodup hsent).notYet b hb hmissing

/-- Nothing else is delivered: every entry of the ready list is a blob that was sent, with its bytes. -/
theorem only_sent_blobs_delivered {α : Type} [DecidableEq α] (cap : Nat) (hcap : 0 < cap)
    (blobs : List (Nat × List α)) (hids : DistinctIds blobs) (ps : List (Packet α)) (hnodup : ps.Nodup)
    (hsent : ∀ p, p ∈ ps → ∃ b, b ∈ blobs ∧ p ∈ packets cap b.1 b.2)
    (e : Nat × List (Option α)) (he : e ∈ (receive ps).ready) :
    ∃ b, b ∈ blobs ∧ e = (b.1, b.2.map some) := by
  have g := receive_good cap hcap blobs hids ps hnodup hsent
  obtain ⟨b, hb, heb⟩ := g.known e he
  refine ⟨b, hb, ?_⟩
  have hmem : e ∈ (receive ps).ready.filter (fun e => decide (e.1 = b.1)) := by
    simp [List.mem_filter, he, heb]
  by_cases hall : AllArrived cap ps b
  · rw [(g.delivered b hb hall).2] at hmem
    simpa using hmem
  · rw [g.notYet b hb hall] at hmem
    simp at hmem

/-- **Proposition 5.3.** Several blobs with distinct identifiers are in flight. Their packets arrive in any
order, each once (`ps` is any arrangement of all the packets sent). Then the receiver delivers every blob
exactly once, each with its own bytes, and delivers nothing else. -/
theorem reassembly_and_delivery_any_order {α : Type} [DecidableEq α] (cap : Nat) (hcap : 0 < cap)
    (blobs : List (Nat × List α)) (hids : DistinctIds blobs) (ps : List (Packet α)) (hnodup : ps.Nodup)
    (hsent : ∀ p, p ∈ ps → ∃ b, b ∈ blobs ∧ p ∈ packets cap b.1 b.2)
    (harrived : ∀ b, b ∈ blobs → ∀ p, p ∈ packets cap b.1 b.2 → p ∈ ps) :
    (∀ b, b ∈ blobs → (receive ps).ready.filter (fun e => decide (e.1 = b.1)) = [(b.1, b.2.map some)]) ∧
    (∀ e, e ∈ (receive ps).ready → ∃ b, b ∈ blobs ∧ e = (b.1, b.2.map some)) :=
  ⟨fun b hb => blob_delivered_once cap hcap blobs hids ps hnodup hsent b hb (harrived b hb),
   fun e he => only_sent_blobs_delivered cap hcap blobs hids ps hnodup hsent e he⟩

/-- A check of the model: three blobs in chunks of two bytes, one of them of no bytes, with their packets
interleaved and out of order. Blob 9 is delivered first, then blob 8, then blob 7. -/
example :
    (receive [⟨7, 3, ⟨2, [12]⟩⟩, ⟨9, 0, ⟨0, []⟩⟩, ⟨8, 4, ⟨2, [22, 23]⟩⟩, ⟨8, 4, ⟨0, [20, 21]⟩⟩,
        ⟨7, 3, ⟨0, [10, 11]⟩⟩]).ready
      = [(9, []), (8, [some 20, some 21, some 22, some 23]), (7, [some 10, some 11, some 12])] := by decide

/-- The same packets are what the sender posts for these blobs. -/
example : packets 2 7 [10, 11, 12] = [⟨7, 3, ⟨0, [10, 11]⟩⟩, ⟨7, 3, ⟨2, [12]⟩⟩] ∧
    packets 2 9 ([] : List Nat) = [⟨9, 0, ⟨0, []⟩⟩] := by decide


end Delivery

end Thesis.Reassembly
