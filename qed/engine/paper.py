"""Check a proof written as on paper, sentence by sentence, against Lean.

Every sentence becomes one Lean step, and the sentence's own formula is the statement
Lean checks, so what you read is exactly what was verified:

  Let s, t ∈ ℝ with P.  (1)       intro (s : ℝ) (t : ℝ) (h1 : P)
  Suppose P.  (H)                 intro (H : P)
  Suppose, for contradiction, P.  intro (star : P)  /  by_contra! star : P
  Take s = t + 1.                 use t + 1          (from then on s means t + 1)
  Then P.   So P.   Hence P.      have l7 : P := by <a standard step>
  There is k ∈ ℤ with P, by (H).  obtain ⟨k, l8⟩ := H
  Contradiction.                  <a standard step proving False>
  First, P.  (+ indented lines)   have l9 : P := by <the indented lines>
  Case P: … / Otherwise: …        obtain h | h : P ∨ ¬P := by …  ·  ·
  By induction on n.              induction' n with k IH   ·  ·

"Then / so / by" is backed by a fixed list of standard Lean tactics (linarith, ring,
positivity, module, …), tried one at a time with the facts the sentence cites. The one that
works is recorded, so the exported Lean file replays exactly. Lean never accepts a step it
did not prove; the only thing automation decides is how big a step may be.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from ..lang import ast as A
from ..lang.lexer import QedSyntaxError
from ..lang.paper import cite_of, label_name, label_text
from ..lang.translate import Kind, Translator, lean_name, OPS, TYPES
from ..lang.pretty import pretty_expr
from .errors import friendly, paper_friendly
from .repl import errors_of, infos_of, warnings_of
from .session import STRICT, rests_on

LEAN_KEYWORDS = {"show", "have", "calc", "example", "theorem", "lemma", "def", "by", "fun", "let", "in", "at",
                 "from", "do", "then", "else", "if", "match", "with", "where", "open", "namespace", "section", "end",
                 "variable", "universe", "instance", "class", "structure", "inductive", "import", "alias", "axiom",
                 "abbrev", "mutual", "deriving", "private", "protected", "noncomputable", "partial", "unsafe",
                 "macro", "syntax", "notation", "infix", "prefix", "attribute", "local", "export", "suffices",
                 "obtain", "sorry", "this", "Type", "Sort", "Prop", "forall", "exists", "using", "only", "for"}
BUDGET = "set_option maxHeartbeats 60000 in "  # each attempt; a slow one fails instead of hanging
GOAL_FORMS = ["rw [LinearIndependent.pair_iff]", "rw [independent3_iff]", "rw [even_iff_exists_two_mul]",
              "unfold Function.Injective", "unfold Function.Surjective", "rw [Set.subset_def]",
              "rw [Submodule.mem_span_pair]", "rw [LinearMap.mem_ker]",
              "rw [Int.modEq_comm, Int.modEq_iff_dvd]",  # a ≡ b (mod n): n ∣ a − b, as on paper
              "rw [Int.modEq_iff_dvd]", "rw [Submodule.eq_bot_iff]"]
HYP_FORMS = ["LinearIndependent.pair_iff", "independent3_iff", "even_iff_exists_two_mul", "LinearMap.mem_ker",
             "sub_eq_zero"]
LATTICE = ["exact bot_le", "exact le_top", "exact inf_le_left", "exact inf_le_right", "exact le_sup_left",
           "exact le_sup_right", "exact le_rfl", "(apply Submodule.span_mono; intro x hx; simp_all)",
           "(apply Submodule.span_mono; intro x hx; simp at hx ⊢; tauto)"]
TRANSITIVE = {"==", "<", "<=", ">", ">=", "dvd"}
# these say "from the line above" (Then only says "true now"); That is, … restates the line above
CONSEQUENCE = {"So", "Hence", "Thus", "Therefore", "In particular"}


@dataclass
class Node:
    """One sentence's Lean, and the blocks under it (a `have` proof, cases, induction)."""
    tactic: str | None
    blocks: list[list["Node"]] = field(default_factory=list)
    bullets: bool = False  # blocks are · goals (cases, induction); else the proof of a `have`


@dataclass
class State:
    ps: int
    goals: list[str]
    env: dict
    labels: dict[str, str] = field(default_factory=dict)  # "*" → star
    facts: list[str] = field(default_factory=list)  # Lean names, oldest first
    by_line: dict[int, str] = field(default_factory=dict)  # 1-based line → fact
    shown: dict[str, str] = field(default_factory=dict)  # Lean name → how to show it: (*)
    failed: bool = False
    ih: dict[str, str] = field(default_factory=dict)  # induction: "var" → k, "ih" → IH
    after_gap: bool = False  # the line before was …: the next one may rest on it
    done_ps: int | None = None  # the state just before a line finished the goal (a restatement is checked there)
    parts: dict[str, list[str]] = field(default_factory=dict)  # an 'and' line → its two parts
    target: int = 0  # the current block is finished when this many goals are left
    last_alt: str | None = None  # the standard step behind the last 'then' (Similarly, … tries it first)
    prev_case: tuple[str, list] | None = None  # the case before this one: its assumption and its steps
    wholes: dict[str, str] = field(default_factory=dict)  # Suppose there is … (H): H's 'there is' statement itself
    fresh: str | None = None  # the fact the sentence just before stated (So … must rest on it)

    @property
    def last(self) -> str | None:
        return self.facts[-1] if self.facts else None

    def scope(self) -> dict:
        """What a block may change but must give back: names, labels, facts, aliases."""
        return {"env": {**self.env, "__aliases__": dict(self.env.get("__aliases__", {}))},
                "labels": dict(self.labels), "facts": list(self.facts), "by_line": dict(self.by_line),
                "shown": dict(self.shown), "parts": dict(self.parts), "target": self.target,
                "done_ps": self.done_ps, "ih": dict(self.ih), "after_gap": self.after_gap,
                "prev_case": self.prev_case}

    def restore(self, saved: dict) -> None:
        for k, v in saved.items():
            setattr(self, k, v)

    def bound(self, name: str) -> bool:
        return isinstance(self.env.get(name), Kind) or name in self.env.get("__aliases__", {})


class PaperProver:
    def __init__(self, session, tr: Translator, rep, lean_parts: list[str], strict: bool = False):
        self._pending: list[Node] = []  # steps a `since` added before the sentence's own
        self._groups: list[tuple[str, list[str]]] = []  # the reasons the last sentence gave (see _cites)
        self._chain_unused: str | None = None
        self._looks_false: str | None = None
        self.strict = strict  # `# qed: strict`: a sentence may use only the line above and what it cites
        self.s = session
        self.tr = tr
        self.rep = rep
        self.lean_parts = lean_parts

    # ── results ──────────────────────────────────────────────────────────────

    def _result(self, line: int, status: str, inline: str, detail: str = "", raw: str = "",
                st: State | None = None, before: list[str] | None = None, ps_before: int | None = None,
                lean: str = "", kind: str | None = None) -> None:
        from .session import LineResult

        goals = [self.display(g, st) for g in st.goals] if st is not None else None
        self.rep.results[line] = LineResult(status, inline, detail, raw, goals=goals, lean=lean,
                                            proof_state=st.ps if st else None, verb=kind,
                                            goals_before=[self.display(g, st) for g in before] if before else None,
                                            ps_before=ps_before, paper=True)

    def display(self, goal: str, st: State | None) -> str:
        """Lean's goal in the words of the proof: your labels, your operations, ⇒ ⇔ · ∩ +, T(u);
        no Lean bookkeeping (α : Type, shadowed k✝, internal names)."""
        goal = re.sub(r"^case [\w.✝]+\n", "", goal)
        goal = re.sub(r"LinearIndependent \S+ !\[([^\]]*)\]", r"\1 are independent", goal)
        goal = re.sub(r"\b(Even|Odd) (\((?:[^()]|\([^()]*\))*\)|[\w'₀-₉]+)",
                      lambda m: f"{m.group(2).strip('()') if m.group(2).startswith('(') else m.group(2)} is "
                                f"{m.group(1).lower()}", goal)
        for sym, name in self.tr.operators.items():
            goal = _infix_back(goal, lean_name(name), sym)
        goal = goal.replace("•", "·").replace("⊓", "∩").replace("⊔", "+").replace("⇑", "")
        if st is None:
            return goal
        functions = [n for n, k in st.env.items() if isinstance(k, Kind) and k.sort in ("fun", "linmap")]
        variables = {lean_name(n) for n, k in st.env.items() if isinstance(k, Kind)}
        out = []
        for line in goal.splitlines():
            for f in functions:  # T u → T(u)
                line = re.sub(rf"(?<![\w.']){re.escape(lean_name(f))} (\((?:[^()]|\([^()]*\))*\)|[\w'₀-₉]+)",
                              lambda m: f"{lean_name(f)}({m.group(1)[1:-1] if m.group(1).startswith('(') else m.group(1)})",
                              line)
            if line.startswith("⊢"):
                out.append(line.replace(" → ", " ⇒ ").replace(" ↔ ", " ⇔ "))
                continue
            names, sep, typ = line.partition(" : ")
            if not sep:
                out.append(line)
                continue
            parts = names.split()
            if typ.strip() == "Type" or all(n.endswith("✝") for n in parts):
                continue  # Lean's bookkeeping: a type variable, or a shadowed copy
            parts = [n for n in parts if not n.endswith("✝")]  # (IH) restated: L_IH✝ L_IH is just (IH)
            if all(n in variables for n in parts):  # a declaration: x y : ℝ, u : ℕ → ℝ (arrows stay)
                out.append(line)
                continue
            typ = typ.replace(" → ", " ⇒ ").replace(" ↔ ", " ⇔ ")
            shown = [st.shown.get(n) for n in parts]
            if all(x == "" for x in shown) or all(re.fullmatch(r"h[\w']+|hfw|hneg|since[\w]*", n) and st.shown.get(n) in (None, n, "")
                                                    for n in parts):
                out.append(f"  {typ}")  # an unnamed fact: x ∈ A ∩ C
                continue
            label = ", ".join(x or n for x, n in zip(shown, parts))
            out.append(f"{label} : {typ}")
        return "\n".join(out)

    # ── the claim ────────────────────────────────────────────────────────────

    def run(self, claim: A.PaperClaim, env: int) -> int:
        tr = self.tr
        st_env: dict = {"__aliases__": {}}
        labels: dict[str, str] = {}
        shown: dict[str, str] = {}
        try:
            tr.notes = []
            binders = self._params(claim.params, st_env, labels, shown)
            stmt = tr.expr(claim.statement, st_env).text
            self._notes = list(dict.fromkeys(tr.notes))
        except QedSyntaxError as e:
            self._result(claim.lineno, "error", "✘ " + e.message, e.message)
            return env
        name = f"«{lean_name(claim.name)}»"  # quoted: any name works, even a Lean keyword like show or scoped
        for attempt in range(3):
            header = f"theorem {name}{binders} : {stmt} := by sorry"
            r = self.s._cmd(STRICT + header, env)
            errs = errors_of(r)
            if errs and "already been declared" in errs[0]:
                name = name[:-1] + "'»" if name.endswith("»") else name + "'"
                continue
            break
        if errs:
            msg = paper_friendly(errs[0])
            self._result(claim.lineno, "error", "✘ " + msg, msg, errs[0], lean=header)
            return env
        sorry = r["sorries"][0]
        st = State(sorry["proofState"], [sorry["goal"]], st_env, labels, [], {}, shown)
        st.facts = list(labels.values())
        self.rep.defs[claim.name] = claim.lineno
        self._result(claim.lineno, "pending", "", "", st=st, lean=f"theorem {name}{binders} : {stmt} := by")
        if all(p.kind in ("var", "hyp") for p in claim.params) and "Fin " not in binders:  # random testing
            cex = self.s._counterexample(f"∀{binders}, {stmt}" if binders else stmt, env)
            if cex:
                self._looks_false = cex
        for extra in claim.header_lines[1:] + ([claim.proof_line] if claim.proof_line is not None else []):
            self._result(extra, "ok", "", "", st=st)
        if not claim.sentences and claim.proof_line is None:
            head = self.rep.results[claim.lineno]
            head.inline = "… write  Proof.  and the sentences under it (Space o writes the outline)"
            return env
        if not claim.sentences:  # Proof. ∎ with nothing between: ∎ alone would let Lean find the whole proof
            head = self.rep.results[claim.lineno]
            head.inline = ("… fix the line marked ✘" if claim.unread else
                           "… the proof is empty: write its sentences under  Proof.  (Space o writes the outline)")
            if claim.end_line is not None:
                self._result(claim.end_line, "pending", "… nothing proved yet",
                             "Write the sentences of the proof between Proof. and ∎.", st=st)
            return env

        self._looks_false = getattr(self, "_looks_false", None)
        script = self._block(claim.sentences, st)
        end = claim.end_line
        head = self.rep.results[claim.lineno]
        if self._looks_false:  # the claim itself is wrong: say so on the claim
            head.status, head.inline = "warn", f"⚠ looks false: {self._looks_false}"
            head.detail = (f"Lean's random testing found a counterexample ({self._looks_false}). "
                           "Check the claim before the proof.")
            self._looks_false = None
            return env
        if st.failed:
            head.status, head.inline = "pending", "… fix the line marked ✘"
            return env
        if st.goals and st.after_gap:  # the proof ends with …
            won, resp, _ = self._send(["sorry"], st)
            self._advance(st, resp)
            script.append(Node("sorry"))
        if st.goals:
            before = list(st.goals)
            closed = self._close(st)
            if closed is None:
                where = end if end is not None else (_last_line(claim.sentences) or claim.lineno)
                msg = "The proof isn't finished. Still to show:\n" + self.display(before[0], st)
                status = "error" if end is not None else "pending"
                self._result(where, status, ("✘ " if end is not None else "… ") + "not finished yet — still to show: "
                             + _goal_line(self.display(before[0], st)), msg, st=st)
                head.status, head.inline = "pending", "… not finished"
                return env
            script.append(Node(closed))
        return self._kernel(claim, name, binders, stmt, script, env, head, st)

    def _kernel(self, claim, name, binders, stmt, script, env, head, st) -> int:
        body = _emit(script, 2)
        full = f"set_option maxHeartbeats 1000000 in\ntheorem {name}{binders} : {stmt} := by\n{body}"
        r = self.s._cmd(STRICT + full, env)
        errs = errors_of(r)
        if errs:
            head.status, head.inline = "error", "✘ the final Lean check failed"
            head.detail, head.raw = paper_friendly(errs[0]), errs[0]
            return env
        self.lean_parts.append(full)
        trouble = rests_on(self.s, name, r["env"])  # what the proof rests on, as Lean reports it
        if any("sorry" in w for w in warnings_of(r)):
            head.status, head.inline = "warn", "⚠ proved, except the … gaps"
            head.detail = "Lean accepted every sentence, but the … lines are still open."
        elif trouble:
            head.status = "warn"
            head.inline = ("⚠ rests on an unproved step: a sorry in a definition or lean: line it uses"
                           if trouble[1] == "sorry" else trouble[1])
            head.detail = head.inline + ". Lean checked this proof, but not everything it relies on."
        else:
            head.status, head.inline = "done", "∎ verified by Lean"
            head.detail = "Lean's kernel checked the whole proof, and it rests only on Lean's standard axioms."
            if getattr(self, "_notes", None):
                head.inline += "  · note: " + "; ".join(self._notes)
                head.detail += " Note: " + "; ".join(self._notes) + "."
        if claim.end_line is not None:
            from .session import LineResult

            self.rep.results[claim.end_line] = LineResult(head.status, head.inline, head.detail, goals=[])
        head.goals = head.goals or []
        return r["env"]

    def _params(self, params: list[A.Param], env: dict, labels: dict, shown: dict) -> str:
        tr, out = self.tr, []
        for p in params:
            if p.kind in ("space", "group"):
                for n in p.names:
                    ln = lean_name(n)
                    if p.kind == "space":
                        fty = TYPES.get(p.field, "ℝ")
                        out.append(f"({ln} : Type) [AddCommGroup {ln}] [Module {fty} {ln}]")
                        env[n] = Kind("vspace", fty)
                    else:
                        out.append(f"({ln} : Type) [{'CommGroup' if p.field == 'comm' else 'Group'} {ln}]")
                        env[n] = Kind("group", None, ("comm",) if p.field == "comm" else ())
            elif p.kind in ("subgroup", "subspace"):
                space = p.field
                if p.kind == "subgroup":
                    out.append(f"({' '.join(lean_name(n) for n in p.names)} : Subgroup {lean_name(space)})")
                else:
                    fty = env.get(space, Kind()).ty or "ℝ"
                    out.append(f"({' '.join(lean_name(n) for n in p.names)} : Submodule {fty} {lean_name(space)})")
                for n in p.names:
                    env[n] = Kind(p.kind, env.get(space, Kind()).ty if p.kind == "subspace" else None, (space,))
            elif p.kind == "linmap":
                dom, cod = p.field.split(",")
                fty = env.get(dom, Kind()).ty or "ℝ"
                out.append(f"({lean_name(p.names[0])} : {lean_name(dom)} →ₗ[{fty}] {lean_name(cod)})")
                env[p.names[0]] = Kind("linmap", fty, (dom, cod))
            elif p.kind == "sets":
                if p.domain is None:
                    if "α" not in env:
                        out.insert(0, "{α : Type}")
                        env["α"] = Kind("type")
                    ty = "α"
                else:
                    ty = tr.expr(p.domain, env, ascribe=False).text
                out.append(f"({' '.join(lean_name(n) for n in p.names)} : Set {ty})")
                for n in p.names:
                    env[n] = Kind("set", None if ty == "α" else TYPES.get(getattr(p.domain, "id", ""), ty))
            elif p.kind == "var":
                if p.domain is not None and isinstance(p.domain, A.BinOp) and p.domain.op == "^" \
                        and isinstance(p.domain.right, A.Name) and p.domain.right.id not in env:
                    dim = p.domain.right.id  # ℝⁿ with n not given: any n
                    env[dim] = Kind("num", "ℕ")
                    out.insert(0, f"{{{lean_name(dim)} : ℕ}}")
                out += self._binder_parts(A.BinderGroup(p.names, p.domain, p.pred), env, labels, shown, None, param=True)
            elif p.kind == "hyp":
                hn = label_name(p.label) if p.label else f"hyp{len(out) + 1}"
                out.append(f"({hn} : {tr.term(p.prop, env)})")
                if p.label:
                    labels[p.label] = hn
                    shown[hn] = f"({p.label})"
                else:
                    labels[f"_{hn}"] = hn  # no label: still a fact the proof can use
        return "".join(" " + b for b in out)

    def _binder_parts(self, g: A.BinderGroup, env: dict, labels: dict, shown: dict, label: str | None,
                      param: bool = False) -> list[str]:
        """Pieces of `intro …` (or theorem binders) for `x, y ∈ S` / `ε > 0`."""
        tr, parts = self.tr, []
        if g.domain is None:
            op, bound = g.pred
            k = tr._pred_kind(g, env)
            b = tr.expr(bound, env, ascribe=False)
            for n in g.names:
                env[n] = k
                hn = f"h{lean_name(n)}"
                parts += [f"({lean_name(n)} : {k.ty})", f"({hn} : {lean_name(n)} {OPS[op][0]} {b.text})"]
            return parts
        if tr._is_type(g.domain, env):
            ty = tr.type_term(g.domain, env).text
            k = tr._kind_of_type(g.domain, env)
            for n in g.names:
                env[n] = k
            if param:
                return [f"({' '.join(lean_name(n) for n in g.names)} : {ty})"]
            return [f"({lean_name(n)} : {ty})" for n in g.names]
        dom = tr.expr(g.domain, env, ascribe=False)
        for n in g.names:
            env[n] = Kind("num", dom.kind.ty) if dom.kind.sort == "set" else (
                Kind("gelem", None, dom.kind.dims) if dom.kind.sort == "subgroup" else Kind("num", dom.kind.ty))
            hn = f"h{lean_name(n)}"
            if param:
                ety = dom.kind.ty or "ℝ"
                parts += [f"({lean_name(n)} : {ety})", f"({hn} : {lean_name(n)} ∈ {dom.text})"]
            else:
                parts += [lean_name(n), f"({hn} : {lean_name(n)} ∈ {dom.text})"]
        return parts

    # ── blocks and sentences ─────────────────────────────────────────────────

    def _block(self, sentences: list[A.Sentence], st: State) -> list[Node]:
        nodes: list[Node] = []
        i = 0
        while i < len(sentences):
            s = sentences[i]
            if s.kind in ("case", "otherwise"):
                j = i + 1
                while j < len(sentences) and sentences[j].kind == "case":
                    j += 1
                if j < len(sentences) and sentences[j].kind == "otherwise" and s.kind == "case":
                    j += 1
                node = self._cases(sentences[i:j], st)
                i = j
            elif s.kind == "induction":
                j = i + 1
                parts = []
                while j < len(sentences) and sentences[j].kind in ("base", "step") and len(parts) < 2:
                    parts.append(sentences[j])
                    j += 1
                node = self._induction(s, parts, st)
                i = j
            else:
                node = self._sentence(s, st)
                i += 1
            if node is not None:
                nodes.append(node)
        return nodes

    def _sentence(self, s: A.Sentence, st: State) -> Node | None:
        if st.failed:
            self._blocked(s)
            return None
        finished = len(st.goals) <= st.target  # this block's goal is already proved
        if finished and st.done_ps is not None and s.kind in ("fact", "that_is", "done") and not s.children:
            return self._restatement(s, st)
        if finished:
            msg = "Nothing is left to prove here: this part was already finished on a line above."
            self._result(s.lineno, "error", "✘ not needed — already proved above", msg, st=st, kind=s.kind)
            st.failed = True
            return None
        handler = getattr(self, f"_s_{s.kind}", None)
        before, ps_before = list(st.goals), st.ps
        facts_before = list(st.facts)
        try:
            node = handler(s, st)
        except QedSyntaxError as e:
            self._fail(s, st, e.message, before, ps_before)
            return None
        st.fresh = st.last if st.facts != facts_before else None
        if node is None and st.failed:
            return None
        if s.then is not None and not st.failed:  # Let k ∈ ℕ and suppose P
            second = self._sentence(s.then, st)
            return _seq([n for n in (node, second) if n is not None]) if (node or second) else None
        return node

    def _restatement(self, s: A.Sentence, st: State) -> None:
        """`Hence u + v ∈ ker T.` after the line above already finished: checked, then nothing to add."""
        if s.kind == "done":
            self._ok(s, st, None, [], st.ps, "✔", "already finished above")
            return None
        probe = State(st.done_ps, ["?"], st.env, dict(st.labels), list(st.facts), dict(st.by_line), dict(st.shown))
        plean = self.term(s.args["prop"], probe)
        cites, defs = self._cites(s, probe)
        alts = ["assumption"] + [f"exact {c}" for c in reversed(st.facts[-3:])] + \
            self._alternatives(s.args["prop"], plean, cites, probe, defs)
        won, _, _ = self._send([f"have _again : {plean} := by {a}" for a in alts], probe, budget=True)
        if won is None:
            self._fail(s, st, "The proof was already finished on the line above, and this line doesn't follow from it.",
                       [], st.ps)
            return None
        self._ok(s, st, None, [], st.ps, "✔", "already shown by the line above — this line says it again")
        return None

    def _blocked(self, s: A.Sentence) -> None:
        from .session import LineResult

        self.rep.results[s.lineno] = LineResult("blocked", "", "fix the error above first", verb=s.kind)
        for c in s.children:
            self._blocked(c)

    def _fail(self, s: A.Sentence, st: State, msg: str, before, ps_before, raw: str = "") -> None:
        self._result(s.lineno, "error", "✘ " + msg.split("\n")[0], msg, raw, st=State(ps_before, before, st.env,
                     st.labels, st.facts, st.by_line, st.shown), before=before, ps_before=ps_before, kind=s.kind)
        st.failed = True
        for c in s.children:
            if c.lineno != s.lineno:  # `Base case: 0 ≥ 0.` — the part after the colon is this same line
                self._blocked(c)

    def _ok(self, s: A.Sentence, st: State, tac: str | None, before, ps_before, inline: str = "✔", detail: str = "",
            status: str = "ok") -> None:
        st.after_gap = False
        self._result(s.lineno, status, inline + ("  ∎" if not st.goals and inline == "✔" else ""), detail,
                     st=st, before=before, ps_before=ps_before, lean=tac or "", kind=s.kind)

    def _send(self, cands: list[str], st: State, budget: bool = False,
              close: bool = False) -> tuple[str | None, dict | None, list[str]]:
        """Try candidate tactics in order; the first Lean accepts wins: (tactic, response, errors).
        With close=True the tactic must also finish the goal it works on."""
        errors: list[str] = []
        seen = set()
        for tac in cands:
            if tac in seen:
                continue
            seen.add(tac)
            sent = _with_budget(tac)  # every attempt gets a budget, so a slow one fails instead of hanging
            resp = self.s._tac(sent, st.ps)  # a Lean timeout (ReplError) stops the whole pass: Lean restarted
            errs = errors_of(resp)
            if not errs and "proofState" in resp:
                if close and len(resp.get("goals", [])) >= len(st.goals):
                    errors.append("did not finish the goal")
                    continue
                return tac, resp, errors
            errors.append(errs[0] if errs else str(resp))
        return None, None, errors

    def _advance(self, st: State, resp: dict) -> None:
        st.ps, st.goals = resp["proofState"], resp.get("goals", [])

    def _fact_name(self, s: A.Sentence, st: State, label: str | None = None) -> str:
        label = label or s.label
        if label:
            name = label_name(label)
            st.labels[label] = name
            st.shown[name] = f"({label})"
        else:
            name = f"l{s.lineno + 1}"
            st.shown[name] = f"line {s.lineno + 1}"
        st.by_line[s.lineno + 1] = name
        return name

    def _remember(self, st: State, name: str) -> None:
        if name in st.facts:
            st.facts.remove(name)
        st.facts.append(name)

    def term(self, e: A.Expr, st: State) -> str:
        return self.tr.expr(e, st.env, ascribe=False).text

    # ── cites: what a sentence says it follows from ──────────────────────────

    def _label_args(self, e: A.Expr, st: State, whole: bool = False) -> A.Expr:
        """isUnit_iff_ne_zero.mpr(3), foo(H): an argument that is a label (and not a letter in use) is that line."""
        if not isinstance(e, A.Call):
            return e
        args = []
        for a in e.args:
            word = a.text if isinstance(a, A.Num) else a.id if isinstance(a, A.Name) else None
            word = label_text(word) if word and not st.bound(word) else word  # mpr(H₂) is (H2)
            if word in st.labels and not st.bound(word):
                name = st.labels[word]
                args.append(A.Raw(st.wholes.get(name, name) if whole else name))
            else:
                args.append(self._label_args(a, st, whole))
        return A.Call(e.func, args)

    def _cites(self, s: A.Sentence, st: State, default_last: bool = True) -> tuple[list[str], list[str]]:
        """(Lean terms to use, extra unfold names). Unknown labels raise."""
        cites, defs = [], []
        groups: list[tuple[str, list[str]]] = []  # each reason given: (as written, the Lean names that count as it)
        self._groups = groups

        def fact(shown: str, name: str) -> None:
            groups.append((shown, [name, *st.parts.get(name, []), *([st.wholes[name]] if name in st.wholes else [])]))

        r = s.reason
        if r is not None:
            for label, bindings in r.refs:
                if label.startswith("line "):
                    n = int(label.split()[1])
                    if n not in st.by_line:
                        raise QedSyntaxError(f"line {n} doesn't state a fact this sentence can use")
                    cites.append(st.by_line[n])
                    fact(label, cites[-1])
                    continue
                if label == "IH" and "IH" not in st.labels and st.ih.get("ih"):
                    cites.append(st.ih["ih"])
                    fact("the induction hypothesis", cites[-1])
                    continue
                if label == "the case":
                    if "the case" not in st.labels:
                        raise QedSyntaxError("'by the case' is for a line inside a Case: … or Otherwise: block")
                    cites.append(st.labels["the case"])
                    fact("the case", cites[-1])
                    continue
                if label not in st.labels:
                    raise QedSyntaxError(f"no line is labelled ({label}) yet. Put ({label}) at the end of the line "
                                         "you mean")
                name = st.labels[label]
                fact(f"({label})", name)
                if bindings:
                    args = " ".join(f"({lean_name(n)} := {self.term(v, st)})" for n, v in bindings)
                    cites.append(f"({name} {args})")
                    st.shown[cites[-1]] = f"({label}) with " + ", ".join(
                        f"{n} = {pretty_expr(self.term(v, st))}" for n, v in bindings)
                else:
                    cites.append(name)
                    if name in st.wholes:
                        cites.append(st.wholes[name])
            plain = {n for _, names in r.plain for n in names}
            for t in r.terms:
                cites.append(f"({self.term(self._label_args(t, st), st)})")
                if any(n in st.wholes for n in st.labels.values()):
                    cites.append(f"({self.term(self._label_args(t, st, whole=True), st)})")
                letters = {lean_name(k) for k in st.env if isinstance(k, str) and st.bound(k)}  # ε is epsilon
                words = [w for w in re.findall(r"[A-Za-z_][\w.']*", cites[-1].replace("«", "").replace("»", ""))
                         if w not in LEAN_KEYWORDS and not st.bound(w) and w not in letters]
                if words and not set(words) <= plain:  # add_pow, e3(a, b): the fact (or a line fed to it)
                    groups.append((pretty_expr(cites[-1].strip("()")).split(" ")[0], words))
            groups += [(phrase, names) for phrase, names in r.plain]
            for d in r.definitions:
                sym = d.strip()
                if sym in self.tr.operators:
                    defs.append(self.tr.operators[sym])
                elif sym in self.tr.defs:
                    defs.append(sym)
            for k, q in enumerate(r.since):  # since P: Lean proves P first, then uses it
                aux = f"since{s.lineno + 1}_{k}"
                plean = self.term(q, st)
                tac, resp, errs = self._send([f"have {aux} : {plean} := by {alt}" for alt in
                                              self._alternatives(q, plean, [], st)], st, budget=True)
                if tac is None:
                    raise QedSyntaxError(f"I can't see why {plean} holds (the 'since' part). Prove it on a line above.")
                self._advance(st, resp)
                self._pending.append(Node(tac))
                cites.append(aux)
                groups.append((f"since {pretty_expr(plean)}", [aux]))
        if not cites and default_last and st.last:
            cites.append(st.last)
        for c in list(cites):  # citing "P and Q" also cites P and Q on their own
            cites += [p for p in st.parts.get(c, []) if p not in cites]
        return cites, defs

    # ── reasons must be used: what a sentence says it follows from is what Lean used ──

    def _send_reasoned(self, cands: list[str], st: State, groups: list[tuple[str, list[str]]],
                       close: bool = False, deriving: list[str] | None = None
                       ) -> tuple[str | None, dict | None, list[str], str | None]:
        """Like _send, but the step must rest on every reason the sentence gives (Lean's qed_uses
        looks at the proof it built). Returns (tactic, response, errors, unused): unused is None,
        or Lean's report when the sentence is true but no candidate uses its reasons. `deriving` are
        steps that work from the reason itself, tried only when the first proof went around it
        (T(0) = 0 follows from T(0) = T(0) + T(0), even though Lean knows T(0) = 0 directly)."""
        tac, resp, errs = self._send(cands, st, budget=True, close=close)
        if tac is None or not groups:
            return tac, resp, errs, None
        spec = ";".join(",".join(n.replace("«", "").replace("»", "") for n in names) for _, names in groups)
        ok, _, check = self._send([_wrap_uses(tac, spec)], st, budget=True, close=close)
        report = next((e for e in check if "qed_uses: unused" in e), None)
        if ok is not None or report is None:  # it does (or the check itself couldn't run: Lean already agreed)
            return tac, resp, errs, None
        names = [n.replace("«", "").replace("»", "") for _, ns in groups for n in ns]
        later = {_wrap_uses(c, spec): c for c in cands[cands.index(tac) + 1:] + (deriving or []) if _could_use(c, names)}
        ok2, resp2, _ = self._send(list(later), st, budget=True, close=close)  # a step that does rest on them
        if ok2 is not None:
            return _found(later[ok2], resp2), resp2, errs, None
        return tac, resp, errs, report

    def _deriving(self, cites: list[str], st: State) -> list[str]:
        """Steps that get a sentence out of the lines it cites: cancel, rewrite with them, take a
        multiple of an equation. A proof found this way rests on the reason, as the sentence says."""
        out = []
        for c in cites:
            out += [f"exact {lemma}.mp {c}" for lemma in ("left_eq_add", "right_eq_add", "add_eq_left", "add_eq_right")]
            out += [f"linear_combination {c}", f"linear_combination -{c}",
                    f"linear_combination (norm := module) {c}", f"linear_combination (norm := module) (-1 : ℝ) • {c}",
                    f"(rw [{c}]; simp [Finset.sum_range_succ, Nat.choose]; try ring)",
                    f"(rw [← {c}]; simp [Finset.sum_range_succ, Nat.choose]; try ring)",
                    f"(simp only [{c}]; norm_num; try ring)",
                    f"(have hfw := {c}; simp at hfw ⊢; first | exact hfw | linarith | tauto)"]
        lines = [c for c in cites if re.fullmatch(r"[\w']+", c)]
        if lines:  # last, and slowest: Mathlib's library search for a lemma that turns these lines into this one
            out.append(f"(set_option maxHeartbeats 40000 in exact? using {', '.join(lines)})")  # quick: only to avoid a false ⚠
        return out

    def _unused_reason(self, report: str, groups: list[tuple[str, list[str]]], tac: str, st: State,
                       opener: str | None) -> tuple[str, str]:
        """(inline, detail) for a true sentence whose reason Lean didn't use: what was flagged, why,
        and how to fix it."""
        m = re.search(r"unused (.*?) \| used:(.*)", report)
        unused, used = (m.group(1).split(), m.group(2).split()) if m else ([], [])
        said = [shown for shown, names in groups if names[0].replace("«", "").replace("»", "") in unused] \
            or [shown for shown, _ in groups]
        what = " and ".join(said)
        whole_of = {part: whole for whole, parts in st.parts.items() for part in parts}  # (H), part 2 → (H)
        instead = [st.shown.get(whole_of.get(u, u)) or cite_of(whole_of.get(u, u)) for u in used]
        instead = list(dict.fromkeys(i for i in instead if i))
        if instead:
            how = f"it follows from {' and '.join(instead)}"
        else:
            proof = tac.split(":= by ", 1)[-1]
            kind = ("by algebra" if re.search(r"\b(ring|ring_nf|field_simp|module|group|abel|noncomm_ring)\b", proof)
                    else "by computation" if re.search(r"\b(norm_num|decide|simp|rfl|omega|positivity)\b", proof)
                    else "on its own")
            how = "it holds on its own" if kind == "on its own" else f"it holds {kind} alone"
        others = " and ".join(instead)
        if said == ["the line above"]:  # So / Hence / Thus / Therefore / In particular / That is
            claim = f"'{opener}' says this line follows from the line above"
            fix = (f"Write 'Then' instead of '{opener}', or cite what it uses (… by {others})." if instead else
                   f"Write 'Then' instead of '{opener}': it doesn't need the line above.")
        else:
            claim = f"this line gives {what} as its reason"
            fix = (f"If {what} alone isn't enough, cite the other line too (… by {what} and {others}); "
                   f"if it plays no part, cite {others} instead or drop it." if instead else
                   "Drop the reason: the line holds without it.")
        rests = f"rests on {others}" if instead else "needs no line at all (" + how.removeprefix("it ") + ")"
        detail = (f"Why ⚠: {claim}, but the proof Lean found {rests}, and qed found no proof that goes through "
                  f"{what}, even with a library search. The line is true and the claim is still proved — only "
                  f"the stated reason doesn't match. {fix}")
        if not self.strict:
            detail += " (Under # qed: strict this is an error.)"
        detail += f" If you're sure {what} is the reason, :report sends this case to qed's issues."
        return f"true, but Lean's proof doesn't rest on {what}: {how}", detail

    def _reason_check(self, s: A.Sentence, st: State, report: str | None, groups, tac: str,
                      before, ps_before) -> tuple[str, str, str] | None:
        """After a step whose reason Lean didn't use: in strict mode the sentence is refused (None);
        otherwise it stands, marked ⚠. Returns (inline, detail, status) for _ok."""
        if report is None:
            return "✔", "", "ok"
        opener = "That is" if s.kind == "that_is" else s.args.get("opener")
        inline, detail = self._unused_reason(report, groups, tac, st, opener)
        if self.strict:
            self._fail(s, st, f"{inline[0].upper()}{inline[1:]}\n{detail.replace('Why ⚠', 'Why ✘')}",
                       before, ps_before)
            return None
        return "⚠ " + inline, detail, "warn"

    # ── the justification: the standard steps behind "then / so / by" ───────

    def _alternatives(self, e: A.Expr | None, lean: str, cites: list[str], st: State,
                      defs: list[str] | None = None) -> list[str]:
        defs = list(defs or []) + [lean_name(n) for n in self.tr.defs
                                    if re.search(rf"(?<![\w.]){re.escape(lean_name(n))}(?![\w.'])", lean)]
        cl = ", ".join(c for c in cites)
        shape = _shape(e, lean)
        alts = ["assumption"] + [f"exact {c}" for c in cites]
        alts += [f"exact {c} {us}" for c in cites for us in ("_", "_ _", "_ _ _")]
        alts += [f"exact {a} {us}{b}" for a in cites if a.startswith("(") for b in cites if b != a  # by f and g: f(…, g)
                 for us in ("", "_ ", "_ _ ")]
        alts += [f"exact {c} {us}" for c in cites if c.startswith("(")  # a library fact fed with known lines
                 for us in ("‹_›", "‹_› ‹_›", "_ ‹_›", "(by assumption) (by assumption)")]
        alts += [f"(have hfw := {c}{us} ‹_›; first | exact hfw | tauto | linarith)"
                 for c in cites for us in ("", " _", " _ _", " _ _ _")]
        if defs:
            d = ", ".join(defs)
            alts += ["rfl", f"(simp only [{d}]; done)", f"(simp only [{d}]; positivity)", f"(simp only [{d}] at *; linarith)",
                     f"(norm_num [{d}])", f"(simp only [{d}] at *; nlinarith)", f"(simp [{d}] at *; linarith)"]
        if shape == "false":
            alts += ["linarith", "(norm_num at *)", "omega", "contradiction", "(simp_all; done)", "tauto", "nlinarith",
                     "(simp only [← Int.not_even_iff_odd, ← Nat.not_even_iff_odd] at *; contradiction)",  # even vs odd
                     "(simp only [← Int.not_odd_iff_even, ← Nat.not_odd_iff_even] at *; contradiction)",
                     "(simp_all [← Int.not_even_iff_odd])"]
            alts += [f"exact {a} {b}" for a in cites for b in st.facts if a != b]
            alts += [f"exact absurd {b} {a}" for a in cites for b in st.facts if a != b]
        elif shape == "arith":
            sums = []
            if "∑" in lean:
                sums = [f"(rw [Finset.sum_range_succ, {c}]; try ring)" for c in cites] + \
                       [f"(simp only [Finset.sum_range_succ, {c}]; ring)" for c in cites] + \
                       ["(simp [Finset.sum_range_succ])", "(norm_num [Finset.sum_range_succ])",
                        "(simp [Finset.sum_range_succ]; ring)", "decide", "rfl"]
            alts += sums + ["norm_num", "positivity", f"linarith [{cl}]" if cl else "linarith", "ring",
                            "(subst_vars; ring)"]
            alts += [f"(rw [{c}]; try ring)" for c in cites] + [f"(rw [← {c}]; try ring)" for c in cites]
            for c in cites + ([st.last] if st.last and st.last not in cites else []):
                alts += [f"(have hc := (Nat.cast_le (α := ℝ)).mpr {c}; linarith)",  # n ≥ N in ℕ, used in ℝ
                         f"(have hc := (Nat.cast_lt (α := ℝ)).mpr {c}; linarith)",
                         f"(have hr := one_div_lt_one_div_of_lt (by positivity) {c}; simpa using hr)",  # 1/a < 1/b
                         f"(have hr := one_div_le_one_div_of_le (by positivity) {c}; simpa using hr)"]
            alts += [f"nlinarith [{cl}]" if cl else "nlinarith", "(field_simp; ring)", "field_simp", "omega",
                     "decide", f"(simp [{cl}])" if cl else "simp", "(subst_vars; norm_num)", "(subst_vars; linarith)",
                     "(subst_vars; nlinarith)", "ring_nf", "(norm_num at *; linarith)"]
        elif shape == "vector":
            alts += ["module", "(subst_vars; module)"] + [f"(rw [{c}]; module)" for c in cites]
            alts += [f"(simp [{cl}])" if cl else "simp", "(subst_vars; match_scalars <;> field_simp <;> ring)",
                     "(simp only [zero_smul, add_zero, zero_add, one_smul, smul_zero] at *; assumption)",
                     f"(simp only [zero_smul, add_zero, zero_add, one_smul, smul_zero]; exact {st.last})" if st.last else "skip"]
        elif shape == "and":
            from ..lang.paper import _conjuncts

            parts = _conjuncts(e)
            each: list[str] = []
            for part in parts:  # what proves each part, tried on both
                try:
                    pl = self.term(part, st)
                except QedSyntaxError:
                    continue
                each += [a for a in self._structure_alternatives(part, pl, cites, st) if "\n" not in a]
            fast = ["assumption", "linarith", "positivity", "norm_num", "omega"]
            slow = ["tauto", "(simp_all; done)"]  # last: a slow one would use up the budget of the rest
            holes = ", ".join("?_" for _ in parts)
            alts.append(f"(refine ⟨{holes}⟩ <;> first | "  # each must finish its part, not just make progress
                        + " | ".join(f"({a}; done)" for a in dict.fromkeys(fast + each + slow)) + ")")
            alts += ["(constructor <;> assumption)", "tauto", "(simp only [Set.mem_inter_iff, Set.mem_union, Set.mem_sdiff, Set.mem_ofPred_eq, Set.mem_compl_iff] at *; tauto)",
                     "(constructor <;> linarith)",
                     "(refine ⟨?_, ?_⟩ <;> simp_all)", "(constructor <;> norm_num)", "(constructor <;> nlinarith)"]
        elif shape == "logic":
            alts += ["tauto", "(simp_all; done)", "(intro hh; linarith)", "(intro hh; simp_all)", "(push_neg; linarith)"]
            if lean.startswith("∀"):  # Then ∀ x < 1, 3 − x > 2: take the letters, then the usual steps
                alts += [f"(intros; {t})" for t in ("linarith", "ring", "nlinarith", "positivity", "norm_num",
                                                    "(field_simp; ring)", "(simp_all; done)")]
        elif shape == "exists":
            alts += [_from_span(c, k) for c in cites for k in range(1, 6)]  # w ∈ span {v₁, …, v₄}: its coefficients
            alts += [f"(obtain ⟨r, hr⟩ := {c}; exact ⟨r, by first | linarith | (subst_vars; ring) | omega | simp_all⟩)"
                     for c in cites] + ["(exact ⟨_, ‹_›⟩)"]
            if re.match(r"(Even|Odd)\b", lean):  # n odd gives n² odd; a product with an even factor is even
                alts += ["exact Odd.pow ‹_›", "exact Even.pow ‹_› (by norm_num)", "exact Int.odd_mul.mpr ⟨‹_›, ‹_›⟩",
                         "exact Nat.odd_mul.mpr ⟨‹_›, ‹_›⟩", "exact (Even.mul_right ‹_› _)", "exact (Even.mul_left ‹_› _)",
                         "(simp_all [parity_simps])"]
        elif shape == "set":
            alts += [f"exact {c} (by tauto)" for c in cites] + [f"exact {c} (by simp_all)" for c in cites]
            alts += ["(intro x hx; simp at hx ⊢; tauto)", "(simp only [Set.mem_inter_iff, Set.mem_union, Set.mem_sdiff, Set.mem_ofPred_eq, Set.mem_compl_iff] at *; tauto)", "(exact ⟨by tauto, by tauto⟩)", "(simp_all; done)", "tauto",
                     "(exact Set.Subset.antisymm ‹_› ‹_›)", "(intro x hx; simp_all)", "(ext x; simp_all)"]
            alts += [f"(exact {c} ‹_›)" for c in cites]
        for c in cites:
            if c.startswith("("):  # a library fact: maybe an 'if and only if', maybe needing rewriting
                alts += [f"exact ({c}).{d} {h}" for h in cites if not h.startswith("(") for d in ("mp", "mpr")]
                alts += [f"exact ({c}).mpr ‹_›", f"exact ({c}).mp ‹_›", f"exact ({c}).mpr (by tauto)",
                         f"(rw [{c}]; first | assumption | tauto | (constructor <;> linarith))",
                         f"(simp only [{c}] at *; first | assumption | tauto | linarith)", f"(rw [← {c}]; assumption)"]
        eqs = [c for c in cites if re.fullmatch(r"[\w']+", c)]
        alts += [f"exact ({a}).trans ({b})" for a in eqs for b in eqs if a != b]  # e = e·f and e·f = f give e = f
        alts += [f"exact ({a}).trans ({b}).symm" for a in eqs for b in eqs if a != b]
        if "|" in lean:  # absolute values: |e| ≥ 0, e ≤ |e|, −|e| ≤ e, and the definition by cases
            inner = list(dict.fromkeys(m.group(1) for m in re.finditer(r"\|([^|]+)\|", lean)))[:3]
            facts = ", ".join(f"abs_nonneg ({x}), le_abs_self ({x}), neg_abs_le ({x})" for x in inner)
            alts += [f"linarith [{facts}]" if facts else "skip", f"(rw [abs_of_nonneg (by linarith)]; try linarith)",
                     f"(rw [abs_of_neg (by linarith)]; try linarith)", "(rw [abs_le]; constructor <;> linarith)",
                     "(rw [abs_lt]; constructor <;> linarith)", f"nlinarith [{facts}]" if facts else "skip",
                     "(simp [abs_of_nonneg, abs_of_neg, *])"]
        if re.search(r" [<>] ", lean):  # x ≤ 0 and x ≠ 0 give x < 0 (after Otherwise, say)
            alts.append("(push_neg at *; first | exact lt_of_le_of_ne ‹_› ‹_› | exact lt_of_le_of_ne ‹_› (Ne.symm ‹_›) "
                        "| exact lt_of_le_of_ne' ‹_› ‹_› | exact lt_of_le_of_ne' ‹_› (Ne.symm ‹_›))")
        alts += self._structure_alternatives(e, lean, cites, st)
        if st.last:  # rewrite the line above with what you cite
            alts += [f"(have hfw := {st.last}; rw [{c}] at hfw; first | exact hfw | simpa using hfw)" for c in cites
                     if c != st.last]
        for c in cites:
            if re.fullmatch(r"[\w']+", c):
                for pf in HYP_FORMS:  # the paper form of a definition, then use it
                    alts += [f"(rw [{pf}] at {c}; exact {c})", f"(simpa [{pf}] using {c})"]
                    alts += [f"(rw [{pf}] at {c}; have hfw := {c}{us} ‹_›; first | exact hfw | tauto | linarith)"
                             for us in (" _", " _ _", " _ _ _")]
        alts += ["(subst_vars; assumption)", "tauto", "(simp_all; done)", "norm_num", "linarith", "nlinarith"]
        return alts

    def _structure_alternatives(self, e: A.Expr | None, lean: str, cites: list[str], st: State) -> list[str]:
        """Groups, subgroups, subspaces, linear maps, spans, matrices, congruences."""
        alts: list[str] = []
        kinds = {k.sort for k in st.env.values() if isinstance(k, Kind)}
        if "gelem" in kinds or "group" in kinds:
            alts += ["group"] + [f"(rw [{c}]; group)" for c in cites] + [f"(rw [← {c}]; group)" for c in cites]
            alts += ["(subst_vars; group)", "(simp only [mul_assoc, mul_inv_cancel, inv_mul_cancel, mul_one, one_mul])",
                     "(simp [mul_assoc])"] + [f"(rw [{c}])" for c in cites]
        if isinstance(e, A.BinOp) and e.op in ("in", "notin"):
            try:
                sk = self.tr.expr(e.right, st.env, ascribe=False)
            except QedSyntaxError:
                sk = None
            if sk is not None and sk.kind.sort in ("subgroup", "subspace"):
                S = f"({sk.text})"
                alts += [f"exact {S}.mul_mem ‹_› ‹_›", f"exact {S}.inv_mem ‹_›", f"exact {S}.one_mem",
                         f"exact {S}.add_mem ‹_› ‹_›", f"exact {S}.sub_mem ‹_› ‹_›", f"exact {S}.smul_mem _ ‹_›",
                         f"exact {S}.zero_mem", f"exact {S}.neg_mem ‹_›",
                         f"exact {S}.mul_mem ‹_› ({S}.inv_mem ‹_›)", f"exact {S}.mul_mem ({S}.inv_mem ‹_›) ({S}.inv_mem ‹_›)",
                         f"exact {S}.add_mem ({S}.smul_mem _ ‹_›) ({S}.smul_mem _ ‹_›)",
                         "(exact Subgroup.subset_closure (by simp))", "(exact Submodule.subset_span (by simp))",
                         "(rw [LinearMap.mem_ker] at *; simp [map_add, map_sub, map_smul, *])",
                         "(simp only [LinearMap.mem_ker] at *; simp_all)"]
                alts += [f"exact {S}.mul_mem (by tauto) (by tauto)", f"exact {S}.add_mem (by tauto) (by tauto)",
                         f"exact {S}.sub_mem (by tauto) (by tauto)", f"exact {S}.smul_mem _ (by tauto)",
                         f"exact {S}.inv_mem (by tauto)", f"exact {S}.neg_mem (by tauto)"]
                if "⊔" in S:  # U + W: a sum u + w, or something already in U or in W
                    alts += ["exact Submodule.add_mem_sup ‹_› ‹_›", "exact Submodule.add_mem_sup (by tauto) (by tauto)",
                             "exact Submodule.mem_sup_left ‹_›", "exact Submodule.mem_sup_right ‹_›",
                             "exact Subgroup.mul_mem_sup ‹_› ‹_›", "exact Subgroup.mul_mem_sup (by tauto) (by tauto)"]
                alts += [f"exact {c} ‹_›" for c in cites] + [f"exact {c} (by tauto)" for c in cites]
        if isinstance(e, (A.BinOp, A.Chain)) and ("≤" in lean or "⊆" in lean or "<" in lean) \
                and (kinds & {"subgroup", "subspace", "group", "vspace"} or "span" in lean or "closure" in lean):
            alts += LATTICE + [f"exact {c}" for c in cites]
            alts += [f"exact le_trans {a} {b}" for a in st.facts[-4:] for b in st.facts[-4:] if a != b]
            alts += [f"exact Submodule.span_mono {c}" for c in cites]
            alts += ["(intro x hx; simp_all)", "(intro x hx; exact ‹_ ≤ _› (‹_ ≤ _› hx))"]
        if "linmap" in kinds:
            cl = ", ".join(cites)
            alts += ["(simp [map_add, map_sub, map_smul])", "(simp only [map_add, map_sub, map_smul, map_zero])",
                     f"(simp [map_add, map_sub, map_smul, {cl}])" if cl else "simp", "simp", "(rw [map_sub])",
                     "exact map_zero _", "(simp_all [map_sub, sub_eq_zero])"]
        if "mat" in kinds or "Matrix" in lean:  # matrices: + and · without commutativity
            alts += ["abel", "noncomm_ring", "(simp only [Matrix.mul_assoc]; noncomm_ring)", "(rw [Matrix.mul_assoc])",
                     "(rw [← Matrix.mul_assoc])", "(simp [Matrix.mul_assoc])", "module"]
            for c in cites:  # A = 1 − A·B gives A + A·B = 1; or put the cited equation in, then expand
                alts += [f"(rw [← sub_eq_zero] at {c} ⊢; convert {c} using 1; abel)", f"(rw [{c}]; noncomm_ring)",
                         f"(rw [← {c}]; noncomm_ring)", f"(simp only [{c}]; noncomm_ring)"]
        if "![" in lean or "Matrix" in lean:
            alts += ["(simp [Matrix.det_fin_two, Matrix.det_fin_three]; ring)",  # det with letters: expand, then algebra
                     "(norm_num [Matrix.det_fin_two, Matrix.det_fin_three]; ring)",
                     "(subst_vars; ext i; fin_cases i <;> simp <;> ring)",  # vectors given by hypothesis, entry by entry
                     *[f"(simp only [{c}]; ext i; fin_cases i <;> simp <;> ring)" for c in cites],  # (U): u₁ = … and …
"(ext i; fin_cases i <;> simp <;> norm_num)",
                     "(ext i; fin_cases i <;> simp [Matrix.mulVec, dotProduct, Fin.sum_univ_succ] <;> norm_num)",
                     "(simp [Matrix.det_fin_two, Matrix.det_fin_three])", "(norm_num [Matrix.det_fin_two, Matrix.det_fin_three])",
                     "(simp; norm_num)", "norm_num",
                     "(simp [← Matrix.ext_iff, Fin.forall_fin_succ])", "(simp [funext_iff, Fin.forall_fin_succ])",  # ≠ 0
                     "(ext i j; fin_cases i <;> fin_cases j <;> simp [Matrix.mul_apply, Fin.sum_univ_succ] <;> norm_num)"]
        if "≡" in lean:
            alts += ["(simp only [Int.ModEq, Nat.ModEq] at *; omega)", "(rw [Int.modEq_iff_dvd]; exact ⟨_, by ring⟩)",
                     "decide"]
        return alts

    # ── openers ──────────────────────────────────────────────────────────────

    def _s_let(self, s: A.Sentence, st: State) -> Node | None:
        before, ps_before = list(st.goals), st.ps
        groups, cond = s.args["groups"], s.args["cond"]
        if st.ih and all(n == st.ih.get("var") for g in groups for n in g.names) and cond is None:
            declared = [self.tr.type_term(g.domain, st.env).text for g in groups if g.domain is not None]
            if any(d != "ℕ" for d in declared):
                raise QedSyntaxError(f"In an induction step, {groups[0].names[0]} is a natural number: write "
                                     f"Let {groups[0].names[0]} ∈ ℕ.")
            self._ok(s, st, None, before, ps_before, "✔", "the induction variable")
            return None  # Induction step: Let k ∈ ℕ.  (k is already there)
        for g in groups:
            for n in g.names:
                if st.bound(n):
                    raise QedSyntaxError(f"{n} already names something above. Choose a new letter.")
        env_before = dict(st.env)
        parts: list[str] = []
        for g in groups:
            parts += self._binder_parts(g, st.env, st.labels, st.shown, None)
        hyp = None
        if cond is not None:
            hyp = self._fact_name(s, st)
            parts.append(f"({hyp} : {self.term(cond, st)})")
        elif s.label and parts and re.match(r"\(h[\w']+ : ", parts[-1]):  # Let x ∈ A.  (1): (1) is x ∈ A
            name = self._fact_name(s, st)
            parts[-1] = re.sub(r"^\(h[\w']+ : ", f"({name} : ", parts[-1])
            hyp = name
        tac = "intro " + " ".join(parts)
        cands = [tac] + [f"({pf}; {tac})" for pf in GOAL_FORMS] + \
                [f"(unfold {lean_name(d)}; {tac})" for d in self.tr.defs]
        won, resp, errs = self._send(cands, st)
        if won is None:
            st.env.clear()
            st.env.update(env_before)
            goal = _goal_line(self.display(before[0], st))
            if not goal.startswith("∀") and "→" not in goal:
                msg = (f"There is nothing to let here: what's left to show doesn't start with 'for all' or "
                       f"'if … then' — it is:  {goal}")
            else:
                msg = paper_friendly(errs[0]) if errs else "Lean didn't accept this."
                msg = f"This doesn't match what's left to show ({goal}). {msg}"
            self._fail(s, st, msg, before, ps_before, errs[0] if errs else "")
            return None
        self._advance(st, resp)
        for h in re.findall(r"\((h[\w']+) : [^()]*∈", tac):  # x ∈ A ∩ C: a fact the next line may use
            self._remember(st, h)
            st.shown.setdefault(h, "")
        if hyp:
            self._remember(st, hyp)
        self._ok(s, st, won, before, ps_before)
        return Node(won)

    def _s_suppose(self, s: A.Sentence, st: State, contra: bool = False) -> Node | None:
        before, ps_before = list(st.goals), st.ps
        prop = s.args["prop"]
        label = s.label or ("*" if contra and "*" not in st.labels else None)
        name = self._fact_name(s, st, label)
        cands = []
        if isinstance(prop, A.Binder) and prop.quant == "some":  # Suppose there is e ∈ ℝ with P
            pat, inner = self._exists_pattern(prop, st, name)
            if label:  # (H) may also be cited as the 'there is' statement itself: by …iff.mp(H)
                st.wholes[name] = f"{name}_whole"
                cands.append(f"(intro {name}_whole; obtain {pat} := id {name}_whole)")
            cands.append(f"rintro {pat}")
        else:
            plean = self.term(prop, st)
            if st.ih.get("ih") and not contra:  # Induction step: Suppose P(k).  (IH)
                cands.append(f"have {name} : {plean} := {st.ih['ih']}")
                if st.ih.get("strong") and isinstance(prop, A.Binder) and prop.quant == "all":
                    cands.append(f"have {name} : {plean} := by intro _m; intros; apply {st.ih['ih']} <;> "
                                 f"first | assumption | omega | linarith | simp_all")
            cands.append(f"intro ({name} : {plean})")
            if contra:
                opposite = self._opposite_of_goal(st, plean)
                if opposite is not None and opposite[0] is False:
                    raise QedSyntaxError(f"That isn't the opposite of what's left. The opposite of "
                                         f"{_goal_line(before[0])} is {opposite[1]}: suppose that.")
                if opposite is not None:  # equivalent: keep exactly the sentence's P as the hypothesis
                    cands.append(f"(by_contra hneg; have {name} : {plean} := "
                                 f"(show (¬ ({_raw_target(before[0])})) ↔ ({plean}) by ({EQUIV})).mp hneg; "
                                 f"clear hneg)")
            cands += [f"({pf}; intro ({name} : {plean}))" for pf in GOAL_FORMS]
        won, resp, errs = self._send(cands, st)
        if won is None:
            goal = _goal_line(self.display(before[0], st))
            if contra:
                msg = (f"Lean couldn't set up this contradiction. What's left to show is:  {goal}.  "
                       f"Suppose the opposite of that.")
            elif goal.startswith("∀"):
                msg = f"What's left starts with 'for every' ({goal}): write  Let … ∈ … .  first."
            elif "→" not in goal and "⇒" not in goal and not goal.startswith("¬"):
                msg = (f"There's nothing to suppose here: what's left to show isn't 'if … then …' — it is:  {goal}. "
                       f"To argue by contradiction, write: Suppose, for contradiction, <the opposite>.")
            elif isinstance(prop, A.BinOp) and prop.op == "=>" and " ⇒ " in goal \
                    and not errors_of(self.s._tac(f"show {plean}", ps_before)):  # Suppose P ⇒ Q: the whole goal
                hyp, concl = goal.split(" ⇒ ", 1)
                msg = (f"That is the whole 'if … then …' you are proving, so it can't be supposed. "
                       f"Suppose only the 'if' part, then show the rest:  Suppose {hyp}, then {concl}.")
            else:
                msg = f"This isn't the 'if' part of what's left to show:  {goal}"
            self._fail(s, st, msg, before, ps_before, errs[0] if errs else "")
            return None
        self._advance(st, resp)
        self._remember(st, name)
        parts = self._split_and(prop, name, st)
        self._ok(s, st, won, before, ps_before)
        return _seq([Node(won)] + parts)

    def _split_and(self, prop: A.Expr, name: str, st: State) -> list[Node]:
        """`Suppose a ∈ H and b ∈ H.`: each part is a fact of its own too."""
        if not (isinstance(prop, A.BinOp) and prop.op == "and"):
            return []
        tac = f"have ⟨{name}_l, {name}_r⟩ := {name}"
        won, resp, _ = self._send([tac], st)
        if won is None:
            return []
        self._advance(st, resp)
        for k, part in enumerate((f"{name}_l", f"{name}_r")):
            st.shown[part] = f"{st.shown.get(name, name)}, part {k + 1}"
        st.parts[name] = [f"{name}_l", f"{name}_r"]
        return [Node(won)]

    def _opposite_of_goal(self, st: State, plean: str) -> tuple[bool, str] | None:
        """Is P the opposite (negation) of what's left? (True, …) yes; (False, the real opposite) no;
        None when Lean can't read the goal back (then the ordinary checks decide)."""
        target = _raw_target(st.goals[0])
        if target.startswith("¬"):
            return None  # a 'not' goal: Suppose P is checked to be exactly what is negated
        probe = self.s._tac(_with_budget(f"have _eqv : (¬ ({target})) ↔ ({plean}) := by {EQUIV}"), st.ps)
        errs = errors_of(probe)
        if not errs and "proofState" in probe:
            return True, ""
        if any(w in (errs[0] if errs else "") for w in ("unknown", "expected", "unexpected", "elaborat")):
            return None
        neg = self.s._tac("(by_contra hneg; push_neg at hneg)", st.ps)
        shown = next((line.split(":", 1)[1].strip() for g in neg.get("goals", [])[:1] for line in g.splitlines()
                      if line.startswith("hneg :")), None)
        return False, pretty_expr(shown) if shown else "its negation"

    def _s_contra(self, s: A.Sentence, st: State) -> Node | None:
        if s.args["prop"] is None:  # Suppose not.
            before, ps_before = list(st.goals), st.ps
            name = self._fact_name(s, st, s.label or "*")
            won, resp, errs = self._send([f"by_contra! {name}", f"intro {name}"], st)
            if won is None:
                self._fail(s, st, "Lean couldn't set up the contradiction here.", before, ps_before)
                return None
            self._advance(st, resp)
            self._remember(st, name)
            self._ok(s, st, won, before, ps_before)
            return Node(won)
        return self._s_suppose(s, st, contra=True)

    def _exists_pattern(self, prop: A.Binder, st: State, name: str) -> tuple[str, A.Expr]:
        pieces = []
        body = prop.body
        for g in prop.groups:
            if g.domain is not None and self.tr._is_type(g.domain, st.env):
                k = self.tr._kind_of_type(g.domain, st.env)
                ty = self.tr.type_term(g.domain, st.env).text
                for n in g.names:
                    st.env[n] = k
                    pieces.append(f"({lean_name(n)} : {ty})")  # the declared type is checked
            elif g.domain is not None:
                dom = self.term(g.domain, st)
                for n in g.names:
                    st.env[n] = Kind("num", "ℝ")
                    pieces += [lean_name(n), f"(h{lean_name(n)} : {lean_name(n)} ∈ {dom})"]
            else:
                op, bound = g.pred
                for n in g.names:
                    st.env[n] = self.tr._pred_kind(g, st.env)
                    pieces += [lean_name(n), f"(h{lean_name(n)} : {lean_name(n)} {OPS[op][0]} {self.term(bound, st)})"]
        pieces.append(f"({name} : {self.term(body, st)})")
        return "⟨" + ", ".join(pieces) + "⟩", body

    def _s_take(self, s: A.Sentence, st: State) -> Node | None:
        before, ps_before = list(st.goals), st.ps
        name, value = s.args["name"], s.args["value"]
        for n, _ in s.args.get("pairs") or [(name, value)]:
            if st.bound(n):
                raise QedSyntaxError(f"{n} already names something above, so it can't name your choice too. "
                                     f"Use a new letter, e.g. Take m = … .")
        v = self.term(value, st)
        raw_goal = next((l[1:].strip() for l in reversed(before[0].splitlines()) if l.startswith("⊢")), "")
        goal = _goal_line(before[0])
        if raw_goal.startswith("∀") or (raw_goal.startswith("¬") is False and " → " in raw_goal and "∃" not in raw_goal.split(" → ")[0]):
            what = "for every …" if raw_goal.startswith("∀") else "if … then …"
            fix = "Let … ∈ … ." if raw_goal.startswith("∀") else "Suppose … ."
            self._fail(s, st, f"What's left says '{what}': that value is given to you, not chosen. Write  {fix}",
                       before, ps_before)
            return None
        wants_witness = raw_goal.startswith(("∃", "Even", "Odd")) or " ∣ " in raw_goal
        pairs = s.args.get("pairs") or [(name, value)]
        vs = ", ".join(self.term(x, st) for _, x in pairs)
        if not wants_witness:  # a definition may hide a 'there is' (span, divides): try opening it
            use = f"use (discharger := skip) {vs}"
            counter = [f"(push_neg; {use})"] if raw_goal.startswith("¬") else []  # not every x …: a counterexample
            won, resp, _ = self._send(counter + [f"({pf}; {use})" for pf in GOAL_FORMS], st)
            if won is not None:
                for n, x in pairs:
                    st.env["__aliases__"][n] = x
                self._advance(st, resp)
                self._ok(s, st, won, before, ps_before)
                return Node(won)
            st.env["__aliases__"][name] = value  # Let x = e: from now on x means e
            self._ok(s, st, None, before, ps_before, "✔", f"{name} stands for {v}")
            return None
        pairs = s.args.get("pairs") or [(name, value)]
        v = ", ".join(self.term(x, st) for _, x in pairs)
        use = f"use (discharger := skip) {v}"
        cands = ([f"(rw [even_iff_exists_two_mul]; {use})", use] if raw_goal.startswith("Even") else [use])
        won, resp, errs = self._send(cands, st)
        if won is None:
            self._fail(s, st, f"Lean didn't accept {v} as the choice here. {paper_friendly(errs[0]) if errs else ''}",
                       before, ps_before, errs[0] if errs else "")
            return None
        left = _raw_target(resp.get("goals", [""])[0]) if resp.get("goals") else ""
        if left and re.search(r"[A-Za-z_\u0391-\u03c9]", left):  # a choice that makes what's left false: say so here
            # (only with a variable in it: Lean's printed numbers alone lose their type when read back)
            bad = self.s._tac(_with_budget(f"have _bad : ¬ ({left}) := by first | (norm_num; done) | omega | "
                                           f"(intro hh; linarith) | (intro hh; norm_num at hh) | decide"), resp["proofState"])
            if not errors_of(bad) and "proofState" in bad:
                self._fail(s, st, f"With this choice, what's left is false: {pretty_expr(left)}. Choose another value.",
                           before, ps_before)
                return None
        for n, x in pairs:
            st.env["__aliases__"][n] = x
        self._advance(st, resp)
        self._ok(s, st, won, before, ps_before)
        return Node(won)

    def _s_define(self, s: A.Sentence, st: State) -> Node | None:
        """Let m = n! + 1.  A new name for a value, never a choice: from now on m means n! + 1."""
        before, ps_before = list(st.goals), st.ps
        name, value = s.args["name"], s.args["value"]
        if st.bound(name):
            raise QedSyntaxError(f"{name} already names something above. Choose a new letter.")
        v = self.term(value, st)
        errs = errors_of(self.s._tac(f"have _value := ({v})", st.ps))  # every name in the value must be known
        if errs:
            raise QedSyntaxError(paper_friendly(errs[0]))
        st.env["__aliases__"][name] = value
        self._ok(s, st, None, before, ps_before, "✔", f"{name} stands for {pretty_expr(v)}")
        return None

    def _s_obtain(self, s: A.Sentence, st: State) -> Node | None:
        before, ps_before = list(st.goals), st.ps
        self._pending: list[Node] = []
        cites, _ = self._cites(s, st)
        names, domain = s.args["names"], s.args["domain"]
        for n in names:
            if st.bound(n):
                raise QedSyntaxError(f"{n} already names something above. Name the new one differently, "
                                     f"e.g. There is m ∈ … with … .")
        env_before = dict(st.env)
        k = None
        if domain is not None and self.tr._is_type(domain, st.env):
            k = self.tr._kind_of_type(domain, st.env)
        for n in names:
            st.env[n] = k or Kind("num", None)
        hyp = self._fact_name(s, st)
        plean = self.term(s.args["prop"], st)
        member = domain is not None and k is None
        dom = self.term(domain, st) if domain is not None else None
        ty = self.tr.type_term(domain, st.env).text if k else None
        pieces = [f"({lean_name(n)} : {ty})" if ty else lean_name(n) for n in names]  # the declared type is checked
        if member:
            pieces = [p for n in names for p in (lean_name(n), f"(h{lean_name(n)} : {lean_name(n)} ∈ {dom})")]
        pat = "⟨" + ", ".join(pieces + [f"({hyp} : {plean})"]) + "⟩"
        cands = [f"obtain {pat} := {c}" for c in cites]
        cands += [f"obtain {pat} := {c}{us}" for c in cites for us in (  # (IH) with m = n − 2: its 'if' part too
                  " (by first | assumption | omega | linarith)",
                  " (by first | assumption | omega | linarith) (by first | assumption | omega | linarith)")]
        cands += [f"(rw [{pf}] at {c}; obtain {pat} := {c})" for c in cites if re.fullmatch(r"[\w']+", c)
                  for pf in HYP_FORMS]
        binder = " ".join(lean_name(n) for n in names) + (f" : {self.tr.type_term(domain, st.env).text}" if k else "")
        ex = f"∃ {binder}, {plean}" if not member else f"∃ {binder} ∈ {dom}, {plean}"
        pat_plain = "⟨" + ", ".join(pieces + [hyp]) + "⟩"
        cands += [f"obtain {pat_plain} : {ex} := by {alt}" for alt in
                  self._strictly(self._alternatives(None, ex, cites, st) + [f"exact ⟨_, {c}⟩" for c in cites], cites, st)]
        groups = self._groups
        won, resp, errs, unused = self._send_reasoned(cands, st, groups)
        if won is None:
            st.env.clear()
            st.env.update(env_before)
            src = ", ".join(st.shown.get(c, c) for c in cites) or "the lines above"
            self._fail(s, st, f"I can't get this from {src}. Is that the fact that says 'there is …'?",
                       before, ps_before, errs[0] if errs else "")
            return None
        verdict = self._reason_check(s, st, unused, groups, won, before, ps_before)
        if verdict is None:
            st.env.clear()
            st.env.update(env_before)
            return None
        self._advance(st, resp)
        self._remember(st, hyp)
        parts = self._split_and(s.args["prop"], hyp, st)
        vs = ", ".join(lean_name(n) for n in names)
        closer, cresp, _ = self._send([f"exact ⟨{vs}, {hyp}⟩"] + ([f"exact ⟨{vs}, h{lean_name(names[0])}, {hyp}⟩"]
                                      if member and len(names) == 1 else []), st)
        if closer is not None and len(cresp.get("goals", [])) < len(st.goals):  # it was what's left to show
            st.done_ps = st.ps
            self._advance(st, cresp)
            parts.append(Node(closer))
        self._ok(s, st, won, before, ps_before, *verdict)
        return _seq(self._pending + [Node(won)] + parts)

    def _s_fact(self, s: A.Sentence, st: State, extra_forms: bool = False) -> Node | None:
        before, ps_before = list(st.goals), st.ps
        self._pending = []
        prop = s.args["prop"]
        cites, defs = self._cites(s, st)
        name = self._fact_name(s, st)
        chain = isinstance(prop, A.Chain) and set(prop.ops) <= TRANSITIVE and prop.modulus is None
        groups = list(self._groups)
        if s.reason is None and (s.args.get("opener") in CONSEQUENCE or s.kind == "that_is") and st.fresh:
            groups.append(("the line above", [st.fresh, *st.parts.get(st.fresh, [])]))
        self._groups = groups  # a chain checks them too
        unused = None
        if chain:
            ps0, goals0 = st.ps, list(st.goals)
            tac = self._chain(s, prop, cites, defs, st, name, before, ps_before)
            if tac is None:
                return None
            unused, self._chain_unused = self._chain_unused, None
            if unused and not self.strict:  # the links went around the reason: again, with only it in view
                kept = st.ps, list(st.goals), self._chain_links
                st.ps, st.goals = ps0, goals0
                again = self._chain(s, prop, cites, defs, st, name, before, ps_before, probe=True)
                if again is not None and self._chain_unused is None:
                    tac, unused = again, None
                else:
                    st.ps, st.goals, self._chain_links = kept
                self._chain_unused = None
        else:
            variants, first_err = [], None  # 2·(7/2) = 7: as ℕ, 7/2 would be 3
            readings = self._number_variants(prop, st)
            if len(readings) > 1 and st.goals:  # restating what's left: read the numbers as the goal does
                fits = [v for v in readings if not errors_of(self.s._tac(f"show {v}", st.ps))]
                readings = fits[:1] or readings
            for v in readings:
                errs = errors_of(self.s._tac(f"have {name} : {v} := by sorry", st.ps))
                if errs:
                    first_err = first_err or errs[0]
                else:
                    variants.append(v)
                    if len(readings) > 1 and v != readings[-1]:
                        break  # an exact reading elaborates: the as-written (ℕ) reading is not used
            if not variants:
                self._fail(s, st, paper_friendly(first_err), before, ps_before, first_err)
                return None
            plean = variants[0]
            tac = None
            for plean in variants:
                alts = self._alternatives(prop, plean, cites, st, defs)
                if s.args.get("opener") == "Similarly" and st.last_alt:
                    alts = [st.last_alt] + alts  # the same kind of step as the line before
                alts = self._strictly(alts, cites, st)
                # when the first proof goes around the reason: steps from the reason itself, then every
                # step with only the cited lines (and the line above) in view
                deriving = self._strictly(self._deriving(cites, st) + ([] if self.strict else alts), cites, st,
                                          force=True) if groups else []
                tac, resp, errs, unused = self._send_reasoned([f"have {name} : {plean} := by {a}" for a in alts],
                                                              st, groups, deriving=[f"have {name} : {plean} := by {a}"
                                                                                    for a in deriving])
                if tac is not None:
                    break
            lines = [c for c in cites if re.fullmatch(r"[\w']+", c)]
            if tac is None and s.reason is not None and lines:  # a step from what's cited, by a library lemma
                search = f"have {name} : {plean} := by (set_option maxHeartbeats 100000 in exact? using {', '.join(lines)})"
                tac, resp, errs = self._send([search], st)
                tac = _found(tac, resp) if tac is not None else None
            if tac is None and st.after_gap:
                return self._provisional(s, st, name, f"have {name} : {plean} := by sorry", before, ps_before)
            if tac is None:
                self._cant_see(s, st, plean, cites, before, ps_before)
                return None
            self._advance(st, resp)
            st.last_alt = tac.split(":= by ", 1)[1] if ":= by " in tac else None
        verdict = self._reason_check(s, st, unused, groups, tac, before, ps_before)
        if verdict is None:
            return None
        self._remember(st, name)
        node_list = self._pending + [Node(tac)] + (self._split_and(prop, name, st) if not chain else [])
        links = getattr(self, "_chain_links", None)
        self._chain_links = None
        # the sentence states what was left to show (or one side of an `or`), maybe with the numbers
        # worked out differently (2·3 < 2x for 2x > 6), or for all letters at once (Then ∀ a, b ∈ ℝ, …)
        target = _raw_target(st.goals[0]) if st.goals else ""
        same = not chain and _relation(target) is not None and _relation(target) == _relation(plean)
        letters = (("", " _", " _ _", " _ _ _") if plean.startswith("∀") else ("",)) if same else ()
        closer, resp, _ = self._send([f"exact {name}", f"exact Or.inl {name}", f"exact Or.inr {name}"]
                                     + ([f"exact {links}"] if links else [])
                                     + [f"(convert {name}{us} using 2 <;> first | (norm_num; done) | (ring_nf; done))"
                                        for us in letters], st)
        if closer is not None and len(resp.get("goals", [])) < len(st.goals):
            st.done_ps = st.ps
            self._advance(st, resp)
            node_list.append(Node(closer))
        inline, detail, status = verdict
        self._ok(s, st, tac, before, ps_before, inline, detail, status)
        return _seq(node_list)

    def _strictly(self, alts: list[str], cites: list[str], st: State, force: bool = False) -> list[str]:
        """In strict mode, give Lean only the line above and the cited lines (and the parts of an
        'and' among them): a reason that doesn't suffice is refused instead of silently helped.
        force=True does the same outside strict mode (a proof found so rests on what's cited)."""
        if not self.strict and not force:
            return alts
        names = set()
        for c in cites + ([st.last] if st.last else []):
            for word in re.findall(r"[A-Za-z_][\w']*", c):
                if word in st.facts or word in st.labels.values() or any(word in v for v in st.parts.values()) \
                        or word in st.wholes.values() \
                        or re.fullmatch(r"since\d+_\d+", word):  # a 'since' part, proved just before
                    names.add(word)
                    names.update(st.parts.get(word, []))
        keep = " ".join(sorted(names))
        return [f"(clear * -{(' ' + keep) if keep else ''}; {a})" for a in alts]

    def _number_variants(self, e: A.Expr, st: State) -> list[str]:
        """How to read a formula. With no variables: over ℝ, then in its exact literal type (ℤ, ℚ) —
        never first as natural numbers, where 2 − 3 = 0 and 7/2 = 3 would be 'true'. The reading
        as written comes last, for things that have no ℝ reading (matrices, sets)."""
        plain = self.term(e, st)
        out: list[str] = []
        if not _has_names(e, st.env):
            tr = self.tr
            for ty in dict.fromkeys(("ℝ", tr._literal_type(e, st.env), "ℚ", "ℤ")):  # the goal's type is among them
                if not ty:
                    continue
                tr._ascribe = tr._default_ty = ty
                tr._container_typed = False
                try:
                    out.append(tr._t(e, dict(st.env)).text)
                except QedSyntaxError:
                    pass
                finally:
                    tr._ascribe = tr._default_ty = None
        return list(dict.fromkeys(out + [plain]))

    def _chain(self, s, prop: A.Chain, cites, defs, st: State, name, before, ps_before,
               probe: bool = False) -> str | None:
        """Then a = b ≤ c: each link by its own standard step, then calc gives a ≤ c.
        probe=True: only the cited lines in view, and a failure is quiet (None)."""
        terms = [self.term(t, st) for t in prop.terms]
        links = []
        for k, (op, lhs, rhs, ast_l, ast_r) in enumerate(zip(prop.ops, terms, terms[1:], prop.terms, prop.terms[1:])):
            sym = OPS[op][0]
            link = f"{lhs} {sym} {rhs}"
            check = self.s._tac(f"have _link : {link} := by sorry", st.ps)
            if errors_of(check):
                self._fail(s, st, paper_friendly(errors_of(check)[0]), before, ps_before, errors_of(check)[0])
                return None
            alts = self._strictly(self._alternatives(A.BinOp(op, ast_l, ast_r), link, cites, st, defs), cites, st,
                                  force=probe)
            won, _, _ = self._send([f"have _link : {link} := by {a}" for a in alts], st, budget=True)
            if won is None and probe:
                return None
            if won is None:
                self._fail(s, st, f"I can't see why {lhs} {sym} {rhs} (step {k + 1} of the chain). "
                           "Add a line in between, or say why: … by (label)", before, ps_before)
                return None
            links.append((sym, rhs, won.split(":= by ", 1)[1]))
        ops = [op for op in prop.ops]
        strict = any(o in ("<", ">") for o in ops)
        down = any(o in (">", ">=") for o in ops)
        rel = (">" if strict else "≥") if down else (("<" if strict else "≤") if any(o != "==" for o in ops) else "=")
        if "dvd" in ops:  # a ∣ b ∣ c gives a ∣ c
            rel = "∣"
        body = "\n".join(f"    {terms[0] if k == 0 else '_'} {sym} {rhs} := by {proof}" for k, (sym, rhs, proof) in enumerate(links))
        tac = f"have {name} : {terms[0]} {rel} {terms[-1]} := by\n  calc\n{body}"
        won, resp, errs, self._chain_unused = self._send_reasoned([tac], st, self._groups)
        if won is None and probe:
            return None
        if won is None:
            self._fail(s, st, "Lean couldn't put the chain together: " + (paper_friendly(errs[0]) if errs else ""),
                       before, ps_before, errs[0] if errs else "")
            return None
        self._advance(st, resp)
        if len(links) > 1:  # every link holds too: 0 < x ≤ 2x also says 0 < x and x ≤ 2x
            lhs = [terms[0]] + [rhs for _, rhs, _ in links[:-1]]
            conj = " ∧ ".join(f"({l} {sym} {rhs})" for l, (sym, rhs, _) in zip(lhs, links))
            proofs = ", ".join(f"by {proof}" for _, _, proof in links)
            each = f"have {name}_links : {conj} := ⟨{proofs}⟩"
            ok, resp2, _ = self._send([each], st)
            if ok is not None:
                self._advance(st, resp2)
                won = f"{won}\n{each}"
                self._chain_links = f"{name}_links"
                st.shown[f"{name}_links"] = f"{st.shown.get(name, name)}, each step"
        return won

    def _provisional(self, s: A.Sentence, st: State, name: str | None, tac: str, before, ps_before) -> Node | None:
        """After a … gap, a line that doesn't follow yet is accepted for now (it may rest on the gap)."""
        won, resp, errs = self._send([tac], st)
        if won is None:
            self._fail(s, st, paper_friendly(errs[0]) if errs else "Lean didn't accept this.", before, ps_before)
            return None
        self._advance(st, resp)
        if name:
            self._remember(st, name)
        st.after_gap = False
        self._result(s.lineno, "warn", "⚠ accepted for now — it should follow once the … above is filled",
                     "Lean can't prove this line yet from what's above; it may need the sentences that go in the … gap.",
                     st=st, before=before, ps_before=ps_before, lean=tac, kind=s.kind)
        return Node(tac)

    def _cant_see(self, s, st: State, plean: str, cites, before, ps_before) -> None:
        refute = self.s._tac(_with_budget(f"have _no : ¬ ({plean}) := by first | (intro hh; linarith) | "
                                          f"(intro hh; norm_num at hh) | (norm_num; done) | (intro hh; simp_all)"), st.ps)
        prop = s.args.get("prop")
        relation = isinstance(prop, (A.BinOp, A.Chain)) and (
            getattr(prop, "op", None) in ("==", "<", "<=", ">", ">=") or isinstance(prop, A.Chain))
        if not errors_of(refute) and "proofState" in refute:
            msg = "This is false here: Lean proved the opposite from what we know so far."
        elif relation and getattr(prop, "op", None) == "==" and not cites:
            msg = ("The two sides aren't equal by algebra. Is the line true? Try a number, e.g. 1. "
                   "If it rests on an earlier line, say so: … by (label)")
        else:
            whole = [c for c in cites if not any(c in parts for parts in st.parts.values() if any(p in cites for p in parts) and
                                                 next((k for k, v in st.parts.items() if c in v), None) in cites)]
            src = ", ".join(st.shown.get(c, c) or "the line above" for c in whole) if whole else "the lines above"
            msg = (f"I can't see why this follows from {src}. Add a line in between, or say why: "
                   "… by (label)  or  … since …")
            if relation:
                msg += ". Is it true? Try numbers for the letters."
            if s.kind == "block" and not s.children:
                msg += " (If the lines below prove it, indent them under it.)"
        self._fail(s, st, msg, before, ps_before)

    def _s_that_is(self, s: A.Sentence, st: State) -> Node | None:
        return self._s_fact(s, st)

    def _s_block(self, s: A.Sentence, st: State) -> Node | None:
        if not s.children:
            return self._s_fact(s, st)
        before, ps_before = list(st.goals), st.ps
        name = self._fact_name(s, st)
        plean = self.term(s.args["prop"], st)
        won, resp, errs = self._send([f"(have {name} : {plean} := ?_; swap)"], st)
        if won is None:
            self._fail(s, st, paper_friendly(errs[0]) if errs else "Lean didn't accept this.", before, ps_before,
                       errs[0] if errs else "")
            return None
        self._advance(st, resp)
        self._ok(s, st, won, before, ps_before, "✔", "proved by the indented lines below")
        target = len(st.goals) - 1
        saved = st.scope()  # what the block introduces stays inside it
        st.target, st.done_ps = target, None
        inner = self._block(s.children, st)
        ok = not st.failed and self._finish_part(s, st, target, inner)
        st.restore(saved)
        if not ok:
            return None
        self._remember(st, name)
        return Node(f"have {name} : {plean} := by", [inner])

    def _finish_part(self, s: A.Sentence, st: State, target: int, inner: list[Node]) -> bool:
        """After a block: its goal must be closed (the last line usually states it)."""
        if len(st.goals) <= target:
            return True
        before = list(st.goals)
        if st.after_gap:  # the block ends with …: it stays open
            won, resp, _ = self._send(["sorry"], st)
            self._advance(st, resp)
            inner.append(Node("sorry"))
            st.after_gap = False
            return True
        closed = self._close(st)
        if closed is not None and len(st.goals) <= target:
            inner.append(Node(closed))
            return True
        last = _last_line(s.children) or s.lineno
        left = _goal_line(self.display(before[0], st))
        try:
            left = pretty_expr(left)  # as the proof writes it: ∑ᵢ₌₀ᵏ⁺¹, not Finset.range
        except Exception:
            pass
        msg = ("This part isn't finished: the goal pane shows what is still to show. Write the sentences that "
               "prove it, indented under this line (Space o writes their outline).")
        self._result(last, "error", "✘ this part isn't finished — still to show: " + left, msg, st=st)
        st.failed = True
        return False

    def _close(self, st: State) -> str | None:
        """`Done.` and the end of a block: the goal from what we have (cheap steps only)."""
        recent = list(reversed(st.facts[-4:]))
        logic = ["assumption"] + [f"exact {c}" for c in recent] + [
            "(constructor <;> assumption)", "tauto", "(exact Set.Subset.antisymm ‹_› ‹_›)", "(exact le_antisymm ‹_› ‹_›)",
            "exact Or.inl ‹_›", "exact Or.inr ‹_›"]
        cands = logic if self.strict else logic + ["linarith", "module", "(simp_all; done)", "norm_num", "positivity",
                                                   "nlinarith", "omega"]
        won, resp, _ = self._send(cands, st, budget=True, close=True)
        if won is None:
            return None
        self._advance(st, resp)
        return won

    def _s_done(self, s: A.Sentence, st: State) -> Node | None:
        before, ps_before = list(st.goals), st.ps
        if self.strict:
            raise QedSyntaxError("Here, say what follows instead of Done: write the last line, Then … .")
        won = self._close(st)
        if won is None and st.after_gap:
            return self._provisional(s, st, None, "sorry", before, ps_before)
        if won is None:
            self._fail(s, st, "Not done yet — still to show:  " + _goal_line(self.display(before[0], st)), before,
                       ps_before)
            return None
        self._ok(s, st, won, before, ps_before)
        return Node(won)

    def _s_contradiction(self, s: A.Sentence, st: State) -> Node | None:
        before, ps_before = list(st.goals), st.ps
        self._pending = []
        cites, _ = self._cites(s, st)
        alts = self._alternatives(A.Name("false"), "False", cites, st)
        is_false = _goal_line(before[0]) == "False"
        cands = alts if is_false else [f"(exfalso; {a})" for a in alts]
        groups = self._groups
        won, resp, errs, unused = self._send_reasoned(cands, st, groups, close=True)
        if won is None and st.after_gap:
            return self._provisional(s, st, None, "sorry", before, ps_before)
        if won is None:
            self._fail(s, st, "I don't see the contradiction yet. Which two lines clash? Write the clash as a line, "
                       "e.g.  Then −1 ≥ 0.", before, ps_before)
            return None
        verdict = self._reason_check(s, st, unused, groups, won, before, ps_before)
        if verdict is None:
            return None
        self._advance(st, resp)
        self._ok(s, st, won, before, ps_before, *verdict)
        return _seq(self._pending + [Node(won)])

    def _s_show(self, s: A.Sentence, st: State) -> Node | None:
        before, ps_before = list(st.goals), st.ps
        plean = self.term(s.args["prop"], st)
        cands = [f"show {plean}"] + [f"({pf}; show {plean})" for pf in GOAL_FORMS] + \
                [f"(unfold {lean_name(d)}; show {plean})" for d in self.tr.defs]
        won, resp, errs = self._send(cands, st)
        if won is None:
            self._fail(s, st, "That's not what's left to show. Left to show:  " + _goal_line(self.display(before[0], st)),
                       before, ps_before, errs[0] if errs else "")
            return None
        self._advance(st, resp)
        self._ok(s, st, won, before, ps_before)
        return Node(won)

    def _s_suffices(self, s: A.Sentence, st: State) -> Node | None:
        before, ps_before = list(st.goals), st.ps
        name = self._fact_name(s, st)
        plean = self.term(s.args["prop"], st)
        alts = ["exact " + name, f"linarith [{name}]", f"(simpa using {name})", "tauto", f"nlinarith [{name}]",
                "(intro hh; linarith)", "(simp_all; done)", f"(exact fun _ => {name})"]
        won, resp, errs = self._send([f"suffices {name} : {plean} by {a}" for a in alts], st, budget=True)
        if won is None:
            self._fail(s, st, "I can't see why that would be enough for what's left to show:  "
                       + _goal_line(self.display(before[0], st)), before, ps_before)
            return None
        self._advance(st, resp)
        self._ok(s, st, won, before, ps_before)
        return Node(won)

    def _s_gap(self, s: A.Sentence, st: State) -> Node | None:
        """`…`: sentences still to write. Take m = … : a choice still to make."""
        before, ps_before = list(st.goals), st.ps
        if s.args.get("choose"):
            won, resp, _ = self._send(["sorry"], st)
            self._advance(st, resp)
            self._result(s.lineno, "warn", f"⚠ choose {s.args['choose']} — you need: "
                         + _goal_line(self.display(before[0], st)), "Replace … with your choice.", st=st, before=before, ps_before=ps_before,
                         lean="sorry", kind="gap")
            return Node("sorry")
        st.after_gap = True
        self._result(s.lineno, "warn", "⚠ … your part: still to show " + _goal_line(self.display(before[0], st)),
                     "Write the sentences that go here; the goal pane shows what you know and what's left.",
                     st=st, before=before, ps_before=ps_before, kind="gap")
        return None

    def _s_raw(self, s: A.Sentence, st: State) -> Node | None:
        before, ps_before = list(st.goals), st.ps
        won, resp, errs = self._send([s.args["lean"]], st)
        if won is None:
            self._fail(s, st, paper_friendly(errs[0]) if errs else "Lean rejected this.", before, ps_before,
                       errs[0] if errs else "")
            return None
        self._advance(st, resp)
        self._ok(s, st, won, before, ps_before)
        return Node(won)

    def _s_case(self, s, st):  # a lone case outside a group (shouldn't happen)
        return self._cases([s], st)

    _s_otherwise = _s_case

    def _s_base(self, s: A.Sentence, st: State) -> Node | None:
        self._fail(s, st, "A base case belongs right after  By induction on n.", list(st.goals), st.ps)
        return None

    _s_step = _s_base

    def _s_induction(self, s, st):
        return self._induction(s, [], st)

    # ── cases and induction ──────────────────────────────────────────────────

    def _cases(self, group: list[A.Sentence], st: State) -> Node | None:
        if st.failed:
            for c in group:
                self._blocked(c)
            return None
        first = group[0]
        before, ps_before = list(st.goals), st.ps
        props: list[str] = []
        names: list[str] = []
        for k, c in enumerate(group):
            if c.kind == "otherwise":
                if not props:
                    self._fail(c, st, "Otherwise needs a Case before it.", before, ps_before)
                    return None
                props.append(" ∧ ".join(f"¬({q})" for q in props))  # none of the cases above
            else:
                props.append(self.term(c.args["prop"], st))
            names.append(self._fact_name(c, st, c.label) if c.label else f"case{c.lineno + 1}")
            if not c.label:
                st.shown[names[-1]] = "the case"
        if len(props) == 1:
            props.append(f"¬({props[0]})")
            names.append(f"case{first.lineno + 1}b")
        disj = " ∨ ".join(f"({p})" for p in props)
        self._pending = []
        cites, _ = self._cites(first, st)
        alts = ["tauto", "omega", "exact em _", "exact le_or_lt _ _", "exact lt_or_le _ _", "exact lt_or_ge _ _",
                "exact Int.even_or_odd _", "exact Nat.even_or_odd _", "exact lt_trichotomy _ _", "exact eq_or_ne _ _",
                "exact (eq_or_ne _ _).symm",
                f"(by_cases hc : {props[0]}; exact Or.inl hc; exact Or.inr (by push_neg at hc; first | exact hc | linarith | omega))",
                f"(by_cases hc : {props[0]}; exact Or.inl hc; right; push_neg at hc; first | exact hc | linarith | omega | simp_all)"]
        alts += [f"(rcases {c} with hh | hh <;> tauto)" for c in cites]
        alts += [f"(rcases {c} with hh | hh | hh <;> tauto)" for c in cites]
        pat = " | ".join(names)
        won, resp, errs = self._send([f"obtain {pat} : {disj} := by {a}" for a in alts], st, budget=True)
        if won is None:
            self._fail(first, st, "I can't see why these cases cover everything. Make the last one  Otherwise:  or "
                       "cite the line that says 'or'.", before, ps_before)
            for c in group[1:]:
                self._blocked(c)
            return None
        self._advance(st, resp)
        blocks = []
        for k, c in enumerate(group):
            if st.failed:
                self._blocked(c)
                continue
            saved = st.scope()  # each case has only its own assumption, and keeps its names to itself
            self._remember(st, names[k])
            st.labels["the case"] = names[k]
            self._ok(c, st, won if k == 0 else None, before if k == 0 else list(st.goals),
                     ps_before if k == 0 else st.ps, "✔", f"in this case: {props[k]}")
            target = len(st.goals) - 1
            st.target, st.done_ps = target, None
            st.prev_case = (names[k - 1], blocks[-1]) if k and blocks else None
            pre = self._split_none(c, k, names[k], st) if c.kind == "otherwise" and k >= 2 else []
            inner = pre + self._block(c.children, st)
            ok = not st.failed and self._finish_part(c, st, target, inner)
            st.restore(saved)
            if not ok:
                return None
            blocks.append(inner)
        while len(blocks) < len(names):
            blocks.append([])
        return _seq(self._pending + [Node(won, blocks, bullets=True)])

    def _split_none(self, c: A.Sentence, k: int, name: str, st: State) -> list[Node]:
        """Otherwise (after two or more cases): 'none of the above' is one fact per case too."""
        pieces = [f"{name}_{j + 1}" for j in range(k)]
        won, resp, _ = self._send([f"have ⟨{', '.join(pieces)}⟩ := {name}"], st)
        if won is None:
            return []
        self._advance(st, resp)
        for j, piece in enumerate(pieces):
            st.shown[piece] = f"{st.shown.get(name, name)}, part {j + 1}"
        st.parts[name] = pieces
        return [Node(won)]

    def _s_similarly(self, s: A.Sentence, st: State) -> Node | None:
        """Similarly.  (a whole case): the steps of the case before, with this case's assumption."""
        before, ps_before = list(st.goals), st.ps
        if st.prev_case is None:
            raise QedSyntaxError("'Similarly.' on its own line finishes a case the way the case before it was "
                                 "finished; here there is no case before. Write the steps out.")
        cands = []
        if st.prev_case and st.prev_case[1] and st.facts:
            old, nodes = st.prev_case
            script = re.sub(rf"(?<![\w']){re.escape(old)}(?![\w'])", st.facts[-1], _emit(nodes, 2))
            cands.append("(\n" + script + ")")
        cands += self._strictly([a for a in self._alternatives(None, _raw_target(before[0]), [], st)
                                 if not a.startswith("exact ")], [], st)
        won, resp, errs = self._send(cands, st, budget=True, close=True)
        if won is None:
            self._fail(s, st, "This case isn't the same as the one before for Lean: write its steps out.",
                       before, ps_before, errs[0] if errs else "")
            return None
        self._advance(st, resp)
        self._ok(s, st, won, before, ps_before, "✔", "the same steps as the case before")
        return Node(won)

    def _s_contrapositive(self, s: A.Sentence, st: State) -> Node | None:
        """We prove the contrapositive: if not Q then not P.  (what's left is: if P then Q)"""
        before, ps_before = list(st.goals), st.ps
        raw = _raw_target(before[0])
        prop = s.args.get("prop")
        if prop is None:
            cands = ["contrapose!", "contrapose"]
        else:
            if not (isinstance(prop, A.BinOp) and prop.op == "=>"):
                raise QedSyntaxError("Write the contrapositive as  if … then … .")
            a, b = self.term(prop.left, st), self.term(prop.right, st)
            parity = "simp only [Int.not_odd_iff_even, Int.not_even_iff_odd, Nat.not_odd_iff_even, Nat.not_even_iff_odd]"
            from_a = (f"first | exact ha | (push_neg; exact ha) | (push_neg; linarith) | (push_neg; omega) | linarith | "
                      f"omega | ({parity} at ha ⊢; exact ha)")
            to_b = f"first | exact hb | (push_neg at hb ⊢; first | exact hb | linarith | omega) | tauto | ({parity} at hb ⊢; exact hb)"
            cands = [f"suffices hcp : ({a}) → ({b}) by {closer}" for closer in (
                "tauto", "(intro hp; by_contra hq; exact absurd hp (hcp hq))",
                f"(contrapose!; intro ha; have hb := hcp (by {from_a}); {to_b})")]
        if "→" not in raw:
            raise QedSyntaxError(f"What's left to show isn't 'if … then …', so it has no contrapositive. "
                                 f"It is:  {_goal_line(self.display(before[0], st))}")
        won, resp, errs = self._send(cands, st, budget=True)
        if won is None:
            self._fail(s, st, "That isn't the contrapositive of what's left to show:  "
                       f"{_goal_line(self.display(before[0], st))}.  Swap the two sides and negate both.",
                       before, ps_before, errs[0] if errs else "")
            return None
        self._advance(st, resp)
        self._ok(s, st, won, before, ps_before, "✔", "now show the contrapositive")
        return Node(won)

    def _strong_induction(self, s: A.Sentence, st: State) -> Node | None:
        """By strong induction on n.  The rest of the block shows the claim for n, using it for every m < n."""
        before, ps_before = list(st.goals), st.ps
        var = s.args["var"]
        ih = label_name("IH")
        won, resp, errs = self._send([f"induction' {lean_name(var)} using Nat.strong_induction_on with "
                                      f"{lean_name(var)} {ih}"], st)
        if won is None:
            self._fail(s, st, f"Lean can't do strong induction on {var} here. Is {var} a natural number you "
                       f"introduced with Let?", before, ps_before, errs[0] if errs else "")
            return None
        self._advance(st, resp)
        st.ih = {"var": var, "ih": ih, "strong": "yes"}
        st.labels["IH"], st.shown[ih] = ih, "(IH)"
        self._ok(s, st, won, before, ps_before, "✔", f"show it for {var}, using it for every smaller number (IH)")
        return Node(won)

    def _induction(self, s: A.Sentence, parts: list[A.Sentence], st: State) -> Node | None:
        before, ps_before = list(st.goals), st.ps
        if st.failed:
            self._blocked(s)
            for p in parts:
                self._blocked(p)
            return None
        if s.args.get("strong"):
            if parts:
                self._fail(s, st, "Strong induction has no separate base case or step: the lines after it show "
                           "the claim for n, using it for every smaller number (IH).", before, ps_before)
                for p in parts:
                    self._blocked(p)
                return None
            return self._strong_induction(s, st)
        kinds = [p.kind for p in parts]
        if kinds != ["base", "step"]:
            self._fail(s, st, "After  By induction on n.  write  Base case: …  and then  Induction step: …",
                       before, ps_before)
            return None
        var = s.args["var"]
        k_name, ih_label = _induction_names(parts[1], var)
        ih = label_name(ih_label)
        won, resp, errs = self._send([f"induction' {lean_name(var)} with {lean_name(k_name)} {ih}"], st)
        if won is None:
            self._fail(s, st, f"Lean can't do induction on {var} here. {paper_friendly(errs[0]) if errs else ''} "
                       f"Is {var} a natural number you introduced with Let?", before, ps_before, errs[0] if errs else "")
            return None
        self._advance(st, resp)
        st.env[k_name] = Kind("num", "ℕ")
        self._ok(s, st, won, before, ps_before, "✔", "two parts: the base case, then the induction step")
        blocks = []
        for idx, part in enumerate(parts):
            if st.failed:
                self._blocked(part)
                continue
            saved = st.scope()
            if idx == 1:
                st.ih = {"var": k_name, "ih": ih}
                st.labels[ih_label] = ih
                st.shown[ih] = f"({ih_label})"
            self._ok(part, st, None, list(st.goals), st.ps, "✔",
                     "show the claim for the first value" if idx == 0 else "show it for k + 1, using it for k")
            target = len(st.goals) - 1
            st.target, st.done_ps = target, None
            inner = self._block(part.children, st)
            ok = not st.failed and self._finish_part(part, st, target, inner)
            st.restore(saved)
            if not ok:
                return None
            blocks.append(inner)
        return Node(won, blocks, bullets=True)


# ── helpers ──────────────────────────────────────────────────────────────────

def _has_names(e, env: dict) -> bool:
    """Does the formula mention a variable (or anything that isn't a number)? After Take x = 5, x is a number."""
    if isinstance(e, A.Name):
        value = env.get("__aliases__", {}).get(e.id)
        return value is None or value is e or _has_names(value, env)
    if isinstance(e, (A.Call, A.Binder, A.Raw, A.SetLit, A.SetBuilder, A.Sum)):
        return True
    return any(_has_names(v, env) for v in vars(e).values() if isinstance(v, A.Expr)) or \
        any(_has_names(x, env) for v in vars(e).values() if isinstance(v, list) for x in v if isinstance(x, A.Expr))


EQUIV = ("first | (push_neg; rfl) | (push_neg; exact Iff.rfl) | (simp only [not_le, not_lt, ne_eq, not_not]) | "
         "(simp only [Int.not_even_iff_odd, Nat.not_even_iff_odd, Int.not_odd_iff_even, Nat.not_odd_iff_even]) | "
         "(constructor <;> intro hh <;> push_neg at * <;> first | exact hh | linarith | omega | tauto) | tauto")


def _raw_target(goal: str) -> str:
    """The ⊢ part of a goal exactly as Lean printed it (to send back to Lean)."""
    return next((line[1:].strip() for line in reversed(goal.strip().splitlines()) if line.startswith("⊢")), "")


def _found(tac: str, resp: dict) -> str:
    """A step that ran a library search, with the search replaced by what it found (fast to replay)."""
    if "exact?" not in tac:
        return tac
    found = next((m.split("Try this:", 1)[1].strip() for m in infos_of(resp) + warnings_of(resp)
                  if "Try this:" in m), None)
    if found is None:
        return tac
    found = found.removeprefix("[apply] ").strip()
    return re.sub(r"\(set_option maxHeartbeats \d+ in exact\? using [^)]*\)", f"({found})", tac)


# steps that read the lines in view; any other step (ring, norm_num, positivity …) can only use a
# cited line by naming it, so a retry that must rest on the reason skips it unless it does
READS_CONTEXT = re.compile(r"\b(n?linarith|simp_all|tauto|assumption|omega|aesop|subst_vars|exact\?|contradiction)\b"
                           r"|‹_›|\bat \*|\[\*")


def _could_use(tac: str, names: list[str]) -> bool:
    proof = re.sub(r"clear \* -[^;]*;", "", tac.split(":= by", 1)[-1])  # keeping a line in view isn't using it
    return bool(READS_CONTEXT.search(proof)) or any(re.search(rf"(?<![\w.']){re.escape(n)}(?![\w'])", proof)
                                                    for n in names)


def _wrap_uses(tac: str, spec: str) -> str:
    """Run a step under qed_uses: it must use a name from every group of spec (see Qed/Paper.lean)."""
    if "\n" in tac:
        return f'qed_uses "{spec}" =>\n' + "\n".join("  " + line for line in tac.splitlines())
    return f'qed_uses "{spec}" => ({tac})'


def _with_budget(tac: str) -> str:
    """Wrap the proof part of a tactic in a heartbeat budget."""
    if ":= by " in tac and "\n" not in tac:
        head, proof = tac.split(":= by ", 1)
        return f"{head}:= by {BUDGET}({proof})"
    if "\n" in tac:
        return tac
    return f"{BUDGET}({tac})"


def _shape(e: A.Expr | None, lean: str) -> str:
    if lean == "False":
        return "false"
    if e is None:
        return "exists" if lean.startswith("∃") else "arith"
    if isinstance(e, A.BinOp) and e.op == "and" or isinstance(e, A.Chain):
        return "and"
    if isinstance(e, A.BinOp) and e.op in ("or", "=>", "<=>") or isinstance(e, A.UnOp) and e.op == "not":
        return "logic"
    if isinstance(e, A.Binder):
        return "exists" if e.quant == "some" else "logic"
    if isinstance(e, A.BinOp) and e.op in ("in", "notin", "sub", "ssub"):
        return "set"
    if "•" in lean:
        return "vector"
    if isinstance(e, A.Call) and e.func in ("even", "odd"):
        return "exists"
    return "arith"


_RELATIONS = {"=": "=", "≠": "≠", "<": "<", ">": "<", "≤": "≤", "≥": "≤"}


def _relation(prop: str) -> str | None:
    """The one comparison a statement makes (x > y counts as y < x), for all its letters at once
    too; None for anything else (and, or, if, False, …)."""
    prop = re.sub(r"^∀[^,]*,\s*", "", prop.strip())
    depth, found = 0, []
    for ch in prop:
        depth += (ch in "([{") - (ch in ")]}")
        if depth == 0 and ch in "∧∨→↔⇒¬∃∀":
            return None
        if depth == 0 and ch in _RELATIONS:
            found.append(_RELATIONS[ch])
    return found[0] if len(found) == 1 else None


def _from_span(c: str, k: int) -> str:
    """The coefficients of a vector in the span of k vectors, given by c, as the ∃ that is left to show."""
    a = [f"a_{i}" for i in range(1, k + 1)]
    inner = f"⟨{a[-1]}, rfl⟩"
    for i in range(k - 2, 0, -1):  # z = a • v + z': each z is a fresh name, so rfl puts it in
        inner = f"⟨{a[i]}, z_{i}, {inner}, rfl⟩"
    pat = f"⟨{a[0]}, hw⟩" if k == 1 else f"⟨{a[0]}, z_0, {inner}, hw⟩"
    return (f"(simp only [Submodule.mem_span_insert, Submodule.mem_span_singleton] at {c}; obtain {pat} := {c}; "
            f"exact ⟨{', '.join(a)}, by first | exact hw | exact hw.symm | (rw [hw]; done) | (rw [hw]; abel) | "
            f"(rw [← hw]; abel) | (rw [hw]; module) | (rw [← hw]; module)⟩)")


def _goal_line(goal: str) -> str:
    """The ⊢ part of a goal, in paper notation."""
    lines = goal.strip().splitlines()
    target = next((line[1:].strip() for line in reversed(lines) if line.startswith("⊢")),
                  lines[-1].strip() if lines else goal)
    return pretty_expr(target)


def _last_line(sentences: list[A.Sentence]) -> int | None:
    if not sentences:
        return None
    s = sentences[-1]
    return _last_line(s.children) or s.lineno


def _induction_names(step: A.Sentence, var: str) -> tuple[str, str]:
    k, ih = var, "IH"
    for c in step.children:
        for x in (c, c.then):
            if x is None:
                continue
            if x.kind == "let" and x.args.get("groups"):
                k = x.args["groups"][0].names[0]
            if x.kind == "suppose" and x.label:
                return k, x.label
    return k, ih


def _seq(nodes: list[Node]) -> Node | None:
    if not nodes:
        return None
    if len(nodes) == 1:
        return nodes[0]
    return Node(None, [nodes])


def _emit(nodes: list[Node], depth: int) -> str:
    pad = " " * depth
    out: list[str] = []
    for n in nodes:
        if n.tactic is None:
            for b in n.blocks:
                out.append(_emit(b, depth))
            continue
        out.append("\n".join(pad + line if k == 0 else pad + line for k, line in enumerate(n.tactic.split("\n"))))
        if n.blocks and n.bullets:
            for b in n.blocks:
                inner = _emit(b, depth + 2) or (" " * (depth + 2) + "skip")
                out.append(pad + "· " + inner.lstrip())
        elif n.blocks:
            out.append(_emit(n.blocks[0], depth + 2) or (" " * (depth + 2) + "skip"))
    return "\n".join(x for x in out if x.strip())


def _infix_back(text: str, fn: str, sym: str) -> str:
    """oplus (-1) e → -1 ⊕ e (Lean prints your operation as a function)."""
    out, i = [], 0
    pat = re.compile(rf"(?<![\w.']){re.escape(fn)} ")
    while True:
        m = pat.search(text, i)
        if not m:
            out.append(text[i:])
            return "".join(out)
        j = m.end()
        a, j = _arg(text, j)
        if a is None or j >= len(text) or text[j] != " ":
            out.append(text[i:m.end()])
            i = m.end()
            continue
        b, k = _arg(text, j + 1)
        if b is None:
            out.append(text[i:m.end()])
            i = m.end()
            continue
        out.append(text[i:m.start()] + f"{a} {sym} {b}")
        i = k


def _arg(text: str, j: int) -> tuple[str | None, int]:
    if j >= len(text):
        return None, j
    if text[j] == "(":
        depth = 0
        for k in range(j, len(text)):
            depth += text[k] == "("
            depth -= text[k] == ")"
            if depth == 0:
                return text[j:k + 1], k + 1
        return None, j
    m = re.match(r"[\w'.✝₀-₉]+", text[j:])
    return (m.group(), j + m.end()) if m else (None, j)
