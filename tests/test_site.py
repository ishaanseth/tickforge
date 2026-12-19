"""The rounds dashboard built for GitHub Pages."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "site"))

import build_site  # noqa: E402


def test_markdown_is_escaped_and_links_stay_in_the_repo() -> None:
    out = build_site.inline("**a** <b> [x](docs/METHOD.md) `c`")
    assert "<strong>a</strong>" in out
    assert "&lt;b&gt;" in out
    assert 'href="https://github.com/ishaanseth/tickforge/blob/main/docs/METHOD.md"' in out
    assert "<code>c</code>" in out


def test_the_site_lists_every_round_from_the_readme(tmp_path: Path) -> None:
    rounds = build_site.build(tmp_path)
    keys = [r.key for r in rounds]
    assert keys[0] == "1"
    assert "62" in keys
    page = (tmp_path / "index.html").read_text()
    assert "<script>" in page
    assert "every strategy round" in page
    data = json.loads((tmp_path / "rounds.json").read_text())
    assert len(data["rounds"]) == len(rounds)
