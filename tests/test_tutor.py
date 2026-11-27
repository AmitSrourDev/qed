"""The tutor works the way a student will use it (real Lean; skipped if not built)."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
pytestmark = pytest.mark.lean

import check_tutor  # noqa: E402


def test_every_chapter_is_solvable_in_order():
    chapters = [check_tutor.load(p) for p in sorted((ROOT / "tutor").glob("*.qed"))]
    assert len(chapters) >= 15
    assert check_tutor.check(chapters) == 0


def test_every_paper_chapter_is_solvable_in_order():
    chapters = [check_tutor.load(p) for p in sorted((ROOT / "tutor-paper").glob("*.qed"))]
    names = [c.path.name[:2] for c in chapters]
    original = [p.name[:2] for p in sorted((ROOT / "tutor").glob("*.qed"))]
    assert names == original  # every chapter of the tutor, written as on paper
    assert check_tutor.check(chapters) == 0
