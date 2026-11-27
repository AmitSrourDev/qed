"""`:` commands, vim style."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import TYPE_CHECKING

from prompt_toolkit.document import Document

from ..help import help_text
from ..lang.parser import parse_document
from ..lang.translate import translate_document

if TYPE_CHECKING:
    from .app import QedApp

ROOT = Path(__file__).resolve().parents[2]
FACTS = ROOT / "facts" / "starter.json"
TUTOR = ROOT / "tutor"
TUTOR_HOME = Path.home() / ".qed" / "tutor"


def run_command(ui: "QedApp", text: str) -> None:
    cmd, _, arg = text.strip().partition(" ")
    arg = arg.strip()
    force = cmd.endswith("!")
    cmd = cmd.rstrip("!")

    if cmd in ("w", "write"):
        ui.save(Path(arg).expanduser() if arg else None)
    elif cmd in ("q", "quit"):
        if ui.modified and not force:
            ui.say("No write since last change (:w to save, :q! to discard)", error=True)
        else:
            ui.app.exit()
    elif cmd in ("wq", "x"):
        ui.save()
        ui.app.exit()
    elif cmd in ("e", "edit"):
        if not arg:
            ui.say("usage: :e file.qed", error=True)
        elif ui.modified and not force:
            ui.say("No write since last change (:w first, or :e! to discard)", error=True)
        else:
            open_file(ui, Path(arg).expanduser())
    elif cmd == "export":
        target = Path(arg).expanduser() if arg else ui.path.with_suffix(".lean")
        if ui.report and ui.report.lean_file:
            target.write_text(ui.report.lean_file + "\n")  # only what Lean accepted
            ui.say(f"verified Lean 4 written to {target}")
        else:
            target.write_text(translate_document(parse_document(ui.buffer.text)))
            ui.say(f"Lean 4 translation (not yet checked) written to {target}")
    elif cmd == "set":
        set_option(ui, arg)
    elif cmd in ("h", "help"):
        ui.say(help_text(arg or None))
    elif cmd == "facts":
        ui.say(facts_text(arg))
    elif cmd in ("notation", "symbols", "digraphs"):
        ui.palette.show(arg, from_insert=False)
    elif cmd == "aliases":
        from .. import config
        from ..lang import symbols

        mine = "  ".join(f"{k} → {v}" for k, v in symbols.ALIASES.items()) or "none yet"
        ui.say(f"your aliases: {mine}\nadd them in {config.PATH}  (qed config creates it with examples)")
    elif cmd == "tutor":
        open_file(ui, tutor_chapter(int(arg) if arg.isdigit() else None, reset=force))
    elif cmd in ("next", "n", "prev", "previous", "N"):
        step(ui, -1 if cmd in ("prev", "previous", "N") else +1)
    elif cmd == "check":
        ui.schedule_check()
    elif cmd == "lean":
        ui.show_lean = not ui.show_lean
    elif cmd == "restart":
        ui.lean_state = "starting"
        ui.in_background(lambda: (ui.session.repl.restart(), setattr(ui, "lean_state", "ready"), ui.schedule_check()))
    elif cmd.isdigit():  # :42 jumps to line 42
        row = max(0, min(int(cmd) - 1, ui.buffer.document.line_count - 1))
        ui.buffer.cursor_position = ui.buffer.document.translate_row_col_to_index(row, 0)
    elif cmd:
        ui.say(f"not a command: {cmd}   (:help lists them)", error=True)


def open_file(ui: "QedApp", path: Path) -> None:
    ui.path = path
    text = ui.render(path.read_text()) if path.exists() else ""
    ui.saved_text = text
    ui.buffer.set_document(Document(text, 0), bypass_readonly=True)
    ui.say(f"opened {path.name}" + ("   — :next for the next chapter" if path.parent == TUTOR_HOME else ""))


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


def tutor_chapter(number: int | None = None, reset: bool = False) -> Path:
    """Copy the lessons to ~/.qed/tutor (keeping your work) and pick a chapter:
    the one asked for, else the first that still has a `todo`."""
    TUTOR_HOME.mkdir(parents=True, exist_ok=True)
    for src in sorted(TUTOR.glob("*.qed")):
        dst = TUTOR_HOME / src.name
        if reset or not dst.exists():
            shutil.copy(src, dst)
    chapters = sorted(TUTOR_HOME.glob("*.qed"))
    if number is not None:
        match = [c for c in chapters if c.name.startswith(f"{number:02d}")]
        return match[0] if match else chapters[0]
    return next((c for c in chapters if re.search(r"^\s+todo\b", c.read_text(), re.M)), chapters[0])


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
