"""The README and docs say what the code does: links resolve, tables match qed's own,
versions agree, and every ```qed block in them checks with Lean."""

import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from qed.help import KEYS

ROOT = Path(__file__).resolve().parents[1]
DOCS = [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md"))]


def qed_blocks():
    blocks = []
    for path in DOCS:
        text = path.read_text()
        for m in re.finditer(r"^```qed\n(.*?)^```", text, flags=re.S | re.M):
            blocks.append(pytest.param(m[1], id=f"{path.name}:{text[:m.start()].count(chr(10)) + 1}"))
    return blocks


def test_links_resolve():
    for path in DOCS:
        for target in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", path.read_text()):
            if not re.match(r"[a-z]+:", target):
                assert (path.parent / target).exists(), f"{path.name}: broken link {target}"


def test_readme_links_work_on_pypi_too():
    """PyPI shows the README without the repository around it: links into it are absolute."""
    readme = (ROOT / "README.md").read_text()
    assert not [t for t in re.findall(r"\]\(([^)#\s]+)\)", readme) if not re.match(r"[a-z]+:", t)]
    for kind, path in re.findall(r"github\.com/qed-lean/qed/(blob|tree)/main/([^)#\s]+)", readme):
        assert (ROOT / path).exists(), f"README links to {path}, which isn't in the repository"


SITE = "https://qed-lean.github.io/qed/"


def test_the_readme_links_the_docs_website_and_its_pages_exist():
    readme = (ROOT / "README.md").read_text()
    assert f"]({SITE})" in readme
    for page in re.findall(re.escape(SITE) + r"([\w-]+)/", readme):  # …/qed/tutor/ is built from docs/tutor.md
        assert (ROOT / "docs" / f"{page}.md").exists(), f"README links {SITE}{page}/, but docs/{page}.md is missing"


def test_every_docs_page_is_on_the_website():
    nav = re.findall(r":\s*([\w-]+\.md)\s*$", (ROOT / "mkdocs.yml").read_text(), re.M)
    assert sorted(nav) == sorted(p.name for p in (ROOT / "docs").glob("*.md")), "add the page to mkdocs.yml's nav"


def test_generated_sections_are_current():
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "gen_docs.py"), "--check"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout


def test_every_key_is_documented():
    editor = (ROOT / "docs" / "editor.md").read_text()
    for keys, _, _ in KEYS:
        for key in re.sub(r"\s*\(insert\)", "", keys).split("  "):  # keys are two spaces apart
            for k in key.split() if all(len(w) == 1 for w in key.split()) else [key]:  # "i a o O"
                assert f"`{k}`" in editor, f"docs/editor.md doesn't mention {k!r}"


def test_every_cli_command_is_in_the_readme():
    readme = (ROOT / "README.md").read_text()
    for cmd in re.findall(r'add_parser\("(\w+)"', (ROOT / "qed" / "cli.py").read_text()):
        if cmd != "edit":  # `qed file.qed` is the editor
            assert f"qed {cmd}" in readme, f"README doesn't show `qed {cmd}`"


def test_versions_agree():
    py = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    npm = json.loads((ROOT / "packaging" / "npm" / "package.json").read_text())["version"]
    assert py == npm


def test_docs_have_qed_examples():
    assert len(qed_blocks()) >= 4


@pytest.mark.lean
@pytest.mark.parametrize("text", qed_blocks())
def test_qed_examples_check(session, text):
    report = session.check(text)
    bad = {k: v for k, v in report.counts().items() if k in ("error", "false", "warn")}
    assert not bad, f"{bad}\n{text}"
    assert report.counts().get("done"), "the example proves nothing"
