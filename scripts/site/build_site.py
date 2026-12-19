"""Build the rounds dashboard for GitHub Pages from the repo's own write-ups and results.

    python scripts/site/build_site.py [out_dir]   # default: _site

Reads README.md (each round's section: its title, opening paragraph, findings and result tables), every
results/<round>/*test*.json (the one-off tests and their luck bars), results/round62/rejudged.json and
paper/round62/. Writes out_dir/index.html, a single static page, and out_dir/rounds.json with the same data.
"""

from __future__ import annotations

import html
import json
import math
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
REPO_URL = "https://github.com/ishaanseth/tickforge"
SPECIAL = {
    "Can it make money? A pre-registered strategy test": ("1", "Nasdaq market making", ["strategy"]),
    "The near miss outside the US: 21 country markets": ("3b", "Round 3's rule outside the US", ["intl"]),
    "The closest rule on real funds": ("4b", "Round 4's rule on real funds", ["fund"]),
}


@dataclass
class Test:
    name: str
    ann_return: float | None
    sharpe: float | None
    p: float
    bar: float | None
    passes: bool
    years_up: int | None
    years: int | None


@dataclass
class Round:
    key: str
    order: float
    title: str
    anchor: str
    intro: str
    findings: list[str]
    tables: list[str]
    tests: list[Test] = field(default_factory=list)
    verdict: str = ""
    note: str = ""


# ------------------------------------------------------------------ text


def inline(md: str) -> str:
    """A little Markdown inside a line, as escaped HTML: code, bold, links (kept only to this repo's files or https)."""
    out = html.escape(md, quote=False)
    out = re.sub(r"`([^`]+)`", r"<code>\1</code>", out)
    out = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", out)

    def link(m: re.Match[str]) -> str:
        text, url = m.group(1), m.group(2)
        if url.startswith("https://"):
            href = url
        elif url.startswith("#"):
            href = REPO_URL + "#" + url[1:]
        else:
            href = f"{REPO_URL}/blob/main/{url.lstrip('./')}"
        return f'<a href="{html.escape(href)}">{text}</a>'

    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, out)


def table_html(md: str) -> str:
    rows = [r.strip() for r in md.strip().splitlines() if r.strip().startswith("|")]
    if len(rows) < 2:
        return ""
    cells = [[c.strip() for c in r.strip("|").split("|")] for r in rows]
    head, body = cells[0], [c for c in cells[2:]]
    right = ["---:" in a for a in [c.strip() for c in rows[1].strip("|").split("|")]]
    th = "".join(f'<th class="{"num" if right[j] else ""}">{inline(h)}</th>' for j, h in enumerate(head))
    trs = "".join(
        "<tr>" + "".join(f'<td class="{"num" if j < len(right) and right[j] else ""}">{inline(c)}</td>'
                         for j, c in enumerate(r)) + "</tr>"
        for r in body
    )  # fmt: skip
    return f'<div class="tbl"><table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>'


def blocks(md: str) -> list[str]:
    """Paragraphs and tables between a section's markers, as HTML."""
    out: list[str] = []
    para: list[str] = []
    tab: list[str] = []
    for line in md.splitlines():
        if line.startswith("|"):
            if para:
                out.append("<p>" + inline(" ".join(para)) + "</p>")
                para = []
            tab.append(line)
            continue
        if tab:
            out.append(table_html("\n".join(tab)))
            tab = []
        if line.strip():
            para.append(line.strip())
        elif para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para = []
    if tab:
        out.append(table_html("\n".join(tab)))
    if para:
        out.append("<p>" + inline(" ".join(para)) + "</p>")
    return out


def anchor_of(title: str) -> str:
    a = re.sub(r"[^\w\- ]", "", title.lower()).strip().replace(" ", "-")
    return a


# ------------------------------------------------------------------ reading


def sections(readme: str) -> list[tuple[str, str]]:
    parts = re.split(r"^## ", readme, flags=re.MULTILINE)
    return [(p.split("\n", 1)[0].strip(), p.split("\n", 1)[1] if "\n" in p else "") for p in parts[1:]]


def round_of(title: str) -> tuple[str, float, str, list[str]] | None:
    if title in SPECIAL:
        key, short, dirs = SPECIAL[title]
        order = {"1": 1.0, "3b": 3.5, "4b": 4.5}[key]
        return key, order, short, dirs
    m = re.match(r"Rounds? (\d+)(?: and (\d+))?: (.+)", title)
    if not m:
        return None
    a = int(m.group(1))
    b = int(m.group(2)) if m.group(2) else None
    dirs = [f"round{a}"] + ([f"round{b}"] if b else [])
    key = f"{a}–{b}" if b else str(a)
    return key, float(a), m.group(3), dirs


def read_tests(dirs: list[str]) -> list[Test]:
    out = []
    for d in dirs:
        for f in sorted((ROOT / "results" / d).glob("*test*.json")):
            try:
                obj = json.loads(f.read_text())
            except (ValueError, OSError):
                continue
            if not isinstance(obj, dict):
                continue
            if "p_one_sided" not in obj and isinstance(obj.get("summary"), dict) and "verdict" in obj:
                obj = {**obj["summary"], "passes": bool(obj["verdict"].get("passes"))}  # a check with no bar of its own
            if "p_one_sided" not in obj:
                continue
            name = f.stem.replace("_test", "").replace("test", "").strip("_") or "test"
            bar = float(obj["bar"]) if "bar" in obj else None
            out.append(Test(name.replace("_", " "), obj.get("ann_return"), obj.get("sharpe"),
                            float(obj["p_one_sided"]), bar, bool(obj.get("passes")),
                            obj.get("years_up"), obj.get("years")))  # fmt: skip
    return out


def read_round(title: str, body: str) -> Round | None:
    got = round_of(title)
    if got is None:
        return None
    key, order, short, dirs = got
    paras = [p.strip() for p in body.split("\n\n") if p.strip()]
    intro = next((p for p in paras if not p.startswith(("#", "|", "-", "<!--", "1."))), "")
    res = body.split("### Results", 1)[1] if "### Results" in body else body
    findings = [ln[2:].strip() for ln in res.splitlines() if ln.startswith("- **")]
    tables = []
    for m in re.finditer(r"<!-- begin:?[\w-]* -->(.*?)<!-- end:?[\w-]* -->", body, flags=re.DOTALL):
        tables.extend(blocks(m.group(1)))
    r = Round(key, order, short, anchor_of(title), intro, findings, tables, read_tests(dirs))
    if key == "1":  # the market-making test was judged in dollars on five days, not by a p-value
        r.verdict = "Tested, failed"
    elif any(t.passes for t in r.tests):
        r.verdict = "Passed"
    elif r.tests:
        r.verdict = "Tested, failed"
    else:
        r.verdict = "Not tested"
    rej = ROOT / "results" / dirs[0] / "rejudged.json"
    if rej.exists():
        j = json.loads(rej.read_text())
        nc = j["next_close"]
        r.tests.append(Test("traded at the next close (rule 1)", nc["ann_return"], nc["sharpe"], nc["p_one_sided"],
                            j["bar"], bool(nc["passes"]), nc["years_up"], nc["years"]))  # fmt: skip
        if not nc["passes"]:
            r.verdict = "Passed as run, fails point in time"
            r.note = (
                f"Traded at the close after each signal (docs/METHOD.md rule 1): {100 * nc['ann_return']:.1f}% a year, "
                f"p {nc['p_one_sided']:.5f} against a bar of {j['bar']:.6f}. {j['test_years_reused']}"
            )
    return r


def read_paper(name: str = "round62") -> dict[str, Any]:
    d = ROOT / "paper" / name
    if not (d / "summary.json").exists():
        return {}
    rows = []
    lines = (d / "ledger.csv").read_text().splitlines() if (d / "ledger.csv").exists() else []
    if lines:
        head = lines[0].split(",")
        rows = [dict(zip(head, ln.split(","), strict=False)) for ln in lines[1:]]
    orders = sorted(p.stem for p in (d / "orders").glob("*.json")) if (d / "orders").exists() else []
    return {"summary": json.loads((d / "summary.json").read_text()), "rows": rows, "orders": orders, "folder": name}


# ------------------------------------------------------------------ page


def pct(x: float | None) -> str:
    return "—" if x is None or not math.isfinite(x) else f"{100 * x:.1f}%".replace("-", "−")


def fmt_p(p: float) -> str:
    return f"{p:.4f}" if p >= 0.0001 else f"{p:.1e}"


def fmt_bar(b: float | None) -> str:
    return "—" if b is None else fmt_p(b)


def chart(rounds: list[Round]) -> str:
    """Every one-off test's p-value by round, on a log scale, with each round's luck bar."""
    pts = [(r, t) for r in rounds for t in r.tests if t.bar is not None]
    if not pts:
        return ""
    w, h, ml, mr, mt, mb = 920, 300, 56, 16, 16, 40
    xs = sorted({r.order for r, _ in pts})
    xmin, xmax = 0.5, max(xs) + 0.5

    def x(v: float) -> float:
        return ml + (v - xmin) / (xmax - xmin) * (w - ml - mr)

    lo, hi = -5.0, 0.0

    def y(p: float) -> float:
        v = min(max(math.log10(max(p, 1e-5)), lo), hi)
        return mt + (hi - v) / (hi - lo) * (h - mt - mb)

    g = []
    for k in range(int(lo), int(hi) + 1):
        yy = y(10.0**k)
        label = f"{10.0**k:.{max(-k, 0)}f}"
        g.append(f'<line class="grid" x1="{ml}" x2="{w - mr}" y1="{yy:.1f}" y2="{yy:.1f}"/>'
                 f'<text class="ax" x="{ml - 8}" y="{yy + 4:.1f}" text-anchor="end">{label}</text>')  # fmt: skip
    for v in range(0, int(xmax) + 1, 5):
        if v >= 1:
            g.append(f'<text class="ax" x="{x(v):.1f}" y="{h - mb + 18}" text-anchor="middle">{v}</text>')
    g.append(f'<text class="ax" x="{(ml + w - mr) / 2:.0f}" y="{h - 4}" text-anchor="middle">Round</text>')
    bars = sorted({(r.order, t.bar) for r, t in pts if t.bar is not None})
    path = " ".join(f"{'M' if i == 0 else 'L'}{x(o):.1f},{y(b):.1f}" for i, (o, b) in enumerate(bars))
    g.append(f'<path class="bar" d="{path}"/>')
    lb = bars[-1]
    g.append(f'<text class="barlbl" x="{x(lb[0]) - 14:.1f}" y="{y(lb[1]) + 18:.1f}" text-anchor="end">'
             f"luck bar 0.05 / N</text>")  # fmt: skip
    for r, t in pts:
        cls = "pass" if t.passes else "fail"
        tip = (f"Round {r.key}, {t.name}: {pct(t.ann_return)} a year, p {fmt_p(t.p)}, bar {fmt_bar(t.bar)}, "
               f"{'passed' if t.passes else 'failed'}")  # fmt: skip
        cx, cy = x(r.order), y(t.p)
        g.append(f'<g class="dot {cls}"><title>{html.escape(tip)}</title>'
                 f'<circle class="hit" cx="{cx:.1f}" cy="{cy:.1f}" r="9"/>'
                 f'<circle class="mark" cx="{cx:.1f}" cy="{cy:.1f}" r="5"/></g>')  # fmt: skip
    return (f'<svg class="chart" viewBox="0 0 {w} {h}" role="img" aria-label="Test p-values by round against the '
            f'luck bar">{"".join(g)}</svg>')  # fmt: skip


CSS = """
:root{color-scheme:light;--bg:#ffffff;--surface:#f6f6f4;--text:#191919;--muted:#666666;--line:#e2e2de;
--pass:#257de0;--fail:#f47230;--none:#9a9a94;--accent:#257de0}
@media (prefers-color-scheme:dark){:root{color-scheme:dark;--bg:#191919;--surface:#222221;--text:#efefef;
--muted:#9c9c9c;--line:#383836;--pass:#338ced;--fail:#e76624;--none:#77776f;--accent:#338ced}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);
font:15px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}
main{max-width:1060px;margin:0 auto;padding:28px 18px 60px}h1{font-size:26px;margin:0 0 4px}
h2{font-size:18px;margin:34px 0 10px}a{color:var(--accent)}.muted{color:var(--muted)}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin:18px 0}
.tile{background:var(--surface);border-radius:10px;padding:12px 14px}.tile b{display:block;font-size:24px}
.tile span{color:var(--muted);font-size:13px}.chart{width:100%;height:auto;background:var(--surface);border-radius:10px}
.grid{stroke:var(--line)}.ax{fill:var(--muted);font-size:11px}.bar{fill:none;stroke:var(--muted);stroke-width:2;
stroke-dasharray:5 4}.barlbl{fill:var(--muted);font-size:11px}.dot .hit{fill:transparent}
.dot.pass .mark{fill:var(--pass);stroke:var(--bg);stroke-width:2}.dot.fail .mark{fill:none;stroke:var(--fail);
stroke-width:2}.legend{display:flex;gap:16px;font-size:13px;color:var(--muted);margin:6px 2px}
.sw{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px;vertical-align:-1px}
.sw.pass{background:var(--pass)}.sw.fail{border:2px solid var(--fail)}.filters{display:flex;gap:8px;flex-wrap:wrap;
margin:10px 0}.filters button{font:inherit;font-size:13px;padding:5px 12px;border-radius:16px;border:1px solid
var(--line);background:transparent;color:var(--text);cursor:pointer}.filters button[aria-pressed=true]{
background:var(--text);color:var(--bg)}details{border-top:1px solid var(--line)}details[hidden]{display:none}
summary{cursor:pointer;padding:10px 2px;display:grid;grid-template-columns:52px 1fr auto;gap:10px;align-items:baseline;
list-style:none}summary::-webkit-details-marker{display:none}.rk{font-weight:600;color:var(--muted)}
.badge{font-size:12px;padding:2px 8px;border-radius:10px;border:1px solid var(--line);white-space:nowrap}
.badge.v-pass{border-color:var(--pass);color:var(--pass)}.badge.v-warn{border-color:var(--fail);color:var(--fail)}
.body{padding:0 2px 16px 62px}.body p{margin:6px 0}.body li{margin:4px 0}.note{border-left:3px solid var(--fail);
padding:4px 10px;margin:8px 0}.tbl{overflow-x:auto;margin:8px 0}table{border-collapse:collapse;font-size:13px}
th,td{padding:5px 8px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}th{color:var(--muted);
font-weight:600}.num{text-align:right;font-variant-numeric:tabular-nums}code{font-size:12.5px}
@media (max-width:600px){.body{padding-left:2px}summary{grid-template-columns:44px 1fr}summary .badge{grid-column:2}}
"""

JS = """
const btns=[...document.querySelectorAll('.filters button')];
btns.forEach(b=>b.addEventListener('click',()=>{btns.forEach(x=>x.setAttribute('aria-pressed',x===b));
const f=b.dataset.f;
document.querySelectorAll('details.round').forEach(d=>{d.hidden=!(f==='all'||d.dataset.v===f);});}));
"""


def badge(v: str) -> str:
    cls = "v-pass" if v == "Passed" else "v-warn" if "fails" in v else ""
    return f'<span class="badge {cls}">{html.escape(v)}</span>'


def round_html(r: Round) -> str:
    v = "pass" if r.verdict == "Passed" else "tested" if r.tests else "untested"
    if "fails" in r.verdict:
        v = "tested"
    parts = [f"<p>{inline(r.intro)}</p>" if r.intro else ""]
    if r.note:
        parts.append(f'<p class="note">{inline(r.note)}</p>')
    if r.findings:
        parts.append("<ul>" + "".join(f"<li>{inline(f)}</li>" for f in r.findings) + "</ul>")
    if r.tests:
        rows = "".join(
            f"<tr><td>{html.escape(t.name)}</td><td class=num>{pct(t.ann_return)}</td>"
            f"<td class=num>{'—' if t.sharpe is None else f'{t.sharpe:.2f}'}</td><td class=num>{fmt_p(t.p)}</td>"
            f"<td class=num>{fmt_bar(t.bar)}</td><td class=num>"
            f"{'—' if t.years is None else f'{t.years_up} of {t.years}'}</td>"
            f"<td>{'passed' if t.passes else 'failed'}</td></tr>"
            for t in r.tests
        )
        parts.append('<div class="tbl"><table><thead><tr><th>One-off test</th><th class=num>Return a year</th>'
                     '<th class=num>Sharpe</th><th class=num>p</th><th class=num>Bar</th><th class=num>Years up</th>'
                     f"<th>Verdict</th></tr></thead><tbody>{rows}</tbody></table></div>")  # fmt: skip
    parts.extend(r.tables)
    parts.append(f'<p class="muted"><a href="{REPO_URL}#{r.anchor}">Full write-up in the README</a></p>')
    return (f'<details class="round" data-v="{v}"><summary><span class="rk">{html.escape(r.key)}</span>'
            f"<span>{html.escape(r.title)}</span>{badge(r.verdict)}</summary>"
            f'<div class="body">{"".join(parts)}</div></details>')  # fmt: skip


def paper_html(p: dict[str, Any], title: str = "Paper record: round 62's book", lead: str = "Round 62's book") -> str:
    if not p:
        return ""
    s = p["summary"]
    text = (f"Data through {s.get('as_of')}. Months finished: {s.get('months', 0)}. "
            f"Order lists written: {len(p['orders'])}.")  # fmt: skip
    rows = p["rows"]
    if rows:
        cols = [c for c in ("book", "book_next_close", "beyond_market") if c in rows[0]]
        trs = "".join(
            f"<tr><td>{r['month']}</td>" + "".join(f"<td class=num>{pct(float(r[c]))}</td>" for c in cols) + "</tr>"
            for r in rows
        )
        names = {"book": "Book as frozen", "book_next_close": "Book, next close", "beyond_market": "Beyond the market"}
        heads = "".join(f"<th class=num>{names[c]}</th>" for c in cols)
        table = (
            f'<div class="tbl"><table><thead><tr><th>Month</th>{heads}</tr></thead><tbody>{trs}</tbody></table></div>'
        )
    else:
        table = '<p class="muted">No month has finished yet; the first counts in January 2027.</p>'
    folder = p.get("folder", "round62")
    link = f'<a href="{REPO_URL}/tree/main/paper/{folder}">Ledger and orders</a>'
    return (f"<h2>{html.escape(title)}</h2><p>{html.escape(lead)}, run each weekday evening on NSE's new files with no "
            "money in. "
            f"{html.escape(text)} {link}.</p>{table}")  # fmt: skip


def page(rounds: list[Round], paper: dict[str, Any]) -> str:
    tests = [t for r in rounds for t in r.tests if t.bar is not None]
    last_bar = min(t.bar for t in tests if t.bar is not None) if tests else math.nan
    best = min(tests, key=lambda t: t.p / (t.bar or 1.0)) if tests else None
    passed = [r for r in rounds if r.verdict == "Passed"]
    tiles = [
        (str(len(rounds)), "rounds written up"),
        (str(round(0.05 / last_bar)) if tests else "—", "ideas and tests counted (N)"),
        (fmt_p(last_bar) if tests else "—", "luck bar now, 0.05 / N"),
        (str(len(passed)), "passing under the point-in-time rules"),
    ]
    tile_html = "".join(f"<div class=tile><b>{a}</b><span>{b}</span></div>" for a, b in tiles)
    best_line = ""
    if best is not None:
        rb = next(r for r in rounds if best in r.tests)
        best_line = (f"Closest test to its bar: round {rb.key}, {best.name}, p {fmt_p(best.p)} against "
                     f"{fmt_bar(best.bar)}.")  # fmt: skip
    body = "".join(round_html(r) for r in sorted(rounds, key=lambda r: -r.order))
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>tickforge: every strategy round</title>
<style>{CSS}</style></head><body><main>
<h1>tickforge: every strategy round</h1>
<p class="muted">Each round commits its plan, fits on early years, freezes a rule and tests it once on later years.
A test passes only below 0.05 divided by every idea and test tried so far. From round 63, the
<a href="{REPO_URL}/blob/main/docs/METHOD.md">point-in-time rules</a> also apply: trade at the close after a
signal, no choosing from the test years, a bootstrap p and 1.5 times the costs. Built from the
<a href="{REPO_URL}">repo</a>'s own results.</p>
<div class="tiles">{tile_html}</div>
<h2>Every one-off test</h2>
<div class="legend"><span><i class="sw pass"></i>passed</span><span><i class="sw fail"></i>failed</span>
<span>dashed line: the luck bar</span></div>
{chart(rounds)}
<p class="muted">{html.escape(best_line)} Rounds whose rules never qualified on their fit years ran no test and are
not plotted. Hover a dot for its numbers.</p>
{paper_html(paper)}
{paper_html(read_paper("round66"), "Paper record: round 66's 52-week high", "Round 66's 52-week-high rule")}
<h2>The rounds</h2>
<div class="filters"><button data-f="all" aria-pressed="true">All</button><button data-f="tested"
aria-pressed="false">Tested</button><button data-f="untested" aria-pressed="false">Not tested</button>
<button data-f="pass" aria-pressed="false">Passed</button></div>
{body}
</main><script>{JS}</script></body></html>
"""


def build(out_dir: Path) -> list[Round]:
    readme = (ROOT / "README.md").read_text()
    rounds = [r for t, b in sections(readme) if (r := read_round(t, b)) is not None]
    out_dir.mkdir(parents=True, exist_ok=True)
    paper = read_paper()
    (out_dir / "index.html").write_text(page(rounds, paper))
    data = {"rounds": [asdict(r) for r in rounds], "paper": paper}
    (out_dir / "rounds.json").write_text(json.dumps(data, indent=1))
    (out_dir / ".nojekyll").write_text("")
    return rounds


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "_site"
    rounds = build(out)
    print(f"{len(rounds)} rounds, {sum(len(r.tests) for r in rounds)} tests -> {out}")


if __name__ == "__main__":
    main()
