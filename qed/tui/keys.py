"""nvim-style keys on top of prompt_toolkit's vi mode."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from prompt_toolkit.document import Document
from prompt_toolkit.clipboard import ClipboardData
from prompt_toolkit.filters import Condition, has_focus, vi_insert_mode, vi_navigation_mode, vi_selection_mode
from prompt_toolkit.selection import SelectionType
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.key_binding.vi_state import InputMode

from ..engine.insights import hint_rung, library_sentence, rank, tactic_to_qed, then_sentence
from ..help import VERBS, verb_help
from ..lang.notation import lookup
from ..lang.translate import split_subscript
from ..lang.pretty import pretty_expr, pretty_goal
from ..lang.symbols import BACK, SIGMA_BLOCK
from ..lang.translate import BUILTINS

if TYPE_CHECKING:
    from .app import QedApp

PROBLEMS = ("error", "warn", "false")


class DotRepeat:
    """Remembers the keys of the last change, for `.`: prompt_toolkit's vi mode has no repeat.

    Keys are collected from NORMAL mode until NORMAL mode is idle again (no operator waiting for
    its motion, no count, no selection, not typing); if the text changed meanwhile, they were a change.
    """

    def __init__(self, app):
        self.app, self.last, self._keys, self._before = app, [], [], None
        kp = app.key_processor
        self._call = kp._call_handler
        kp._call_handler = self._recording

    def _recording(self, handler, key_sequence) -> None:
        buf = self.app.current_buffer
        if not self._keys:
            self._before = (buf, buf.text)
        self._call(handler, key_sequence)
        self._keys += key_sequence
        vi = self.app.vi_state
        if vi.input_mode != InputMode.NAVIGATION or vi.operator_func or self.app.key_processor.arg \
                or buf.selection_state:
            return
        keys, self._keys = self._keys, []
        if self._before == (buf, buf.text) or self._before[0] is not buf:
            return  # a motion, or something outside this buffer
        if keys[0].key not in ("u", "c-r", ":"):  # undo, redo and : commands aren't changes to repeat
            self.last = keys


def build_key_bindings(ui: "QedApp") -> KeyBindings:
    kb = KeyBindings()
    in_cmd = Condition(lambda: ui.command_mode)
    in_palette = Condition(lambda: ui.palette.open)
    in_editor = has_focus(ui.buffer)  # not the : line, the palette, help or the / search bar
    in_help = has_focus(ui.viewer.buffer) & ~in_cmd
    normal = vi_navigation_mode & in_editor & ~in_cmd & ~in_palette
    insert = vi_insert_mode & in_editor & ~in_cmd & ~in_palette

    # ── the notation palette ──
    @kb.add("c-k", filter=insert, eager=True)
    def _(event):  # vim's digraph key: forgot how to type a symbol? search for it
        ui.palette.show(from_insert=True)

    @kb.add("space", "n", filter=normal)
    def _(event):
        ui.palette.show(from_insert=False)

    @kb.add("escape", filter=in_palette, eager=True)
    @kb.add("c-c", filter=in_palette, eager=True)
    def _(event):
        ui.palette.hide()

    @kb.add("enter", filter=in_palette, eager=True)
    def _(event):
        ui.palette.choose()

    @kb.add("down", filter=in_palette, eager=True)
    @kb.add("c-n", filter=in_palette, eager=True)
    def _(event):
        ui.palette.move(+1)

    @kb.add("up", filter=in_palette, eager=True)
    @kb.add("c-p", filter=in_palette, eager=True)
    def _(event):
        ui.palette.move(-1)

    @kb.add("tab", filter=in_palette, eager=True)
    def _(event):
        ui.palette.next_group(+1)

    @kb.add("s-tab", filter=in_palette, eager=True)
    def _(event):
        ui.palette.next_group(-1)

    @kb.add(":", filter=normal | (in_help & vi_navigation_mode), eager=True)
    def _(event):
        ui.command_mode = True
        ui.cmd_buffer.reset()
        event.app.layout.focus(ui.cmd_buffer)
        event.app.vi_state.input_mode = InputMode.INSERT

    @kb.add("escape", filter=in_cmd, eager=True)
    @kb.add("c-c", filter=in_cmd, eager=True)
    def _(event):
        ui.command_mode = False
        event.app.layout.focus(ui.viewer.buffer if ui.viewer.open else ui.buffer)
        event.app.vi_state.input_mode = InputMode.NAVIGATION

    # ── help viewer ──
    @kb.add("f1")
    def _(event):
        ui.viewer.show("index")

    @kb.add("enter", filter=in_help, eager=True)
    @kb.add("K", filter=in_help, eager=True)
    @kb.add("c-]", filter=in_help, eager=True)
    def _(event):
        ui.viewer.follow()

    @kb.add("backspace", filter=in_help, eager=True)
    @kb.add("c-o", filter=in_help, eager=True)
    def _(event):
        ui.viewer.back()

    @kb.add("q", filter=in_help, eager=True)
    @kb.add("escape", filter=in_help, eager=True)
    def _(event):
        ui.viewer.close()

    # ── chapters ──
    visual = vi_selection_mode & in_editor & ~in_cmd & ~in_palette

    @kb.add("p", filter=visual)
    @kb.add("P", filter=visual)
    def _(event):  # vim: what you copied replaces the selection; p then holds what it replaced, P keeps it
        paste_over_selection(event.current_buffer, event.app.clipboard, keep=event.data == "P")

    @kb.add(".", filter=normal)
    def _(event):  # vim's repeat: replay the keys of the last change (`3.` replays it three times)
        event.app.key_processor.feed_multiple(ui.dot.last * event.arg, first=True)

    @kb.add("c-r", filter=normal, save_before=lambda e: False)
    def _(event):  # vim's redo (prompt_toolkit has Ctrl-r start a backward search; / and ? still search)
        for _ in range(event.arg):
            event.current_buffer.redo()

    @kb.add("g", "t", filter=normal)
    def _(event):
        from .commands import step

        step(ui, +1)

    @kb.add("g", "T", filter=normal)
    def _(event):
        from .commands import step

        step(ui, -1)

    @kb.add("space", "c", filter=normal)
    def _(event):
        ui.viewer.show("chapters")

    @kb.add("escape", filter=normal)
    def _(event):
        ui.say("")

    @kb.add("enter", filter=insert)
    def _(event):
        ui.finish_word(event.current_buffer)  # `… in R⏎` → `… ∈ ℝ`
        smart_newline(event.current_buffer)

    @kb.add("escape", filter=insert)
    def _(event):  # leave insert mode like vim, finishing a symbol word first
        buf = event.current_buffer
        ui.finish_word(buf)
        event.app.vi_state.input_mode = InputMode.NAVIGATION
        buf.cursor_position += buf.document.get_cursor_left_position()

    @kb.add("tab", filter=insert)
    def _(event):  # the line moves right by `indent` spaces (~/.qed/config.toml), wherever the cursor is
        shift_line(event.current_buffer, ui.indent)

    @kb.add("s-tab", filter=insert)
    def _(event):
        shift_line(event.current_buffer, -ui.indent)

    @kb.add("backspace", filter=insert)
    def _(event):  # ∑ᵢ₌₀ⁿ is one symbol: one backspace removes it
        buf = event.current_buffer
        m = SIGMA_BLOCK.search(buf.document.current_line_before_cursor)
        if m and m.end() == len(buf.document.current_line_before_cursor):
            buf.delete_before_cursor(m.end() - m.start())
        else:
            buf.delete_before_cursor(1)

    @kb.add("G", filter=normal)
    def _(event):  # 42G jumps to line 42, G alone to the end; lands on the first word like vim
        doc = ui.buffer.document
        row = max(0, min(event.arg - 1 if event.arg_present else doc.line_count - 1, doc.line_count - 1))
        line = doc.lines[row]
        ui.buffer.cursor_position = doc.translate_row_col_to_index(row, len(line) - len(line.lstrip()))

    @kb.add("space", "u", filter=normal)
    def _(event):
        ui.toggle_symbols()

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

    @kb.add("space", "o", filter=normal)
    def _(event):  # the outline of the claim under the cursor: givens, what to show, … gaps
        from .commands import outline_here

        outline_here(ui)

    @kb.add("space", "=", filter=normal)
    def _(event):  # line up the reasons
        from .commands import _format

        _format(ui, "", False)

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
    if stripped in ("qed", "∎") and indent:
        buf.delete_before_cursor(len(line))
        buf.insert_text(stripped)
        indent = 0
    if stripped.startswith("claim") and " by " not in stripped:
        new = indent + 2
    elif stripped in ("qed", "∎"):
        new = 0
    elif stripped.startswith("calc"):
        new = indent + 3
    else:
        new = indent
    buf.insert_text("\n" + " " * new)


def paste_over_selection(buf, clipboard, keep: bool = False) -> None:
    """V…p / v…p: the selection is replaced by the clipboard; unless keep, the clipboard then
    holds what was replaced (as in vim, so p again pastes it back)."""
    data, doc = clipboard.get_data(), buf.document
    if doc.selection is None:
        return
    if doc.selection.type == SelectionType.LINES:
        start, end = doc.selection_range()
        r0, r1 = doc.translate_index_to_position(start)[0], doc.translate_index_to_position(end)[0]
        lines = doc.lines
        replaced = ClipboardData("\n".join(lines[r0:r1 + 1]), SelectionType.LINES)
        new = data.text.split("\n") if data.type == SelectionType.LINES else [data.text]
        text = "\n".join(lines[:r0] + new + lines[r1 + 1:])
        cursor = len("\n".join(lines[:r0])) + (1 if r0 else 0)
        cursor += len(new[0]) - len(new[0].lstrip())  # on the first word, as vim leaves it
    else:
        rest, replaced = doc.cut_selection()
        at = rest.cursor_position
        put = f"\n{data.text}\n" if data.type == SelectionType.LINES else data.text
        text = rest.text[:at] + put + rest.text[at:]
        cursor = at + max(len(put) - 1, 0)
    buf.selection_state = None
    buf.document = Document(text, min(cursor, len(text)))
    if not keep:
        clipboard.set_data(replaced)


def shift_line(buf, by: int) -> None:
    """Move the cursor's line right by `by` spaces, or left (never past the margin); the cursor moves with its text."""
    doc = buf.document
    start, line = doc.cursor_position - doc.cursor_position_col, doc.current_line
    lead = len(line) - len(line.lstrip(" "))
    by = max(by, -lead)
    text = doc.text[:start] + " " * (lead + by) + doc.text[start + lead:]
    buf.document = Document(text, max(start, doc.cursor_position + by))


def word_at_cursor(ui: "QedApp") -> str:
    """The word (or math symbol) under the cursor; else the next one on the line; else the first."""
    doc = ui.buffer.document
    line, col = doc.current_line, doc.cursor_position_col
    marks = "".join(BACK) + "∎∘∖ᵀᶜ"  # math symbols, and the end of a proof
    if col < len(line) and line[col] in "⁻¹" and "⁻¹" in line[max(0, col - 1):col + 2]:
        return "⁻¹"  # A⁻¹: the cursor on the inverse sign
    if col < len(line) and line[col] in marks:
        return line[col]
    words = list(re.finditer(r"[\w.']+|[" + re.escape(marks) + "]", line))

    def clean(w: str) -> str:  # Aᵀ, Aᶜ, a⁻¹ on the letter: the letter
        return re.sub(r"(?:ᵀ|ᶜ|⁻¹)+$", "", w.strip(".")) or w

    for m in words:
        if m.start() <= col <= m.end():
            return clean(m.group())
    after = [m for m in words if m.start() > col]
    pick = after[0] if after else (words[0] if words else None)
    return clean(pick.group()) if pick else ""


def hover(ui: "QedApp") -> None:
    word = word_at_cursor(ui)
    if not word:
        ui.say("K explains the word under the cursor — this line is empty")
        return
    from ..help import PAPER_HELP
    from ..lang.paper import line_context

    doc = ui.buffer.document
    formula = re.search(rf"(?<![\w.']){re.escape(word)}\(", doc.current_line)  # choose(5, 2): the function
    if line_context(doc.lines, doc.cursor_position_row) and not formula \
            and (word in PAPER_HELP or word.capitalize() in PAPER_HELP):
        ui.say(PAPER_HELP.get(word) or PAPER_HELP[word.capitalize()])  # in a paper proof: the paper meaning
        return
    entry = lookup(word) or lookup(BACK.get(word, word))
    text = verb_help(word) if word in VERBS else None
    if text:
        ui.say(text)
        return
    if entry:
        typed = f"   type: {entry.typed}" if entry.typed != entry.symbol else ""
        example = f"\n   e.g. {entry.example}" if entry.example else ""
        ui.say(f"{entry.symbol}  {entry.name} — {entry.meaning or entry.name}{typed}{example}"
               "\n   (Ctrl-k / Space n lists every symbol)")
        return
    parts = split_subscript(word)
    if parts and not (ui.report and word in ui.report.defs):
        base, idx = parts
        ui.say(f"{word}  — the name {base} with subscript {idx} (type: {base}_{idx}). If {base} is a sequence "
               f"(∀ {base} ∈ ℕ → ℝ), {word} is its term number {idx}.")
        return
    if word in BACK:
        word = BACK[word]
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
    if res.paper:  # a proof written as on paper: hints are sentences
        paper_hint(ui, goal, ps)
        return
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


def paper_hint(ui: "QedApp", goal: str, ps: int | None) -> None:
    """The hint ladder in sentences: a question → the opener that fits → a sentence Lean confirms."""
    from ..engine.insights import classify, paper_move

    target = pretty_goal(goal, ui.ascii)[1]
    if ui.hint_rung == 1:
        ui.say("💭 " + classify(goal).question + "    (? again for more)")
        return
    if ui.hint_rung == 2:
        ui.say("🧭 " + paper_move(goal) + "    (? again for more)")
        return

    def ask():
        found = ui.session.hint(ps) if ps is not None else []
        if any(closes for _, closes, _ in found):
            ui.suggestion = then_sentence(target, goal, getattr(ui.session, "strict", False))
            ui.say(f"💡 Lean can prove what's left from the lines above. Write:  {ui.suggestion}    (Space i inserts it)")
        else:
            ui.say("Lean can't close what's left in one step. Take a step first: the opener that fits (? twice), "
                   "a stepping stone (Then …), or a library fact (Space s).")

    ui.say("asking Lean…")
    ui.in_background(ask)


def search(ui: "QedApp") -> None:
    res, _ = ui.cursor_result()
    goals, ps = res.open_goal() if res else (None, None)
    if not goals or ps is None:
        ui.say("no open goal here")
        return

    def ask():
        found = ui.session.search(ps)
        if found and res.paper:  # a sentence citing the fact by name
            fact = library_sentence(pretty_goal(goals[0], ui.ascii)[1], found[0])
            if fact:
                ui.suggestion, name = fact
                ui.say(f"🔎 Lean's library has it: {name}. Write:  {ui.suggestion}    (Space i inserts it; "
                       f"K on the name says what it states)")
                return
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
    if line.lstrip().startswith(("claim", "Proof")):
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
