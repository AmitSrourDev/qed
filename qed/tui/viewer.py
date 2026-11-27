"""The help viewer: a read-only page you scroll with vim keys and browse through |links|.

j k  Ctrl-d Ctrl-u  gg G  / n N   move and search (it is an ordinary read-only buffer)
Enter, K, Ctrl-]                  follow the |link| under the cursor (or the first on the line)
Backspace, Ctrl-o                 back            q, Esc, :q   close
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from prompt_toolkit.buffer import Buffer
from prompt_toolkit.document import Document
from prompt_toolkit.key_binding.vi_state import InputMode
from prompt_toolkit.layout import HSplit, Window
from prompt_toolkit.layout.controls import BufferControl, FormattedTextControl
from prompt_toolkit.lexers import Lexer
from prompt_toolkit.widgets import Frame

from . import helppages

if TYPE_CHECKING:
    from .app import QedApp


class HelpLexer(Lexer):
    def lex_document(self, document):
        lines = document.lines

        def get_line(i: int):
            text = lines[i]
            if i + 1 < len(lines) and lines[i + 1].startswith("═"):
                return [("class:help.title", text)]
            if text.startswith("═") or text.startswith("─"):
                return [("class:dim", text)]
            if text.isupper() and text.strip():
                return [("class:help.heading", text)]
            out, pos = [], 0
            for m in helppages.LINK.finditer(text):
                out.append(("", text[pos : m.start()]))
                out.append(("class:help.link", m.group(0)))
                pos = m.end()
            out.append(("", text[pos:]))
            return out

        return get_line


class Viewer:
    def __init__(self, ui: "QedApp"):
        self.ui = ui
        self.open = False
        self.topic = "index"
        self.history: list[tuple[str, int]] = []
        self.buffer = Buffer(read_only=True, multiline=True)
        self.container = Frame(
            HSplit([
                Window(BufferControl(self.buffer, lexer=HelpLexer(),
                                     search_buffer_control=ui.search_toolbar.control), wrap_lines=True),
                Window(FormattedTextControl(self.status), height=1, style="class:status"),
            ]),
            title=lambda: f"help · {self.topic}",
        )

    def status(self):
        doc = self.buffer.document
        back = "  Backspace back" if self.history else ""
        return [("class:status", f" {doc.cursor_position_row + 1}/{doc.line_count}   "
                                 f"Enter follow link{back}   q close   / search ")]

    # ── showing pages ────────────────────────────────────────────────────────

    def show(self, query: str = "index", remember: bool = True) -> None:
        topic = helppages.resolve(query)
        if isinstance(topic, list):
            text, title = helppages.search_page(query, topic), f"search: {query}"
        else:
            text, title = helppages.page(topic, self.ui.path), topic
        if self.open and remember:
            self.history.append((self.topic, self.buffer.cursor_position))
        self.topic = title
        self.buffer.set_document(Document(text, 0), bypass_readonly=True)
        if not self.open:
            self.open = True
            self.ui.app.layout.focus(self.buffer)
        self.ui.app.vi_state.input_mode = InputMode.NAVIGATION

    def text_page(self, title: str, text: str) -> None:
        """Show any long text (fact lists, …) in the viewer so it can be scrolled."""
        if self.open:
            self.history.append((self.topic, self.buffer.cursor_position))
        self.topic = title
        self.buffer.set_document(Document(text + helppages.FOOTER, 0), bypass_readonly=True)
        if not self.open:
            self.open = True
            self.ui.app.layout.focus(self.buffer)
        self.ui.app.vi_state.input_mode = InputMode.NAVIGATION

    def close(self) -> None:
        self.open = False
        self.history.clear()
        self.ui.app.layout.focus(self.ui.buffer)
        self.ui.app.vi_state.input_mode = InputMode.NAVIGATION

    def back(self) -> None:
        if not self.history:
            self.close()
            return
        topic, pos = self.history.pop()
        self.show(topic if not topic.startswith("search: ") else topic[8:], remember=False)
        self.buffer.cursor_position = min(pos, len(self.buffer.text))

    # ── links ────────────────────────────────────────────────────────────────

    def link_at_cursor(self) -> str | None:
        doc = self.buffer.document
        links = list(helppages.LINK.finditer(doc.current_line))
        for m in links:
            if m.start() <= doc.cursor_position_col <= m.end():
                return m.group(1)
        return links[0].group(1) if links else None

    def follow(self) -> None:
        target = self.link_at_cursor()
        if not target:
            self.ui.say("no link on this line — move to one (j / k) and press Enter")
            return
        if target.startswith("chapter:"):
            from .commands import open_file, tutor_chapter

            folder = helppages.chapter_folder(self.ui.path)
            match = sorted(folder.glob(f"{target.split(':')[1]}*.qed"))
            self.close()
            if self.ui.modified:
                self.ui.save()
            open_file(self.ui, match[0] if match and not helppages.is_source(folder)
                      else tutor_chapter(int(target.split(":")[1]), paper=folder.name == "tutor-paper"))
            return
        self.show(target)
