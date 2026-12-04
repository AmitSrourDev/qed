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
/-- `qed_uses "H,H₁;add_pow" => tac` runs `tac`, then insists that the proof it built rests on a
name from every `;`-separated group (a hypothesis or a library fact): the proof uses it, and for a
hypothesis, the same step fails without it. This is how qed checks that the reason a sentence
gives is the reason Lean used, not just something true nearby. On failure the error lists the
other hypotheses the proof used: `qed_uses: unused H₁ | used: l5 h`. -/
elab "qed_uses " spec:str " => " t:tacticSeq : tactic => do
  let goal ← getMainGoal
  let lctx := (← goal.getDecl).lctx
  let before ← saveState
  evalTactic t
  let after ← saveState
  let pf := qedLive (← instantiateMVars (mkMVar goal))
  let consts ← qedConsts pf
  let usedConst (n : Name) : Bool := Id.run do
    let mut m := n
    while !m.isAnonymous do  -- isUnit_iff_ne_zero.mpr: the fact is isUnit_iff_ne_zero
      -- mul_assoc also names Matrix.mul_assoc: a citation needn't spell out the namespace
      if consts.contains m || consts.toList.any (m.isSuffixOf ·) then return true
      m := m.getPrefix
    return false
  -- a cited line stands for itself and every line that says the same thing
  -- (since 2x = 6, when line 5 already says 2x = 6)
  let sameAs (ds : Array LocalDecl) : MetaM (Array LocalDecl) := goal.withContext do
    let mut out := #[]
    for d' in lctx do
      if d'.isImplementationDetail || !(← isProp d'.type) then continue
      if ← ds.anyM (fun d => withReducible (isDefEq d'.type d.type)) then out := out.push d'
    return out
  -- the step without those lines: each becomes `name : True`, so a step that merely mentions
  -- the name still runs. If it succeeds, the lines were touched in passing (subst_vars
  -- substitutes y = 3 everywhere), not rested on.
  let worksWithout (ds : Array LocalDecl) : TacticM Bool := do
    before.restore
    try
      let mut g ← getMainGoal
      g ← g.tryClearMany (ds.map (·.fvarId))
      for d in ds do
        let (_, g') ← (← g.assert d.userName (mkConst ``True) (mkConst ``True.intro)).intro1P
        g := g'
      setGoals [g]
      let before := (← Core.getMessageLog).hasErrors
      Term.withoutErrToSorry (withoutRecover (evalTactic t))
      -- an inner `by` that fails is logged and replaced by sorry, not thrown: that is failing too
      let pf ← instantiateMVars (mkMVar g)
      return !pf.hasSorry && ((← Core.getMessageLog).hasErrors == before)
    catch _ => return false
  -- a line true by reflexivity (x = x, True) says nothing, so nothing can rest on it
  let vacuous (t : Expr) : MetaM Bool := goal.withContext do
    let t ← whnfR (← instantiateMVars t)
    if t.isConstOf ``True then return true
    match t.eq? with
    | some (_, l, r) => withReducible (isDefEq l r)
    | none => return false
  let mut unused : Array String := #[]
  for group in spec.getString.splitOn ";" do
    let names := (group.splitOn ",").filter (· ≠ "")
    if names.isEmpty then continue
    let facts ← names.filterMapM fun n => do  -- lines of the proof; a letter like ε is no reason
      match lctx.findFromUserName? n.toName with
      | some d => return if ← goal.withContext (isProp d.type) then some d else none
      | none => return none
    let used ← if facts.isEmpty then
        pure (names.any fun n => (lctx.findFromUserName? n.toName).isNone && usedConst n.toName) else do
      let cls ← sameAs facts.toArray
      if !cls.any (pf.containsFVar ·.fvarId) then pure false
      else if ← facts.allM (vacuous ·.type) then pure false  -- x = x says nothing: no reason
      else pure !(← worksWithout cls)
    unless used do unused := unused.push names.head!
  after.restore
  unless unused.isEmpty do
    let used := lctx.foldl (init := #[]) fun acc d =>
      if !d.isImplementationDetail && pf.containsFVar d.fvarId then acc.push d.userName.toString else acc
    let props ← used.filterM fun n => do
      match lctx.findFromUserName? n.toName with
      | some d => return (← isProp d.type)
      | none => return false
    let mine := spec.getString.splitOn ";" |>.flatMap (·.splitOn ",")
    let props := props.filter (!mine.contains ·)
    throwError "qed_uses: unused {" ".intercalate unused.toList} | used: {" ".intercalate props.toList}"
