"""A persistent Lean process (leanprover-community/repl) spoken to over JSON stdio.

Mathlib is imported once; after that every command or tactic answers in milliseconds.
Environment and proof-state numbers stay valid for the life of the process, which is
what makes per-line caching and instant undo possible.
"""

from __future__ import annotations

import json
import os
import queue
import shutil
import signal
import subprocess
import threading
import time
from pathlib import Path

from ..paths import LEAN_DIR, REPL_BIN


class ReplError(Exception):
    pass


class LeanRepl:
    def __init__(self, lean_dir: Path = LEAN_DIR, timeout: float = 30.0):
        self.lean_dir = lean_dir
        self.timeout = timeout
        self.proc: subprocess.Popen | None = None
        self.generation = 0  # bumps on restart; caches keyed on it go stale
        self.base_env: int | None = None
        self.startup_seconds: float | None = None
        self._lock = threading.Lock()
        self._lines: queue.Queue[str | None] = queue.Queue()

    # ── lifecycle ────────────────────────────────────────────────────────────

    def start(self) -> None:
        from ..lean_setup import refresh

        try:
            refresh()  # an upgraded qed brings new Lean files (its prelude): rebuild them first
        except (subprocess.CalledProcessError, OSError) as e:
            raise ReplError(f"Lean couldn't rebuild qed's files ({e}). Run:  qed setup") from e
        lake = shutil.which("lake") or str(Path.home() / ".elan" / "bin" / "lake")
        if not REPL_BIN.exists() or not (self.lean_dir / "lakefile.toml").exists():
            raise ReplError("Lean isn't set up yet. Run:  qed setup")
        env = dict(os.environ)
        env["PATH"] = f"{Path.home() / '.elan' / 'bin'}:{env.get('PATH', '')}"
        self.proc = subprocess.Popen(
            [lake, "env", str(REPL_BIN)],
            cwd=self.lean_dir, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True, env=env, bufsize=1,
            start_new_session=True,  # its own process group: closing kills `lake` AND the repl under it
        )
        self._lines = queue.Queue()
        threading.Thread(target=self._pump, args=(self.proc, self._lines), daemon=True).start()
        self.generation += 1
        t0 = time.time()
        r = self._request({"cmd": "import Qed"}, timeout=600)
        self.startup_seconds = time.time() - t0
        if "env" not in r:
            raise ReplError(f"Lean failed to load the qed prelude: {r}")
        self.base_env = r["env"]

    @staticmethod
    def _pump(proc: subprocess.Popen, out: queue.Queue) -> None:
        for line in proc.stdout:  # type: ignore[union-attr]
            out.put(line)
        out.put(None)

    def ensure_started(self) -> None:
        if self.proc is None or self.proc.poll() is not None:
            self.start()

    def close(self) -> None:
        if self.proc and self.proc.poll() is None:
            try:
                os.killpg(os.getpgid(self.proc.pid), signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                self.proc.kill()
        self.proc = None

    def restart(self) -> None:
        self.close()
        self.start()

    # ── protocol ─────────────────────────────────────────────────────────────

    def command(self, text: str, env: int | None = None, timeout: float | None = None) -> dict:
        self.ensure_started()
        return self._request({"cmd": text, "env": self.base_env if env is None else env}, timeout)

    def tactic(self, text: str, proof_state: int, timeout: float | None = None) -> dict:
        self.ensure_started()
        return self._request({"tactic": text, "proofState": proof_state}, timeout)

    def _request(self, obj: dict, timeout: float | None = None) -> dict:
        with self._lock:
            assert self.proc and self.proc.stdin
            self.proc.stdin.write(json.dumps(obj, ensure_ascii=False) + "\n\n")
            self.proc.stdin.flush()
            deadline = time.time() + (timeout or self.timeout)
            buf: list[str] = []
            while True:
                try:
                    line = self._lines.get(timeout=max(0.01, deadline - time.time()))
                except queue.Empty:
                    self.close()  # a stuck tactic: restart fresh on next use
                    raise ReplError("Lean took too long (timed out); restarting Lean")
                if line is None:
                    self.proc = None
                    raise ReplError("Lean stopped unexpectedly")
                if not line.strip():
                    if buf:
                        break
                    continue
                buf.append(line)
            return json.loads("".join(buf))


def errors_of(resp: dict) -> list[str]:
    """Error texts in a REPL response (both command and tactic shapes)."""
    out = [m["data"] for m in resp.get("messages", []) if m.get("severity") == "error"]
    if "message" in resp and "env" not in resp and "proofState" not in resp:
        out.append(resp["message"].removeprefix("Lean error:\n"))
    return out


def infos_of(resp: dict) -> list[str]:
    return [m["data"] for m in resp.get("messages", []) if m.get("severity") == "info"]


def warnings_of(resp: dict) -> list[str]:
    return [m["data"] for m in resp.get("messages", []) if m.get("severity") == "warning"]
