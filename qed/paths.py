"""Where qed finds its lessons, facts and Lean project.

In a git checkout everything sits next to the package. An installed qed (pip, brew, npm)
carries the same folders in `qed/_data`, and builds its Lean project in `~/.qed/lean`
(or `$QED_HOME/lean`), since the site-packages copy is read-only and Mathlib is ~6 GB.
"""

from __future__ import annotations

import os
from pathlib import Path

_CHECKOUT = Path(__file__).resolve().parents[1]
DEV = (_CHECKOUT / "lean" / "lakefile.toml").exists()

DATA = _CHECKOUT if DEV else Path(__file__).resolve().parent / "_data"
HOME = Path(os.environ.get("QED_HOME") or Path.home() / ".qed")
LEAN_SRC = DATA / "lean"
LEAN_DIR = LEAN_SRC if DEV else HOME / "lean"
REPL_BIN = LEAN_DIR / ".lake" / "packages" / "REPL" / ".lake" / "build" / "bin" / "repl"
