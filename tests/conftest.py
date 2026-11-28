import os
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
os.environ["QED_NO_SYSTEM_CLIPBOARD"] = "1"  # tests that yank must not overwrite your clipboard
REPL_BIN = ROOT / "lean" / ".lake" / "packages" / "REPL" / ".lake" / "build" / "bin" / "repl"


def pytest_collection_modifyitems(config, items):
    if REPL_BIN.exists() and (shutil.which("lake") or (Path.home() / ".elan" / "bin" / "lake").exists()):
        return
    skip = pytest.mark.skip(reason="Lean toolchain not built (cd lean && lake build)")
    for item in items:
        if "lean" in item.keywords:
            item.add_marker(skip)


@pytest.fixture(scope="session")
def session():
    from qed.engine.repl import LeanRepl
    from qed.engine.session import Session

    repl = LeanRepl()
    repl.start()
    yield Session(repl)
    repl.close()
