"""Command line: `qed` (TUI), `qed check`, `qed translate`, `qed eval`, `qed tutor`."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .lang.parser import parse_document
from .lang.pretty import pretty_expr, pretty_goal
from .lang.translate import translate_document

C = {"ok": "32", "done": "1;32", "error": "31", "warn": "33", "false": "35", "info": "36",
     "pending": "33", "blocked": "2", "dim": "2", "bold": "1"}


def color(text: str, key: str, enabled: bool) -> str:
    return f"\033[{C[key]}m{text}\033[0m" if enabled and text else text


def cmd_check(args: argparse.Namespace) -> int:
    from .engine.repl import LeanRepl, ReplError
    from .engine.session import Session

    text = Path(args.file).read_text() if args.file != "-" else sys.stdin.read()
    tty = sys.stdout.isatty() and not args.no_color
    repl = LeanRepl()
    try:
        repl.start()
    except ReplError as e:
        print(f"qed: {e}", file=sys.stderr)
        return 2
    report = Session(repl).check(text)
    if args.lean:
        Path(args.lean).write_text(report.lean_file + "\n")
    lines = text.splitlines()
    width = min(max((len(l) for l in lines), default=20) + 2, 64)
    print(color(f"qed check {args.file}   (Lean ready in {repl.startup_seconds:.1f}s)", "dim", tty))
    for i, src in enumerate(lines):
        res = report.results.get(i)
        num = color(f"{i + 1:4} │", "dim", tty)
        if res is None:
            if src.strip():
                print(f"{num} {color(src, 'dim', tty) if src.lstrip().startswith('#') else src}")
            continue
        pad = " " * max(2, width - len(src))
        print(f"{num} {src}{pad}{color(res.inline, res.status, tty)}")
        if res.status in ("error", "warn") and res.detail and res.detail not in res.inline:
            print(f"      {color('→ ' + res.detail, res.status, tty)}")
        if args.raw and res.raw:
            for raw_line in res.raw.splitlines()[:8]:
                print(f"      {color('lean: ' + raw_line, 'dim', tty)}")
        if args.goals and res.open_goal()[0] is not None:
            show_goals(res.open_goal()[0], tty, args.ascii, res.paper)
    counts = report.counts()
    summary = "  ".join(f"{sym} {counts[k]}" for k, sym in
                        (("ok", "✔"), ("done", "∎"), ("false", "✗false"), ("warn", "⚠"), ("error", "✘"))
                        if counts.get(k))
    print(color("─" * 40, "dim", tty))
    print(f"{summary}   {color(f'({report.elapsed:.1f}s)', 'dim', tty)}")
    repl.close()
    return 1 if counts.get("error") else 0


def show_goals(goals: list[str], tty: bool, ascii: bool, paper: bool = False) -> None:
    from .engine.insights import classify, paper_move

    if not goals:
        print(color("        no goals left", "dim", tty))
        return
    for g in goals[:1]:
        hyps, target = pretty_goal(g, ascii)
        for h in hyps:
            print(color(f"        {h}", "dim", tty))
        move = paper_move(g) if paper else classify(g).move
        print(color(f"        ⊢ {target}", "info", tty) + color(f"     ({move})", "dim", tty))
    if len(goals) > 1:
        print(color(f"        (+{len(goals) - 1} more goal{'s' if len(goals) > 2 else ''})", "dim", tty))


def cmd_suggest(args: argparse.Namespace) -> int:
    """What to do at one line: the goal, the move that fits, finishers Lean confirms, a library fact."""
    from .engine.insights import classify, rank, tactic_to_qed
    from .engine.repl import LeanRepl, ReplError
    from .engine.session import Session

    text = Path(args.file).read_text()
    repl = LeanRepl()
    try:
        repl.start()
    except ReplError as e:
        print(f"qed: {e}", file=sys.stderr)
        return 2
    session = Session(repl)
    report = session.check(text)
    row = args.line - 1
    res = report.results.get(row)
    lines = text.splitlines()
    print(f"line {args.line}: {lines[row].strip() if row < len(lines) else ''}")
    if res is None:
        print("  no proof step on this line (put the line inside a claim, or use a `todo` line)")
        return 1
    goals, ps = res.open_goal()
    if res.status == "error":
        print(f"  ✘ {res.detail}")
    if not goals or ps is None:
        print("  no open goal here" + ("" if res.status != "done" else " — the proof is complete"))
        return 0
    hyps, target = pretty_goal(goals[0], args.ascii)
    for h in hyps:
        print(f"  {h}")
    print(f"  ⊢ {target}")
    if len(goals) > 1:
        print(f"  (+{len(goals) - 1} more goal{'s' if len(goals) > 2 else ''})")
    shape = classify(goals[0])
    if res.paper:  # a proof written as on paper: suggest sentences, never tactics
        from .engine.insights import library_sentence, paper_move, then_sentence

        print(f"\n  opener:   {paper_move(goals[0])}")
        print(f"  question: {shape.question}")
        if any(closes for _, closes, _ in session.hint(ps)):
            print(f"  Lean can prove what's left from the lines above. Write:  "
                  f"{then_sentence(target, goals[0], session.strict)}")
        facts = session.search(ps)
        fact = library_sentence(target, facts[0]) if facts else None
        if fact:
            print(f"  a library fact that gives it:  {fact[0]}")
        repl.close()
        return 0
    print(f"\n  move:     {shape.move}")
    print(f"  question: {shape.question}")
    found = session.hint(ps)
    closers = rank([t for t, closes, _ in found if closes])
    progress = [(t, rest) for t, closes, rest in found if not closes and rest]
    if closers:
        print("  finishers Lean confirms: " + "  ·  ".join(tactic_to_qed(t) for t in closers[:4]))
    elif progress:
        t, rest = progress[0]
        print(f"  no one-step finish; {tactic_to_qed(t)} makes progress, leaving: {pretty_expr(rest, args.ascii)}")
    facts = session.search(ps)
    if facts:
        print("  a library fact that closes it: " + tactic_to_qed(facts[0]))
    repl.close()
    return 0


def cmd_translate(args: argparse.Namespace) -> int:
    text = Path(args.file).read_text() if args.file != "-" else sys.stdin.read()
    print(translate_document(parse_document(text)))
    return 0


def cmd_eval(args: argparse.Namespace) -> int:
    import tempfile

    with tempfile.NamedTemporaryFile("w", suffix=".qed", delete=False) as f:
        f.write(" ".join(args.expr) + "\n")
    ns = argparse.Namespace(file=f.name, raw=args.raw, goals=False, ascii=False, no_color=False, lean=None)
    return cmd_check(ns)


def cmd_tui(args: argparse.Namespace) -> int:
    from .tui.app import run

    path = Path(args.file) if args.file else Path("scratch.qed")
    return run(path)


def cmd_tutor(args: argparse.Namespace) -> int:
    from .tui.app import run
    from .tui.commands import tutor_chapter

    return run(tutor_chapter(args.chapter, reset=args.reset, paper=not args.script))


def cmd_report(args: argparse.Namespace) -> int:
    """Check the file, then open a pre-filled GitHub issue about one line (nothing is sent until Submit)."""
    from .engine.repl import LeanRepl, ReplError
    from .engine.session import Session
    from .report import issue_url, open_issue

    text = Path(args.file).read_text()
    line = args.line - 1
    if not 0 <= line < len(text.splitlines()):
        print(f"qed: {args.file} has no line {args.line}", file=sys.stderr)
        return 2
    repl = LeanRepl()
    try:
        repl.start()
    except ReplError as e:
        print(f"qed: {e}", file=sys.stderr)
        return 2
    session = Session(repl)
    res = session.check(text).results.get(line)
    url = issue_url(text, line, res.inline if res else "", res.detail if res else "", session.strict)
    print(f"line {args.line}: {res.inline if res else '(no verdict)'}")
    if not args.no_open and open_issue(url):
        print("opened a pre-filled issue in your browser: add why qed is wrong here, then press Submit")
    else:
        print(url)
    return 0


def cmd_setup(args: argparse.Namespace) -> int:
    from . import lean_setup

    return lean_setup.run(yes=args.yes)


def cmd_config(args: argparse.Namespace) -> int:
    from . import config

    path = config.ensure_template()
    cfg = config.load(path)
    print(f"qed settings: {path}")
    print(f"  start in paper notation: {cfg.symbols}")
    print("  aliases: " + ("  ".join(f"{k} → {v}" for k, v in cfg.aliases.items()) or "none (edit the file to add some)"))
    for problem in cfg.problems:
        print(f"  ✘ {problem}")
    return 1 if cfg.problems else 0


def cmd_outline(args: argparse.Namespace) -> int:
    """Print (or write into the file) the outline of the claim at a line."""
    from .lang.lexer import QedSyntaxError
    from .lang.paper import outline_edit

    path = Path(args.file)
    text = path.read_text()
    try:
        new, row = outline_edit(text, args.line - 1)
    except QedSyntaxError as e:
        print(f"qed: {e.message}", file=sys.stderr)
        return 1
    if args.write:
        path.write_text(new)
        print(f"outline written into {path} (first gap at line {row + 1})")
    else:
        old, fresh = text.split("\n"), new.split("\n")
        start = next((i for i, (a, b) in enumerate(zip(old, fresh)) if a != b), len(old))
        added = len(fresh) - len(old)
        print("\n".join(fresh[start:start + added + 1]))
    return 0


def cmd_format(args: argparse.Namespace) -> int:
    from .lang.paper import align

    path = Path(args.file)
    new = align(path.read_text())
    if args.write:
        path.write_text(new)
    else:
        print(new)
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    commands = {"check", "translate", "eval", "tutor", "config", "suggest", "outline", "format", "setup", "report"}
    if not argv or (argv[0] not in commands and not argv[0].startswith("-")):
        argv = ["edit", *argv]
    p = argparse.ArgumentParser(prog="qed", description="Write proofs in plain mathematical language; Lean 4 + Mathlib checks every sentence.")
    sub = p.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("edit", help="open the interactive editor (default)")
    e.add_argument("file", nargs="?")
    e.set_defaults(fn=cmd_tui)
    c = sub.add_parser("check", help="check a .qed file and print results")
    c.add_argument("file")
    c.add_argument("--goals", action="store_true", help="show the goal after every proof step")
    c.add_argument("--raw", action="store_true", help="also show Lean's own error text")
    c.add_argument("--ascii", action="store_true", help="show goals in ASCII qed spelling")
    c.add_argument("--no-color", action="store_true")
    c.add_argument("--lean", metavar="OUT", help="write the Lean 4 that Lean accepted to OUT")
    c.set_defaults(fn=cmd_check)
    t = sub.add_parser("translate", help="print the Lean 4 that a .qed file becomes")
    t.add_argument("file")
    t.set_defaults(fn=cmd_translate)
    v = sub.add_parser("eval", help="evaluate one line, e.g.  qed eval '2^10 > 1000'")
    v.add_argument("expr", nargs="+")
    v.add_argument("--raw", action="store_true")
    v.set_defaults(fn=cmd_eval)
    tu = sub.add_parser("tutor", help="lessons in writing proofs, from the first Let to linear algebra (like vimtutor)")
    tu.add_argument("chapter", nargs="?", type=int, help="chapter number (default: first unfinished)")
    tu.add_argument("--reset", action="store_true", help="start the lessons over")
    tu.add_argument("--script", action="store_true",
                    help="the short-move tutor: the same lessons, one Lean step per line (claim … qed)")
    tu.add_argument("--paper", action="store_true", help=argparse.SUPPRESS)  # the default; kept for old habits
    tu.set_defaults(fn=cmd_tutor)
    sg = sub.add_parser("suggest", help="the goal at a line, and what Lean suggests (like ? and Space s)")
    sg.add_argument("file")
    sg.add_argument("--line", type=int, required=True, help="line number (put `todo` where you're stuck)")
    sg.add_argument("--ascii", action="store_true")
    sg.set_defaults(fn=cmd_suggest)
    ol = sub.add_parser("outline", help="the outline of the claim at a line: givens, what to show, … gaps")
    ol.add_argument("file")
    ol.add_argument("--line", type=int, required=True, help="a line of the claim")
    ol.add_argument("--write", action="store_true", help="write it into the file")
    ol.set_defaults(fn=cmd_outline)
    fm = sub.add_parser("format", help="line up the `by …` reasons of every proof in a column")
    fm.add_argument("file")
    fm.add_argument("--write", action="store_true", help="rewrite the file (default: print)")
    fm.set_defaults(fn=cmd_format)
    rp = sub.add_parser("report", help="qed got a line wrong? open a pre-filled GitHub issue about it")
    rp.add_argument("file")
    rp.add_argument("--line", type=int, required=True, help="the line qed got wrong")
    rp.add_argument("--no-open", action="store_true", help="print the link instead of opening a browser")
    rp.set_defaults(fn=cmd_report)
    su = sub.add_parser("setup", help="install Lean + Mathlib for qed (once, ~6 GB)")
    su.add_argument("-y", "--yes", action="store_true", help="install elan without asking")
    su.set_defaults(fn=cmd_setup)
    cf = sub.add_parser("config", help="create / show ~/.qed/config.toml (aliases, default notation)")
    cf.set_defaults(fn=cmd_config)
    args = p.parse_args(argv)
    return args.fn(args)
