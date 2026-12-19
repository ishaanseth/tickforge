(() => {
  "use strict";
  const D = JSON.parse(document.getElementById("data").textContent);
  const RS = D.rounds;
  const BY = new Map(RS.map((r) => [r.key, r]));
  const NS = "http://www.w3.org/2000/svg";
  const COLORS = ["#338ced", "#e76624", "#3fb0a0", "#a48ad8"];
  const MAXCMP = 4;
  const app = document.getElementById("app");
  const tip = document.getElementById("tip");

  // ---------------------------------------------------------------- dom helpers
  function attrs(e, a, svg) {
    if (!a) return;
    for (const [k, v] of Object.entries(a)) {
      if (v == null || v === false) continue;
      if (k === "class") svg ? e.setAttribute("class", v) : (e.className = v);
      else if (k === "html") e.innerHTML = v;
      else if (k === "text") e.textContent = v;
      else if (k.startsWith("on") && typeof v === "function") e.addEventListener(k.slice(2), v);
      else e.setAttribute(k, v === true ? "" : v);
    }
  }
  function add(e, kids) {
    for (const k of kids.flat(Infinity)) {
      if (k == null || k === false) continue;
      e.appendChild(typeof k === "object" ? k : document.createTextNode(String(k)));
    }
    return e;
  }
  const h = (t, a, ...k) => { const e = document.createElement(t); attrs(e, a, false); return add(e, k); };
  const s = (t, a, ...k) => { const e = document.createElementNS(NS, t); attrs(e, a, true); return add(e, k); };

  // ---------------------------------------------------------------- formats
  const fin = (x) => typeof x === "number" && isFinite(x);
  const minus = (t) => t.replace(/-/g, "−");
  const pct = (x, d = 1) => { if (!fin(x)) return "—"; const v = (100 * x).toFixed(d); return minus(/^-0(\.0+)?$/.test(v) ? v.slice(1) : v) + "%"; };
  const spct = (x, d = 1) => (fin(x) ? (x > 0 && pct(x, d) !== pct(0, d) ? "+" : "") + pct(x, d) : "—");
  const f2 = (x) => (fin(x) ? minus(x.toFixed(2)) : "—");
  const fp = (p) => (fin(p) ? (p >= 0.0001 ? p.toFixed(4) : minus(p.toExponential(1))) : "—");
  const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const ym = (v) => (fin(v) && v > 100000 ? MON[(v % 100) - 1] + " " + Math.floor(v / 100) : "—");
  const yu = (t) => (fin(t.years) ? `${t.years_up} of ${t.years}` : "—");
  const idOf = (k) => k.replace(/–/g, "-");
  const keyOf = (id) => RS.find((r) => idOf(r.key) === id)?.key;
  const textOf = (html) => { const d = document.createElement("div"); d.innerHTML = html || ""; return d.textContent; };
  const STATUS = { pass: "Passed", pitfail: "Passed as run · fails point in time", tested: "Tested, failed", untested: "Not tested" };
  const isTested = (r) => r.status !== "untested";

  function prim(r) { return r.primary == null ? null : r.tests[r.primary]; }
  function mainTests(r) { return r.tests.filter((t) => !t.rejudged); }
  RS.forEach((r) => {
    r._text = (r.key + " " + r.title + " " + textOf(r.intro) + " " + textOf(r.lesson?.html) + " " + textOf(r.body)).toLowerCase();
    r._num = r.order;
  });

  // ---------------------------------------------------------------- tooltip
  function tipShow(x, y, content) {
    tip.innerHTML = "";
    add(tip, [content]);
    tip.hidden = false;
    const r = tip.getBoundingClientRect();
    let L = x + 14, T = y + 14;
    if (L + r.width > window.innerWidth - 8) L = x - r.width - 14;
    if (T + r.height > window.innerHeight - 8) T = y - r.height - 14;
    tip.style.left = Math.max(4, L) + "px";
    tip.style.top = Math.max(4, T) + "px";
  }
  const tipHide = () => { tip.hidden = true; };
  function tipBox(title, rows, note) {
    return h("div", null, title ? h("div", { class: "t" }, title) : null,
      rows.map(([a, b]) => h("div", { class: "r" }, h("span", null, a), h("span", null, b))),
      note ? h("div", { class: "g" }, note) : null);
  }
  function hoverable(el, make) {
    el.addEventListener("mousemove", (e) => tipShow(e.clientX, e.clientY, make()));
    el.addEventListener("mouseleave", tipHide);
    el.addEventListener("focus", () => { const b = el.getBoundingClientRect(); tipShow(b.right, b.top, make()); });
    el.addEventListener("blur", tipHide);
  }

  // ---------------------------------------------------------------- math
  function ticks(lo, hi, n = 5) {
    if (!(hi > lo)) { hi = lo + 1; }
    const raw = (hi - lo) / n, mag = Math.pow(10, Math.floor(Math.log10(raw)));
    const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((st) => st >= raw) || 10 * mag;
    const out = [];
    for (let v = Math.ceil(lo / step) * step; v <= hi + step * 1e-9; v += step) out.push(+v.toFixed(10));
    return out;
  }
  function lin(d0, d1, r0, r1) { const k = d1 === d0 ? 0 : (r1 - r0) / (d1 - d0); return (v) => r0 + (v - d0) * k; }
  function curve(pts) {
    let g = 1, peak = 1;
    return pts.map(([m, r]) => { g *= 1 + r; peak = Math.max(peak, g); return { m, r, cum: g - 1, dd: g / peak - 1 }; });
  }
  function annual(pts) {
    const by = new Map();
    for (const [m, r] of pts) { const y = Math.floor(m / 100); const o = by.get(y) || { g: 1, n: 0 }; o.g *= 1 + r; o.n++; by.set(y, o); }
    return [...by].map(([y, o]) => ({ y, v: o.g - 1, n: o.n }));
  }
  function maxDD(pts) { return Math.min(0, ...curve(pts).map((c) => c.dd)); }

  // ---------------------------------------------------------------- charts
  function equityChart(series, opt = {}) {
    const W = opt.W || (window.innerWidth < 700 ? 560 : 900), H1 = opt.h1 || 200, H2 = opt.h2 || 78, ml = 54, mr = 14, mt = 8, gap = 22, mb = 22;
    const H = mt + H1 + gap + H2 + mb;
    const months = [...new Set(series.flatMap((x) => x.pts.map((p) => p[0])))].sort((a, b) => a - b);
    const idx = new Map(months.map((m, i) => [m, i]));
    const cs = series.map((x) => ({ ...x, c: curve(x.pts) }));
    const all = cs.flatMap((x) => x.c);
    const ylo = Math.min(0, ...all.map((c) => c.cum)), yhi = Math.max(0, ...all.map((c) => c.cum));
    const yt = ticks(ylo, yhi, 5), dlo = Math.min(-0.01, ...all.map((c) => c.dd)), dt = ticks(dlo, 0, 2);
    const X = lin(0, Math.max(1, months.length - 1), ml, W - mr);
    const Y = lin(Math.min(ylo, yt[0]), Math.max(yhi, yt[yt.length - 1]), mt + H1, mt);
    const top2 = mt + H1 + gap;
    const Y2 = lin(Math.min(dlo, dt[0]), 0, top2 + H2, top2);
    const g = s("svg", { class: "ch", viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": opt.label || "Cumulative return and drawdown" });
    for (const v of yt) g.append(s("line", { class: v === 0 ? "zero" : "gridl", x1: ml, x2: W - mr, y1: Y(v), y2: Y(v) }),
      s("text", { x: ml - 8, y: Y(v) + 3.5, "text-anchor": "end" }, pct(v, 0)));
    for (const v of dt) g.append(s("line", { class: v === 0 ? "zero" : "gridl", x1: ml, x2: W - mr, y1: Y2(v), y2: Y2(v) }),
      s("text", { x: ml - 8, y: Y2(v) + 3.5, "text-anchor": "end" }, pct(v, 0)));
    g.append(s("text", { class: "ttl", x: ml, y: top2 - 7 }, "Drawdown"));
    const years = [...new Set(months.map((m) => Math.floor(m / 100)))];
    const every = years.length > 24 ? 5 : years.length > 12 ? 2 : 1;
    for (const y of years) {
      const i = months.findIndex((m) => Math.floor(m / 100) === y);
      if (y % every && every > 1) continue;
      g.append(s("line", { class: "gridl", x1: X(i), x2: X(i), y1: top2 + H2, y2: top2 + H2 + 4 }),
        s("text", { x: X(i), y: H - 6, "text-anchor": "start" }, String(y)));
    }
    cs.forEach((x, si) => {
      const col = x.color || COLORS[si % 4];
      const P = x.c.map((c) => [X(idx.get(c.m)), Y(c.cum)]);
      const Q = x.c.map((c) => [X(idx.get(c.m)), Y2(c.dd)]);
      if (cs.length === 1) {
        const area = `M${P[0][0]},${Y(0)} ` + P.map((p) => `L${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(" ") + ` L${P[P.length - 1][0]},${Y(0)}Z`;
        g.append(s("path", { d: area, fill: col, opacity: 0.08 }));
      }
      g.append(s("path", { class: "eq", stroke: col, d: "M" + P.map((p) => p[0].toFixed(1) + "," + p[1].toFixed(1)).join("L") }));
      const dd = `M${Q[0][0]},${Y2(0)} ` + Q.map((p) => `L${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(" ") + ` L${Q[Q.length - 1][0]},${Y2(0)}Z`;
      g.append(s("path", { class: "dd", d: dd, fill: col, opacity: cs.length === 1 ? 0.45 : 0.18 }));
      if (cs.length > 1) g.append(s("path", { class: "eq", stroke: col, "stroke-width": 1, d: "M" + Q.map((p) => p[0].toFixed(1) + "," + p[1].toFixed(1)).join("L") }));
    });
    const hair = s("line", { class: "hair", y1: mt, y2: top2 + H2, visibility: "hidden" });
    const marks = cs.map((x, si) => s("circle", { r: 3.2, fill: x.color || COLORS[si % 4], stroke: "#121212", "stroke-width": 1.2, visibility: "hidden" }));
    g.append(hair, ...marks);
    const hit = s("rect", { x: ml, y: mt, width: W - ml - mr, height: top2 + H2 - mt, fill: "transparent" });
    g.append(hit);
    const lookup = cs.map((x) => new Map(x.c.map((c) => [c.m, c])));
    hit.addEventListener("mousemove", (e) => {
      const b = g.getBoundingClientRect();
      const vx = ((e.clientX - b.left) / b.width) * W;
      const i = Math.max(0, Math.min(months.length - 1, Math.round((vx - ml) / ((W - ml - mr) / Math.max(1, months.length - 1)))));
      const m = months[i];
      hair.setAttribute("x1", X(i)); hair.setAttribute("x2", X(i)); hair.setAttribute("visibility", "visible");
      const rows = [];
      cs.forEach((x, si) => {
        const c = lookup[si].get(m);
        if (!c) { marks[si].setAttribute("visibility", "hidden"); return; }
        marks[si].setAttribute("cx", X(i)); marks[si].setAttribute("cy", Y(c.cum)); marks[si].setAttribute("visibility", "visible");
        if (cs.length > 1) rows.push([x.name, ""]);
        rows.push(["month", spct(c.r, 2)], ["cumulative", spct(c.cum, 1)], ["drawdown", pct(c.dd, 1)]);
      });
      tipShow(e.clientX, e.clientY, tipBox(ym(m), rows));
    });
    hit.addEventListener("mouseleave", () => { hair.setAttribute("visibility", "hidden"); marks.forEach((k) => k.setAttribute("visibility", "hidden")); tipHide(); });
    return g;
  }

  function vbars(items, opt = {}) {
    const W = opt.W || 440, H = opt.H || 170, ml = 44, mr = 8, mt = opt.title ? 34 : 18, mb = 22;
    const vals = items.map((i) => i.v).filter(fin);
    const lo = Math.min(0, ...vals), hi = Math.max(0, ...vals);
    const t = ticks(lo, hi, 4);
    const Y = lin(Math.min(lo, t[0]), Math.max(hi, t[t.length - 1]), H - mb, mt);
    const bw = (W - ml - mr) / Math.max(1, items.length);
    const g = s("svg", { class: "ch", viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": opt.label || "" });
    if (opt.title) g.append(s("text", { class: "ttl", x: 0, y: 10 }, opt.title));
    for (const v of t) g.append(s("line", { class: v === 0 ? "zero" : "gridl", x1: ml, x2: W - mr, y1: Y(v), y2: Y(v) }),
      s("text", { x: ml - 6, y: Y(v) + 3.5, "text-anchor": "end" }, (opt.fmt || pct)(v, 0)));
    items.forEach((it, i) => {
      const x = ml + i * bw + bw * 0.18, w = bw * 0.64;
      if (!fin(it.v)) return;
      const y0 = Y(0), y1 = Y(it.v);
      const r = s("rect", { class: it.cls || (it.v >= 0 ? "b-pos" : "b-neg"), x, width: Math.max(1, w), y: Math.min(y0, y1), height: Math.max(1, Math.abs(y1 - y0)), tabindex: 0 });
      hoverable(r, () => tipBox(it.label, it.rows || [["value", (opt.vfmt || spct)(it.v)]], it.note));
      g.append(r);
      if (items.length <= 14) g.append(s("text", { class: "val", x: x + w / 2, y: it.v >= 0 ? y1 - 4 : Math.min(y1 + 11, H - mb - 2), "text-anchor": "middle" }, (opt.vfmt || spct)(it.v, 0)));
      const step = items.length > 16 ? Math.ceil(items.length / 10) : 1;
      if (i % step === 0) g.append(s("text", { x: x + w / 2, y: H - 6, "text-anchor": "middle" }, it.short || it.label));
    });
    return g;
  }

  function hbars(rows, opt = {}) {
    // rows: {label, bars:[{v, cls, tag}]}
    const lw = opt.lw || 150, W = opt.W || 440, rh = opt.rh || 22, mt = opt.title ? 20 : 4, mr = 56;
    const vals = rows.flatMap((r) => r.bars.map((b) => b.v)).filter(fin);
    const lo = Math.min(0, ...vals), hi = Math.max(0, ...vals);
    const nb = Math.max(...rows.map((r) => r.bars.length));
    const H = mt + rows.length * rh * (nb > 1 ? 1.35 : 1) + 18;
    const X = lin(lo, hi === lo ? lo + 1 : hi, lw, W - mr);
    const g = s("svg", { class: "ch", viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": opt.label || "" });
    if (opt.title) g.append(s("text", { class: "ttl", x: 0, y: 10 }, opt.title));
    g.append(s("line", { class: "zero", x1: X(0), x2: X(0), y1: mt - 2, y2: H - 16 }));
    for (const v of ticks(lo, hi, 3)) g.append(s("text", { x: X(v), y: H - 4, "text-anchor": "middle" }, (opt.fmt || pct)(v, 0)));
    let y = mt;
    for (const r of rows) {
      const bh = nb > 1 ? (rh * 1.35 - 6) / nb : rh - 8;
      g.append(s("text", { class: "lbl", x: lw - 8, y: y + (nb > 1 ? rh * 0.68 : rh / 2 + 4), "text-anchor": "end" }, r.label));
      r.bars.forEach((b, j) => {
        const yy = y + 3 + j * bh;
        if (!fin(b.v)) { g.append(s("text", { x: X(0) + 4, y: yy + bh - 2 }, "—")); return; }
        const x0 = X(0), x1 = X(b.v);
        const el = s("rect", { class: b.cls || (b.v >= 0 ? "b-pos" : "b-neg"), x: Math.min(x0, x1), y: yy, width: Math.max(1, Math.abs(x1 - x0)), height: Math.max(2, bh - 2), tabindex: 0 });
        if (b.rows) hoverable(el, () => tipBox(r.label + (b.tag ? " · " + b.tag : ""), b.rows));
        g.append(el, s("text", { class: "val", x: Math.max(x0, x1) + 5, y: yy + bh - 3 }, (opt.vfmt || spct)(b.v) + (b.tag && nb > 1 ? "  " + b.tag : "")));
      });
      y += rh * (nb > 1 ? 1.35 : 1);
    }
    return g;
  }

  function pScatter(onPick) {
    const W = window.innerWidth < 700 ? 620 : 1000, H = 300, ml = 56, mr = 16, mt = 14, mb = 34;
    const maxO = Math.max(...RS.map((r) => r.order));
    const X = lin(0.5, maxO + 0.5, ml, W - mr);
    const lo = -5, hi = 0;
    const Y = (p) => { const v = Math.min(Math.max(Math.log10(Math.max(p, 1e-5)), lo), hi); return mt + ((hi - v) / (hi - lo)) * (H - mt - mb); };
    const g = s("svg", { class: "ch", viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Every one-off test's p-value by round, against the luck bar" });
    for (let k = lo; k <= hi; k++) g.append(s("line", { class: "gridl", x1: ml, x2: W - mr, y1: Y(10 ** k), y2: Y(10 ** k) }),
      s("text", { x: ml - 8, y: Y(10 ** k) + 3.5, "text-anchor": "end" }, k === 0 ? "1" : (10 ** k).toFixed(-k)));
    for (let v = 5; v <= maxO; v += 5) g.append(s("text", { x: X(v), y: H - mb + 16, "text-anchor": "middle" }, String(v)));
    g.append(s("text", { x: (ml + W - mr) / 2, y: H - 3, "text-anchor": "middle" }, "round"));
    // rounds with no test, as ticks on the axis
    for (const r of RS) if (!r.tests.some((t) => fin(t.bar))) g.append(s("line", { class: "axis", x1: X(r.order), x2: X(r.order), y1: H - mb, y2: H - mb + 4 }));
    const pit = D.pit_from || 63;
    g.append(s("line", { class: "pitline", x1: X(pit - 0.5), x2: X(pit - 0.5), y1: mt, y2: H - mb }),
      s("text", { class: "pittxt", x: X(pit - 0.5) - 5, y: H - mb - 6, "text-anchor": "end" }, "point-in-time rules from here →"));
    const pts = [];
    for (const r of RS) for (const t of r.tests) if (fin(t.bar)) pts.push([r, t]);
    const bars = [...new Map(pts.map(([r, t]) => [r.order, t.bar])).entries()].sort((a, b) => a[0] - b[0]);
    if (D.n_now) bars.push([maxO, 0.05 / D.n_now]);
    g.append(s("path", { class: "barline", d: bars.map(([o, b], i) => (i ? "L" : "M") + X(o).toFixed(1) + "," + Y(b).toFixed(1)).join(" ") }));
    g.append(s("text", { x: X(maxO) - 4, y: Y(bars[bars.length - 1][1]) + 16, "text-anchor": "end", class: "lbl" }, "luck bar 0.05 / N"));
    for (const [r, t] of pts) {
      const cls = t.passes ? (r.status === "pitfail" ? "pit" : "pass") : "fail";
      const dot = s("g", { class: "dot " + cls, tabindex: 0, role: "button", "aria-label": `Round ${r.key}, ${t.name}, p ${fp(t.p)}` },
        s("circle", { class: "hit", cx: X(r.order), cy: Y(t.p), r: 9 }), s("circle", { class: "m", cx: X(r.order), cy: Y(t.p), r: 4.5 }));
      hoverable(dot, () => tipBox(`Round ${r.key} · ${t.name}`, [["return a year", pct(t.ann_return)], ["one-sided p", fp(t.p)], ["luck bar", fp(t.bar)],
        ["verdict", t.passes ? (r.status === "pitfail" ? "passed as run" : "passed") : "failed"]], "Click to open the round."));
      dot.addEventListener("click", () => onPick(r.key));
      dot.addEventListener("keydown", (e) => { if (e.key === "Enter") onPick(r.key); });
      g.append(dot);
    }
    return g;
  }

  function fitTestScatter(onPick, keys) {
    const pts = [];
    for (const r of RS) {
      if (keys && !keys.includes(r.key)) continue;
      for (const t of mainTests(r)) if (t.fit && fin(t.fit.ann) && fin(t.ann_return)) pts.push([r, t]);
    }
    const W = 520, H = 300, ml = 52, mr = 14, mt = 14, mb = 34;
    const xs = pts.map(([, t]) => t.fit.ann), ys = pts.map(([, t]) => t.ann_return);
    const lo = Math.min(0, ...xs, ...ys), hi = Math.max(0.05, ...xs, ...ys);
    const tk = ticks(lo, hi, 5);
    const a = Math.min(lo, tk[0]), b = Math.max(hi, tk[tk.length - 1]);
    const X = lin(a, b, ml, W - mr), Y = lin(a, b, H - mb, mt);
    const g = s("svg", { class: "ch", viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Fit-year return against test-year return" });
    for (const v of tk) g.append(s("line", { class: v === 0 ? "zero" : "gridl", x1: ml, x2: W - mr, y1: Y(v), y2: Y(v) }),
      s("line", { class: v === 0 ? "zero" : "gridl", y1: mt, y2: H - mb, x1: X(v), x2: X(v) }),
      s("text", { x: ml - 6, y: Y(v) + 3.5, "text-anchor": "end" }, pct(v, 0)), s("text", { x: X(v), y: H - mb + 14, "text-anchor": "middle" }, pct(v, 0)));
    g.append(s("line", { class: "diag", x1: X(a), y1: Y(a), x2: X(b), y2: Y(b) }),
      s("text", { x: X(b) - 4, y: Y(b) + 12, "text-anchor": "end" }, "test = fit"),
      s("text", { x: (ml + W - mr) / 2, y: H - 3, "text-anchor": "middle" }, "fit years, return a year"),
      s("text", { x: 12, y: (mt + H - mb) / 2, transform: `rotate(-90 12 ${(mt + H - mb) / 2})`, "text-anchor": "middle" }, "test years, return a year"));
    for (const [r, t] of pts) {
      const cls = t.passes ? (r.status === "pitfail" ? "pit" : "pass") : "fail";
      const dot = s("g", { class: "dot " + cls, tabindex: 0, role: "button", "aria-label": `Round ${r.key}` },
        s("circle", { class: "hit", cx: X(t.fit.ann), cy: Y(t.ann_return), r: 9 }), s("circle", { class: "m", cx: X(t.fit.ann), cy: Y(t.ann_return), r: 4.5 }));
      hoverable(dot, () => tipBox(`Round ${r.key} · ${r.title}`, [["fit, a year", pct(t.fit.ann)], ["fit t", f2(t.fit.t)], ["test, a year", pct(t.ann_return)],
        ["kept", fin(t.fit.ann) && t.fit.ann > 0 ? pct(t.ann_return / t.fit.ann, 0) + " of fit" : "—"]], onPick ? "Click to open the round." : null));
      if (onPick) { dot.addEventListener("click", () => onPick(r.key)); dot.addEventListener("keydown", (e) => { if (e.key === "Enter") onPick(r.key); }); }
      g.append(dot);
    }
    return { svg: g, n: pts.length, below: pts.filter(([, t]) => t.ann_return < t.fit.ann).length };
  }

  function gateChart(fit) {
    const b = fit.best, W = 900, lw = 170, mr = 150, rh = 40, mt = 6;
    const ts = fit.settings.map((x) => x.t);
    const tlo = Math.min(-3, ...ts) - 0.2, thi = Math.max(3.5, ...ts) + 0.2;
    const X = lin(tlo, thi, lw, W - mr);
    const g = s("svg", { class: "ch", viewBox: `0 0 ${W} ${mt + rh * 3 + 6}`, role: "img", "aria-label": "Best fit setting against the qualifying thresholds" });
    // row 1: t
    let y = mt + 14;
    g.append(s("text", { class: "lbl", x: lw - 10, y: y + 4, "text-anchor": "end" }, "Newey-West t"),
      s("rect", { class: "trk", x: lw, y: y - 5, width: W - mr - lw, height: 10, rx: 1 }),
      s("rect", { x: X(2), y: y - 5, width: W - mr - X(2), height: 10, fill: "rgba(51,140,237,.13)" }),
      s("line", { class: "zero", x1: X(0), x2: X(0), y1: y - 8, y2: y + 8 }),
      s("line", { class: "thr", x1: X(2), x2: X(2), y1: y - 10, y2: y + 10 }),
      s("text", { class: "thrt", x: X(2), y: y + 21, "text-anchor": "middle" }, "≥ 2"),
      s("text", { x: X(0), y: y + 21, "text-anchor": "middle" }, "0"));
    for (const x of fit.settings) {
      const c = s("circle", { class: "set" + (x.q ? " q" : ""), cx: X(x.t), cy: y, r: 3.4, tabindex: 0 });
      hoverable(c, () => tipBox(x.label || "setting", [["t", f2(x.t)], ["return a year", pct(x.ann)], ["years up", fin(x.years) ? `${x.years_up} of ${x.years}` : "—"], ["qualified", x.q ? "yes" : x.q === false ? "no" : "—"]]));
      g.append(c);
    }
    g.append(s("circle", { cx: X(b.t), cy: y, r: 6, fill: "none", class: "best" }),
      s("text", { class: "val", x: W - mr + 12, y: y + 4 }, `best ${f2(b.t)}`));
    // row 2: years up
    y += rh;
    const fr = fin(b.years) && b.years > 0 ? b.years_up / b.years : null;
    const Xf = lin(0, 1, lw, W - mr);
    g.append(s("text", { class: "lbl", x: lw - 10, y: y + 4, "text-anchor": "end" }, "Years up"),
      s("rect", { class: "trk", x: lw, y: y - 5, width: W - mr - lw, height: 10, rx: 1 }));
    if (fr != null) g.append(s("rect", { class: fr > 0.5 ? "ok" : "no", x: lw, y: y - 5, width: Math.max(1, Xf(fr) - lw), height: 10, rx: 1 }));
    g.append(s("line", { class: "thr", x1: Xf(0.5), x2: Xf(0.5), y1: y - 10, y2: y + 10 }), s("text", { class: "thrt", x: Xf(0.5), y: y + 21, "text-anchor": "middle" }, "> half"),
      s("text", { class: "val", x: W - mr + 12, y: y + 4 }, fr == null ? "—" : `${b.years_up} of ${b.years}`));
    // row 3: skipped
    y += rh;
    const months = fin(b.months) ? b.months : fin(b.years) ? b.years * 12 : null;
    const sk = fin(b.skipped) && months ? b.skipped / months : null;
    const Xs = lin(0, 0.3, lw, W - mr);
    g.append(s("text", { class: "lbl", x: lw - 10, y: y + 4, "text-anchor": "end" }, "Months skipped"),
      s("rect", { class: "trk", x: lw, y: y - 5, width: W - mr - lw, height: 10, rx: 1 }));
    if (sk != null) g.append(s("rect", { class: sk <= 0.1 ? "ok" : "no", x: lw, y: y - 5, width: Math.max(1, Xs(Math.min(sk, 0.3)) - lw), height: 10, rx: 1 }));
    g.append(s("line", { class: "thr", x1: Xs(0.1), x2: Xs(0.1), y1: y - 10, y2: y + 10 }), s("text", { class: "thrt", x: Xs(0.1), y: y + 21, "text-anchor": "middle" }, "≤ 10%"),
      s("text", { class: "val", x: W - mr + 12, y: y + 4 }, sk == null ? "not recorded" : `${b.skipped} (${pct(sk, 0)}${fin(b.months) ? "" : " approx."})`));
    return g;
  }

  function multiLine(series, opt = {}) {
    // series: [{name, color, pts:[[ym,r]], width}] -> cumulative lines
    const W = opt.W || 900, H = opt.H || 220, ml = 54, mr = 130, mt = 10, mb = 24;
    const months = [...new Set(series.flatMap((x) => x.pts.map((p) => p[0])))].sort((a, b) => a - b);
    const cs = series.map((x) => ({ ...x, c: curve(x.pts) }));
    const all = cs.flatMap((x) => x.c.map((c) => c.cum));
    const t = ticks(Math.min(0, ...all), Math.max(0, ...all), 4);
    const X = lin(0, Math.max(1, months.length - 1), ml, W - mr), Y = lin(t[0], t[t.length - 1], H - mb, mt);
    const g = s("svg", { class: "ch", viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": opt.label || "Cumulative returns" });
    for (const v of t) g.append(s("line", { class: v === 0 ? "zero" : "gridl", x1: ml, x2: W - mr, y1: Y(v), y2: Y(v) }), s("text", { x: ml - 8, y: Y(v) + 3.5, "text-anchor": "end" }, pct(v, 0)));
    months.forEach((m, i) => { if (months.length <= 14 || i % 3 === 0) g.append(s("text", { x: X(i), y: H - 6, "text-anchor": "middle" }, MON[(m % 100) - 1])); });
    const idx = new Map(months.map((m, i) => [m, i]));
    cs.forEach((x) => {
      const P = x.c.map((c) => [X(idx.get(c.m)), Y(c.cum)]);
      g.append(s("path", { class: "eq", stroke: x.color, "stroke-width": x.width || 1.5, d: "M" + P.map((p) => p[0].toFixed(1) + "," + p[1].toFixed(1)).join("L") }));
      const last = x.c[x.c.length - 1];
      g.append(s("text", { class: "lbl", x: W - mr + 8, y: Y(last.cum) + 3.5, fill: x.color }, `${x.name} ${spct(last.cum, 1)}`));
    });
    const hit = s("rect", { x: ml, y: mt, width: W - ml - mr, height: H - mt - mb, fill: "transparent" });
    hit.addEventListener("mousemove", (e) => {
      const b = g.getBoundingClientRect();
      const vx = ((e.clientX - b.left) / b.width) * W;
      const i = Math.max(0, Math.min(months.length - 1, Math.round((vx - ml) / ((W - ml - mr) / Math.max(1, months.length - 1)))));
      const m = months[i];
      tipShow(e.clientX, e.clientY, tipBox(ym(m), cs.map((x) => { const c = x.c.find((q) => q.m === m); return [x.name, c ? `${spct(c.r, 2)} · cum ${spct(c.cum, 1)}` : "—"]; })));
    });
    hit.addEventListener("mouseleave", tipHide);
    g.append(hit);
    return g;
  }

  // ---------------------------------------------------------------- glossary
  const GLOSS = [
    ["Newey-West t", /Newey[- ]West(?: t)?/i, "A t-statistic whose standard error allows for returns that are correlated from month to month (6 lags here). On the fit years, a setting qualifies with t of at least 2."],
    ["luck bar", /luck bar|0\.05 \/ N\b/i, "The p-value a test must beat: 0.05 divided by N, the number of ideas and tests tried so far (a Bonferroni correction). The bar falls with every new idea."],
    ["point-in-time rules", /point[- ]in[- ]time/i, "docs/METHOD.md, from round 63: trade at the close after a signal, use only what was published that day, never choose ideas from the test years, and pass a block bootstrap and a 1.5 times costs check too."],
    ["bootstrap p", /block bootstrap|bootstrap/i, "A p-value from resampling 6-month blocks of the test's monthly returns 20,000 times, which keeps their clustering. From round 63 it must also beat the luck bar."],
    ["beta", /\bbeta\b/i, "How much a book moves with the market. A beta of −0.8 means it tends to fall 0.8% when the market rises 1%. \"Beyond the market\" takes out beta times the market's return."],
    ["max pain", /max pain/i, "The strike at which the options expiring that day would pay their holders least in total. Rounds 57 to 62 tested whether prices drift toward or away from it near expiry."],
    ["Sharpe", /\bSharpe(?: ratio)?\b/, "Yearly average return divided by yearly volatility, from monthly returns."],
    ["one-sided p", /one-sided p|\bp-value\b/i, "The chance of a mean at least this high if the rule really earned nothing. One-sided because only a positive mean can pass."],
    ["beyond the market", /beyond the market/i, "The book's return after removing its exposure to the market (beta times the market's return), so what is left is what the signal adds."],
    ["fit years", /fit years|fit window/i, "The early years on which each setting was tried and one was frozen. They are never used to judge the rule."],
    ["frozen", /\bfrozen\b/i, "The single setting picked on the fit years and committed to the repo before the one-off test ran."],
    ["notional", /\bnotional\b/i, "Returns are per rupee of the position's face value, not of the margin posted; on margin, gains and losses would both be several times larger."],
    ["drawdown", /drawdown|deepest fall|worst fall/i, "The fall from the highest value reached so far to a later low."],
    ["qualifies", /\bqualif(?:y|ies|ied)\b/i, "Passes the fit-year screen (for most rounds: t of at least 2, more than half the years up, at most 10% of months skipped). Only a qualifying rule is frozen and tested."],
  ];
  function gloss(root) {
    const used = new Set();
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode: (n) => (n.parentElement.closest("a,code,.gl,th,svg") ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT),
    });
    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    for (const node of nodes) {
      let cur = node;
      for (const [name, re, def] of GLOSS) {
        if (used.has(name) || !cur) continue;
        const m = re.exec(cur.nodeValue);
        if (!m) continue;
        used.add(name);
        const after = cur.splitText(m.index);
        const rest = after.splitText(m[0].length);
        const span = h("span", { class: "gl", tabindex: 0 }, after.nodeValue);
        after.replaceWith(span);
        hoverable(span, () => h("div", null, h("div", { class: "t" }, name), h("div", { class: "g" }, def)));
        cur = rest;
      }
    }
  }

  // ---------------------------------------------------------------- state
  const store = {
    get(k, d) { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch { return d; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* private mode */ } },
  };
  const latest = [...RS].sort((a, b) => b.order - a.order)[0];
  const state = {
    tab: "overview", sel: latest.key, filter: "all", sort: "new", q: "", testIdx: {}, v62: "test",
    cmp: store.get("tf.cmp", []).filter((k) => BY.has(k)).slice(0, MAXCMP),
  };
  function saveCmp() { store.set("tf.cmp", state.cmp); document.getElementById("cmp-count").textContent = state.cmp.length || ""; }
  function toggleCmp(k) {
    const i = state.cmp.indexOf(k);
    if (i >= 0) state.cmp.splice(i, 1);
    else if (state.cmp.length >= MAXCMP) { state.cmp.shift(); state.cmp.push(k); }
    else state.cmp.push(k);
    saveCmp();
  }
  const go = (k) => { location.hash = "#round-" + idOf(k); };

  // ---------------------------------------------------------------- shared bits
  function pill(r) { return h("span", { class: "pill " + r.status }, STATUS[r.status]); }
  function kpis(list) {
    return h("div", { class: "kpis" }, list.map(([v, k, sub, cls]) => h("div", { class: "kpi" }, h("div", { class: "v " + (cls || "") }, v), h("div", { class: "k" }, k), sub ? h("div", { class: "s" }, sub) : null)));
  }
  function section(title, aside, ...kids) { return h("section", { class: "sec" }, h("h2", null, title, aside ? h("span", { class: "aside" }, aside) : null), kids); }
  function headline(r) {
    const t = prim(r);
    if (t) return `p ${fp(t.p)}`;
    if (r.fit) return `best t ${f2(r.fit.best.t)}`;
    return "—";
  }

  // ---------------------------------------------------------------- overview
  function overview() {
    const tested = RS.filter(isTested), asRun = RS.filter((r) => r.status === "pass" || r.status === "pitfail"), pit = RS.filter((r) => r.status === "pass");
    const N = D.n_now, bar = N ? 0.05 / N : null;
    const v = h("div", { class: "view" });
    v.append(h("p", { class: "lede" }, "Each round commits its plan, fits its settings on early years, freezes one rule and tests it once on later years. A test passes only if its p-value is below 0.05 divided by every idea and test tried so far. From round 63 the ",
      h("a", { href: D.repo + "/blob/main/docs/METHOD.md" }, "point-in-time rules"), " also apply."));
    v.append(kpis([[String(RS.length), "rounds written up", `latest: round ${latest.key}`], [N ? String(N) : "—", "ideas and tests counted (N)"],
      [fp(bar), "luck bar now, 0.05 / N"], [String(pit.length), "passing under the point-in-time rules", `${asRun.length} passed as run`, pit.length ? "pos" : "neg"]]));
    const fun = h("div", { class: "funnel" }, [
      ["Rounds written up", RS.length, ""], ["Qualified on fit years and tested", tested.length, ""], ["Passed as run", asRun.length, "b"], ["Passing point in time", pit.length, "b"],
    ].map(([l, n, c]) => h("div", { class: "frow" }, h("span", { class: "lab" }, l), h("div", { class: "track" }, h("div", { class: "fill " + c, style: `width:${(100 * n) / RS.length}%` })), h("span", { class: "n" }, String(n)))));
    const close = RS.flatMap((r) => mainTests(r).filter((t) => fin(t.bar)).map((t) => [r, t])).sort((a, b) => a[1].p / a[1].bar - b[1].p / b[1].bar).slice(0, 6);
    const closeTbl = h("div", { class: "tbl" }, h("table", { style: "width:100%" }, h("thead", null, h("tr", null, h("th", null, "Round"), h("th", null, "Test"), h("th", { class: "num" }, "a year"), h("th", { class: "num" }, "p"), h("th", { class: "num" }, "p ÷ bar"))),
      h("tbody", null, close.map(([r, t]) => h("tr", { class: t.passes ? "hit" : "" }, h("td", null, h("a", { href: "#round-" + idOf(r.key) }, r.key)), h("td", null, t.name), h("td", { class: "num" }, pct(t.ann_return)), h("td", { class: "num" }, fp(t.p)), h("td", { class: "num" }, f2(t.p / t.bar)))))));
    v.append(h("div", { class: "grid2 sec" }, h("div", { class: "panel p" }, h("div", { class: "h2" }, "From idea to pass"), fun,
      h("p", { class: "cap" }, "Most rounds stop at the fit: a rule is tested on later years only if a setting qualifies on the early ones.")),
      h("div", { class: "panel p" }, h("div", { class: "h2" }, "Closest to the bar", h("span", { class: "aside" }, "p divided by its luck bar; below 1 passes")), closeTbl)));
    v.append(section("Every one-off test", "log scale; click a dot to open its round",
      h("div", { class: "panel p" }, h("div", { class: "legend" }, h("span", null, h("i", { class: "pass" }), "passed"), h("span", null, h("i", { class: "pit" }), "passed as run, fails point in time"),
        h("span", null, h("i", { class: "fail" }), "failed"), h("span", null, h("i", { class: "ln" }), "luck bar 0.05 / N"), h("span", null, h("i", { class: "pl" }), "point-in-time rules from round " + D.pit_from)),
        pScatter(go), h("p", { class: "cap" }, "Ticks on the axis mark rounds that never qualified on their fit years and ran no test. Round 62's second dot is the same book traded at the next close, as the point-in-time rules require."))));
    const ft = fitTestScatter(go);
    const papers = RS.filter((r) => r.paper && r.paper.summary);
    v.append(h("div", { class: "grid2 sec" },
      h("div", { class: "panel p" }, h("div", { class: "h2" }, "Fit against test", h("span", { class: "aside" }, `${ft.below} of ${ft.n} earned less on the test`)),
        h("div", { class: "legend" }, h("span", null, h("i", { class: "pass" }), "passed"), h("span", null, h("i", { class: "pit" }), "fails point in time"), h("span", null, h("i", { class: "fail" }), "failed")),
        ft.svg, h("p", { class: "cap" }, "Each frozen rule's return on its fit years against its one-off test. Points below the dashed line kept less than they showed in the fit, the usual sign of a fit that was partly luck.")),
      h("div", { class: "panel p" }, h("div", { class: "h2" }, "Paper records"), papers.map((r) => {
        const sm = r.paper.summary || {};
        return h("div", { style: "padding:8px 0;border-bottom:1px solid var(--line)" }, h("div", null, h("a", { href: "#round-" + idOf(r.key) }, `Round ${r.key}`), " · ", r.title),
          h("div", { class: "cap", style: "margin-top:2px" }, `Data through ${ymd(sm.as_of)}. Months finished: ${sm.months || 0}. Counts from ${ym(sm.first_month)}, with no money in.`));
      }), h("p", { class: "cap" }, "The frozen rules run each weekday evening on NSE's new files. Until the first month finishes, each round's page shows a replay of January to November 2026 instead."))));
    return v;
  }
  function ymd(v) { if (!fin(v)) return "—"; const d = String(v); return `${+d.slice(6)} ${MON[+d.slice(4, 6) - 1]} ${d.slice(0, 4)}`; }

  // ---------------------------------------------------------------- rounds tab
  function filtered() {
    const q = state.q.trim().toLowerCase();
    let L = RS.filter((r) => {
      if (state.filter === "tested" && !isTested(r)) return false;
      if (state.filter === "untested" && isTested(r)) return false;
      if (state.filter === "passed" && !(r.status === "pass" || r.status === "pitfail" || r.paper)) return false;
      if (!q) return true;
      const terms = q.split(/\s+/);
      return terms.every((w) => (/^\d+$/.test(w) ? r.key === w || r.key.split("–").includes(w) || r._text.includes(w) : r._text.includes(w)));
    });
    const val = (r, f) => { const t = prim(r); return t ? f(t) : null; };
    const by = {
      new: (a, b) => b.order - a.order, old: (a, b) => a.order - b.order,
      p: (a, b) => (val(a, (t) => t.p) ?? 9) - (val(b, (t) => t.p) ?? 9),
      sharpe: (a, b) => (val(b, (t) => t.sharpe) ?? -99) - (val(a, (t) => t.sharpe) ?? -99),
      ret: (a, b) => (val(b, (t) => t.ann_return) ?? -99) - (val(a, (t) => t.ann_return) ?? -99),
    };
    return L.sort(by[state.sort] || by.new);
  }
  let ws = null;
  function roundsView() {
    const list = h("div", { class: "list", role: "listbox", "aria-label": "Rounds" });
    const search = h("input", { class: "search", type: "search", placeholder: "Search rounds: number, title or word", value: state.q, "aria-label": "Search rounds" });
    search.addEventListener("input", () => { state.q = search.value; fillList(); });
    const counts = { all: RS.length, tested: RS.filter(isTested).length, untested: RS.filter((r) => !isTested(r)).length, passed: RS.filter((r) => r.status === "pass" || r.status === "pitfail" || r.paper).length };
    const chips = h("div", { class: "chips" }, [["all", "All"], ["tested", "Tested"], ["untested", "Not tested"], ["passed", "Passed / paper"]].map(([k, l]) =>
      h("button", { class: "chip", "aria-pressed": String(state.filter === k), onclick: (e) => { state.filter = k; chips.querySelectorAll(".chip").forEach((c) => c.setAttribute("aria-pressed", String(c === e.currentTarget))); fillList(); } }, l, h("span", { class: "c" }, counts[k]))));
    const sort = h("select", { "aria-label": "Sort rounds" }, [["new", "Round, newest first"], ["old", "Round, oldest first"], ["p", "Lowest p-value"], ["sharpe", "Test Sharpe"], ["ret", "Test return"]].map(([k, l]) => h("option", { value: k, selected: state.sort === k }, l)));
    sort.addEventListener("change", () => { state.sort = sort.value; fillList(); });
    const rail = h("aside", { class: "rail" }, h("div", { class: "ctl" }, search, chips, h("div", { class: "sortrow" }, "Sort", sort)), list);
    const detail = h("div", { class: "detail" });
    const sw = h("div", { class: "mobile-switch" }, h("button", { class: "btn", onclick: () => rail.classList.toggle("open") }, "☰ Rounds"), h("span", { class: "muted", id: "msel" }));
    const root = h("div", { class: "ws" }, rail, h("div", { style: "min-width:0;display:flex;flex-direction:column;min-height:0" }, sw, detail));
    ws = { root, rail, list, detail, search };
    function fillList() {
      const L = filtered();
      list.innerHTML = "";
      if (!L.length) list.append(h("div", { class: "empty" }, "No round matches."));
      for (const r of L) {
        const on = state.cmp.includes(r.key);
        const addb = h("button", { class: "add", "aria-pressed": String(on), title: on ? "Remove from compare" : "Add to compare" }, on ? "✓ cmp" : "+ cmp");
        addb.addEventListener("click", (e) => { e.stopPropagation(); toggleCmp(r.key); fillList(); if (state.sel === r.key) renderDetail(); });
        const li = h("div", { class: "li", role: "option", "aria-selected": String(r.key === state.sel), "data-k": r.key },
          h("span", { class: "no" }, r.key), h("span", { class: "tt" }, r.title), addb,
          h("span", { class: "mt" }, h("span", { class: "sd " + r.status, title: STATUS[r.status] }), headline(r)));
        li.addEventListener("click", () => { rail.classList.remove("open"); go(r.key); });
        list.append(li);
      }
    }
    ws.fillList = fillList;
    fillList();
    return root;
  }
  function markSel(how) {
    if (!ws) return;
    ws.list.querySelectorAll(".li").forEach((li) => li.setAttribute("aria-selected", String(li.dataset.k === state.sel)));
    const cur = ws.list.querySelector('.li[aria-selected="true"]');
    if (cur) cur.scrollIntoView({ block: how || "center" });
    const ms = document.getElementById("msel");
    if (ms) ms.textContent = `Round ${state.sel}`;
  }
  function renderDetail(how) {
    if (!ws) return;
    const r = BY.get(state.sel);
    ws.detail.innerHTML = "";
    ws.detail.scrollTop = 0;
    ws.detail.append(r ? roundDetail(r) : h("div", { class: "empty" }, "Pick a round."));
    markSel(how);
  }

  function roundDetail(r) {
    const box = h("div", { class: "in" });
    const on = state.cmp.includes(r.key);
    const cmpBtn = h("button", { class: "btn", "aria-pressed": String(on) }, on ? "✓ In compare" : "+ Compare");
    cmpBtn.addEventListener("click", () => { toggleCmp(r.key); ws.fillList(); renderDetail(); });
    box.append(h("div", { class: "rh" }, h("div", null, h("div", { class: "rn" }, `ROUND ${r.key}`), h("h1", null, r.title),
      h("div", { class: "links" }, pill(r), r.links.map((l) => h("a", { href: l.href }, l.label)))), h("div", { class: "act" }, cmpBtn)));
    const t = prim(r);
    if (t) {
      const daily = !fin(t.ann_return) && t.daily;
      box.append(kpis(daily ? [[`$${Math.round(t.daily.pnl.reduce((a, b) => a + b, 0)).toLocaleString("en-US")}`, "total over the test days", `${t.daily.days.length} days`],
        [String(t.daily.pnl.filter((x) => x > 0).length) + " of " + t.daily.days.length, "days up"], [fp(t.p), "one-sided p", `bar ${fp(t.bar)}`, t.passes ? "pos" : "neg"], [mainTests(r).length + "", "tests in this round"]] :
        [[pct(t.ann_return), "test return a year", t.name !== "test" ? t.name : `${ym(t.first)} – ${ym(t.last)}`, t.ann_return > 0 ? "pos" : "neg"], [f2(t.sharpe), "Sharpe"],
          [fp(t.p), "one-sided p", fin(t.bar) ? `bar ${fp(t.bar)} · ${f2(t.p / t.bar)}× bar` : "", t.passes ? "pos" : "neg"], [yu(t), "years up"]]));
    } else if (r.fit) {
      const b = r.fit.best;
      const win = fin(b.first) && fin(b.last) ? `${ym(b.first)} – ${ym(b.last)}` : null;
      box.append(kpis([[pct(b.ann), "best fit return a year", b.label, b.ann > 0 ? "pos" : "neg"], [f2(b.t), "best Newey-West t", "qualifies at 2", b.t >= 2 ? "pos" : "neg"],
        [`${r.fit.qualified} of ${r.fit.n}`, "settings qualified"], [fin(b.years) ? `${b.years} years` : "—", "fit window", win]]));
    } else {
      box.append(kpis([["—", "no one-off test"], ["—", "no fit grid saved"], [STATUS[r.status], "verdict"], [r.key, "round"]]));
    }
    if (r.note) box.append(h("div", { class: "callout warn" }, h("div", { class: "ck" }, "Re-judged under the point-in-time rules"), h("p", { html: r.note })));
    if (r.lesson) box.append(h("div", { class: "callout" }, h("div", { class: "ck" }, r.lesson.kind), h("p", { html: r.lesson.html })));
    box.append(visuals(r));
    if (r.tests.length) box.append(testsTable(r));
    if (r.paper && r.paper.summary) box.append(paperBlock(r));
    const wu = h("div", { class: "wu", html: r.body });
    box.append(section("Full write-up", "from the README", wu));
    gloss(wu);
    gloss(box.querySelector(".callout") || h("div"));
    return box;
  }

  function visuals(r) {
    const wrap = h("section", { class: "sec" });
    const tests = mainTests(r);
    if (!tests.length) {
      wrap.append(h("h2", null, "How the fit went", h("span", { class: "aside" }, "no setting qualified, so no test was run")));
      if (r.fit) wrap.append(h("div", { class: "panel p" }, gateLegend(), gateChart(r.fit), gateCap()));
      else wrap.append(h("div", { class: "panel p" }, h("p", { class: "cap", style: "margin:0" }, "No fit grid was saved as JSON for this round; its write-up below says why and gives its numbers.")));
      return wrap;
    }
    const has62 = r.paper && r.paper.components;
    let i = state.testIdx[r.key] ?? tests.indexOf(prim(r));
    if (i < 0 || i >= tests.length) i = 0;
    const t = tests[i];
    const head = h("div", { class: "vhead" }, h("h2", { class: "h2", style: "margin:0" }, "Test results", h("span", { class: "aside" }, t.first ? `${ym(t.first)} – ${ym(t.last)}` : t.daily ? `${t.daily.days.length} test days` : "")));
    const ctl = h("div", { style: "display:flex;gap:8px;flex-wrap:wrap" });
    if (tests.length > 1) ctl.append(h("div", { class: "seg", role: "group", "aria-label": "Test" }, tests.map((x, j) => h("button", { "aria-pressed": String(j === i), onclick: () => { state.testIdx[r.key] = j; renderDetail(); } }, x.name))));
    if (has62) ctl.append(h("div", { class: "seg", role: "group", "aria-label": "View" }, [["test", "Test series 2021–2026"], ["paper", "Paper record and parts"]].map(([k, l]) =>
      h("button", { "aria-pressed": String(state.v62 === k), onclick: () => { state.v62 = k; renderDetail(); } }, l))));
    head.append(ctl);
    wrap.append(head);
    if (has62 && state.v62 === "paper") { wrap.append(parts62(r)); return wrap; }
    const panel = h("div", { class: "panel p" });
    if (t.series) {
      panel.append(h("div", { class: "legend" }, h("span", null, h("i", { class: "sw", style: `background:${t.ann_return >= 0 ? COLORS[0] : COLORS[1]}` }), "cumulative return of the frozen rule, compounded monthly"), h("span", null, "max drawdown " + pct(maxDD(t.series)))),
        equityChart([{ name: t.name, pts: t.series, color: t.ann_return >= 0 ? COLORS[0] : COLORS[1] }]));
    } else if (t.daily) {
      panel.append(vbars(t.daily.pnl.map((v, j) => ({ label: t.daily.days[j], short: t.daily.days[j].slice(2, 7), v, rows: [["P&L", "$" + v.toLocaleString("en-US")]] })),
        { W: 900, H: 200, title: "Dollar P&L on each test day", fmt: (v) => "$" + Math.round(v), vfmt: (v) => "$" + Math.round(v) }));
    } else {
      panel.append(h("p", { class: "cap", style: "margin:0" }, "No monthly series was saved for this test, so it has no curve; its numbers are in the tables below."));
    }
    wrap.append(panel);
    const minis = [];
    if (t.series) {
      const an = annual(t.series);
      minis.push(h("div", { class: "panel p" }, vbars(an.map((a) => ({ label: String(a.y) + (a.n < 12 ? ` (${a.n} months)` : ""), short: an.length > 10 ? "'" + String(a.y).slice(2) : String(a.y), v: a.v, rows: [["return", spct(a.v)], ["months", String(a.n)]] })),
        { title: "Calendar-year returns", label: "Calendar-year returns" })));
    }
    if (t.costs && t.costs.length > 1) minis.push(h("div", { class: "panel p" }, hbars(t.costs.map((c) => ({ label: c.label, bars: [{ v: c.ann, rows: [["return a year", pct(c.ann)], ["one-sided p", fp(c.p)]] }] })), { title: "Cost sensitivity, return a year", lw: 110 })));
    if (t.fit) minis.push(h("div", { class: "panel p" }, hbars([{ label: "Fit years", bars: [{ v: t.fit.ann, cls: "b-mut", rows: [["return a year", pct(t.fit.ann)], ["t", f2(t.fit.t)]] }] }, { label: "Test years", bars: [{ v: t.ann_return, rows: [["return a year", pct(t.ann_return)], ["p", fp(t.p)]] }] }],
      { title: "Fit against test, return a year", lw: 110 }), h("p", { class: "cap" }, !(fin(t.fit.ann) && t.fit.ann > 0) ? "" : t.ann_return > 0 ? `The test kept ${pct(t.ann_return / t.fit.ann, 0)} of the fit's return.` : `The fit earned ${pct(t.fit.ann)} a year; the test lost money.`)));
    if (t.checks && t.checks.length) minis.push(h("div", { class: "panel p" }, hbars(t.checks.map((c) => ({ label: c.label, bars: [{ v: c.ann_return, rows: [["return a year", pct(c.ann_return)], ["p", fp(c.p_one_sided)], ["years up", fin(c.years) ? `${c.years_up} of ${c.years}` : "—"]] }] })), { title: "Checks on the test, return a year", lw: 150 })));
    if (minis.length) wrap.append(h("div", { class: "grid2", style: "margin-top:14px" }, minis));
    if (t.gates && Object.keys(t.gates).length) wrap.append(h("div", { class: "gates" }, h("span", { class: "muted", style: "font-size:12px;margin-right:4px" }, "Pass checks:"),
      Object.entries(t.gates).map(([k, v]) => h("span", { class: "gate " + (v ? "ok" : "no") }, (v ? "✓ " : "✗ ") + k.replace(/_/g, " ")))));
    if (has62) wrap.append(parts62Test(r));
    if (r.fit) {
      const det = h("details", { class: "more", style: "margin-top:12px" }, h("summary", null, "How the rule qualified on its fit years"), h("div", { class: "panel p", style: "margin-top:8px" }, gateLegend(), gateChart(r.fit), gateCap()));
      wrap.append(det);
    }
    return wrap;
  }
  function gateLegend() {
    return h("div", { class: "legend" }, h("span", null, h("i", { style: "background:var(--line2)" }), "a setting tried"), h("span", null, h("i", { style: "background:var(--pass);opacity:.55" }), "qualified"),
      h("span", null, h("i", { style: "border:1.5px solid var(--text)" }), "best by t"));
  }
  function gateCap() {
    return h("p", { class: "cap" }, "The thresholds drawn are the qualifying rule most rounds used: t of at least 2, more than half the years up and at most 10% of months skipped. Each round's own rule is in its write-up. Hover a dot for that setting.");
  }
  function parts62Test(r) {
    const c = r.paper.components;
    if (!c) return null;
    const rows = c.parts.map((p) => ({ label: p.name + (fin(p.weight) ? ` (${pct(p.weight, 0)})` : ""), bars: [
      { v: p.fit?.ann_return, cls: "b-mut", tag: "fit", rows: [["return a year", pct(p.fit?.ann_return)], ["p", fp(p.fit?.p_one_sided)]] },
      { v: p.test?.ann_return, tag: "test", rows: [["return a year", pct(p.test?.ann_return)], ["p", fp(p.test?.p_one_sided)], ["years up", p.test ? `${p.test.years_up} of ${p.test.years}` : "—"]] }] }));
    const pairs = Object.keys(c.corr_test).sort((a, b) => Math.abs(c.corr_test[b]) - Math.abs(c.corr_test[a]));
    const tbl = h("div", { class: "tbl" }, h("table", null, h("thead", null, h("tr", null, h("th", null, "Pair of parts"), h("th", { class: "num" }, "Fit"), h("th", { class: "num" }, "Test"))),
      h("tbody", null, pairs.map((k) => h("tr", { class: Math.abs(c.corr_test[k]) > 0.7 ? "q-yes" : "" }, h("td", null, k.replace(/_/g, " ").replace("~", " · ")), h("td", { class: "num" }, f2(c.corr_fit[k])), h("td", { class: "num" }, f2(c.corr_test[k])))))));
    return h("div", { class: "grid2", style: "margin-top:14px" },
      h("div", { class: "panel p" }, hbars(rows, { title: "The four parts, fit against test (weight as frozen)", lw: 190, W: 460 }),
        h("p", { class: "cap" }, "Per-part summaries from results/round62. The repo keeps monthly series for the book only, not for each part over 2021 to 2026.")),
      h("div", { class: "panel p" }, h("div", { class: "h2" }, "How the parts moved together", h("span", { class: "aside" }, "monthly correlation")), tbl,
        h("p", { class: "cap" }, "Away from max pain and the month's winners moved almost as one on the test years, so the book held fewer independent bets than four.")));
  }
  function parts62(r) {
    const rep = r.paper.replay;
    const out = h("div", null);
    if (rep && Object.keys(rep.parts).length) {
      const names = Object.keys(rep.parts);
      const ser = names.map((k, j) => ({ name: k.replace(/_/g, " "), color: ["#7f9fbf", "#c9905e", "#6fae9f", "#9a8cc0"][j % 4], pts: rep.parts[k] }));
      if (rep.book) ser.push({ name: "book", color: "#e8e8e6", pts: rep.book, width: 2.4 });
      out.append(h("div", { class: "panel p" }, h("div", { class: "h2" }, "Replay, January to November 2026", h("span", { class: "aside" }, "each part's monthly return, compounded; book = parts weighted as frozen")),
        multiLine(ser, { label: "Replay of round 62's parts" }),
        h("p", { class: "cap" }, "These months sit inside the test years: the replay checks that the paper tracker reproduces the research code, not new evidence. Hover for each month.")));
    }
    out.append(paperBlock(r, true));
    return out;
  }
  function paperBlock(r, inner) {
    const p = r.paper, sm = p.summary || {};
    const box = h("div", { class: inner ? "" : "sec" });
    if (!inner) box.append(h("h2", { class: "h2" }, "Paper record", h("span", { class: "aside" }, `paper/${p.folder}/`)));
    const panel = h("div", { class: "panel p", style: inner ? "margin-top:14px" : "" });
    panel.append(h("p", { style: "margin:0 0 8px;color:var(--text2)" }, `Runs each weekday evening on NSE's new files, with no money in. Data through ${ymd(sm.as_of)}. Months finished: ${sm.months || 0}. Order lists written: ${p.orders.length}. `,
      h("a", { href: `${D.repo}/tree/main/paper/${p.folder}` }, "Ledger and orders")));
    if (p.rows.length) {
      const cols = p.columns.filter((c) => c !== "month" && c !== "growth");
      panel.append(h("div", { class: "tbl" }, h("table", null, h("thead", null, h("tr", null, h("th", null, "Month"), cols.map((c) => h("th", { class: "num" }, c.replace(/_/g, " "))))),
        h("tbody", null, p.rows.map((row) => h("tr", null, h("td", { class: "num" }, row.month), cols.map((c) => h("td", { class: "num " + (+row[c] < 0 ? "neg" : "") }, pct(+row[c])))))))));
      if (!inner && p.rows.length > 1 && p.columns.includes("book")) panel.append(equityChart([{ name: "book", pts: p.rows.map((x) => [+x.month, +x.book]) }], { h1: 140, h2: 50 }));
    } else {
      panel.append(h("p", { class: "cap", style: "margin:0" }, `No month has finished yet; the first counts in ${ym(sm.first_month)}.`));
    }
    if (!inner && p.replay && p.replay.parts && Object.keys(p.replay.parts).length && !p.components) {
      const k = Object.keys(p.replay.parts)[0];
      panel.append(h("div", { class: "h2", style: "margin-top:12px" }, "Replay, January to November 2026", h("span", { class: "aside" }, "inside the test years; checks the tracker against the research code")),
        multiLine([{ name: "rule", color: COLORS[0], pts: p.replay.parts[k], width: 2 }], { H: 180 }));
    }
    box.append(panel);
    return box;
  }
  function testsTable(r) {
    const rows = r.tests.map((t) => h("tr", { class: t.passes ? "hit" : "miss" }, h("td", null, t.name), h("td", { class: "num" }, t.first ? `${ym(t.first)} – ${ym(t.last)}` : t.daily ? `${t.daily.days.length} days` : "—"),
      h("td", { class: "num " + (t.ann_return < 0 ? "neg" : "") }, pct(t.ann_return)), h("td", { class: "num" }, f2(t.sharpe)), h("td", { class: "num" }, f2(t.t_nw)), h("td", { class: "num" }, fp(t.p)),
      h("td", { class: "num" }, fp(t.bar)), h("td", { class: "num" }, yu(t)), h("td", { class: "v" }, t.passes ? "passed" : "failed")));
    return section("One-off tests", "every test file in this round's results",
      h("div", { class: "tbl" }, h("table", null, h("thead", null, h("tr", null, ["Test", "Period", "Return a year", "Sharpe", "Newey-West t", "One-sided p", "Bar", "Years up", "Verdict"].map((x, j) => h("th", { class: j > 0 && j < 8 ? "num" : "" }, x)))), h("tbody", null, rows))));
  }

  // ---------------------------------------------------------------- compare
  function compareView() {
    const v = h("div", { class: "view" });
    const sel = state.cmp.map((k) => BY.get(k)).filter(Boolean);
    const picker = h("div", { class: "picker" }, sel.map((r, i) => h("span", { class: "tag" }, h("span", { class: "sw", style: `background:${COLORS[i]}` }), `${r.key} · ${r.title}`,
      h("button", { "aria-label": `Remove round ${r.key}`, onclick: () => { toggleCmp(r.key); render(); } }, "×"))));
    if (sel.length < MAXCMP) {
      const pick = h("select", { "aria-label": "Add a round to compare" }, h("option", { value: "" }, "Add a round…"),
        h("optgroup", { label: "Tested" }, RS.filter((r) => isTested(r) && !state.cmp.includes(r.key)).sort((a, b) => b.order - a.order).map((r) => h("option", { value: r.key }, `${r.key} · ${r.title}`))),
        h("optgroup", { label: "Not tested" }, RS.filter((r) => !isTested(r) && !state.cmp.includes(r.key)).sort((a, b) => b.order - a.order).map((r) => h("option", { value: r.key }, `${r.key} · ${r.title}`))));
      pick.addEventListener("change", () => { if (pick.value) { toggleCmp(pick.value); render(); } });
      picker.append(pick);
    }
    if (sel.length) picker.append(h("button", { class: "btn", onclick: () => { state.cmp = []; saveCmp(); render(); } }, "Clear"));
    v.append(h("p", { class: "lede" }, `Put 2 to ${MAXCMP} rounds side by side. Add them here or with + cmp in the Rounds list.`), picker);
    if (sel.length < 2) {
      const sugg = [["62", "64", "65", "66"], ["10", "50", "48"], ["7", "9"]].map((g) => g.filter((k) => BY.has(k)));
      v.append(h("div", { class: "panel p" }, h("p", { style: "margin:0 0 8px" }, "Pick at least two rounds. Some useful pairs:"),
        h("div", { class: "chips" }, sugg.map((g) => h("button", { class: "chip", onclick: () => { state.cmp = g.slice(0, MAXCMP); saveCmp(); render(); } }, g.map((k) => "round " + k).join(" · "))))));
      return v;
    }
    const withS = sel.map((r, i) => [r, i]).filter(([r]) => prim(r)?.series);
    const noS = sel.filter((r) => !prim(r)?.series);
    if (withS.length) v.append(section("Cumulative return and drawdown", "each round's main test, by calendar month",
      h("div", { class: "panel p" }, h("div", { class: "legend" }, withS.map(([r, i]) => h("span", null, h("i", { class: "sw", style: `background:${COLORS[i]};border-radius:1px;height:3px;width:14px;vertical-align:3px` }), `Round ${r.key}`))),
        equityChart(withS.map(([r, i]) => ({ name: `Round ${r.key}`, color: COLORS[i], pts: prim(r).series })), { label: "Compared cumulative returns" }),
        noS.length ? h("p", { class: "cap" }, noS.map((r) => `Round ${r.key} ${isTested(r) ? "has no monthly series saved" : "was never tested"}`).join("; ") + ", so it is not drawn.") : null,
        h("p", { class: "cap" }, "Test periods differ between rounds, and returns are as each round measured them (beyond the market, per rupee of notional, or the book's own return). Read the write-ups before comparing levels."))));
    const metrics = [
      ["Verdict", (r) => STATUS[r.status], null],
      ["Test period", (r) => { const t = prim(r); return t && t.first ? `${ym(t.first)} – ${ym(t.last)}` : "—"; }, null],
      ["Fit return a year", (r) => prim(r)?.fit?.ann ?? (isTested(r) ? null : r.fit?.best.ann), 1, (x) => pct(x)],
      ["Fit t", (r) => prim(r)?.fit?.t ?? (isTested(r) ? null : r.fit?.best.t), 1, (x) => f2(x)],
      ["Test return a year", (r) => prim(r)?.ann_return, 1, (x) => pct(x)],
      ["Sharpe", (r) => prim(r)?.sharpe, 1, (x) => f2(x)],
      ["One-sided p", (r) => prim(r)?.p, -1, (x) => fp(x)],
      ["Luck bar", (r) => prim(r)?.bar, null, (x) => fp(x)],
      ["p ÷ bar", (r) => { const t = prim(r); return t && fin(t.bar) ? t.p / t.bar : null; }, -1, (x) => f2(x)],
      ["Years up", (r) => { const t = prim(r); return t && fin(t.years) ? t.years_up / t.years : null; }, 1, (x, r) => yu(prim(r))],
      ["Max drawdown", (r) => { const t = prim(r); return t?.series ? maxDD(t.series) : t?.max_drawdown; }, 1, (x) => pct(x)],
      ["At 1.5× costs", (r) => prim(r)?.costs?.find((c) => c.x === 1.5)?.ann, 1, (x) => pct(x)],
      ["At 2× costs", (r) => prim(r)?.costs?.find((c) => c.x === 2)?.ann, 1, (x) => pct(x)],
    ];
    const body = metrics.map(([name, get, dir, fmt]) => {
      const vals = sel.map((r) => get(r));
      const nums = vals.filter(fin);
      const best = dir && nums.length > 1 ? (dir > 0 ? Math.max(...nums) : Math.min(...nums)) : null;
      const worst = dir && nums.length > 1 ? (dir > 0 ? Math.min(...nums) : Math.max(...nums)) : null;
      return h("tr", null, h("td", null, name), vals.map((x, i) => h("td", { class: (fmt ? "num " : "") + (best !== null && x === best ? "best" : worst !== null && x === worst ? "worst" : "") },
        fmt ? (fin(x) ? fmt(x, sel[i]) : "—") : (x ?? "—"))));
    });
    v.append(section("Side by side", "best value in blue, weakest in orange",
      h("div", { class: "panel" }, h("div", { class: "tbl", style: "margin:0" }, h("table", { class: "mx" }, h("thead", null, h("tr", null, h("th", null, ""), sel.map((r, i) => h("th", { class: "num" }, h("span", { style: `color:${COLORS[i]}` }, "■ "), `Round ${r.key}`)))), h("tbody", null, body))))));
    const ft = fitTestScatter(go, state.cmp);
    if (ft.n) v.append(section("Fit against test", "", h("div", { class: "panel p", style: "max-width:620px" }, ft.svg)));
    const cards = h("div", { class: "cards", style: `grid-template-columns:repeat(${sel.length},minmax(0,1fr))` }, sel.map((r, i) => h("div", { class: "card", style: `border-top:2px solid ${COLORS[i]}` },
      h("h3", null, h("a", { href: "#round-" + idOf(r.key) }, `Round ${r.key}`), " · ", r.title), h("div", null, pill(r)),
      h("div", { class: "k" }, "Hypothesis"), h("p", { html: r.intro }), h("div", { class: "k" }, r.lesson ? r.lesson.kind : "Lesson"), h("p", { html: r.lesson ? r.lesson.html : "—" }))));
    v.append(section("What each round set out to test, and what it taught", "", cards));
    gloss(cards);
    return v;
  }

  // ---------------------------------------------------------------- lessons
  function lessonsView() {
    const v = h("div", { class: "view" });
    const L = (D.lessons && D.lessons.lessons) || [];
    v.append(h("p", { class: "lede" }, (D.lessons && D.lessons.about) || ""));
    const toc = h("nav", { class: "ltoc", "aria-label": "Lessons" }, L.map((l) => h("a", { href: "#lesson-" + l.id }, l.title, h("span", { class: "n" }, String(l.rounds.length)))),
      h("a", { href: "#lesson-own-words" }, "In the rounds' own words"), h("a", { href: "#lesson-unfiled" }, "Not filed under a lesson"));
    const main = h("div", null);
    for (const l of L) {
      main.append(h("article", { class: "lesson", id: "lesson-" + l.id }, h("h3", null, l.title), h("p", { class: "rule" }, l.rule), l.detail ? h("p", { class: "det" }, l.detail) : null,
        h("ul", null, l.rounds.filter((x) => BY.has(x.key)).map((x) => { const r = BY.get(x.key); return h("li", null, h("a", { href: "#round-" + idOf(r.key) }, h("span", { class: "sd " + r.status }), `Round ${r.key}`, h("span", { class: "n" }, headline(r))), h("span", null, x.note)); }))));
    }
    const own = RS.filter((r) => r.lesson && r.lesson.kind === "Lesson for the method");
    main.append(h("article", { class: "lesson", id: "lesson-own-words" }, h("h3", null, "In the rounds' own words"), h("p", { class: "det" }, "Rounds whose write-up states a lesson for the method directly."),
      h("ul", null, own.map((r) => h("li", null, h("a", { href: "#round-" + idOf(r.key) }, h("span", { class: "sd " + r.status }), `Round ${r.key}`), h("span", { html: r.lesson.html }))))));
    const filed = new Set(L.flatMap((l) => l.rounds.map((x) => x.key)));
    const rest = RS.filter((r) => !filed.has(r.key)).sort((a, b) => a.order - b.order);
    main.append(h("article", { class: "lesson", id: "lesson-unfiled" }, h("h3", null, "Not filed under a lesson"), h("p", { class: "det" }, "These rounds mostly found nothing on their fit years. Each one's key finding is on its page."),
      h("div", { class: "chips" }, rest.map((r) => h("a", { class: "chip", href: "#round-" + idOf(r.key), title: r.title }, r.key)))));
    v.append(h("div", { class: "lcols" }, toc, main));
    gloss(main);
    return v;
  }

  // ---------------------------------------------------------------- routing
  function parse() {
    const hs = decodeURIComponent(location.hash.slice(1));
    if (hs.startsWith("round-")) { const k = keyOf(hs.slice(6)); state.tab = "rounds"; if (k) state.sel = k; return null; }
    if (hs === "rounds") { state.tab = "rounds"; return null; }
    if (hs.startsWith("compare")) {
      state.tab = "compare";
      const m = hs.match(/^compare=(.+)$/);
      if (m) { state.cmp = m[1].split(",").map((x) => keyOf(x)).filter(Boolean).slice(0, MAXCMP); saveCmp(); }
      return null;
    }
    if (hs.startsWith("lesson")) { state.tab = "lessons"; return hs.startsWith("lesson-") ? hs : null; }
    state.tab = "overview";
    return null;
  }
  let shownTab = null;
  function render() {
    const anchor = parse();
    document.querySelectorAll(".tabs a").forEach((a) => a.setAttribute("aria-selected", String(a.dataset.tab === state.tab)));
    tipHide();
    if (state.tab === "rounds") {
      if (shownTab !== "rounds" || !ws) { app.innerHTML = ""; app.append(roundsView()); }
      shownTab = "rounds";
      renderDetail();
      document.title = `Round ${state.sel} · tickforge`;
      return;
    }
    ws = null;
    shownTab = state.tab;
    app.innerHTML = "";
    window.scrollTo(0, 0);
    app.append(state.tab === "compare" ? compareView() : state.tab === "lessons" ? lessonsView() : overview());
    document.title = { compare: "Compare rounds", lessons: "Lessons", overview: "tickforge: every strategy round" }[state.tab] + (state.tab === "overview" ? "" : " · tickforge");
    if (anchor) { const el = document.getElementById(anchor); if (el) el.scrollIntoView(); }
  }
  document.addEventListener("keydown", (e) => {
    if (state.tab !== "rounds" || !ws || (e.key !== "ArrowDown" && e.key !== "ArrowUp")) return;
    const tag = (e.target.tagName || "").toLowerCase();
    if (tag === "select" || tag === "textarea" || (tag === "input" && e.target !== ws.search)) return;
    const L = filtered();
    if (!L.length) return;
    let i = L.findIndex((r) => r.key === state.sel);
    i = e.key === "ArrowDown" ? Math.min(L.length - 1, i + 1) : Math.max(0, i - 1);
    e.preventDefault();
    history.replaceState(null, "", "#round-" + idOf(L[i].key));
    state.sel = L[i].key;
    renderDetail("nearest");
    document.title = `Round ${state.sel} · tickforge`;
  });
  window.addEventListener("hashchange", render);
  window.addEventListener("scroll", tipHide, true);
  document.getElementById("build-meta").textContent = `data ${D.commit || "local"} · N ${D.n_now || "—"}`;
  saveCmp();
  render();
})();
