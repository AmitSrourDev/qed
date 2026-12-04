"""The qed editor: vi editing on the left of your brain, Lean on the right.

Lean runs on a worker thread. Every edit (debounced) re-checks the document; cached
answers make that instant except for the lines you actually changed.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import threading
import time
from pathlib import Path

from prompt_toolkit.application import Application
from prompt_toolkit.buffer import Buffer
from prompt_toolkit.clipboard import ClipboardData, InMemoryClipboard
from prompt_toolkit.selection import SelectionType
from prompt_toolkit.document import Document
from prompt_toolkit.enums import EditingMode
from prompt_toolkit.filters import Condition
from prompt_toolkit.key_binding.vi_state import InputMode
from prompt_toolkit.layout import ConditionalContainer, Dimension, Float, FloatContainer, HSplit, Layout, Window
from prompt_toolkit.layout.controls import BufferControl, FormattedTextControl
from prompt_toolkit.layout.margins import NumberedMargin

from ..engine.repl import LeanRepl, ReplError
from ..engine.session import LineResult, Report, Session
from ..lang import ast as A
from ..lang.paper import line_context
from ..lang.parser import _logical_lines, parse_document
from ..lang.pretty import matrix_rows, matrix_spans, pretty_expr, render_matrix
from .. import config
from ..lang import symbols
from ..lang.symbols import finish_word, live, to_ascii, to_unicode
from . import panes
from prompt_toolkit.layout.menus import CompletionsMenu
from prompt_toolkit.widgets import SearchToolbar

from .commands import command_completer, is_tutor, mark_done
from .palette import Palette
from .viewer import Viewer

WELCOME = """\
# qed scratchpad — type a line; Lean answers on the right as you type.
# :help for keys · :tutor for lessons · Esc then :q to quit
2 + 2
"""


class SystemClipboard(InMemoryClipboard):
    """What y and d copy is pasted by p as usual, and also goes to the system clipboard, so
    Cmd-V pastes it in other programs (vim's clipboard=unnamed)."""

    COMMANDS = (["pbcopy"], ["wl-copy"], ["xclip", "-selection", "clipboard"])

    def set_data(self, data: ClipboardData) -> None:
        super().set_data(data)
        cmd = next((c for c in self.COMMANDS if shutil.which(c[0])), None)
        if cmd is None or os.environ.get("QED_NO_SYSTEM_CLIPBOARD"):
            return
        text = data.text + ("\n" if data.type == SelectionType.LINES else "")  # yy: whole lines, ending in a newline
        try:
            subprocess.run(cmd, input=text, text=True, timeout=2)
        except (OSError, subprocess.SubprocessError):
            pass  # no clipboard program: copying inside qed still works


class QedApp:
    def __init__(self, path: Path, repl: LeanRepl | None = None, start_lean: bool = True):
        self.path = path
        cfg = config.load()
        symbols.configure(cfg.aliases)
        self.indent = cfg.indent  # Tab / Shift-Tab in INSERT mode
        self.ascii = not cfg.symbols  # False: paper notation (∀ ∈ ℝ x² ∑ᵢ₌₀ⁿ) as you type; Space u switches
        text = self.render(path.read_text() if path.exists() else WELCOME)
        self.saved_text = text if path.exists() else ""
        self.buffer = Buffer(document=Document(text, 0), multiline=True,
                             on_text_changed=lambda _: self.schedule_check(),
                             on_text_insert=lambda buf: self.on_insert(buf),
                             on_cursor_position_changed=lambda _: self.on_cursor_moved())
        self.cmd_buffer = Buffer(multiline=False, accept_handler=self._accept_command,
                                 completer=command_completer(), complete_while_typing=True)
        self.session = Session(repl or LeanRepl())
        self.report: Report | None = None
        self.checked_lines: list[str] = []
        self.checked_items: list[A.Line] = []
        self.lean_state = "starting"  # starting | ready | checking | error
        self.lean_error = ""
        self.message = ""
        self.message_is_error = False
        self.show_lean = False
        self.show_raw = False
        self.relative_numbers = False
        self.hint_key: tuple | None = None
        self.hint_rung = 0
        self.suggestion: str | None = None
        self.result_column = 48
        self._version = 0
        self._wake = threading.Event()
        self._stop = False
        self.command_mode = False
        self.search_toolbar = SearchToolbar(vi_mode=True)  # / and n, N, like vim
        self.palette = Palette(self)
        self.viewer = Viewer(self)
        self.app = self._build_app()
        from .keys import DotRepeat

        self.dot = DotRepeat(self.app)  # vim's `.`
        if cfg.problems:
            self.say("config: " + "; ".join(cfg.problems), error=True)
        if start_lean:
            threading.Thread(target=self._worker, daemon=True).start()
            self.schedule_check()

    # ── layout ───────────────────────────────────────────────────────────────

    def _build_app(self) -> Application:
        from .keys import build_key_bindings

        editor = Window(
            BufferControl(self.buffer, lexer=panes.QedLexer(), search_buffer_control=self.search_toolbar.control,
                          input_processors=[panes.ResultsProcessor(self)], include_default_input_processors=True),
            left_margins=[NumberedMargin(relative=Condition(lambda: self.relative_numbers),
                                         display_tildes=True)],
            wrap_lines=False, cursorline=True,
        )

        def title(text_fn):
            return Window(FormattedTextControl(lambda: [("class:pane.title", f" {text_fn()} ")]), height=1,
                          style="class:pane.title")

        goal = Window(FormattedTextControl(lambda: panes.goal_fragments(self)), height=Dimension(min=2, max=10),
                      wrap_lines=True)
        lean = ConditionalContainer(
            HSplit([title(lambda: "lean  (Space t to hide)"),
                    Window(FormattedTextControl(lambda: panes.lean_fragments(self)),
                           height=Dimension(min=2, max=8), wrap_lines=True)]),
            filter=Condition(lambda: self.show_lean))
        message = Window(FormattedTextControl(lambda: panes.message_fragments(self)),
                         height=Dimension(min=1, max=14), wrap_lines=True)
        status = Window(FormattedTextControl(lambda: panes.status_fragments(self)), height=1, style="class:status")
        cmdline = ConditionalContainer(
            Window(BufferControl(self.cmd_buffer), height=1, get_line_prefix=lambda *_: ":"),
            filter=Condition(lambda: self.command_mode))
        body = HSplit([
            editor,
            title(self.goal_title), goal,
            lean,
            title(lambda: "insight"), message,
            self.search_toolbar, status, cmdline,
        ])
        root = FloatContainer(body, floats=[
            Float(ConditionalContainer(self.viewer.container, filter=Condition(lambda: self.viewer.open)),
                  top=0, bottom=1, left=1, right=1),
            Float(ConditionalContainer(self.palette.container, filter=Condition(lambda: self.palette.open)), top=1),
            Float(CompletionsMenu(max_height=14, scroll_offset=1), xcursor=True, ycursor=True),
        ])
        return Application(layout=Layout(root, focused_element=editor), key_bindings=build_key_bindings(self),
                           editing_mode=EditingMode.VI, full_screen=True, style=panes.STYLE,
                           clipboard=SystemClipboard(),
                           mouse_support=False)

    def goal_title(self) -> str:
        res, line = self.cursor_result()
        where = f"line {line + 1}" if line is not None else ""
        return f"goal  {where}"

    # ── Lean worker ──────────────────────────────────────────────────────────

    def schedule_check(self) -> None:
        self._version += 1
        self._wake.set()

    def _worker(self) -> None:
        try:
            self.session.repl.ensure_started()
            self.lean_state = "ready"
        except ReplError as e:
            self.lean_state, self.lean_error = "error", str(e)
            self._invalidate()
            return
        self._invalidate()
        while not self._stop:
            self._wake.wait()
            self._wake.clear()
            time.sleep(0.25)  # debounce typing
            if self._wake.is_set():
                continue
            version = self._version
            text = self.buffer.text
            self.lean_state = "checking"
            self._invalidate()
            try:
                report = self.session.check(text, cancel=lambda: self._version != version,
                                            on_update=lambda rep: self._publish(rep, text, version, final=False))
                self._publish(report, text, version)
            except ReplError as e:
                self.message, self.message_is_error = str(e), True
            except Exception as e:  # keep the editor alive whatever happens
                self.message, self.message_is_error = f"internal error: {e!r}", True
            self.lean_state = "ready"
            self._invalidate()

    def chapter_position(self) -> str:
        """"chapter 3/15" when editing a tutor chapter."""
        if not is_tutor(self.path):
            return ""
        files = sorted(self.path.parent.glob("*.qed"))
        if self.path not in files:
            return ""
        last = files[-1].name[:2]
        total = int(last) if last.isdigit() else len(files) - 1
        return f"chapter {self.path.name[:2].lstrip('0') or '0'}/{total}"

    def todo_count(self) -> int:
        return sum(1 for line in self.buffer.document.lines if line.strip() in ("todo", "…", "..."))

    def _publish(self, report: Report, text: str, version: int, final: bool = True) -> None:
        if version != self._version and report.cancelled:
            return
        was_done = self._chapter_done()
        self.report = report
        self.checked_lines = text.splitlines()
        self.checked_items = parse_document(text)
        widths = [len(l) for l in self.checked_lines if l.strip()]
        self.result_column = min(max(widths, default=20) + 3, 60)
        if final and not report.cancelled and not was_done and self._chapter_done() and version == self._version:
            mark_done(self.path)
            self.say("🎉 chapter complete: everything checks, nothing left to fix.   gt or :next for the next chapter")
        self._invalidate()

    def _chapter_done(self) -> bool:
        """A tutor chapter is done when nothing is false, ✘, ⚠ or unsettled, and no todo is left."""
        if not self.report or not is_tutor(self.path):
            return False
        statuses = {r.status for r in self.report.results.values()}
        unfinished = {"error", "false", "warn", "info", "pending", "blocked"}
        return bool(statuses) and not statuses & unfinished and self.todo_count() == 0

    def _invalidate(self) -> None:
        try:
            self.app.invalidate()
        except Exception:
            pass

    def lean_status_text(self) -> str:
        if self.lean_state == "starting":
            return "Lean warming up…"
        if self.lean_state == "error":
            return f"Lean unavailable: {self.lean_error}"
        if self.lean_state == "checking":
            return "Lean checking…"
        secs = self.session.repl.startup_seconds
        return "Lean ready" + (f" ({secs:.0f}s start)" if secs and secs > 3 and not self.report else "")

    # ── per-line lookups ─────────────────────────────────────────────────────

    def result_for_line(self, i: int) -> tuple[LineResult | None, bool]:
        if not self.report:
            return None, False
        res = self.report.results.get(i)
        lines = self.buffer.document.lines
        stale = i >= len(self.checked_lines) or i >= len(lines) or self.checked_lines[i] != lines[i]
        return res, stale

    def cursor_result(self) -> tuple[LineResult | None, int | None]:
        row = self.buffer.document.cursor_position_row
        if not self.report:
            return None, None
        for i in range(row, max(-1, row - 30), -1):  # walk up past blanks/comments
            res = self.report.results.get(i)
            if res is not None:
                return res, i
            line = self.buffer.document.lines[i] if i < len(self.buffer.document.lines) else ""
            if line.strip() and not line.lstrip().startswith("#"):
                return None, None
        return None, None

    def item_at(self, row: int) -> A.Line | None:
        for item in self.checked_items:
            if isinstance(item, A.Claim):
                end = item.qed_line if item.qed_line is not None else max(
                    [item.lineno] + [ln for s in item.steps for ln in s.lines])
                if item.lineno <= row <= end:
                    return item
            elif isinstance(item, A.PaperClaim):
                if item.lineno <= row <= (item.end_line if item.end_line is not None else row):
                    return item
            elif item.lineno == row:
                return item
        return None

    def lean_for_cursor(self) -> list[tuple[str, bool]]:
        if not self.report:
            return []
        row = self.buffer.document.cursor_position_row
        item = self.item_at(row)
        if item is None:
            res = self.report.results.get(row)
            return [(res.lean, True)] if res and res.lean else []
        if isinstance(item, A.PaperClaim):  # the theorem so far: each sentence's Lean, yours highlighted
            lines = self.buffer.document.lines
            out = []
            end = item.end_line if item.end_line is not None else row
            for i in range(item.lineno, min(end, len(lines) - 1) + 1):
                res = self.report.results.get(i)
                if not (res and res.lean):
                    continue
                if i == item.lineno:
                    out.append((res.lean.removesuffix(" := by sorry") + (" := by" if "sorry" in res.lean else ""),
                                row == i))
                    continue
                pad = " " * max(2, len(lines[i]) - len(lines[i].lstrip()))
                out.append(("\n".join(pad + l for l in res.lean.splitlines()), row == i))
            return out
        if not isinstance(item, A.Claim):
            res = self.report.results.get(item.lineno)
            return [(res.lean, True)] if res and res.lean else []
        out = []
        head = self.report.results.get(item.lineno)
        if head and head.lean:
            out.append((head.lean.removesuffix(" := by sorry") + (" := by" if "sorry" in head.lean else ""),
                        row == item.lineno))
        for step in item.steps:
            res = self.report.results.get(step.lineno)
            if res and res.lean:
                lean = "\n".join("  " + l for l in res.lean.splitlines())
                out.append((lean, row in step.lines))
        return out

    # ── paper notation ───────────────────────────────────────────────────────

    def render(self, text: str) -> str:
        return to_ascii(text) if self.ascii else to_unicode(text)

    def on_insert(self, buf: Buffer) -> None:
        """Turn what was just typed into paper notation: `all ` → `∀ `, `>=` → `≥`, `^2` → `²`.
        In ASCII mode only your aliases convert (to qed's standard words)."""
        if self.app.vi_state.input_mode != InputMode.INSERT:
            return
        doc = buf.document
        change = live(doc.current_line_before_cursor, self.ascii, line_context(doc.lines, doc.cursor_position_row))
        if change:
            buf.delete_before_cursor(change[0])
            buf.insert_text(change[1], fire_event=False)

    def finish_word(self, buf: Buffer) -> None:
        doc = buf.document
        change = finish_word(doc.current_line_before_cursor, self.ascii, line_context(doc.lines, doc.cursor_position_row))
        if change:
            buf.delete_before_cursor(change[0])
            buf.insert_text(change[1], fire_event=False)

    def toggle_symbols(self, ascii: bool | None = None) -> None:
        """Switch the whole buffer between paper notation and typed ASCII (Space u)."""
        self.ascii = (not self.ascii) if ascii is None else ascii
        doc = self.buffer.document
        row, col = doc.cursor_position_row, doc.cursor_position_col
        was_saved = self.buffer.text == self.saved_text
        new = self.render(self.buffer.text)
        lines = new.split("\n")
        row = min(row, len(lines) - 1)
        self.buffer.set_document(Document(new, Document(new).translate_row_col_to_index(row, min(col, len(lines[row])))),
                                 bypass_readonly=True)
        if was_saved:
            self.saved_text = new
        self.say("typed ASCII (Space u for symbols)" if self.ascii else "paper notation: ∀ ∃ ∈ ℝ x² ∑ (Space u for ASCII)")

    # ── matrices, drawn properly ─────────────────────────────────────────────

    def matrix_preview(self) -> list[str]:
        """2D drawings of the matrices on the cursor's line (and of a computed matrix value)."""
        row = self.buffer.document.cursor_position_row
        out: list[str] = []
        for first, _raw, code, extra in _logical_lines(self.buffer.text):
            if first <= row <= max([first] + extra):
                for span in matrix_spans(code):
                    rows = matrix_rows(span)
                    if rows:
                        out += [f"{len(rows)}×{len(rows[0])} matrix"] + render_matrix(rows) + [""]
                break
        res, _ = self.cursor_result()
        if res and res.value:
            rows = matrix_rows(res.value)
            if rows:
                drawn = render_matrix([[pretty_expr(e, self.ascii) for e in r] for r in rows])
                out += ["result"] + drawn
        return out[:16]

    # ── events ───────────────────────────────────────────────────────────────

    def on_cursor_moved(self) -> None:
        if not self.message_is_error:
            self.message = ""
        self.message_is_error = False

    @property
    def modified(self) -> bool:
        return self.buffer.text != self.saved_text

    def mode_name(self) -> str:
        if self.command_mode:
            return "COMMAND"
        if self.buffer.selection_state:
            return "VISUAL"
        mode = self.app.vi_state.input_mode
        return {InputMode.INSERT: "INSERT", InputMode.REPLACE: "REPLACE"}.get(mode, "NORMAL")

    def say(self, text: str, error: bool = False) -> None:
        if text.count("\n") >= 10:  # too long for the insight pane: show it where it can scroll
            self.viewer.text_page(text.splitlines()[0][:40], text)
            return
        self.message, self.message_is_error = text, error
        self._invalidate()

    def in_background(self, fn, *args) -> None:
        def run():
            try:
                fn(*args)
            except ReplError as e:
                self.say(str(e), error=True)
            self._invalidate()

        threading.Thread(target=run, daemon=True).start()

    def _accept_command(self, buf: Buffer) -> bool:
        from .commands import run_command

        text = buf.text
        self.command_mode = False
        self.app.layout.focus(self.viewer.buffer if self.viewer.open else self.buffer)
        self.app.vi_state.input_mode = InputMode.NAVIGATION
        run_command(self, text)
        return False

    def save(self, path: Path | None = None) -> None:
        target = path or self.path
        target.write_text(self.buffer.text)
        if target == self.path:
            self.saved_text = self.buffer.text
        self.say(f"written {target}  ({len(self.buffer.text.splitlines())} lines)")

    def shutdown(self) -> None:
        self._stop = True
        self._wake.set()
        self.session.repl.close()


def run(path: Path) -> int:
    ui = QedApp(path)
    try:
        ui.app.run(pre_run=lambda: setattr(ui.app.vi_state, "input_mode", InputMode.NAVIGATION))  # start like vim
    finally:
        ui.shutdown()
    return 0
