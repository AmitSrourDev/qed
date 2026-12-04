"""`:` commands, vim style."""

from __future__ import annotations

import json
import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Callable

from prompt_toolkit.document import Document

from ..lang.parser import parse_document
from ..lang.translate import translate_document
from ..paths import DATA as ROOT, HOME

if TYPE_CHECKING:
    from .app import QedApp

FACTS = ROOT / "facts" / "starter.json"
TUTOR = ROOT / "tutor"
TUTOR_HOME = HOME / "tutor"
TUTOR_PAPER = ROOT / "tutor-paper"  # the same lessons, with proofs written as on paper
TUTOR_PAPER_HOME = HOME / "tutor-paper"
TUTOR_FOLDERS = ("tutor", "tutor-paper")


def is_tutor(path: Path) -> bool:
    return path.parent.name in TUTOR_FOLDERS


@dataclass(frozen=True)
class Command:
    names: tuple[str, ...]  # the first is the one shown in help
    args: str  # usage, e.g. "[file]"
    summary: str
    run: Callable[["QedApp", str, bool], None]
    keys: str = ""  # the shortcut that does the same thing, if any
    detail: str = ""  # a longer explanation for :help

    @property
    def name(self) -> str:
        return self.names[0]

    @property
    def usage(self) -> str:
        return f":{self.name}" + (f" {self.args}" if self.args else "")


def _write(ui: "QedApp", arg: str, force: bool) -> None:
    ui.save(Path(arg).expanduser() if arg else None)


def _quit(ui: "QedApp", arg: str, force: bool) -> None:
    if ui.viewer.open:  # in help, :q closes help (as in vim)
        ui.viewer.close()
    elif ui.modified and not force:
        ui.say("No write since last change (:w to save, :q! to discard)", error=True)
    else:
        ui.app.exit()


def _write_quit(ui: "QedApp", arg: str, force: bool) -> None:
    ui.save()
    ui.app.exit()


def _edit(ui: "QedApp", arg: str, force: bool) -> None:
    if not arg:
        ui.say("usage: :e file.qed", error=True)
    elif ui.modified and not force:
        ui.say("No write since last change (:w first, or :e! to discard)", error=True)
    else:
        open_file(ui, Path(arg).expanduser())


def _export(ui: "QedApp", arg: str, force: bool) -> None:
    target = Path(arg).expanduser() if arg else ui.path.with_suffix(".lean")
    if ui.report and ui.report.lean_file:
        target.write_text(ui.report.lean_file + "\n")  # only what Lean accepted
        ui.say(f"verified Lean 4 written to {target}")
    else:
        target.write_text(translate_document(parse_document(ui.buffer.text)))
        ui.say(f"Lean 4 translation (not yet checked) written to {target}")


def _help(ui: "QedApp", arg: str, force: bool) -> None:
    ui.viewer.show(arg or "index")


def _facts(ui: "QedApp", arg: str, force: bool) -> None:
    ui.say(facts_text(arg))


def _notation(ui: "QedApp", arg: str, force: bool) -> None:
    ui.palette.show(arg, from_insert=False)


def _aliases(ui: "QedApp", arg: str, force: bool) -> None:
    from .. import config
    from ..lang import symbols

    mine = "  ".join(f"{k} → {v}" for k, v in symbols.ALIASES.items()) or "none yet"
    ui.say(f"your aliases: {mine}\nadd them in {config.PATH}  (qed config creates it with examples)")


def _tutor(ui: "QedApp", arg: str, force: bool) -> None:
    words = arg.split()
    script = "script" in words or (not words and ui.path.parent.name == "tutor")  # the paper tutor is the default
    paper = "paper" in words or not script
    number = next((int(w) for w in words if w.isdigit()), None)
    open_file(ui, tutor_chapter(number, reset=force, paper=paper))


def _chapters(ui: "QedApp", arg: str, force: bool) -> None:
    ui.viewer.show("chapters")


def _check(ui: "QedApp", arg: str, force: bool) -> None:
    ui.schedule_check()
    ui.say("checking again")


def _report(ui: "QedApp", arg: str, force: bool) -> None:
    """Open a pre-filled GitHub issue about the line under the cursor (nothing is sent until Submit)."""
    from ..report import issue_url, open_issue

    res, row = ui.cursor_result()
    row = ui.buffer.document.cursor_position_row if row is None else row
    strict = bool(getattr(getattr(ui, "session", None), "strict", False))
    url = issue_url(ui.buffer.text, row, res.inline if res else "", res.detail if res else "", strict)
    if open_issue(url):
        ui.say(f"opened a pre-filled issue about line {row + 1} in your browser: read it, add why qed is "
               "wrong here, and press Submit (nothing is sent before that)")
    else:
        ui.say(f"no browser here. The pre-filled issue about line {row + 1}:\n{url}")


def _lean(ui: "QedApp", arg: str, force: bool) -> None:
    ui.show_lean = not ui.show_lean


def _outline(ui: "QedApp", arg: str, force: bool) -> None:
    outline_here(ui)


def outline_here(ui: "QedApp") -> None:
    """Spread the claim under the cursor into its proof outline: what is given, what to show."""
    from prompt_toolkit.document import Document

    from ..lang.lexer import QedSyntaxError
    from ..lang.paper import outline_edit

    doc = ui.buffer.document
    try:
        new, row = outline_edit(doc.text, doc.cursor_position_row)
    except QedSyntaxError as e:
        ui.say(e.message, error=True)
        return
    new = ui.render(new)
    lines = new.split("\n")
    col = len(lines[row]) - len(lines[row].lstrip()) if row < len(lines) else 0
    ui.buffer.set_document(Document(new, Document(new).translate_row_col_to_index(row, col)), bypass_readonly=True)
    ui.say("outline written: Lean checks it now; replace each … with your sentences")


def _format(ui: "QedApp", arg: str, force: bool) -> None:
    from prompt_toolkit.document import Document

    from ..lang.paper import align

    doc = ui.buffer.document
    new = align(doc.text)
    ui.buffer.set_document(Document(new, min(doc.cursor_position, len(new))), bypass_readonly=True)
    ui.say("reasons lined up")


def _restart(ui: "QedApp", arg: str, force: bool) -> None:
    ui.lean_state = "starting"
    ui.in_background(lambda: (ui.session.repl.restart(), setattr(ui, "lean_state", "ready"), ui.schedule_check()))


COMMANDS: list[Command] = [
    Command(("write", "w"), "[file]", "save the file (or save as file)", _write,
            detail="Saves in the notation you see. Press Space u first to save plain ASCII."),
    Command(("quit", "q"), "", "quit; in help, close help", _quit,
            detail="Refuses if there are unsaved changes. :q! quits and throws them away."),
    Command(("wq", "x"), "", "save, then quit", _write_quit),
    Command(("edit", "e"), "file", "open another file", _edit,
            detail="Refuses if there are unsaved changes. :e! file opens it anyway. A new name starts an empty file."),
    Command(("next", "n"), "", "next chapter (next .qed file in this folder)", lambda ui, a, f: step(ui, +1), keys="gt",
            detail="Saves your work first, then opens the next file in the folder. In the tutor: the next chapter."),
    Command(("prev", "previous", "N"), "", "previous chapter (previous .qed file in this folder)",
            lambda ui, a, f: step(ui, -1), keys="gT",
            detail="Saves your work first, then opens the previous file in the folder. In the tutor: the chapter before."),
    Command(("chapters", "toc"), "", "list the tutor chapters; Enter opens one", _chapters, keys="Space c",
            detail="Shows every chapter with whether it is done. Move to one and press Enter."),
    Command(("tutor",), "[script] [N]", "open the tutor (chapter N; script: the short-move tutor; :tutor! starts over)", _tutor,
            detail="Without N: the first chapter that still has a todo. Your work is kept in ~/.qed/tutor; "
                   ":tutor! copies fresh chapters over it."),
    Command(("help", "h"), "[topic]", "this help (or the page for a topic, command, verb or key)", _help, keys="F1",
            detail="Examples:  :help next   :help take   :help matrices   :help Space s"),
    Command(("notation", "symbols", "digraphs"), "[search]", "the notation palette, optionally searching",
            _notation, keys="Ctrl-k  ·  Space n"),
    Command(("aliases",), "", "show your typing shortcuts (from ~/.qed/config.toml)", _aliases),
    Command(("facts",), "[topic]", "library facts by topic", _facts, keys="Space f"),
    Command(("set",), "option", "ascii · symbols · rnu · nornu · raw · noraw", lambda ui, a, f: set_option(ui, a),
            keys="Space u (ascii ⇄ symbols)  ·  Space r (raw)",
            detail="ascii / symbols: plain typing or paper notation for the whole file. rnu / nornu: relative "
                   "line numbers. raw / noraw: also show Lean's own error text."),
    Command(("export",), "[file]", "write the Lean 4 that Lean accepted", _export,
            detail="Default file: the same name ending in .lean. Only lines Lean accepted are written."),
    Command(("check",), "", "check the whole file again", _check),
    Command(("outline", "o"), "", "write the proof outline of the claim under the cursor: givens, what to show, … gaps",
            _outline, keys="Space o",
            detail="Reads the claim and its definitions: for all → Let …, if … then → Suppose …, there is → "
                   "Take … = …, not → Suppose, for contradiction, …, and → First, … / Next, …, independent / "
                   "even / ⊆ / injective → what they mean. The … lines are yours."),
    Command(("format", "align"), "", "line up the `by …` reasons of every proof in a column", _format, keys="Space =",
            detail="Sentences on the left, reasons on the right, like a two-column proof."),
    Command(("lean",), "", "show or hide the Lean pane", _lean, keys="Space t"),
    Command(("restart",), "", "restart Lean (if it got stuck)", _restart),
    Command(("report",), "", "tell qed's authors it got this line wrong: opens a pre-filled GitHub issue", _report,
            detail="For a line qed flags or refuses although the step is right on paper. The issue holds the line, "
                   "what qed said, the claim, and your qed version; it opens in your browser, and nothing is sent "
                   "until you press Submit."),
]
BY_NAME = {name: c for c in COMMANDS for name in c.names}


def run_command(ui: "QedApp", text: str) -> None:
    cmd, _, arg = text.strip().partition(" ")
    arg = arg.strip()
    force = cmd.endswith("!")
    cmd = cmd.rstrip("!")
    if cmd.isdigit():  # :42 jumps to line 42
        row = max(0, min(int(cmd) - 1, ui.buffer.document.line_count - 1))
        ui.buffer.cursor_position = ui.buffer.document.translate_row_col_to_index(row, 0)
    elif cmd in BY_NAME:
        BY_NAME[cmd].run(ui, arg, force)
    elif cmd:
        close = sorted(BY_NAME, key=lambda n: -_similar(n, cmd))[:3]
        ui.say(f"not a command: {cmd}   did you mean: {'  '.join(':' + c for c in close)}?   (:help commands)",
               error=True)


def command_completer():
    """Tab completion for the : line, showing what each command does and its shortcut."""
    from prompt_toolkit.completion import WordCompleter

    meta = {}
    for c in COMMANDS:
        for n in c.names:
            meta[n] = c.summary + (f"   [{c.keys}]" if c.keys else "")
    return WordCompleter(list(meta), meta_dict=meta, sentence=True, match_middle=False)


def _similar(a: str, b: str) -> int:
    return sum(1 for x, y in zip(a, b) if x == y) + (2 if a.startswith(b[:1]) else 0)


def open_file(ui: "QedApp", path: Path) -> None:
    ui.path = path
    text = ui.render(path.read_text()) if path.exists() else ""
    ui.saved_text = text
    ui.buffer.set_document(Document(text, 0), bypass_readonly=True)
    ui.say(f"opened {path.name}" + ("   — gt / :next next chapter · gT / :prev previous · :chapters all"
                                    if is_tutor(path) else ""))


def step(ui: "QedApp", direction: int) -> None:
    """:next / :prev — neighbouring .qed file in the same folder (tutor chapters). Saves first."""
    files = sorted(ui.path.parent.glob("*.qed"))
    if ui.path not in files:
        ui.say("not in a folder of .qed files", error=True)
        return
    i = files.index(ui.path) + direction
    if not 0 <= i < len(files):
        ui.say("that was the last chapter 🎓" if direction > 0 else "this is the first file")
        return
    if ui.modified:
        ui.save()
    open_file(ui, files[i])


def _progress_file(folder: Path) -> Path:
    return folder / ".progress.json"


def mark_done(chapter: Path) -> None:
    """Remember that a tutor chapter was finished (shown in :chapters)."""
    path = _progress_file(chapter.parent)
    done = json.loads(path.read_text()) if path.exists() else {}
    done[chapter.name] = True
    try:
        path.write_text(json.dumps(done, indent=1))
    except OSError:
        pass


def is_done(chapter: Path) -> bool:
    path = _progress_file(chapter.parent)
    try:
        return bool(json.loads(path.read_text()).get(chapter.name))
    except (OSError, ValueError):
        return False


def tutor_chapter(number: int | None = None, reset: bool = False, paper: bool = True) -> Path:
    """Copy the lessons to ~/.qed/tutor (or ~/.qed/tutor-paper), keeping your work, and pick a
    chapter: the one asked for, else the first one not finished yet."""
    source, home = (TUTOR_PAPER, TUTOR_PAPER_HOME) if paper else (TUTOR, TUTOR_HOME)
    home.mkdir(parents=True, exist_ok=True)
    for src in sorted(source.glob("*.qed")):
        dst = home / src.name
        if reset or not dst.exists():
            shutil.copy(src, dst)
    if reset and _progress_file(home).exists():
        _progress_file(home).unlink()
    chapters = sorted(home.glob("*.qed"))
    if number is not None:
        match = [c for c in chapters if c.name.startswith(f"{number:02d}")]
        return match[0] if match else chapters[0]
    # the first chapter not finished yet (a finished one is recorded when everything checks)
    return next((c for c in chapters if not is_done(c)), chapters[-1])


def set_option(ui: "QedApp", arg: str) -> None:
    if arg in ("ascii", "unicode", "noascii", "symbols"):
        ui.toggle_symbols(ascii=arg == "ascii")
        return
    options = {
        "rnu": ("relative_numbers", True), "relativenumber": ("relative_numbers", True),
        "nornu": ("relative_numbers", False), "norelativenumber": ("relative_numbers", False),
        "raw": ("show_raw", True), "noraw": ("show_raw", False),
    }
    if arg not in options:
        ui.say("options: ascii symbols rnu nornu raw noraw", error=True)
        return
    attr, value = options[arg]
    setattr(ui, attr, value)
    ui.say(f"set {arg}")


def facts_text(topic: str) -> str:
    if not FACTS.exists():
        return "facts not built yet: run  python scripts/build_facts.py"
    facts = json.loads(FACTS.read_text())
    topics = sorted({f["topic"] for f in facts})
    if not topic:
        return "topics: " + " · ".join(topics) + "\n:facts <topic> lists them · K on a name shows it · use name / rw name"
    chosen = [f for f in facts if f["topic"].startswith(topic)]
    if not chosen:
        return f"no topic {topic!r}. topics: " + " · ".join(topics)
    width = max(len(f["name"]) for f in chosen)
    return "\n".join(f"{f['name']:<{width}}  {f['statement']}" for f in chosen)
