"""`qed setup`: install elan if needed, then fetch Mathlib's prebuilt cache and build the
qed prelude and the Lean REPL. Safe to run again; it picks up where it stopped."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from .paths import DEV, LEAN_DIR, LEAN_SRC, REPL_BIN

ELAN_BIN = Path.home() / ".elan" / "bin"
ELAN_INIT = "curl https://elan.lean-lang.org/elan-init.sh -sSf | sh -s -- -y --default-toolchain none"
SOURCES = ("lakefile.toml", "lake-manifest.json", "lean-toolchain", "Qed.lean", "Qed")


def _sync_sources() -> None:
    """Copy the Lean sources shipped with this qed into LEAN_DIR, keeping its .lake build."""
    LEAN_DIR.mkdir(parents=True, exist_ok=True)
    for name in SOURCES:
        src, dst = LEAN_SRC / name, LEAN_DIR / name
        if src.is_dir():
            shutil.copytree(src, dst, dirs_exist_ok=True)
        else:
            shutil.copy2(src, dst)


def _stale() -> bool:
    """The Lean sources in LEAN_DIR are not the ones this qed ships (qed was upgraded)."""
    for name in SOURCES:
        src, dst = LEAN_SRC / name, LEAN_DIR / name
        files = [f for f in src.rglob("*") if f.is_file()] if src.is_dir() else [src]
        for f in files:
            g = dst / f.relative_to(src) if src.is_dir() else dst
            if not g.exists() or g.read_bytes() != f.read_bytes():
                return True
    return False


def refresh() -> None:
    """After an upgrade: copy qed's Lean files over and rebuild them (seconds; Mathlib is kept).
    Raises CalledProcessError when the build fails."""
    if DEV or not REPL_BIN.exists() or not _stale():
        return
    print("qed: updating its Lean files after an upgrade…", file=sys.stderr, flush=True)
    _sync_sources()
    env = dict(os.environ)
    env["PATH"] = f"{ELAN_BIN}:{env.get('PATH', '')}"
    subprocess.run(["lake", "build", "Qed", "repl"], cwd=LEAN_DIR, env=env, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def _run(cmd: list[str] | str, env: dict[str, str]) -> None:
    print(f"$ {cmd if isinstance(cmd, str) else ' '.join(cmd)}", flush=True)
    subprocess.run(cmd, cwd=LEAN_DIR, env=env, check=True, shell=isinstance(cmd, str))


def run(yes: bool = False) -> int:
    env = dict(os.environ)
    env["PATH"] = f"{ELAN_BIN}:{env.get('PATH', '')}"
    try:
        if not DEV:
            _sync_sources()
        if not shutil.which("lake", path=env["PATH"]):
            print("Lean's installer (elan) is not installed. qed will run:\n  " + ELAN_INIT)
            if not yes and input("Install it now? [Y/n] ").strip().lower() not in ("", "y", "yes"):
                return 1
            _run(ELAN_INIT, env)
        print(f"Building Lean in {LEAN_DIR} (Mathlib's cache is ~6 GB; the first time takes a while).")
        _run(["lake", "exe", "cache", "get"], env)
        _run(["lake", "build", "Qed", "repl"], env)
    except (subprocess.CalledProcessError, OSError, KeyboardInterrupt) as e:
        print(f"✘ setup stopped: {e}\n  Run `qed setup` again to continue.")
        return 1
    if not REPL_BIN.exists():
        print(f"✘ the build finished but {REPL_BIN} is missing.")
        return 1
    print("✔ Lean is ready. Try:  qed tutor")
    return 0
