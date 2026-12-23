"""Build the rounds dashboard for GitHub Pages from the repo's own write-ups and results.

    python scripts/site/build_site.py [out_dir]   # default: _site

Reads README.md (each round's section, rendered whole), every results/<round>/**/*test*.json (the one-off tests,
their luck bars, monthly test series and robustness checks), every *fit*.json (the fit grids that decided whether a
rule was tested), results/round62/rejudged.json and the paper records in paper/. Writes out_dir/index.html, a single
static page with the data inlined, and out_dir/rounds.json with the same data.

The page itself is scripts/site/app.css and scripts/site/app.js; scripts/site/lessons.json indexes the method lessons
by round. Nothing here edits a result: every number on the page is read from the files above.
"""

from __future__ import annotations

import html
import json
import math
import os
import re
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
SITE = Path(__file__).resolve().parent
REPO_URL = "https://github.com/ishaanseth/tickforge"
SPECIAL = {
    "Can it make money? A pre-registered strategy test": ("1", "Nasdaq market making", ["strategy"]),
    "The near miss outside the US: 21 country markets": ("3b", "Round 3's rule outside the US", ["intl"]),
    "The closest rule on real funds": ("4b", "Round 4's rule on real funds", ["fund"]),
}
SKIP_DIRS = ("as_run_with_carry_error",)
STAT_KEYS = {
    "ann_return", "ann_vol", "beta", "first", "last", "max_drawdown", "mean_month", "months", "p_one_sided",
    "qualifies", "sharpe", "skipped", "t_nw", "years", "years_up", "monthly", "raw", "worst_month", "worst_period",
    "turnover", "held", "before_costs", "unpriced_share", "weeks", "fit_sharpe", "params", "p_bootstrap", "score",
    "delisted", "skipped_share", "periods", "trades", "won_share", "correlations", "parts", "note",
}  # fmt: skip


@dataclass
class Round:
    key: str
    order: float
    title: str
    anchor: str
    intro: str
    body: str
    lesson: dict[str, str] | None = None
    tests: list[dict[str, Any]] = field(default_factory=list)
    primary: int | None = None
    fit: dict[str, Any] | None = None
    verdict: str = ""
    status: str = ""
    note: str = ""
    links: list[dict[str, str]] = field(default_factory=list)
    paper: dict[str, Any] | None = None
    market: str = "india"


# ------------------------------------------------------------------ text


def _href(url: str) -> str:
    if url.startswith("https://"):
        return url
    if url.startswith("#"):
        return REPO_URL + "#" + url[1:]
    path = re.sub(r"^(\.\./|\./)+", "", url)
    kind = "tree" if path.endswith("/") else "blob"
    return f"{REPO_URL}/{kind}/main/{path}"


def inline(md: str) -> str:
    """A little Markdown inside a line, as escaped HTML: code, bold, italics and links (to this repo or https)."""
    out = html.escape(md, quote=False)
    codes: list[str] = []

    def keep(m: re.Match[str]) -> str:
        codes.append(f"<code>{m.group(1)}</code>")
        return f"\x00{len(codes) - 1}\x00"

    out = re.sub(r"`([^`]+)`", keep, out)
    out = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", out)
    out = re.sub(r"(?<![\w*])\*([^*\s][^*]*)\*(?![\w*])", r"<em>\1</em>", out)

    def link(m: re.Match[str]) -> str:
        return f'<a href="{html.escape(_href(m.group(2)))}">{m.group(1)}</a>'

    out = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, out)
    return re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], out)


NUM_CELL = re.compile(r"^(\*\*)?[−\-+]?\$?[\d.,]+(%|x| bps| c/sh)?(\*\*)?$")


def table_html(md: str) -> str:
    """A Markdown table with numbers right-aligned, losses tinted, qualifying rows marked and bold rows as frozen."""
    rows = [r.strip() for r in md.strip().splitlines() if r.strip().startswith("|")]
    if len(rows) < 2:
        return ""
    cells = [[c.strip() for c in r.strip("|").split("|")] for r in rows]
    head, body = cells[0], cells[2:]
    right = [a.endswith(":") and not a.startswith(":") for a in [c.strip() for c in rows[1].strip("|").split("|")]]
    th = "".join(f'<th class="{"num" if j < len(right) and right[j] else ""}">{inline(h)}</th>'
                 for j, h in enumerate(head))  # fmt: skip
    qual_col = next((j for j, h in enumerate(head) if h.lower().startswith("qualif")), None)
    trs = []
    for r in body:
        cls = []
        if r and all(c.startswith("**") and c.endswith("**") for c in r if c):
            cls.append("frozen")
        if qual_col is not None and qual_col < len(r):
            q = r[qual_col].strip("* ").lower()
            cls.append("q-yes" if q.startswith("yes") else "q-no" if q.startswith("no") else "")
        tds = []
        for j, c in enumerate(r):
            cc = ["num"] if j < len(right) and right[j] else []
            bare = c.strip("* ")
            if re.match(r"^[−\-]\$?\d", bare):
                cc.append("neg")
            tds.append(f'<td class="{" ".join(cc)}">{inline(c)}</td>')
        trs.append(f'<tr class="{" ".join(c for c in cls if c)}">{"".join(tds)}</tr>')
    return f'<div class="tbl"><table><thead><tr>{th}</tr></thead><tbody>{"".join(trs)}</tbody></table></div>'


def md_html(md: str) -> str:
    """A round's README section as HTML: headings, paragraphs, bullet and numbered lists, and tables."""
    md = re.sub(r"<!--.*?-->", "", md, flags=re.DOTALL)
    out: list[str] = []
    para: list[str] = []
    table: list[str] = []
    items: list[str] = []
    list_kind = ""

    def flush() -> None:
        nonlocal para, table, items, list_kind
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para = []
        if table:
            out.append(table_html("\n".join(table)))
            table = []
        if items:
            lis = []
            for it in items:
                cls = ' class="lesson-src"' if it.startswith("**Lesson for the method") else ""
                lis.append(f"<li{cls}>{inline(it)}</li>")
            out.append(f"<{list_kind}>{''.join(lis)}</{list_kind}>")
            items = []
            list_kind = ""

    for raw in md.splitlines():
        line = raw.rstrip()
        s = line.strip()
        if not s:
            if table or para:
                flush()
            continue
        if s.startswith("|"):
            if para or items:
                flush()
            table.append(s)
            continue
        if table:
            flush()
        h = re.match(r"^(#{3,6})\s+(.*)", s)
        if h:
            flush()
            level = min(len(h.group(1)) + 1, 6)
            out.append(f"<h{level}>{inline(h.group(2))}</h{level}>")
            continue
        b = re.match(r"^([-*]|\d+\.)\s+(.*)", s)
        if b and (not raw.startswith("   ") or not items):
            kind = "ol" if b.group(1)[0].isdigit() else "ul"
            if para or (items and kind != list_kind):
                flush()
            list_kind = kind
            items.append(b.group(2))
            continue
        if items and (raw.startswith(" ") or not para):
            items[-1] += " " + s
            continue
        para.append(s)
    flush()
    return "".join(out)


def anchor_of(title: str) -> str:
    return re.sub(r"[^\w\- ]", "", title.lower()).strip().replace(" ", "-")


def plain(md: str) -> str:
    """Markdown as plain text, for search."""
    return re.sub(r"[`*_\[\]]|\([^)]*\)", "", md)


# ------------------------------------------------------------------ reading


def sections(readme: str) -> list[tuple[str, str]]:
    parts = re.split(r"^## ", readme, flags=re.MULTILINE)
    return [(p.split("\n", 1)[0].strip(), p.split("\n", 1)[1] if "\n" in p else "") for p in parts[1:]]


def round_of(title: str) -> tuple[str, float, str, list[str]] | None:
    if title in SPECIAL:
        key, short, dirs = SPECIAL[title]
        order = {"1": 1.0, "3b": 3.5, "4b": 4.5}[key]
        return key, order, short, dirs
    c = re.match(r"Crypto rounds? C(\d+)(?: to C(\d+))?: (.+)", title)
    if c:
        lo, hi = int(c.group(1)), int(c.group(2) or c.group(1))
        ckey = f"C{lo}" if lo == hi else f"C{lo}–C{hi}"
        return ckey, float(hi), c.group(3), [f"crypto/C{n}" for n in range(lo, hi + 1)]
    m = re.match(r"Rounds? (\d+)(?: (and|to) (\d+))?: (.+)", title)
    if not m:
        return None
    a = int(m.group(1))
    b = int(m.group(3)) if m.group(3) else None
    if b is None:
        dirs = [f"round{a}"]
    elif m.group(2) == "to":
        dirs = [f"round{n}" for n in range(a, b + 1)]
    else:
        dirs = [f"round{a}", f"round{b}"]
    key = f"{a}–{b}" if b else str(a)
    return key, float(a), m.group(4), dirs


def load(path: Path) -> Any:
    try:
        return json.loads(path.read_text())
    except (ValueError, OSError):
        return None


def num(x: Any) -> float | None:
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        return None
    return float(x) if math.isfinite(x) else None


def _files(dirs: list[str], word: str) -> list[Path]:
    out: list[Path] = []
    for d in dirs:
        base = ROOT / "results" / d
        if base.exists():
            out.extend(f for f in sorted(base.rglob("*.json"))
                       if word in f.name and not any(s in f.parts for s in SKIP_DIRS))  # fmt: skip
    return out


def _series(obj: dict[str, Any]) -> list[list[float]] | None:
    m = obj.get("monthly")
    if not isinstance(m, list) or not m:
        return None
    out = []
    for row in m:
        if isinstance(row, (list, tuple)) and len(row) == 2 and num(row[1]) is not None:
            out.append([int(row[0]), round(float(row[1]), 6)])
    return out or None


def _stat(d: Any) -> dict[str, Any] | None:
    if not isinstance(d, dict) or num(d.get("ann_return")) is None:
        return None
    return {k: num(d.get(k)) for k in ("ann_return", "p_one_sided", "sharpe", "years_up", "years")}


def test_name(f: Path) -> str:
    name = f.stem.replace("_test", "").replace("test", "").strip("_")
    if not name and f.parent.name not in {f"round{n}" for n in range(200)} | {"fund", "intl", "strategy"}:
        name = f.parent.name
    return (name or "test").replace("_", " ")


def read_test(f: Path) -> dict[str, Any] | None:
    obj = load(f)
    if not isinstance(obj, dict):
        return None
    series = _series(obj)
    if "p_one_sided" not in obj and isinstance(obj.get("summary"), dict) and "verdict" in obj:
        obj = {**obj["summary"], "passes": bool(obj["verdict"].get("passes"))}  # a check with no bar of its own
    if "p_one_sided" not in obj:
        return None
    t: dict[str, Any] = {
        "name": test_name(f),
        "file": str(f.relative_to(ROOT)),
        "p": float(obj["p_one_sided"]),
        "bar": num(obj.get("bar")),
        "passes": bool(obj.get("passes")),
        "series": series,
    }
    for k in ("ann_return", "sharpe", "years_up", "years", "t_nw", "max_drawdown", "ann_vol", "beta", "first",
              "last", "p_bootstrap", "worst_month"):  # fmt: skip
        t[k] = num(obj.get(k))
    if isinstance(obj.get("daily"), list) and isinstance(obj.get("days"), list):
        t["daily"] = {"days": obj["days"], "pnl": [round(float(x), 2) for x in obj["daily"]]}
    costs = [{"label": "As run", "x": 1.0, "ann": t["ann_return"], "p": t["p"]}] if t["ann_return"] is not None else []
    checks: list[dict[str, Any]] = []
    gates: dict[str, bool] = {}
    pools = [obj.get("checks"), obj.get("reported")]
    for pool in pools:
        if not isinstance(pool, dict):
            continue
        for k, v in pool.items():
            if isinstance(v, bool):
                gates[k] = v
                continue
            s = _stat(v)
            if s is None:
                continue
            if k == "double_costs":
                costs.append({"label": "2x costs", "x": 2.0, "ann": s["ann_return"], "p": s["p_one_sided"]})
            elif k not in ("raw",):
                checks.append({"label": k.replace("_", " "), **s})
    c15 = obj.get("costs_x1.5")
    s15 = _stat(c15)
    if s15:
        costs.append({"label": "1.5x costs", "x": 1.5, "ann": s15["ann_return"], "p": s15["p_one_sided"]})
    t["costs"] = sorted(costs, key=lambda c: c["x"])
    t["checks"] = checks
    t["gates"] = gates
    return t


def read_tests(dirs: list[str]) -> list[dict[str, Any]]:
    return [t for f in _files(dirs, "test") if "gross" not in f.name and (t := read_test(f)) is not None]


def _rows(obj: Any, path: str = "") -> list[tuple[str, dict[str, Any]]]:
    out: list[tuple[str, dict[str, Any]]] = []
    if isinstance(obj, dict):
        if num(obj.get("t_nw")) is not None and ("ann_return" in obj or "mean_month" in obj):
            return [(path, obj)]
        for k, v in obj.items():
            if k in ("monthly", "raw", "checks", "reported", "parts", "correlations") or "before" in k:
                continue
            out.extend(_rows(v, f"{path}/{k}"))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            out.extend(_rows(v, f"{path}[{i}]"))
    return out


def _label(row: dict[str, Any], idea: str) -> str:
    bits = [
        f"{k} {v}"
        for k, v in row.items()
        if k not in STAT_KEYS and isinstance(v, (int, str)) and not isinstance(v, bool) and len(str(v)) < 16
    ]
    return " · ".join(([idea] if idea else []) + bits)


def read_fit(dirs: list[str], tests: list[dict[str, Any]]) -> dict[str, Any] | None:
    settings: list[dict[str, Any]] = []
    seen: set[tuple[float, float]] = set()
    frozen_rows: dict[str, dict[str, Any]] = {}
    for f in _files(dirs, "fit"):
        idea = f.stem.replace("_fit", "").replace("fit_years", "").replace("fit", "").strip("_")
        if not idea and f.parent.name not in dirs:
            idea = f.parent.name
        for path, row in _rows(load(f)):
            if path.endswith(("/frozen", "/after_costs")) or path == "":
                frozen_rows[idea or "test"] = row
            sig = (round(float(row["t_nw"]), 4), round(float(row.get("ann_return") or 0.0), 4))
            if sig in seen:
                continue
            seen.add(sig)
            months = num(row.get("months"))
            years = num(row.get("years"))
            settings.append({
                "idea": idea.replace("_", " "), "label": _label(row, idea.replace("_", " ")),
                "t": round(float(row["t_nw"]), 3), "ann": num(row.get("ann_return")),
                "years_up": num(row.get("years_up")), "years": years, "skipped": num(row.get("skipped")),
                "months": months, "q": row.get("qualifies"), "first": num(row.get("first")),
                "last": num(row.get("last")), "sharpe": num(row.get("sharpe")),
            })  # fmt: skip
    for d in dirs:
        for f in sorted((ROOT / "results" / d).rglob("frozen.json")):
            obj = load(f)
            if isinstance(obj, dict):
                for k, v in obj.items():
                    if isinstance(v, dict) and num(v.get("t_nw")) is not None and num(v.get("ann_return")) is not None:
                        frozen_rows.setdefault(k, v)
    if not settings:
        return None
    best = max(settings, key=lambda s: s["t"])
    for t in tests:
        key = t["name"].replace(" ", "_")
        fr: dict[str, Any] | None = frozen_rows.get(key)
        if fr is None and len(frozen_rows) == 1:
            fr = next(iter(frozen_rows.values()))
        if fr is None:
            quals = [s for s in settings if s["q"] is True and (not s["idea"] or s["idea"] == t["name"])]
            if len(quals) == 1:
                fr = {"t_nw": quals[0]["t"], "ann_return": quals[0]["ann"]}
        if fr is not None and num(fr.get("ann_return")) is not None:
            t["fit"] = {"ann": num(fr.get("ann_return")), "t": num(fr.get("t_nw")), "sharpe": num(fr.get("sharpe"))}
    return {
        "settings": settings,
        "best": best,
        "n": len(settings),
        "qualified": sum(1 for s in settings if s["q"] is True),
    }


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
    out: dict[str, Any] = {"summary": load(d / "summary.json"), "rows": rows, "orders": orders, "folder": name,
                           "columns": lines[0].split(",") if lines else []}  # fmt: skip
    rep = load(ROOT / "results" / name / "paper_replay.json")
    if isinstance(rep, dict):
        parts: dict[str, list[list[float]]] = {}
        if isinstance(rep.get("parts"), dict):
            for k, v in rep["parts"].items():
                parts[k] = [[int(m), float(x[0])] for m, x in sorted(v.get("by_month", {}).items())]
        elif isinstance(rep.get("by_month"), dict):
            parts["rule"] = [[int(m), float(x[0])] for m, x in sorted(rep["by_month"].items())]
        weights = (load(ROOT / "results" / name / "frozen.json") or {}).get("weights")
        book = None
        if isinstance(weights, dict) and parts and all(k in weights for k in parts):
            months = sorted({m for v in parts.values() for m, _ in v})
            look = {k: dict((m, x) for m, x in v) for k, v in parts.items()}
            if all(m in look[k] for k in parts for m in months):
                book = [[m, round(sum(weights[k] * look[k][m] for k in parts), 6)] for m in months]
        out["replay"] = {"parts": parts, "book": book, "weights": weights}
    return out


def round62_parts() -> dict[str, Any] | None:
    test = load(ROOT / "results" / "round62" / "test.json")
    fit = load(ROOT / "results" / "round62" / "fit.json")
    if not isinstance(test, dict) or not isinstance(fit, dict):
        return None
    tp = (test.get("checks") or {}).get("parts") or {}
    fp = fit.get("parts") or {}
    corr = (test.get("checks") or {}).get("correlations") or {}
    return {
        "parts": [{"name": k.replace("_", " "), "test": _stat(tp.get(k)), "fit": _stat(fp.get(k)),
                   "weight": (test.get("weights") or {}).get(k)} for k in tp],
        "corr_test": corr, "corr_fit": fit.get("correlations") or {},
    }  # fmt: skip


def read_round(title: str, body: str) -> Round | None:
    got = round_of(title)
    if got is None:
        return None
    key, order, short, dirs = got
    paras = [p.strip() for p in body.split("\n\n") if p.strip()]
    intro_md = next((p for p in paras if not p.startswith(("#", "|", "-", "<!--", "1."))), "")
    res = body.split("### Results", 1)[1] if "### Results" in body else body
    findings = [ln[2:].strip() for ln in res.splitlines() if ln.startswith("- **")]
    tests = read_tests(dirs)
    r = Round(key, order, short, anchor_of(title), inline(intro_md), md_html(body), tests=tests)
    if title.startswith("Crypto round"):
        r.market = "crypto"
    r.fit = read_fit(dirs, tests)
    lesson = next((f for f in findings if f.startswith("**Lesson for the method")), None)
    if lesson:
        r.lesson = {"kind": "Lesson for the method", "html": inline(re.sub(r"^\*\*[^*]+\*\*\s*", "", lesson))}
    elif findings:
        r.lesson = {"kind": "Key finding", "html": inline(findings[0])}
    if key == "1":  # the market-making test was judged in dollars on five days, not by a p-value
        r.verdict, r.status = "Tested, failed", "tested"
    elif any(t["passes"] for t in r.tests):
        r.verdict, r.status = "Passed", "pass"
    elif r.tests:
        r.verdict, r.status = "Tested, failed", "tested"
    else:
        r.verdict, r.status = "Not tested", "untested"
    rej = load(ROOT / "results" / dirs[0] / "rejudged.json")
    if isinstance(rej, dict) and isinstance(rej.get("next_close"), dict):
        nc = rej["next_close"]
        r.tests.append({
            "name": "traded at the next close (rule 1)", "file": f"results/{dirs[0]}/rejudged.json",
            "ann_return": num(nc.get("ann_return")), "sharpe": num(nc.get("sharpe")), "p": float(nc["p_one_sided"]),
            "bar": num(rej.get("bar")), "passes": bool(nc.get("passes")), "years_up": num(nc.get("years_up")),
            "years": num(nc.get("years")), "series": None, "costs": [], "checks": [], "gates": {}, "rejudged": True,
        })  # fmt: skip
        if not nc.get("passes"):
            r.verdict, r.status = "Passed as run, fails point in time", "pitfail"
            r.note = inline(
                f"Traded at the close after each signal (docs/METHOD.md rule 1): {100 * nc['ann_return']:.1f}% a year, "
                f"p {nc['p_one_sided']:.5f} against a bar of {rej['bar']:.6f}. {rej.get('test_years_reused', '')}"
            )
    if r.tests:
        cands = [i for i, t in enumerate(r.tests) if not t.get("rejudged")]
        passing = [i for i in cands if r.tests[i]["passes"]]
        r.primary = (passing or sorted(cands, key=lambda i: r.tests[i]["p"] / (r.tests[i]["bar"] or 1.0)) or [0])[0]
    r.links = [{"label": "README section", "href": f"{REPO_URL}#{r.anchor}"}]
    plan = r"\((docs/(?:round[\w]*|crypto/C\d+_)plan\.md)\)"
    for label, pat in (("Plan", plan), ("Report", r"\((results/[\w/]*report\.md)\)")):
        m = re.search(pat, body)
        if m:
            r.links.append({"label": label, "href": _href(m.group(1))})
    for d in dirs:
        if (ROOT / "results" / d).exists():
            r.links.append({"label": f"results/{d}/", "href": f"{REPO_URL}/tree/main/results/{d}"})
    if (ROOT / "paper" / dirs[0]).exists():
        r.links.append({"label": f"paper/{dirs[0]}/", "href": f"{REPO_URL}/tree/main/paper/{dirs[0]}"})
        r.paper = read_paper(dirs[0])
        if dirs[0] == "round62":
            r.paper["components"] = round62_parts()
            diag = load(ROOT / "results" / "round62" / "diagnostics.json")
            if isinstance(diag, dict) and r.primary is not None:
                t = r.tests[r.primary]
                for k, x in (("costs_x1.25", 1.25), ("costs_x1.5", 1.5)):
                    s = _stat(diag.get(k))
                    if s and all(c["x"] != x for c in t["costs"]):
                        t["costs"].append({"label": f"{x:g}x costs", "x": x, "ann": s["ann_return"],
                                           "p": s["p_one_sided"]})  # fmt: skip
                t["costs"].sort(key=lambda c: c["x"])
    return r


def current_n(readme: str) -> int | None:
    found = re.findall(r"0\.05 / (\d+)", readme)
    return max(int(x) for x in found) if found else None


def commit() -> str:
    sha = os.environ.get("GITHUB_SHA", "")
    if not sha:
        try:
            sha = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True,
                                 check=False).stdout.strip()  # fmt: skip
        except OSError:
            sha = ""
    return sha[:7]


# ------------------------------------------------------------------ page


def page(data: dict[str, Any]) -> str:
    crypto = data.get("market") == "crypto"
    sub = "every crypto round" if crypto else "every strategy round"
    other = '<a href="../">India rounds</a>' if crypto else '<a href="crypto/">crypto rounds</a>'
    blob = json.dumps(data, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
    css = (SITE / "app.css").read_text()
    js = (SITE / "app.js").read_text()
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>tickforge: {sub}</title>
<meta name="description" content="Every pre-registered strategy round in tickforge: fits, frozen rules, one-off tests.">
<style>{css}</style></head><body>
<header class="top"><div class="brand"><span class="mark">tf</span><span class="name">tickforge</span>
<span class="sub">{sub}</span></div>
<nav class="tabs" role="tablist"><a role="tab" href="#overview" data-tab="overview">Overview</a>
<a role="tab" href="#rounds" data-tab="rounds">Rounds</a><a role="tab" href="#compare" data-tab="compare">Compare
<span class="count" id="cmp-count"></span></a><a role="tab" href="#lessons" data-tab="lessons">Lessons</a></nav>
<div class="meta">{other}<a href="{REPO_URL}">repo</a><a href="{REPO_URL}/blob/main/docs/METHOD.md">method</a>
<span class="mono" id="build-meta"></span></div></header>
<main id="app"><noscript><p class="pad">This dashboard needs JavaScript. Every round is also in the
<a href="{REPO_URL}#contents">README</a> and the data in <a href="rounds.json">rounds.json</a>.</p></noscript></main>
<div id="tip" role="tooltip" hidden></div>
<script id="data" type="application/json">{blob}</script>
<script>{js}</script></body></html>
"""


def build(out_dir: Path) -> list[Round]:
    """India rounds go to out_dir; crypto rounds (kept apart, with their own count and bar) to out_dir/crypto."""
    readme = (ROOT / "README.md").read_text()
    secs = sections(readme)
    rounds = [r for t, b in secs if (r := read_round(t, b)) is not None]
    crypto_text = "\n".join(b for t, b in secs if t.startswith("Crypto round"))
    india_text = "\n".join(b for t, b in secs if not t.startswith("Crypto round"))
    out_dir.mkdir(parents=True, exist_ok=True)
    lessons = load(SITE / "lessons.json") or {}
    sha = commit()
    for market, sub, n_now, pit in (("india", out_dir, current_n(india_text), 63),
                                     ("crypto", out_dir / "crypto", current_n(crypto_text), 1)):  # fmt: skip
        mine = [r for r in rounds if r.market == market]
        if not mine:
            continue
        sub.mkdir(parents=True, exist_ok=True)
        data = {
            "repo": REPO_URL,
            "commit": sha,
            "market": market,
            "n_now": n_now,
            "pit_from": pit,
            "rounds": [asdict(r) for r in mine],
            "lessons": lessons if market == "india" else {},
        }
        (sub / "index.html").write_text(page(data))
        (sub / "rounds.json").write_text(json.dumps(data, indent=1))
    (out_dir / ".nojekyll").write_text("")
    return rounds


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "_site"
    rounds = build(out)
    series = sum(1 for r in rounds for t in r.tests if t.get("series"))
    print(f"{len(rounds)} rounds, {sum(len(r.tests) for r in rounds)} tests, {series} monthly test series -> {out}")


if __name__ == "__main__":
    main()
