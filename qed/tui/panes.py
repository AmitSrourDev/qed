"""What the editor draws: syntax colours, inline results, goal / Lean / message panes."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from prompt_toolkit.formatted_text import StyleAndTextTuples
from prompt_toolkit.layout.processors import Processor, Transformation, TransformationInput
from prompt_toolkit.layout.utils import explode_text_fragments
from prompt_toolkit.lexers import Lexer
from prompt_toolkit.styles import Style

from ..engine.insights import classify, paper_move
from ..lang.pretty import pretty_goal

if TYPE_CHECKING:
    from .app import QedApp

STYLE = Style.from_dict({
    "kw": "bold #c678dd", "logic": "#56b6c2", "verb": "#e5c07b", "auto": "#98c379",
    "num": "#61afef", "type": "bold #61afef", "comment": "italic #5c6370", "raw": "italic #abb2bf",
    "res.ok": "#98c379", "res.done": "bold #98c379", "res.error": "#e06c75", "res.warn": "#e5c07b",
    "res.false": "#c678dd", "res.info": "#56b6c2", "res.pending": "#5c6370", "res.blocked": "#5c6370",
    "res.stale": "#5c6370",
    "pane.title": "reverse bold", "dim": "#5c6370", "goal.target": "bold", "goal.move": "#e5c07b",
    "hyp": "#abb2bf", "msg": "#d7dae0", "msg.error": "#e06c75", "lean": "#abb2bf", "lean.cur": "bold #e5c07b",
    "status": "reverse", "status.mode": "reverse bold #98c379", "status.insert": "reverse bold #61afef",
    "status.err": "reverse #e06c75", "cmdline": "",
    "line-number": "#5c6370", "line-number.current": "bold #e5c07b",
    "palette.sel": "reverse", "matrix": "#61afef",
    "help.title": "bold #e5c07b", "help.heading": "bold #c678dd", "help.link": "underline #61afef",
})

KEYWORDS = {"claim", "qed", "let", "lean"}
LOGIC = {"all", "some", "in", "notin", "and", "or", "not", "sub", "cap", "cup", "dvd", "mod", "sum", "true", "false"}
VERBS = {"take", "assume", "pick", "get", "from", "split", "cases", "left", "right", "contra", "have", "use",
         "rw", "unfold", "calc", "induct", "show", "ext", "by", "as", "with", "at", "todo"}
AUTOS = {"ring", "simp", "linarith", "nlinarith", "positivity", "norm", "decide", "omega", "tauto", "auto",
         "trivial", "rfl", "exfalso", "assumption", "field_simp"}
TYPES = {"N", "Z", "Q", "R", "C"}
_TOKEN = re.compile(r"(#.*$)|(`[^`]*`?)|(\d+(?:\.\d+)?)|([A-Za-z_][\w'.]*)|(<=>|=>|->|==|!=|<=|>=)|(\s+)|(.)")


class QedLexer(Lexer):
    def lex_document(self, document):
        lines = document.lines

        def get_line(i: int) -> StyleAndTextTuples:
            out: StyleAndTextTuples = []
            for m in _TOKEN.finditer(lines[i]):
                text = m.group(0)
                if m.group(1):
                    out.append(("class:comment", text))
                elif m.group(2):
                    out.append(("class:raw", text))
                elif m.group(3):
                    out.append(("class:num", text))
                elif m.group(4):
                    cls = ("kw" if text in KEYWORDS else "logic" if text in LOGIC else "verb" if text in VERBS
                           else "auto" if text in AUTOS else "type" if text in TYPES else "")
                    out.append((f"class:{cls}" if cls else "", text))
                elif m.group(5):
                    out.append(("class:logic", text))
                else:
                    out.append(("", text))
            return out

        return get_line


class ResultsProcessor(Processor):
    """Append each line's result as virtual text, like inline diagnostics in nvim."""

    def __init__(self, app: "QedApp"):
        self.app = app

    def apply_transformation(self, ti: TransformationInput) -> Transformation:
        res, stale = self.app.result_for_line(ti.lineno)
        if res is None or not res.inline:
            return Transformation(ti.fragments)
        length = len("".join(t for _, t, *_ in explode_text_fragments(ti.fragments)))
        pad = max(2, self.app.result_column - length)
        cls = "class:res.stale" if stale else f"class:res.{res.status}"
        return Transformation(list(ti.fragments) + [("", " " * pad), (cls, res.inline)])


def goal_fragments(app: "QedApp") -> StyleAndTextTuples:
    out: StyleAndTextTuples = []
    if app.lean_state != "ready":
        return [("class:dim", f" {app.lean_status_text()}")]
    res, line = app.cursor_result()
    if res is None:
        return [("class:dim", " move to a claim or proof step to see its goal")]
    goals, _ = res.open_goal()
    if goals is None:
        tip = res.detail or ""
        return [("class:dim", f" {tip}" if tip else " (no goal on this line)")]
    if not goals:
        return [("class:res.done", " no goals left — proof complete ∎")]
    goal = goals[0]
    if res.verb == "todo":
        out.append(("class:res.warn", " skipped by todo — still to prove:\n"))
    hyps, target = pretty_goal(goal, app.ascii)
    for h in hyps:
        out.append(("class:hyp", f" {h}\n"))
    move = paper_move(goal) if res.paper else classify(goal).move
    out.append(("class:goal.target", f" ⊢ {target}"))
    out.append(("class:goal.move", f"      {move}"))
    if len(goals) > 1:
        out.append(("class:dim", f"\n (+{len(goals) - 1} more goal{'s' if len(goals) > 2 else ''})"))
    return out


def message_fragments(app: "QedApp") -> StyleAndTextTuples:
    if app.message:
        style = "class:msg.error" if app.message_is_error else "class:msg"
        return [(style, " " + app.message.replace("\n", "\n "))]
    res, _ = app.cursor_result()
    if res and res.status in ("error", "warn", "false", "info") and res.detail:
        style = "class:msg.error" if res.status == "error" else "class:msg"
        text = res.detail
        if res.raw and app.show_raw:
            text += "\nlean: " + res.raw.splitlines()[0]
        return [(style, " " + text)]
    preview = app.matrix_preview()
    if preview:
        return [("class:matrix", " " + "\n ".join(preview))]
    if app.chapter_position():
        return [("class:dim", " ? hint · K what-is · gt / gT next / previous chapter · :chapters · F1 or :help")]
    return [("class:dim", " ? hint · K what-is · Ctrl-k / Space n notation · Space s search · F1 or :help")]


def lean_fragments(app: "QedApp") -> StyleAndTextTuples:
    lines = app.lean_for_cursor()
    if not lines:
        return [("class:dim", " (no Lean for this line yet)")]
    out: StyleAndTextTuples = []
    for text, current in lines:
        for i, l in enumerate(text.splitlines()):
            out.append(("class:lean.cur" if current else "class:lean", f" {l}\n"))
    return out


def status_fragments(app: "QedApp") -> StyleAndTextTuples:
    mode = app.mode_name()
    doc = app.buffer.document
    counts = app.report.counts() if app.report else {}
    tally = "  ".join(f"{s}{counts[k]}" for k, s in (("done", "∎"), ("ok", "✔"), ("false", "false "),
                                                      ("error", "✘"), ("warn", "⚠")) if counts.get(k))
    todos = app.todo_count()
    if todos:
        tally += f"  todo {todos}"
    tally += "   " + ("ASCII" if app.ascii else "∀∃ℝ")
    chapter = app.chapter_position()
    if chapter:
        left_extra = f"  {chapter} · gT ◀ ▶ gt"
        tally = left_extra + "   " + tally
    modified = " [+]" if app.modified else ""
    lean = app.lean_status_text()
    mode_cls = "class:status.insert" if mode == "INSERT" else "class:status.mode"
    left = f" {app.path.name}{modified}  {doc.cursor_position_row + 1}:{doc.cursor_position_col + 1} "
    right = f" {tally}  {lean} "
    return [(mode_cls, f" {mode} "), ("class:status", left), ("class:status", " " * 2),
            ("class:status.err" if app.lean_state == "error" else "class:status", right)]
