"""nvim-style keys on top of prompt_toolkit's vi mode."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from prompt_toolkit.filters import Condition, vi_insert_mode, vi_navigation_mode
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.key_binding.vi_state import InputMode

from ..engine.insights import hint_rung, rank, tactic_to_qed
from ..help import verb_help
from ..lang.pretty import pretty_expr, pretty_goal
from ..lang.translate import BUILTINS

if TYPE_CHECKING:
    from .app import QedApp

PROBLEMS = ("error", "warn", "false")


def build_key_bindings(ui: "QedApp") -> KeyBindings:
    kb = KeyBindings()
    in_cmd = Condition(lambda: ui.command_mode)
    normal = vi_navigation_mode & ~in_cmd
    insert = vi_insert_mode & ~in_cmd

    @kb.add(":", filter=normal, eager=True)
    def _(event):
        ui.command_mode = True
        ui.cmd_buffer.reset()
        event.app.layout.focus(ui.cmd_buffer)
        event.app.vi_state.input_mode = InputMode.INSERT

    @kb.add("escape", filter=in_cmd, eager=True)
    @kb.add("c-c", filter=in_cmd, eager=True)
    def _(event):
        ui.command_mode = False
        event.app.layout.focus(ui.buffer)
        event.app.vi_state.input_mode = InputMode.NAVIGATION

    @kb.add("escape", filter=normal)
    def _(event):
        ui.say("")

    @kb.add("enter", filter=insert)
    def _(event):
        smart_newline(event.current_buffer)

    @kb.add("G", filter=normal)
    def _(event):  # 42G jumps to line 42, G alone to the end
        doc = ui.buffer.document
        row = event.arg - 1 if event.arg_present else doc.line_count - 1
        ui.buffer.cursor_position = doc.translate_row_col_to_index(max(0, min(row, doc.line_count - 1)), 0)

    @kb.add("K", filter=normal)
    def _(event):
        hover(ui)

    @kb.add("g", "d", filter=normal)
    def _(event):
        goto_definition(ui)

    @kb.add("?", filter=normal, eager=True)
    def _(event):
        hint(ui)

    @kb.add("space", "s", filter=normal)
    def _(event):
        search(ui)

    @kb.add("space", "i", filter=normal)
    def _(event):
        insert_suggestion(ui)

    @kb.add("space", "t", filter=normal)
    def _(event):
        ui.show_lean = not ui.show_lean

    @kb.add("space", "r", filter=normal)
    def _(event):
        ui.show_raw = not ui.show_raw
        ui.say("raw Lean errors " + ("on" if ui.show_raw else "off"))

    @kb.add("space", "f", filter=normal)
    def _(event):
        from .commands import facts_text

        ui.say(facts_text(""))

    @kb.add("]", "e", filter=normal)
    def _(event):
        jump_problem(ui, +1)

    @kb.add("[", "e", filter=normal)
    def _(event):
        jump_problem(ui, -1)

    return kb


# ── actions ──────────────────────────────────────────────────────────────────

def smart_newline(buf) -> None:
    """New line with the indentation a proof needs: steps under a claim, back out after qed."""
    line = buf.document.current_line_before_cursor
    stripped = line.strip()
    indent = len(line) - len(line.lstrip())
    if stripped == "qed" and indent:
        buf.delete_before_cursor(len(line))
        buf.insert_text("qed")
        indent = 0
    if stripped.startswith("claim") and " by " not in stripped:
        new = indent + 2
    elif stripped == "qed":
        new = 0
    elif stripped.startswith("calc"):
        new = indent + 3
    else:
        new = indent
    buf.insert_text("\n" + " " * new)


def word_at_cursor(ui: "QedApp") -> str:
    doc = ui.buffer.document
    line, col = doc.current_line, doc.cursor_position_col
    for m in re.finditer(r"[\w.']+", line):
        if m.start() <= col <= m.end():
            return m.group().strip(".")
    return ""


def hover(ui: "QedApp") -> None:
    word = word_at_cursor(ui)
    if not word:
        return
    text = verb_help(word)
    if text:
        ui.say(text)
        return
    rep = ui.report
    if rep and word in rep.defs:
        res = rep.results.get(rep.defs[word])
        stmt = pretty_expr(res.lean, ui.ascii) if res and res.lean else word
        ui.say(f"{word}  — defined on line {rep.defs[word] + 1}\n{stmt}")
        return
    lean_name = BUILTINS[word][0] if word in BUILTINS else word

    def ask():
        info = ui.session.describe(lean_name, rep.final_env if rep else None)
        ui.say(pretty_expr(info, ui.ascii) if info else f"{word}: not a known name")

    ui.say(f"looking up {word}…")
    ui.in_background(ask)


def goto_definition(ui: "QedApp") -> None:
    word = word_at_cursor(ui)
    rep = ui.report
    if rep and word in rep.defs:
        doc = ui.buffer.document
        ui.buffer.cursor_position = doc.translate_row_col_to_index(rep.defs[word], 0)
        return
    hover(ui)


def hint(ui: "QedApp") -> None:
    res, line = ui.cursor_result()
    goals, ps = res.open_goal() if res else (None, None)
    if not goals:
        ui.say("no open goal here — put the cursor on a proof step")
        return
    goal = goals[0]
    key = (line, goal)
    if ui.hint_key != key:
        ui.hint_key, ui.hint_rung = key, 0
    ui.hint_rung += 1
    if ui.hint_rung <= 2:
        ui.say(hint_rung(goal, ui.hint_rung) + "    (? again for more)")
        return

    def ask():
        found = ui.session.hint(ps) if ps is not None else []
        closers = rank([t for t, closes, _ in found if closes])
        if closers:
            options = [tactic_to_qed(t) for t in closers[:3]]
            ui.suggestion = options[0]
            ui.say(f"💡 Lean confirms these finish it: {' · '.join(options)}    (Space i inserts {options[0]})")
            return
        progress = [(t, rest) for t, closes, rest in found if not closes and rest and rest != pretty_goal(goal)[1]]
        if progress:
            t, rest = progress[0]
            ui.suggestion = tactic_to_qed(t)
            ui.say(f"🪜 no one-step finish. {ui.suggestion} makes progress, leaving:  {pretty_expr(rest, ui.ascii)}"
                   f"    (Space i inserts it)")
        else:
            ui.say("Lean's hint found no one-step finish. Break the goal down first (take / split / have …).")

    ui.say("asking Lean which finishers work…")
    ui.in_background(ask)


def search(ui: "QedApp") -> None:
    res, _ = ui.cursor_result()
    goals, ps = res.open_goal() if res else (None, None)
    if not goals or ps is None:
        ui.say("no open goal here")
        return

    def ask():
        found = ui.session.search(ps)
        if found:
            ui.suggestion = tactic_to_qed(found[0])
            ui.say(f"🔎 Mathlib has it: {ui.suggestion}    (Space i to insert)")
        else:
            ui.say("No single Mathlib fact closes this goal.")

    ui.say("searching Mathlib (exact?)…")
    ui.in_background(ask)


def insert_suggestion(ui: "QedApp") -> None:
    if not ui.suggestion:
        ui.say("no suggestion yet — press ? (three times) or Space s")
        return
    doc = ui.buffer.document
    line = doc.current_line
    indent = len(line) - len(line.lstrip())
    if line.lstrip().startswith("claim"):
        indent += 2
    ui.buffer.cursor_position = doc.get_end_of_line_position() + doc.cursor_position
    ui.buffer.insert_text("\n" + " " * indent + ui.suggestion)
    ui.say(f"inserted: {ui.suggestion}")
    ui.suggestion = None


def jump_problem(ui: "QedApp", direction: int) -> None:
    if not ui.report:
        return
    row = ui.buffer.document.cursor_position_row
    rows = sorted(i for i, r in ui.report.results.items() if r.status in PROBLEMS)
    targets = [i for i in rows if (i > row if direction > 0 else i < row)]
    if not targets:
        ui.say("no more problems ✔")
        return
    target = targets[0] if direction > 0 else targets[-1]
    ui.buffer.cursor_position = ui.buffer.document.translate_row_col_to_index(target, 0)
