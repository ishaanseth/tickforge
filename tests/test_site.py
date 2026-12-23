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
    india = [r for r in rounds if r.market == "india"]
    assert len(data["rounds"]) == len(india)
    crypto = [r for r in rounds if r.market == "crypto"]
    if crypto:  # the crypto search has its own page, count and bar
        cdata = json.loads((tmp_path / "crypto" / "rounds.json").read_text())
        assert [r["key"] for r in cdata["rounds"]] == [r.key for r in crypto]
        assert all(r["key"].startswith("C") for r in cdata["rounds"])
        assert "every crypto round" in (tmp_path / "crypto" / "index.html").read_text()


def test_the_site_carries_test_series_fit_grids_and_nested_tests(tmp_path: Path) -> None:
    rounds = {r.key: r for r in build_site.build(tmp_path)}
    r62, r66 = rounds["62"], rounds["66"]
    assert r62.status == "pitfail"
    assert r62.primary is not None
    assert r62.tests[r62.primary]["series"]
    assert any(t.get("rejudged") for t in r62.tests)
    assert r66.tests
    assert r66.tests[0]["name"] == "near high"  # results/round66/near_high/test.json
    assert all(r.fit is not None for r in rounds.values() if r.key in {"15", "65", "72"})
    page = (tmp_path / "index.html").read_text()
    assert '<script id="data" type="application/json">' in page
    assert "</script" not in page.split('<script id="data" type="application/json">', 1)[1].split("</script>", 1)[0]
