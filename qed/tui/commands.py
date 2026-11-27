"""`:` commands, vim style."""

from __future__ import annotations

import json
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
TUTOR = ROOT / "tutor" / "tutor.qed"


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
    elif cmd == "tutor":
        target = Path.home() / ".qed" / "tutor.qed"
        target.parent.mkdir(exist_ok=True)
        if not target.exists() or force:
            shutil.copy(TUTOR, target)
        open_file(ui, target)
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
    text = path.read_text() if path.exists() else ""
    ui.saved_text = text
    ui.buffer.set_document(Document(text, 0), bypass_readonly=True)
    ui.say(f"opened {path}")


def set_option(ui: "QedApp", arg: str) -> None:
    options = {
        "ascii": ("ascii", True), "unicode": ("ascii", False), "noascii": ("ascii", False),
        "rnu": ("relative_numbers", True), "relativenumber": ("relative_numbers", True),
        "nornu": ("relative_numbers", False), "norelativenumber": ("relative_numbers", False),
        "raw": ("show_raw", True), "noraw": ("show_raw", False),
    }
    if arg not in options:
        ui.say("options: ascii unicode rnu nornu raw noraw", error=True)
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
