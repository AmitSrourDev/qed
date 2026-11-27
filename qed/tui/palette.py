"""The notation palette: every symbol and template, grouped and searchable.

Ctrl-k in insert mode (vim's digraph key) or Space n in normal mode. Type to search by
symbol, typed form, name or meaning ("subset", "sigma", "for all"); Enter inserts.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from prompt_toolkit.buffer import Buffer
from prompt_toolkit.formatted_text import StyleAndTextTuples
from prompt_toolkit.key_binding.vi_state import InputMode
from prompt_toolkit.layout import Dimension, HSplit, Window
from prompt_toolkit.layout.controls import BufferControl, FormattedTextControl
from prompt_toolkit.widgets import Frame

from ..lang import symbols
from ..lang.notation import CATEGORIES, Notation, catalog, search

if TYPE_CHECKING:
    from .app import QedApp

VISIBLE = 16


class Palette:
    def __init__(self, ui: "QedApp"):
        self.ui = ui
        self.open = False
        self.buffer = Buffer(multiline=False, on_text_changed=lambda _: self.refilter())
        self.matches: list[Notation] = catalog()
        self.selected = 0
        self.from_insert = False
        self.container = Frame(
            HSplit([
                Window(BufferControl(self.buffer), height=1, get_line_prefix=lambda *_: "search › "),
                Window(height=1, char="─", style="class:dim"),
                Window(FormattedTextControl(self.fragments), height=Dimension(min=4, max=VISIBLE + 4)),
                Window(FormattedTextControl(lambda: [("class:dim", " ↑↓ choose · Enter insert · Tab next group · Esc close")]),
                       height=1),
            ]),
            title="notation",
            width=Dimension(preferred=96, max=110),
        )

    # ── open / close ─────────────────────────────────────────────────────────

    def show(self, query: str = "", from_insert: bool = False) -> None:
        self.open = True
        self.from_insert = from_insert
        self.buffer.set_document(self.buffer.document.__class__(query, len(query)), bypass_readonly=True)
        self.refilter()
        self.ui.app.layout.focus(self.buffer)
        self.ui.app.vi_state.input_mode = InputMode.INSERT

    def hide(self) -> None:
        self.open = False
        self.ui.app.layout.focus(self.ui.buffer)
        self.ui.app.vi_state.input_mode = InputMode.INSERT if self.from_insert else InputMode.NAVIGATION

    # ── list ─────────────────────────────────────────────────────────────────

    def refilter(self) -> None:
        self.matches = search(self.buffer.text)
        self.selected = 0

    def move(self, delta: int) -> None:
        if self.matches:
            self.selected = (self.selected + delta) % len(self.matches)

    def next_group(self, delta: int = 1) -> None:
        if not self.matches:
            return
        current = self.matches[self.selected].category
        order = [c for c in CATEGORIES if any(m.category == c for m in self.matches)]
        target = order[(order.index(current) + delta) % len(order)]
        self.selected = next(i for i, m in enumerate(self.matches) if m.category == target)

    def choose(self) -> None:
        if not self.matches:
            self.hide()
            return
        item = self.matches[self.selected]
        self.hide()
        self.insert(item)

    def insert(self, item: Notation) -> None:
        buf = self.ui.buffer
        text = item.text_to_insert(self.ui.ascii)
        if item.insert and not self.ui.ascii:
            text = symbols.to_unicode(text)
        col = buf.document.cursor_position_col
        lines = text.split("\n")  # a multi-line template lines up under where it started
        text = "\n".join([lines[0]] + [" " * col + line for line in lines[1:]])
        if not self.from_insert and buf.document.current_line:
            buf.cursor_position += 1 if buf.document.cursor_position_col < len(buf.document.current_line) else 0
        buf.insert_text(text, fire_event=False)
        self.ui.app.vi_state.input_mode = InputMode.INSERT
        self.ui.say(f"{item.symbol}  {item.name}" + (f"   — type it as:  {item.typed}" if item.typed != item.symbol else ""))

    def fragments(self) -> StyleAndTextTuples:
        if not self.matches:
            return [("class:dim", " nothing matches — try a name (subset), a meaning (for all) or a symbol")]
        rows: list[tuple[str, int | None]] = []  # (category header) or (item index)
        last = None
        for i, m in enumerate(self.matches):
            if m.category != last:
                rows.append((m.category, None))
                last = m.category
            rows.append(("", i))
        sel_row = next(r for r, (_, i) in enumerate(rows) if i == self.selected)
        start = max(0, min(sel_row - VISIBLE // 2, len(rows) - VISIBLE))
        out: StyleAndTextTuples = []
        for header, i in rows[start : start + VISIBLE]:
            if i is None:
                out.append(("class:pane.title", f" {header.upper()} \n"))
                continue
            m = self.matches[i]
            style = "class:palette.sel" if i == self.selected else ""
            extra = [k for k, v in symbols.ALIASES.items() if v == m.symbol]
            typed = m.typed.replace("\n", " ") + (f"  ({', '.join(extra)})" if extra else "")
            line = f" {'▸' if i == self.selected else ' '} {m.symbol:<14.14} {typed:<18.18} {m.name:<26.26} {m.example}"
            out.append((style, line[:108] + "\n"))
        return out
