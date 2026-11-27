"""Help is complete: every command and key has a page, and every link leads somewhere."""
import pytest

from qed.help import KEYS, VERBS
from qed.tui import helppages
from qed.tui.commands import BY_NAME, COMMANDS, command_completer


def test_every_link_on_every_page_resolves():
    dangling = [(t, m.group(1)) for t in helppages.all_topics() for m in helppages.LINK.finditer(helppages.page(t))
                if not m.group(1).startswith("chapter:") and isinstance(helppages.resolve(m.group(1)), list)]
    assert not dangling


def test_every_command_has_a_page_with_its_shortcut():
    commands = helppages.page("commands")
    for c in COMMANDS:
        assert f"|:{c.name}|" in commands
        page = helppages.page(f":{c.name}")
        assert c.summary in page and (not c.keys or c.keys in page)


def test_every_key_and_verb_is_documented():
    keys = helppages.page("keys")
    assert all(k in keys for k, _, _ in KEYS)
    verbs = helppages.page("verbs")
    assert all(f"|{v}|" in verbs for v in VERBS)


@pytest.mark.parametrize("query, page", [
    ("next", ":next"), (":w", ":write"), ("q!", ":quit"), ("take", "take"), ("Space s", "search"), ("gT", ":prev"),
    ("chapters", "chapters"), (":chapters", ":chapters"), ("matrices", "matrices"), ("sigma", "notation:Sums"),
    ("F1", "index"), ("", "index"),
])
def test_help_finds_what_people_type(query, page):
    assert helppages.resolve(query) == page


def test_unknown_help_lists_pages_that_mention_it():
    hits = helppages.resolve("backspace")
    assert isinstance(hits, list) and hits


def test_command_line_completes_every_name():
    words = command_completer().words
    assert all(n in words for n in BY_NAME)
