/-!
# Propositions 6.4, 6.5 and 6.6: the rule tree

Thesis, Section 6.3 and Algorithm 6.2.

* Proposition 6.4: "each field holds the value given by the first rule, in sorted order, that was evaluated,
  whose condition held, and whose action names that field. If there is no such rule, the field holds its
  default."
* Proposition 6.5: "The decision is the same as if every node of every rule were evaluated": an and node
  may stop at its first false child and an or node at its first true child, and evaluation may stop once
  both fields are set.
* Proposition 6.6: "One decision costs time proportional to the total number of nodes in the policy."

## The model

* A decision has the two fields of the thesis, the route and whether to compress. A field is `none` while
  it is unset.
* A condition is a tree with leaves of any type `L` and the inner nodes and, or and not. The and and or
  nodes are binary; a node with more children is a chain of binary nodes.
* `ask l d` is the value of leaf `l` for the transfer and the system state at hand and for the decision
  so far `d`. A leaf may read the decision so far, as the rule of priority 60 of the default policy does.
* The rules are in sorted order (sorting is done when the policy is loaded). A rule has a condition, the
  values its action names for each field (`none` for a field it does not name), and the mark "final".
* `run` is the loop of Algorithm 6.2 with both kinds of early stop, `runFull` evaluates every node of
  every rule, and `finish` is line 10, the defaults.

## What is assumed

`ask` is a function: a leaf has one value during one decision. For a leaf that calls a classifier which
updates its history, this is what the engine provides by calling each named classifier at most once per
decision and reusing the answer. That memo table is not modeled here.
-/

namespace Thesis.RuleTree

inductive Route where
  | hot
  | cold
  | storage
  deriving DecidableEq, Repr

/-- The decision so far. -/
structure Decision where
  route : Option Route
  compress : Option Bool
  deriving DecidableEq, Repr

/-- Line 1 of Algorithm 6.2. -/
def Decision.empty : Decision := ⟨none, none⟩

/-- The first of two optional values that is set. -/
def first {α : Type} : Option α → Option α → Option α
  | some x, _ => some x
  | none, b => b

theorem first_assoc {α : Type} (a b c : Option α) : first (first a b) c = first a (first b c) := by
  cases a <;> rfl

/-- A condition. -/
inductive Cond (L : Type) where
  | leaf : L → Cond L
  | not : Cond L → Cond L
  | and : Cond L → Cond L → Cond L
  | or : Cond L → Cond L → Cond L

/-- The cost of evaluating every node once: `w l` for leaf `l` (a comparison costs a constant, a
membership test the length of its list) and one for an inner node. -/
def Cond.size {L : Type} (w : L → Nat) : Cond L → Nat
  | .leaf l => w l
  | .not c => c.size w + 1
  | .and a b => a.size w + b.size w + 1
  | .or a b => a.size w + b.size w + 1

/-- The value of a condition when every node is evaluated. -/
def Cond.evalFull {L : Type} (ask : L → Decision → Bool) (d : Decision) : Cond L → Bool
  | .leaf l => ask l d
  | .not c => !(c.evalFull ask d)
  | .and a b => a.evalFull ask d && b.evalFull ask d
  | .or a b => a.evalFull ask d || b.evalFull ask d

/-- The value of a condition with early stop, and the cost of the nodes that were evaluated. -/
def Cond.evalLazy {L : Type} (ask : L → Decision → Bool) (w : L → Nat) (d : Decision) : Cond L → Bool × Nat
  | .leaf l => (ask l d, w l)
  | .not c => (!(c.evalLazy ask w d).1, (c.evalLazy ask w d).2 + 1)
  | .and a b =>
    if (a.evalLazy ask w d).1 then
      ((b.evalLazy ask w d).1, (a.evalLazy ask w d).2 + (b.evalLazy ask w d).2 + 1)
    else (false, (a.evalLazy ask w d).2 + 1)
  | .or a b =>
    if (a.evalLazy ask w d).1 then (true, (a.evalLazy ask w d).2 + 1)
    else ((b.evalLazy ask w d).1, (a.evalLazy ask w d).2 + (b.evalLazy ask w d).2 + 1)

/-- **Proposition 6.5, inside a condition.** Stopping an and node at its first false child and an or node
at its first true child gives the value that evaluating every node gives. -/
theorem evalLazy_value {L : Type} (ask : L → Decision → Bool) (w : L → Nat) (d : Decision) (c : Cond L) :
    (c.evalLazy ask w d).1 = c.evalFull ask d := by
  induction c with
  | leaf l => rfl
  | not c ih => simp [Cond.evalLazy, Cond.evalFull, ih]
  | and a b iha ihb =>
    simp only [Cond.evalLazy, Cond.evalFull]
    split
    · rename_i h
      rw [← iha, h, ← ihb]
      simp
    · rename_i h
      rw [← iha]
      simp at h
      simp [h]
  | or a b iha ihb =>
    simp only [Cond.evalLazy, Cond.evalFull]
    split
    · rename_i h
      rw [← iha, h]
      simp
    · rename_i h
      rw [← iha, ← ihb]
      simp at h
      simp [h]

/-- **Proposition 6.6, for one condition.** The evaluation costs at most the size of the condition: each
node is evaluated at most once. -/
theorem evalLazy_cost {L : Type} (ask : L → Decision → Bool) (w : L → Nat) (d : Decision) (c : Cond L) :
    (c.evalLazy ask w d).2 ≤ c.size w := by
  induction c with
  | leaf l => simp [Cond.evalLazy, Cond.size]
  | not c ih => simp [Cond.evalLazy, Cond.size, ih]
  | and a b iha ihb =>
    simp only [Cond.evalLazy, Cond.size]
    split <;> simp <;> omega
  | or a b iha ihb =>
    simp only [Cond.evalLazy, Cond.size]
    split <;> simp <;> omega

/-- A rule of the policy. `route` and `compress` are the values its action names. -/
structure Rule (L : Type) where
  cond : Cond L
  route : Option Route
  compress : Option Bool
  final : Bool

/-- Line 4 of Algorithm 6.2: set each field the rule names, if that field is still unset. -/
def setFields {L : Type} (r : Rule L) (d : Decision) : Decision :=
  ⟨first d.route r.route, first d.compress r.compress⟩

/-- Both fields are set. -/
def bothSet (d : Decision) : Bool := d.route.isSome && d.compress.isSome

/-- Lines 2 to 9 of Algorithm 6.2, with both kinds of early stop. -/
def run {L : Type} (ask : L → Decision → Bool) (w : L → Nat) : List (Rule L) → Decision → Decision
  | [], d => d
  | r :: rest, d =>
    if (r.cond.evalLazy ask w d).1 then
      if r.final || bothSet (setFields r d) then setFields r d else run ask w rest (setFields r d)
    else run ask w rest d

/-- The same loop when every node of every rule is evaluated. Only a matching rule that is marked final
ends it, because that mark is part of the policy and not a shortcut. -/
def runFull {L : Type} (ask : L → Decision → Bool) : List (Rule L) → Decision → Decision
  | [], d => d
  | r :: rest, d =>
    if r.cond.evalFull ask d then
      if r.final then setFields r d else runFull ask rest (setFields r d)
    else runFull ask rest d

/-- Line 10 of Algorithm 6.2: route cold and no compression for a field that is still unset. -/
def finish (d : Decision) : Route × Bool := (d.route.getD Route.cold, d.compress.getD false)

/-- A rule changes nothing once both fields are set. -/
theorem setFields_of_bothSet {L : Type} (r : Rule L) (d : Decision) (h : bothSet d = true) :
    setFields r d = d := by
  obtain ⟨route, compress⟩ := d
  cases route <;> cases compress <;> simp [bothSet] at h <;> rfl

theorem runFull_of_bothSet {L : Type} (ask : L → Decision → Bool) (rules : List (Rule L)) (d : Decision)
    (h : bothSet d = true) : runFull ask rules d = d := by
  induction rules with
  | nil => rfl
  | cons r rest ih =>
    simp only [runFull]
    split
    · rw [setFields_of_bothSet r d h]
      split
      · rfl
      · exact ih
    · exact ih

/-- **Proposition 6.5.** The loop with early stop inside the conditions and across the rules gives the
decision that evaluating every node of every rule gives. -/
theorem run_eq_runFull {L : Type} (ask : L → Decision → Bool) (w : L → Nat) (rules : List (Rule L))
    (d : Decision) : run ask w rules d = runFull ask rules d := by
  induction rules generalizing d with
  | nil => rfl
  | cons r rest ih =>
    simp only [run, runFull, evalLazy_value]
    split
    · by_cases hf : r.final = true
      · simp [hf]
      · by_cases hb : bothSet (setFields r d) = true
        · simp [hf, hb, runFull_of_bothSet ask rest _ hb]
        · simp [hf, hb, ih]
    · exact ih d

/-- The rules that were evaluated and whose condition held, in the order of the loop. -/
def matched {L : Type} (ask : L → Decision → Bool) (w : L → Nat) : List (Rule L) → Decision → List (Rule L)
  | [], _ => []
  | r :: rest, d =>
    if (r.cond.evalLazy ask w d).1 then
      if r.final || bothSet (setFields r d) then [r] else r :: matched ask w rest (setFields r d)
    else matched ask w rest d

/-- The value that the first rule of a list names for a field, if any rule names one. -/
def firstNamed {L α : Type} (field : Rule L → Option α) : List (Rule L) → Option α
  | [] => none
  | r :: rest => first (field r) (firstNamed field rest)

theorem run_route {L : Type} (ask : L → Decision → Bool) (w : L → Nat) (rules : List (Rule L))
    (d : Decision) :
    (run ask w rules d).route = first d.route (firstNamed (fun r => r.route) (matched ask w rules d)) := by
  induction rules generalizing d with
  | nil => cases h : d.route <;> simp [run, matched, firstNamed, first, h]
  | cons r rest ih =>
    simp only [run, matched]
    split
    · split
      · simp only [setFields, firstNamed]
        cases r.route <;> cases d.route <;> rfl
      · rw [ih]
        simp only [setFields, firstNamed, first_assoc]
    · exact ih d

theorem run_compress {L : Type} (ask : L → Decision → Bool) (w : L → Nat) (rules : List (Rule L))
    (d : Decision) :
    (run ask w rules d).compress =
      first d.compress (firstNamed (fun r => r.compress) (matched ask w rules d)) := by
  induction rules generalizing d with
  | nil => cases h : d.compress <;> simp [run, matched, firstNamed, first, h]
  | cons r rest ih =>
    simp only [run, matched]
    split
    · split
      · simp only [setFields, firstNamed]
        cases r.compress <;> cases d.compress <;> rfl
      · rw [ih]
        simp only [setFields, firstNamed, first_assoc]
    · exact ih d

/-- **Proposition 6.4.** When the procedure ends, the route is the one named by the first rule that was
evaluated, whose condition held, and whose action names a route, and it is the default, cold, if there is
no such rule. The same holds for the compression field, with the default "no compression". -/
theorem each_field_belongs_to_one_rule {L : Type} (ask : L → Decision → Bool) (w : L → Nat)
    (rules : List (Rule L)) :
    finish (run ask w rules Decision.empty) =
      ((firstNamed (fun r => r.route) (matched ask w rules Decision.empty)).getD Route.cold,
       (firstNamed (fun r => r.compress) (matched ask w rules Decision.empty)).getD false) := by
  simp [finish, run_route, run_compress, Decision.empty, first]

/-- The cost of one decision: the nodes evaluated in the loop with early stop. -/
def cost {L : Type} (ask : L → Decision → Bool) (w : L → Nat) : List (Rule L) → Decision → Nat
  | [], _ => 0
  | r :: rest, d =>
    if (r.cond.evalLazy ask w d).1 then
      if r.final || bothSet (setFields r d) then (r.cond.evalLazy ask w d).2
      else (r.cond.evalLazy ask w d).2 + cost ask w rest (setFields r d)
    else (r.cond.evalLazy ask w d).2 + cost ask w rest d

/-- The total size of the policy. -/
def policySize {L : Type} (w : L → Nat) : List (Rule L) → Nat
  | [] => 0
  | r :: rest => r.cond.size w + policySize w rest

/-- **Proposition 6.6.** One decision costs at most the total size of the policy: each rule is evaluated
at most once, and each of its nodes at most once. -/
theorem cost_le_policySize {L : Type} (ask : L → Decision → Bool) (w : L → Nat) (rules : List (Rule L))
    (d : Decision) : cost ask w rules d ≤ policySize w rules := by
  induction rules generalizing d with
  | nil => simp [cost, policySize]
  | cons r rest ih =>
    simp only [cost, policySize]
    have hc := evalLazy_cost ask w d r.cond
    split
    · split
      · omega
      · have := ih (setFields r d)
        omega
    · have := ih d
      omega

end Thesis.RuleTree
