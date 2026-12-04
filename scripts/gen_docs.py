"""Rewrite the generated parts of the docs from qed's own tables (run after changing them).

    python scripts/gen_docs.py          rewrite the docs
    python scripts/gen_docs.py --check  exit 1 if they are stale (tests/test_docs.py runs this)
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from qed.tui.commands import COMMANDS  # noqa: E402


def commands_table() -> str:
    rows = ["| Command | Does | Key |", "|---|---|---|"]
    for c in COMMANDS:
        name = f"`:{c.names[0]}{' ' + c.args if c.args else ''}`"
        if len(c.names) > 1:
            name += " (" + ", ".join(f"`:{n}`" for n in c.names[1:]) + ")"
        keys = " · ".join(f"`{k.strip()}`" for k in re.split(r"·", c.keys) if k.strip())
        rows.append(f"| {name} | {c.summary.replace('|', '¦')} | {keys} |")
    return "\n".join(rows)


SECTIONS = {ROOT / "docs" / "editor.md": {"commands": commands_table}}


def render(text: str, parts: dict) -> str:
    for tag, make in parts.items():
        text = re.sub(rf"(<!-- {tag}:begin[^>]*-->\n).*?(<!-- {tag}:end -->)",
                      lambda m: m[1] + make() + "\n" + m[2], text, flags=re.S)
    return text


def main(check: bool) -> int:
    stale = []
    for path, parts in SECTIONS.items():
        old = path.read_text()
        new = render(old, parts)
        if new != old:
            stale.append(path.relative_to(ROOT))
            if not check:
                path.write_text(new)
    if check and stale:
        print("stale (run scripts/gen_docs.py): " + ", ".join(map(str, stale)))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main("--check" in sys.argv))
