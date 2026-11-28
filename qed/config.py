"""User settings: ~/.qed/config.toml (created with comments by `qed config`)."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

PATH = Path.home() / ".qed" / "config.toml"

TEMPLATE = """\
# qed settings. Changes apply the next time qed starts.

# Start in paper notation (∀ ∈ ℝ x²). Space u switches while you edit.
symbols = true

# In INSERT mode, Tab moves the line right by this many spaces and
# Shift-Tab moves it back left.
indent = 2

# Your own shortcuts. Left: what you type. Right: what appears.
# A word converts when you finish it (space, colon, bracket …);
# anything else converts the moment you type its last character.
# Files are always saved in qed's standard spelling, so they work
# for people without your aliases.
[aliases]
# fa = "∀"
# ex = "∃"
# eps = "ε"
# ss = "⊆"
# "<<" = "≤"
"""


@dataclass
class Config:
    symbols: bool = True
    indent: int = 2  # spaces for Tab / Shift-Tab in INSERT mode
    aliases: dict[str, str] = field(default_factory=dict)
    problems: list[str] = field(default_factory=list)


def load(path: Path = PATH) -> Config:
    cfg = Config()
    if not path.exists():
        return cfg
    try:
        data = tomllib.loads(path.read_text())
    except tomllib.TOMLDecodeError as e:
        cfg.problems.append(f"{path}: {e}")
        return cfg
    cfg.symbols = bool(data.get("symbols", True))
    indent = data.get("indent", 2)
    if isinstance(indent, int) and not isinstance(indent, bool) and 1 <= indent <= 8:
        cfg.indent = indent
    else:
        cfg.problems.append(f"indent = {indent!r}: write a number of spaces from 1 to 8")
    from .lang.symbols import known_symbol

    for typed, shown in (data.get("aliases") or {}).items():
        if not isinstance(shown, str) or not typed:
            cfg.problems.append(f"alias {typed!r}: the right side must be text in quotes")
        elif not known_symbol(shown):
            cfg.problems.append(f"alias {typed} = {shown!r}: qed doesn't know {shown!r} (see Ctrl-k for what it knows)")
        else:
            cfg.aliases[typed] = shown
    return cfg


def ensure_template(path: Path = PATH) -> Path:
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(TEMPLATE)
    return path
