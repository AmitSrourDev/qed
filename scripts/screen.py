"""Drive the qed TUI in a pseudo-terminal and print the screen (for tests and docs).

usage: python scripts/screen.py FILE [--wait SECONDS] [--keys KEYS ...]
KEYS are sent in order; each is a literal string with escapes like \\x1b (Esc), \\r (Enter).
A key of the form @N waits N seconds.
"""
import argparse, os, pty, select, sys, time

import pyte


def run(file, keys, wait, cols=96, rows=34, venv_python=sys.executable):
    pid, fd = pty.fork()
    if pid == 0:
        os.environ.update(TERM="xterm-256color", COLUMNS=str(cols), LINES=str(rows))
        os.execv(venv_python, [venv_python, "-m", "qed", file])
    import fcntl, struct, termios
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
    screen = pyte.Screen(cols, rows)
    stream = pyte.ByteStream(screen)

    def pump(seconds):
        end = time.time() + seconds
        while time.time() < end:
            r, _, _ = select.select([fd], [], [], 0.05)
            if r:
                try:
                    stream.feed(os.read(fd, 65536))
                except OSError:
                    return
    pump(wait)
    for k in keys:
        if k.startswith("@"):
            pump(float(k[1:]))
            continue
        os.write(fd, k.encode().decode("unicode_escape").encode())
        pump(0.4)
    pump(1.0)
    text = "\n".join(line.rstrip() for line in screen.display)
    os.write(fd, b"\x1b:q!\r")
    pump(0.5)
    try:
        os.kill(pid, 9)
    except ProcessLookupError:
        pass
    return text


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--wait", type=float, default=25)
    ap.add_argument("--keys", nargs="*", default=[])
    ap.add_argument("--cols", type=int, default=96)
    ap.add_argument("--rows", type=int, default=34)
    a = ap.parse_args()
    print(run(a.file, a.keys, a.wait, a.cols, a.rows))
