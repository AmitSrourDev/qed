"""Editor behaviour: keys and commands, driven without a terminal (no Lean needed)."""
from pathlib import Path

from prompt_toolkit.document import Document

from qed.engine.session import LineResult, Report
from qed.tui import keys
from qed.tui.app import QedApp
from qed.tui.commands import run_command


def make_ui(tmp_path: Path, text: str) -> QedApp:
    path = tmp_path / "t.qed"
    path.write_text(text)
    ui = QedApp(path, start_lean=False)
    return ui


def fake_report(ui: QedApp, results: dict) -> None:
    rep = Report(results=results, defs={"c": 0})
    ui._publish(rep, ui.buffer.text, ui._version)


def test_smart_newline_indents_proofs(tmp_path):
    ui = make_ui(tmp_path, "")
    buf = ui.buffer
    buf.insert_text("claim c: all x in R: x == x")
    keys.smart_newline(buf)
    buf.insert_text("take x")
    keys.smart_newline(buf)
    buf.insert_text("qed")
    keys.smart_newline(buf)
    assert buf.text == "claim c: all x in R: x == x\n  take x\nqed\n"


def test_hint_ladder_climbs(tmp_path):
    ui = make_ui(tmp_path, "claim c: all x in R: x^2 >= 0\n  take x\n")
    fake_report(ui, {1: LineResult("ok", "✔", goals=["x : ℝ\n⊢ x ^ 2 ≥ 0"], proof_state=None)})
    ui.buffer.cursor_position = ui.buffer.document.translate_row_col_to_index(1, 0)
    keys.hint(ui)
    assert ui.message.startswith("💭")
    keys.hint(ui)
    assert "linarith" in ui.message  # rung 2: the moves for an inequality


def test_goto_definition_and_problems(tmp_path):
    ui = make_ui(tmp_path, "claim c: 1 == 1 by norm\nuse c\n2 +\n")
    fake_report(ui, {0: LineResult("done", "∎"), 2: LineResult("error", "✘ oops", "oops")})
    ui.buffer.cursor_position = ui.buffer.document.translate_row_col_to_index(1, 4)
    keys.goto_definition(ui)
    assert ui.buffer.document.cursor_position_row == 0
    keys.jump_problem(ui, +1)
    assert ui.buffer.document.cursor_position_row == 2


def test_hover_on_verb(tmp_path):
    ui = make_ui(tmp_path, "  take x\n")
    ui.buffer.cursor_position = 3
    keys.hover(ui)
    assert ui.message.startswith("take —")


def test_commands_write_and_refuse_dirty_quit(tmp_path):
    ui = make_ui(tmp_path, "1 + 1\n")
    ui.buffer.set_document(Document("2 + 2\n", 0))
    run_command(ui, "q")
    assert ui.message_is_error and "No write" in ui.message
    run_command(ui, "w")
    assert (tmp_path / "t.qed").read_text() == "2 + 2\n" and not ui.modified
    run_command(ui, "set ascii")
    assert ui.ascii
    run_command(ui, "help take")
    assert ui.viewer.open and "intro" in ui.viewer.buffer.text


def test_symbols_render_on_open_and_toggle(tmp_path):
    ui = make_ui(tmp_path, "claim c: all x in R: x^2 >= 0\n")
    assert ui.buffer.text.startswith("claim c: ∀ x ∈ ℝ: x² ≥ 0") and not ui.modified
    ui.toggle_symbols()
    assert ui.buffer.text.startswith("claim c: all x in R: x^2 >= 0") and ui.ascii
    ui.toggle_symbols()
    assert "∀" in ui.buffer.text


def test_live_conversion_and_single_backspace(tmp_path):
    from prompt_toolkit.key_binding.vi_state import InputMode

    ui = make_ui(tmp_path, "")
    ui.app.vi_state.input_mode = InputMode.INSERT
    for ch in "sum k in 1..m:":
        ui.buffer.insert_text(ch)
    assert ui.buffer.text == "∑ₖ₌₁ᵐ"
    ui.finish_word(ui.buffer)
    from qed.lang.symbols import SIGMA_BLOCK
    assert SIGMA_BLOCK.fullmatch(ui.buffer.text)


def test_hover_on_indentation_explains_the_line(tmp_path):
    ui = make_ui(tmp_path, "claim c: all x in R: x == x\n  take x\n")
    ui.buffer.cursor_position = ui.buffer.document.translate_row_col_to_index(1, 0)
    keys.hover(ui)
    assert ui.message.startswith("take —")
    ui.buffer.cursor_position = ui.buffer.document.translate_row_col_to_index(0, 9)  # on ∀
    keys.hover(ui)
    assert "for all" in ui.message and "type: all" in ui.message


def test_palette_finds_and_inserts(tmp_path):
    ui = make_ui(tmp_path, "claim c: all A B in Set(Z): A cap B \n")
    ui.buffer.cursor_position = len(ui.buffer.document.lines[0])
    ui.palette.show("subset", from_insert=True)
    assert ui.palette.matches[0].symbol == "⊆"
    ui.palette.choose()
    assert not ui.palette.open and ui.buffer.document.lines[0].endswith("⊆")
    ui.palette.show("matrix 3", from_insert=True)
    ui.palette.choose()  # a multi-line template lines up under where it started
    assert "0, 0, 0;" in ui.buffer.text


def test_matrix_preview_for_the_cursor_line(tmp_path):
    ui = make_ui(tmp_path, "let A := [1, 2;\n          3, 4]\n")
    ui.buffer.cursor_position = ui.buffer.document.translate_row_col_to_index(1, 12)
    assert ui.matrix_preview()[:3] == ["2×2 matrix", "⎡1  2⎤", "⎣3  4⎦"]


def test_help_viewer_scrolls_follows_links_and_goes_back(tmp_path):
    ui = make_ui(tmp_path, "1 + 1\n")
    run_command(ui, "help")
    assert ui.viewer.open and ui.viewer.topic == "index" and ui.viewer.buffer.read_only()
    doc = ui.viewer.buffer.document
    row = next(i for i, l in enumerate(doc.lines) if "|commands|" in l)
    ui.viewer.buffer.cursor_position = doc.translate_row_col_to_index(row, doc.lines[row].index("|commands|") + 2)
    ui.viewer.follow()
    assert ui.viewer.topic == "commands" and "|:next|" in ui.viewer.buffer.text
    ui.viewer.back()
    assert ui.viewer.topic == "index"
    run_command(ui, "q")  # in help, :q closes help, not qed
    assert not ui.viewer.open


def test_chapters_next_and_previous(tmp_path):
    folder = tmp_path / "tutor"
    folder.mkdir()
    for name in ("00-a.qed", "01-b.qed", "02-c.qed"):
        (folder / name).write_text(f"# {name}\n1 + 1 == 2\n")
    ui = QedApp(folder / "01-b.qed", start_lean=False)
    assert ui.chapter_position() == "chapter 1/2"
    from qed.tui.commands import step

    step(ui, -1)
    assert ui.path.name == "00-a.qed"
    step(ui, +1)
    step(ui, +1)
    assert ui.path.name == "02-c.qed"
    ui.viewer.show("chapters")
    assert "◀ you are here" in ui.viewer.buffer.text and "|chapter:00|" in ui.viewer.buffer.text


def test_long_messages_open_where_they_can_scroll(tmp_path):
    ui = make_ui(tmp_path, "")
    ui.say("\n".join(f"line {i}" for i in range(30)))
    assert ui.viewer.open and "line 29" in ui.viewer.buffer.text


def test_paper_claim_types_as_spoken_and_outlines(tmp_path):
    from prompt_toolkit.key_binding.vi_state import InputMode

    from qed.tui.commands import outline_here

    ui = make_ui(tmp_path, "")
    ui.app.vi_state.input_mode = InputMode.INSERT
    for ch in "Claim. for all n in Z, if n is even then n^2 is even":
        ui.buffer.insert_text(ch)
    assert ui.buffer.text == "Claim. ∀ n ∈ ℤ, if n is even then n² is even"
    ui.app.vi_state.input_mode = InputMode.NAVIGATION
    outline_here(ui)
    assert ui.buffer.text.splitlines()[1:5] == ["Proof.", "  Let n ∈ ℤ.", "  Suppose n is even.  (H)",
                                                 "  There is k ∈ ℤ with n = 2k, by (H)."]
    assert ui.buffer.text.rstrip().endswith("∎")


def test_paper_sentences_keep_their_words(tmp_path):
    from prompt_toolkit.key_binding.vi_state import InputMode

    ui = make_ui(tmp_path, "Claim. P.\nProof.\n")
    ui.buffer.cursor_position = len(ui.buffer.text)
    ui.app.vi_state.input_mode = InputMode.INSERT
    for ch in "  Then, in particular, x in A and there is k with v1 = 2k":
        ui.buffer.insert_text(ch)
    assert ui.buffer.document.current_line == "  Then, in particular, x ∈ A and there is k with v₁ = 2k"


def test_paper_tutor_opens_first_unfinished_chapter(tmp_path, monkeypatch):
    from qed.tui import commands

    monkeypatch.setattr(commands, "TUTOR_PAPER_HOME", tmp_path / "tutor-paper")
    first = commands.tutor_chapter(paper=True)
    assert first.parent.name == "tutor-paper" and first.name.startswith("00")  # a new learner starts at 0
    commands.mark_done(first)
    assert commands.tutor_chapter(paper=True).name.startswith("01")  # then the first unfinished one
    assert commands.tutor_chapter(7, paper=True).name.startswith("07")
    assert commands.is_tutor(first)


def press(ui: QedApp, *keys: str) -> None:
    """Type keys starting in NORMAL mode, as the key processor would see them."""
    from prompt_toolkit.application.current import set_app
    from prompt_toolkit.key_binding.key_processor import KeyPress
    from prompt_toolkit.key_binding.vi_state import InputMode
    from prompt_toolkit.keys import Keys

    named = {"<esc>": Keys.Escape, "<c-r>": Keys.ControlR, "<tab>": Keys.Tab, "<s-tab>": Keys.BackTab}
    ui.app.timeoutlen = None  # no flush timer: there is no event loop here
    with set_app(ui.app):
        ui.app.vi_state.input_mode = InputMode.NAVIGATION
        ui.app.key_processor.feed_multiple([KeyPress(named.get(k, k)) for k in keys])
        ui.app.key_processor.process_keys()


def test_dot_repeats_the_last_change(tmp_path):
    ui = make_ui(tmp_path, "one two three four\n")
    press(ui, "d", "w", "j", "k", ".")  # motions in between don't count
    assert ui.buffer.text == "three four\n"
    ui = make_ui(tmp_path, "a\nb\n")
    press(ui, "A", "!", "<esc>", "j", ".")
    assert ui.buffer.text == "a!\nb!\n"
    ui = make_ui(tmp_path, "abcdef\n")
    press(ui, "x", "u", "2", ".")  # undo isn't a change; a count repeats it
    assert ui.buffer.text == "cdef\n"


def test_ctrl_r_redoes_what_u_undid(tmp_path):
    ui = make_ui(tmp_path, "abc\n")
    press(ui, "x", "x", "u", "u", "<c-r>")
    assert ui.buffer.text == "bc\n"
    press(ui, "<c-r>")
    assert ui.buffer.text == "c\n"


def test_tab_moves_the_line_and_shift_tab_moves_it_back(tmp_path):
    ui = make_ui(tmp_path, "Then x > 0\n")
    press(ui, "A", "<tab>", "<tab>")
    assert ui.buffer.text == "    Then x > 0\n"
    press(ui, "A", "<s-tab>", "<s-tab>", "<s-tab>", "!")  # never past the margin; the cursor stays at the end
    assert ui.buffer.text == "Then x > 0!\n"


def test_K_explains_the_end_of_a_proof_and_qed_becomes_it(tmp_path):
    ui = make_ui(tmp_path, "Claim (c). 1 = 1.\nProof.\n  Then 1 = 1.\nqed")
    ui.buffer.cursor_position = len(ui.buffer.text)
    ui.finish_word(ui.buffer)
    assert ui.buffer.text.endswith("\n∎")
    keys.hover(ui)
    assert "end of a proof" in ui.message


def test_K_explains_every_word_qed_knows(tmp_path):
    """No built-in word falls back to Lean's signature (or 'not a known name')."""
    from qed.lang.parser import ADJ_CALL, ADJ_ZERO, PREFIX_FUNS
    from qed.lang.translate import BUILTINS, GROUP_WORDS

    types = {"Mat", "Set", "Group", "CommGroup", "Subgroup", "Subspace", "Lin", "VectorSpace"}
    words = PREFIX_FUNS | set(BUILTINS) | ADJ_CALL | set(ADJ_ZERO) | GROUP_WORDS | types | {"dependent", "linearly"}
    unexplained = []
    for w in sorted(words) + ["⁻¹", "ᵀ", "ᶜ", "∘", "∖", "∎"]:
        ui = make_ui(tmp_path, f"Claim (c). 1 = 1.\nProof.\n  {w} x\n∎\n")
        ui.in_background = lambda f: None
        ui.buffer.cursor_position = ui.buffer.document.translate_row_col_to_index(2, 2)
        keys.hover(ui)
        if ui.message.startswith("looking up") or not ui.message:
            unexplained.append(w)
    assert not unexplained


def test_yanked_lines_reach_the_system_clipboard(tmp_path, monkeypatch):
    from qed.tui import app

    sent = []
    monkeypatch.delenv("QED_NO_SYSTEM_CLIPBOARD")
    monkeypatch.setattr(app.shutil, "which", lambda cmd: cmd == "pbcopy")
    monkeypatch.setattr(app.subprocess, "run", lambda cmd, input, **kw: sent.append((cmd, input)))
    ui = make_ui(tmp_path, "one\ntwo\nthree\n")
    press(ui, "V", "j", "y", "G", "p")
    assert sent == [(["pbcopy"], "one\ntwo\n")]
    assert ui.buffer.text == "one\ntwo\nthree\n\none\ntwo"  # p pastes every line, as before


def test_p_over_a_selection_replaces_it(tmp_path):
    ui = make_ui(tmp_path, "one\ntwo\nthree\nfour\n")
    press(ui, "y", "y", "j", "V", "j", "p")  # copy a line, select two, paste over them
    assert ui.buffer.text == "one\none\nfour\n"
    ui = make_ui(tmp_path, "one\ntwo\nthree\nfour\n")
    press(ui, "y", "y", "j", "V", "p", "j", "V", "p")  # p keeps what it replaced, as vim does
    assert ui.buffer.text == "one\none\ntwo\nfour\n"
    ui = make_ui(tmp_path, "one\ntwo\nthree\nfour\n")
    press(ui, "y", "y", "j", "V", "P", "j", "V", "P")  # P keeps the copy
    assert ui.buffer.text == "one\none\none\nfour\n"
    ui = make_ui(tmp_path, "aa bb cc\n")
    press(ui, "y", "w", "w", "v", "e", "p")  # within a line
    assert ui.buffer.text == "aa aa  cc\n"


def test_the_lean_pane_shows_the_whole_theorem_of_a_paper_proof(tmp_path):
    text = "Claim (c). ∀ x ∈ ℝ: x + 0 = x.\nProof.\n  Let x ∈ ℝ.\n  Then x + 0 = x.\n∎\n"
    ui = make_ui(tmp_path, text)
    fake_report(ui, {0: LineResult("done", "∎", lean="theorem c : ∀ x : ℝ, x + 0 = x := by"),
                     2: LineResult("ok", "✔", lean="intro (x : ℝ)"),
                     3: LineResult("ok", "✔", lean="have l4 : x + 0 = x := by ring")})
    ui.buffer.document = Document(text, cursor_position=text.index("Then"))
    shown = ui.lean_for_cursor()
    assert [lean for lean, _ in shown] == ["theorem c : ∀ x : ℝ, x + 0 = x := by", "  intro (x : ℝ)",
                                           "  have l4 : x + 0 = x := by ring"]
    assert [here for _, here in shown] == [False, False, True]  # the sentence under the cursor
