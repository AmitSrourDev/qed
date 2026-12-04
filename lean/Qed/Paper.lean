/-
Definitions in the form a proof on paper uses them. Each is proved equivalent to
Mathlib's own definition, so a proof that uses the paper form proves the real thing.
-/
import Qed.Prelude

/-- u, v, w are independent: s·u + t·v + r·w = 0 only when s = t = r = 0. -/
theorem independent3_iff {K V : Type*} [Field K] [AddCommGroup V] [Module K V] (u v w : V) :
    LinearIndependent K ![u, v, w] ↔
      ∀ s t r : K, s • u + t • v + r • w = 0 → s = 0 ∧ t = 0 ∧ r = 0 := by
  rw [Fintype.linearIndependent_iff]
  constructor
  · intro h s t r hs
    have := h ![s, t, r] (by simpa [Fin.sum_univ_three] using hs)
    exact ⟨this 0, this 1, this 2⟩
  · intro h g hg
    rw [Fin.sum_univ_three] at hg
    obtain ⟨h0, h1, h2⟩ := h _ _ _ (by simpa using hg)
    intro i; fin_cases i <;> assumption

open Lean Elab Tactic Meta in
/-- The constants a proof uses, looking inside the auxiliary lemmas tactics wrap parts of it in. -/
private partial def qedConsts (e : Expr) (seen : NameSet := {}) : MetaM NameSet := do
  let mut out := seen
  for c in e.getUsedConstants do
    if out.contains c then continue
    out := out.insert c
    if c.isInternal then  -- foo._proof_1, _auxLemma: part of this proof, not a library fact
      if let some v := (← getEnv).find? c |>.bind (·.value?) then
        out ← qedConsts v out
  return out

open Lean in
/-- A proof without the `have`s it never uses: `have h := add_pow x; linarith` mentions add_pow
but doesn't rest on it. -/
private partial def qedLive (e : Expr) : Expr :=
  e.replace fun e =>
    let dead (b : Expr) : Option Expr :=
      if b.hasLooseBVar 0 then none else some (qedLive (b.lowerLooseBVars 1 1))
    match e with
    | .letE _ _ _ b _ => dead b
    | .app (.lam _ _ b _) _ => dead b
    | _ =>
      if e.isAppOfArity ``letFun 4 then
        match e.appArg! with
        | .lam _ _ b _ => dead b
        | _ => none
      else none

open Lean Elab Tactic Meta in
/-- `qed_uses "H,H₁;add_pow" => tac` runs `tac`, then insists that the proof it built uses a name
from every `;`-separated group (a hypothesis or a library fact). This is how qed checks that the
reason a sentence gives is the reason Lean used, not just something true nearby. On failure the
error lists the hypotheses the proof did use: `qed_uses: unused H₁ | used: l5 h`. -/
elab "qed_uses " spec:str " => " t:tacticSeq : tactic => do
  let goal ← getMainGoal
  let lctx := (← goal.getDecl).lctx
  evalTactic t
  let pf := qedLive (← instantiateMVars (mkMVar goal))
  let consts ← qedConsts pf
  let usedConst (n : Name) : Bool := Id.run do
    let mut m := n
    while !m.isAnonymous do  -- isUnit_iff_ne_zero.mpr: the fact is isUnit_iff_ne_zero
      -- mul_assoc also names Matrix.mul_assoc: a citation needn't spell out the namespace
      if consts.contains m || consts.toList.any (m.isSuffixOf ·) then return true
      m := m.getPrefix
    return false
  -- H counts as used when the proof uses H, or a line that says the same as H
  -- (since 2x = 6, when line 5 already says 2x = 6)
  let usedFact (d : LocalDecl) : MetaM Bool := goal.withContext do
    for d' in lctx do
      if d'.isImplementationDetail || !pf.containsFVar d'.fvarId then continue
      if d'.fvarId == d.fvarId then return true
      if (← isProp d'.type) && (← withReducible (isDefEq d'.type d.type)) then return true
    return false
  let mut unused : Array String := #[]
  for group in spec.getString.splitOn ";" do
    let names := (group.splitOn ",").filter (· ≠ "")
    if names.isEmpty then continue
    let mut used := false
    for n in names do
      used ← match lctx.findFromUserName? n.toName with
        | some d => usedFact d
        | none => pure (usedConst n.toName)
      if used then break
    unless used do unused := unused.push names.head!
  unless unused.isEmpty do
    let used := lctx.foldl (init := #[]) fun acc d =>
      if !d.isImplementationDetail && pf.containsFVar d.fvarId then acc.push d.userName.toString else acc
    let props ← used.filterM fun n => do
      match lctx.findFromUserName? n.toName with
      | some d => return (← isProp d.type)
      | none => return false
    throwError "qed_uses: unused {" ".intercalate unused.toList} | used: {" ".intercalate props.toList}"
