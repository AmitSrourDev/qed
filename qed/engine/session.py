"""Check a qed document line by line against a live Lean process.

Every Lean answer is cached by (environment or proof state, text), so re-checking after an
edit only does real work from the edited line onward.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Callable

from ..lang import ast as A
from ..lang.lexer import QedSyntaxError
from ..lang.parser import parse_document
from ..lang.pretty import pretty_expr
from ..lang.translate import AUTO_CHAIN, Translator, indent
from .errors import friendly
from .insights import parse_hint, parse_try_this
from .repl import LeanRepl, ReplError, errors_of, infos_of, warnings_of

LINT = "set_option linter.unusedVariables.analyzeTactics true in\n"  # report unused `assume h` too
DECIDE_TACTICS = ["decide", "norm_num", "simp", "linarith", "positivity", "omega", "tauto", "nlinarith"]
REFUTE_TACTICS = ["decide", "norm_num", "simp",  # vectors and matrices: compare entries one at a time
                  "(intro h; have h0 := congrFun h 0; simp [Matrix.mulVec, dotProduct, Fin.sum_univ_succ] at h0)",
                  "(intro h; have h1 := congrFun h 1; simp [Matrix.mulVec, dotProduct, Fin.sum_univ_succ] at h1)"]


@dataclass
class LineResult:
    status: str  # ok | done | error | warn | info | false | pending | blocked
    inline: str = ""  # virtual text shown at the end of the line
    detail: str = ""  # longer explanation for the message pane
    raw: str = ""  # Lean's own words
    goals: list[str] | None = None  # goals after this line
    lean: str = ""  # the Lean this line became
    proof_state: int | None = None
    verb: str | None = None
    goals_before: list[str] | None = None  # the goal this step worked on
    ps_before: int | None = None
    value: str | None = None  # a computed value, as Lean printed it
    paper: bool = False  # a sentence of a proof written as on paper (hints use its words)

    def open_goal(self) -> tuple[list[str] | None, int | None]:
        """The goal worth showing/hinting here: a `todo` is about the goal it skipped."""
        if self.verb == "todo" or self.status == "error":
            return self.goals_before or self.goals, self.ps_before if self.ps_before is not None else self.proof_state
        return self.goals, self.proof_state


@dataclass
class Report:
    results: dict[int, LineResult] = field(default_factory=dict)
    lean_file: str = ""
    defs: dict[str, int] = field(default_factory=dict)  # name → line, for `gd`
    final_env: int | None = None
    elapsed: float = 0.0
    cancelled: bool = False

    def counts(self) -> dict[str, int]:
        out: dict[str, int] = {}
        for r in self.results.values():
            out[r.status] = out.get(r.status, 0) + 1
        return out


class Session:
    def __init__(self, repl: LeanRepl | None = None):
        self.repl = repl or LeanRepl()
        self._cache: dict[tuple, dict] = {}

    # ── cached Lean calls ────────────────────────────────────────────────────

    def _cmd(self, text: str, env: int | None) -> dict:
        key = (self.repl.generation, "c", env, text)
        if key not in self._cache:
            self._cache[key] = self.repl.command(text, env)
        return self._cache[key]

    def _tac(self, text: str, ps: int) -> dict:
        key = (self.repl.generation, "t", ps, text)
        if key not in self._cache:
            # tactic mode reads ONE tactic: `a; b` must be sent as `(a; b)`
            sent = f"({text})" if ";" in text and not text.startswith("(") else text
            self._cache[key] = self.repl.tactic(sent, ps)
        return self._cache[key]

    # ── the main loop ────────────────────────────────────────────────────────

    def check(self, text: str, cancel: Callable[[], bool] = lambda: False,
              on_update: Callable[[Report], None] | None = None) -> Report:
        t0 = time.time()
        rep = Report()
        self.repl.ensure_started()
        env = self.repl.base_env
        tr = Translator()
        lean_parts = ["import Qed", ""]
        self.strict = bool(re.search(r"^#\s*qed:\s*strict\b", text, re.M))  # reasons must suffice on their own
        for item in parse_document(text):
            if cancel():
                rep.cancelled = True
                break
            try:
                env = self._item(item, tr, env, rep, lean_parts)
            except QedSyntaxError as e:
                rep.results[item.lineno] = LineResult("error", "✘ " + e.message, e.message)
            except ReplError as e:
                rep.results[item.lineno] = LineResult("error", "✘ Lean timed out", str(e))
                break  # Lean restarted: environments are gone, stop this pass
            except RecursionError:
                rep.results[item.lineno] = LineResult("error", "✘ this line refers to itself (a name defined by itself)",
                                                      "A name seems to be defined in terms of itself. Use a new name.")
            except Exception as e:  # a bug in qed must not stop the rest of the file
                rep.results[item.lineno] = LineResult("error", f"✘ qed could not check this ({type(e).__name__})",
                                                      f"Internal error: {e}. Please report it with this line.")
            if on_update:
                on_update(rep)
        rep.final_env = env
        rep.lean_file = "\n".join(lean_parts)
        rep.elapsed = time.time() - t0
        return rep

    def _item(self, item: A.Line, tr: Translator, env: int, rep: Report, lean: list[str]) -> int:
        if isinstance(item, A.Problem):
            rep.results[item.lineno] = LineResult("error", "✘ " + item.message, item.message)
            return env
        if isinstance(item, A.Let):
            return self._let(item, tr, env, rep, lean)
        if isinstance(item, A.RawCommand):
            return self._raw(item, env, rep, lean)
        if isinstance(item, A.Evaluate):
            self._evaluate(item, tr, env, rep, lean)
            return env
        if isinstance(item, A.Claim):
            return self._claim(item, tr, env, rep, lean)
        if isinstance(item, A.Define):
            return self._let(item, tr, env, rep, lean)
        if isinstance(item, A.PaperClaim):
            from .paper import PaperProver

            return PaperProver(self, tr, rep, lean, strict=getattr(self, "strict", False)).run(item, env)
        return env

    # ── definitions and raw commands ─────────────────────────────────────────

    def _let(self, item: A.Let | A.Define, tr: Translator, env: int, rep: Report, lean: list[str]) -> int:
        code = tr.define(item) if isinstance(item, A.Define) else tr.let(item)
        r = self._cmd(code, env)
        errs = errors_of(r)
        if errs:
            rep.results[item.lineno] = LineResult("error", "✘ " + friendly(errs[0]), friendly(errs[0]), errs[0], lean=code)
            return env
        new_env = r["env"]
        if any("sorry" in w for w in warnings_of(r)):
            msg = "⚠ uses sorry: this definition is not proved, and nothing that uses it will be ∎"
            rep.results[item.lineno] = LineResult("warn", msg, msg, lean=code)
            rep.defs[item.name] = item.lineno
            lean.append(code)
            return new_env
        info = infos_of(self._cmd(f"#check {item.name}", new_env))
        sig = pretty_expr(info[0]) if info else item.name
        if isinstance(item, A.Define) and item.symbol:
            dom = item.domain_src or "ℝ"
            sig = f"{item.params[0]} {item.symbol} {item.params[1]} for {item.params[0]}, {item.params[1]} ∈ {dom}"
        rep.results[item.lineno] = LineResult("ok", f"✔ {sig}", f"defined {sig}", lean=code)
        rep.defs[item.name] = item.lineno
        lean.append(code)
        return new_env

    def _raw(self, item: A.RawCommand, env: int, rep: Report, lean: list[str]) -> int:
        r = self._cmd(item.lean, env)
        errs = errors_of(r)
        if errs:
            rep.results[item.lineno] = LineResult("error", "✘ " + friendly(errs[0]), errs[0], errs[0], lean=item.lean)
            return env
        infos = infos_of(r)
        if any("sorry" in w for w in warnings_of(r)) or re.match(r"\s*(axiom|opaque)\b", item.lean):
            msg = "⚠ unproved (sorry or axiom): anything that uses it won't be ∎"
            rep.results[item.lineno] = LineResult("warn", msg, msg, lean=item.lean)
            lean.append(item.lean)
            return r.get("env", env)
        rep.results[item.lineno] = LineResult("ok", ("ℹ " + infos[0].splitlines()[0]) if infos else "✔",
                                              "\n".join(infos), lean=item.lean)
        lean.append(item.lean)
        return r.get("env", env)

    # ── evaluate: compute a value, or decide a statement ─────────────────────

    def _evaluate(self, item: A.Evaluate, tr: Translator, env: int, rep: Report, lean: list[str]) -> None:
        t = tr.expr(item.expr)
        if t.kind.sort == "prop":
            rep.results[item.lineno] = self._decide(t.text, env, lean, tr)
            return
        code = f"#eval {t.text}"
        r = self._cmd(code, env)
        errs = errors_of(r)
        if errs:
            if "Prop" in errs[0] or "Decidable" in errs[0]:  # a statement the kinds didn't spot
                rep.results[item.lineno] = self._decide(t.text, env, lean, tr)
                return
            msg = friendly(errs[0])
            if "noncomputable" in errs[0]:
                msg = "Lean can't compute this exactly (real numbers); prove facts about it with `claim` instead."
            rep.results[item.lineno] = LineResult("error", "✘ " + msg, msg, errs[0], lean=code)
            return
        value = (infos_of(r) or [""])[0].strip()
        proof = f"example : {t.text} = {value} := by {_verify_tactic(t.text, tr)}"
        verified = not errors_of(self._cmd(proof, env))
        shown = pretty_expr(value)
        lean.append(code)
        if verified:
            lean.append(proof)
            rep.results[item.lineno] = LineResult("ok", f"= {shown}  ✔",
                                                  "computed by Lean and proved equal (kernel-checked)", lean=code,
                                                  value=value)
        else:
            rep.results[item.lineno] = LineResult("info", f"= {shown}",
                                                  "computed by Lean (#eval); the equality itself was not proof-checked",
                                                  lean=code, value=value)

    def _decide(self, prop: str, env: int, lean: list[str], tr: Translator | None = None) -> LineResult:
        head = f"example : {prop} := by "
        for tac in _decide_tactics(prop, tr):
            r = self._cmd(head + tac, env)
            errs = errors_of(r)
            if not errs and not _uses_sorry(r):
                lean.append(head + tac)
                return LineResult("ok", "true  ✔", f"Lean proved it ({tac})", lean=head + tac)
            if errs and _statement_error(r, len(head)):
                return LineResult("error", "✘ " + friendly(errs[0]), friendly(errs[0]), errs[0], lean=head + tac)
        for tac in _refute_tactics(prop, tr):
            code = f"example : ¬ ({prop}) := by {tac}"
            if not errors_of(self._cmd(code, env)):
                lean.append(code)
                return LineResult("false", "false  ✔", f"Lean proved the opposite ({tac})", lean=code)
        cex = self._counterexample(prop, env)
        if cex:
            return LineResult("false", f"false — counterexample {cex}",
                              f"Lean found a counterexample by testing (plausible): {cex}", lean=head + "plausible")
        return LineResult("info", "? not settled automatically",
                          "Lean couldn't settle this on its own. Put `claim` in front to prove it step by step.",
                          lean=head + "sorry")

    def _counterexample(self, prop: str, env: int) -> str | None:
        r = self._cmd(f"example : {prop} := by plausible", env)
        for e in errors_of(r):
            if "Found a counter-example" in e:
                lines = e.splitlines()
                start = next(i for i, l in enumerate(lines) if "Found a counter-example" in l) + 1
                vals = []
                for l in lines[start:]:
                    if l.startswith("issue") or l.startswith("(") or l.startswith("-"):
                        break
                    vals.append(l.strip().replace(" := ", " = "))
                return ", ".join(v for v in vals if v)
        return None

    # ── claims: step-by-step proof ───────────────────────────────────────────

    def _claim(self, item: A.Claim, tr: Translator, env: int, rep: Report, lean: list[str]) -> int:
        stmt, cenv = tr.claim_statement(item)
        header = f"theorem {item.name} : {stmt} := by sorry"
        r = self._cmd(STRICT + header, env)
        errs = errors_of(r)
        if errs:
            rep.results[item.lineno] = LineResult("error", "✘ " + friendly(errs[0]), friendly(errs[0]), errs[0], lean=header)
            return env
        rep.defs[item.name] = item.lineno
        ps = r["sorries"][0]["proofState"]
        goals = [r["sorries"][0]["goal"]]
        head_res = LineResult("pending", "", "", goals=goals, lean=f"theorem {item.name} : {stmt} := by",
                              proof_state=ps)
        rep.results[item.lineno] = head_res
        cex = self._counterexample(stmt, env)
        if cex:
            head_res.status, head_res.inline = "warn", f"⚠ looks false: {cex}"
            head_res.detail = f"Lean's random testing found a counterexample ({cex}). Check the statement."

        steps = [item.inline_by] if item.inline_by else item.steps
        tactics: list[tuple[A.Step, str]] = []
        failed = False
        for step in steps:
            if failed:
                rep.results[step.lineno] = LineResult("blocked", "", "fix the error above first", verb=step.verb)
                continue
            if not goals:
                msg = "Nothing left to prove — the proof was already complete before this line."
                rep.results[step.lineno] = LineResult("error", "✘ not needed", msg, verb=step.verb)
                failed = True
                continue
            goal_before = goals[0]
            try:
                tac = tr.step(step, cenv)
            except QedSyntaxError as e:
                rep.results[step.lineno] = LineResult("error", "✘ " + e.message, e.message, verb=step.verb)
                failed = True
                continue
            if step.verb == "auto":
                tac, resp = self._auto(ps)
            else:
                resp = self._tac(tac, ps)
            errs = errors_of(resp)
            target_line = step.lineno if step is not item.inline_by else item.lineno
            if errs or "proofState" not in resp:
                raw = errs[0] if errs else str(resp)
                msg = friendly(raw, step.verb, goal_before)
                rep.results[target_line] = LineResult("error", "✘ " + msg, msg, raw, goals=[goal_before],
                                                      lean=tac, proof_state=ps, verb=step.verb,
                                                      goals_before=[goal_before], ps_before=ps)
                failed = True
                continue
            new_goals = resp.get("goals", [])
            before_goals, before_ps = goals, ps
            if step.verb == "ring" and len(new_goals) >= len(goals):  # ring fell back to ring_nf
                msg = friendly("ring failed", "ring", goal_before)
                rep.results[target_line] = LineResult("error", "✘ " + msg, msg, "ring_nf left: " + new_goals[0],
                                                      goals=new_goals, lean=tac, proof_state=ps, verb="ring",
                                                      goals_before=goals, ps_before=ps)
                failed = True
                continue
            ps, goals = resp["proofState"], new_goals
            inline = "✔" if step.verb != "auto" else f"✔ auto → {tac}"
            if not goals:
                inline += "  ∎" if step is steps[-1] else ""
            status = "ok"
            if step.verb == "todo":
                status, inline = "warn", "⚠ todo — skipped, not proved"
            if target_line != item.lineno:
                rep.results[target_line] = LineResult(status, inline, "", goals=goals, lean=tac,
                                                      proof_state=ps, verb=step.verb,
                                                      goals_before=before_goals, ps_before=before_ps)
            for extra in step.lines[1:]:
                rep.results[extra] = LineResult("ok", "", "", goals=goals, lean=tac, proof_state=ps)
            tactics.append((step, tac))

        if failed:
            return r["env"]
        if goals:
            n = len(goals)
            msg = f"{n} goal{'s' if n > 1 else ''} left to prove"
            where = item.qed_line if item.qed_line is not None else (steps[-1].lineno if steps else item.lineno)
            status = "error" if item.qed_line is not None else "pending"
            rep.results[where] = LineResult(status, ("✘ " if status == "error" else "… ") + msg, msg, goals=goals,
                                            proof_state=ps)
            if where == item.lineno:
                head_res.status, head_res.inline = status, msg
            return r["env"]
        return self._kernel_check(item, stmt, tactics, env, rep, lean, head_res, r["env"])

    def _auto(self, ps: int) -> tuple[str, dict]:
        """First tactic that closes the goal outright, also trying after `intros`."""
        for tac in AUTO_CHAIN + [f"intros; {t}" for t in AUTO_CHAIN]:
            resp = self._tac(tac, ps)
            if not errors_of(resp) and "proofState" in resp and not resp.get("goals"):
                return tac, resp
        return "auto", {"message": "auto couldn't finish this goal on its own. Take a step first "
                                   "(take / assume / split …), then try auto again."}

    def _kernel_check(self, item: A.Claim, stmt: str, tactics: list[tuple[A.Step, str]], env: int, rep: Report,
                      lean: list[str], head_res: LineResult, fallback_env: int) -> int:
        body = "\n".join(indent(tac, 2) for _, tac in tactics)
        full = f"theorem {item.name} : {stmt} := by\n{body}"
        r = self._cmd(STRICT + LINT + full, env)
        errs = errors_of(r)
        if errs:
            head_res.status, head_res.inline = "error", "✘ final Lean check failed"
            head_res.detail, head_res.raw = friendly(errs[0]), errs[0]
            return fallback_env
        lean.append(full)
        warns = warnings_of(r)
        if any("sorry" in w for w in warns):
            if not head_res.inline.startswith("⚠ looks false"):
                head_res.status, head_res.inline = "warn", "⚠ proved, except the `todo` steps"
                head_res.detail = "Lean accepted the proof, but `todo` steps are unproven placeholders."
        else:
            head_res.status, head_res.inline = "done", "∎ verified by Lean"
            head_res.detail = f"Lean's kernel checked the whole proof of {item.name}."
            trouble = rests_on(self, item.name, r["env"])
            if trouble:
                head_res.status = "warn"
                head_res.inline = ("⚠ rests on an unproved step (a sorry in a definition or lean: line it uses)"
                                   if trouble[1] == "sorry" else trouble[1])
                head_res.detail = head_res.inline
        self._unused(warns, tactics, rep)
        if item.qed_line is not None:
            rep.results[item.qed_line] = LineResult(head_res.status, head_res.inline, head_res.detail, goals=[])
        head_res.goals = head_res.goals or []
        return r["env"]

    @staticmethod
    def _unused(warns: list[str], tactics: list[tuple[A.Step, str]], rep: Report) -> None:
        for w in warns:
            m = re.search(r"Variable name `([^`]+)` is not explicitly referenced|unused variable `([^`]+)`", w)
            if not m:
                continue
            name = m.group(1) or m.group(2)
            for step, _ in tactics:  # only givens you introduced; an unneeded `have` is no mistake
                if step.verb in ("take", "assume") and name in step.args.get("names", []):
                    res = rep.results.get(step.lineno)
                    if res and res.status == "ok":
                        res.status = "warn"
                        res.inline = f"⚠ `{name}` is never used"
                        res.detail = f"`{name}` was introduced but the proof never uses it. Is it needed?"

    # ── on-demand insight (TUI keys) ─────────────────────────────────────────

    def hint(self, ps: int) -> list[tuple[str, bool, str]]:
        """Mathlib `hint`: [(tactic, closes the goal?, what remains)]."""
        try:
            r = self._tac("hint", ps)
        except ReplError:
            return []
        return parse_hint(infos_of(r) + [r.get("message", "")])

    def search(self, ps: int) -> list[str]:
        try:
            r = self._tac("exact?", ps)
        except ReplError:
            return []
        return parse_try_this(infos_of(r) + [r.get("message", "")])

    def describe(self, lean_name: str, env: int | None) -> str | None:
        try:
            r = self._cmd(f"#check {lean_name}", env)
        except ReplError:
            return None
        infos = infos_of(r)
        return infos[0] if infos and not errors_of(r) else None


STANDARD_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}
STRICT = "set_option autoImplicit false in\n"  # an undeclared name is an error, never a hidden variable


def rests_on(session, name: str, env: int) -> tuple[str, str] | None:
    """After a proof is accepted: does it depend on anything Lean did not prove?
    None when it rests only on Lean's three standard axioms; else (status, message)."""
    try:
        infos = infos_of(session._cmd(f"#print axioms {name}", env))
    except ReplError:
        return None
    text = " ".join(infos)
    m = re.search(r"depends on axioms: \[(.*?)\]", text)
    axioms = {a.strip() for a in m.group(1).split(",")} if m else set()
    if "sorryAx" in axioms:
        return "warn", "sorry"
    extra = sorted(axioms - STANDARD_AXIOMS)
    if extra:
        return "warn", f"⚠ rests on {', '.join(extra)}, which Lean assumes without proof"
    return None


def _defs_in(term: str, tr: Translator | None) -> list[str]:
    if tr is None:
        return []
    return [n for n in tr.defs if re.search(rf"(?<![\w.]){re.escape(n)}(?![\w.'])", term)]


def _unfolding(prop: str, tr: Translator | None) -> list[str]:
    """norm_num and simp told to unfold the `define`d names the statement mentions."""
    defs = _defs_in(prop, tr)
    return [f"norm_num [{', '.join(defs)}]", f"simp [{', '.join(defs)}]"] if defs else []


def _refute_tactics(prop: str, tr: Translator | None) -> list[str]:
    return _unfolding(prop, tr) + REFUTE_TACTICS


def _decide_tactics(prop: str, tr: Translator | None) -> list[str]:
    tactics = _unfolding(prop, tr) + DECIDE_TACTICS
    if prop.startswith("∀"):
        tactics += [f"intros; {t}" for t in ("nlinarith", "linarith", "positivity", "omega", "simp")]
    if "![" in prop:  # vectors / matrices: compare entry by entry
        tactics.append("ext i; fin_cases i <;> simp [Matrix.mulVec, dotProduct, Fin.sum_univ_succ] <;> norm_num")
        tactics.append("ext i j; fin_cases i <;> fin_cases j <;> simp [Matrix.mul_apply, Fin.sum_univ_succ] <;> norm_num")
    return tactics


def _verify_tactic(term: str, tr: Translator) -> str:
    """Tactic proving `term = value`; unfolds any `let` definitions the term mentions."""
    defs = _defs_in(term, tr)
    lemmas = ", ".join(defs + ["Matrix.det_fin_two", "Matrix.det_fin_three", "Matrix.mulVec",
                               "dotProduct", "Fin.sum_univ_succ"])
    alts = ["rfl", "decide", f"norm_num [{lemmas}]", f"simp [{lemmas}]",
            f"ext i; fin_cases i <;> simp [{lemmas}] <;> norm_num"]
    return "first | " + " | ".join(f"({a}; done)" for a in alts)


def _uses_sorry(resp: dict) -> bool:
    return any("sorry" in w for w in warnings_of(resp))


def _statement_error(resp: dict, head_len: int) -> bool:
    """True if Lean rejected the statement itself (not just the tactic)."""
    for m in resp.get("messages", []):
        if m.get("severity") == "error" and m["pos"]["line"] == 1 and m["pos"]["column"] < head_len - 4:
            return True
    return False
