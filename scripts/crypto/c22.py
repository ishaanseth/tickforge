"""Crypto round C22: on-chain value (weekly active addresses per dollar of market value) across ERC-20 tokens with a
Binance USDT perpetual, long the cheapest third and short the dearest third, weekly (docs/crypto/C22_plan.md).

The on-chain inputs were aggregated in BigQuery (results/crypto/C22/bigquery.sql) and cached, one line per mapped
(base, contract) as `BASE|contract tail|w:active[:supply];w:active[:supply];...`, where w counts weeks from Monday
6 January 2020, active is the week's distinct sending or receiving addresses and supply (given when it changes) is the
contract's cumulative net mint up to the end of week w, in tokens."""

from __future__ import annotations

import json
import sys
from datetime import date, timedelta
from typing import Any

import c1
import c14
import numpy as np
import pandas as pd

sys.path.insert(0, str(c1.ROOT / "scripts" / "round3"))
from pit import judge
from r3common import monthly, newey_west_t, qualifies, summarise

OUT = c1.ROOT / "results" / "crypto" / "C22"
CACHE = c1.ROOT / "data" / "crypto" / "onchain_c22" / "series.txt"
FIT = (20200601, 20221231)
TEST = (20230101, 20261130)
CRYPTO_N = 37
WEEK0 = date(2020, 1, 6)  # Monday of week 0
MIN_RANKED, MIN_AVG_FIT, CUT = 9, 20.0, 0.5
TDS = 0.01

_SHARES = """
AAOI AAPL ABBV ACN ADBE AGPU AKAM ALAB AMAT AMC AMD AMDL AMGN AMZN ANET APLD APP ARM ASML ASTS AVGO
AXTI BABA BAC BE BITO BMNR BRKB BX BYD BZ CBRS CCJ CEG CHIP CIEN CL COHR COIN COPPER COST CRCL CRDO CRM CRML CRWD
CRWV CSCO CSOPSAMSUNG2L CSOPSKHYNIX2L CVNA CXMT DDOG DELL DIS DJT DKNG DRAM EBAY EIDO EQT ETN EWJ EWY EWZ EWZS FLNC
FRHC GDX GEV GLW GME GOOGL GPRO GS GTLB HANMI HD HIMS HK0625 HK0700 HK0992 HK1810 HK1888 HOOD HPE HUT HYUNDAI IBIT
IBKR IBM IGV INTC IONQ IREN IWM JNJ JPM KLAC KO KODEX200 KORU KUAISHOU LGELECTRONICS LITE LLY LRCX MARA MCD MDB
MEITUAN MELI META MINIMAX MP MRK MRNA MRVL MSFT MSTR MSTU MU NATGAS NAVER NBIS NET NFLX NIO NKE NOK NOW NVDA NVDL NVO
OKLO ONDS OPENAI ORCL OXY PANW PATH PAXG PAYP PDD PFE PLTR POPMART PYPL QCOM QQQ RDDT RDW RIVN RKLB SAMSUNG
SAMSUNGEM SHOP SKDD SKHY SKHYNIX SKUU SLX SMCI SMH SMR SNDK SNOW SNPS SNXX SOFI SONY SOXL SOXS SOXX SPCX SPY SQQQ
STXX TBT TEAM TEM TENCENT TER TMF TQQQ TSLA TSLL TSM TTWO TXN TZA UBER UNH UNITREE URNM USAR USDBRL UVXY V VKTX VRT
WDC WMT XAG XAU XAUT XBI XIAOMI XLE XOM XPD XPT ZHIPU ZHONGJI ZM ZS"""
SHARES = set(_SHARES.split())
_OTHER_CHAIN = """
A ACE AERGO AERO ALCH ALGO ALPACA AMB APT AR ARB ARC ARK ASTER ASTR ATOM AVAX AXL BABY BABYDOGE BAKE BAND
BANK BAS BB BCH BNB BNC BOME BONK BRETT BSV BSW BTC BTS BTT BTTC C98 CAKE CAT CATI CC CELO CETUS CFX CGPT CHEEMS CHESS
CHILLGUY CKB COCOS COS COTI CTK DASH DEEP DEGEN DGB DOGE DOGS DOT DRIFT DYM EGLD EOS ETC ETH EWT FARTCOIN FIDA FIL
FLOCK FLOW FLUX FORM FTM G GAS GLMR GMT GMX GOAT GRASS GRIFFAIN HAEDAL HBAR HIPPO HIVE HMSTR HNT ICP ICX INJ IO IOST
IOTA IOTX JOE JST JTO JUP KAIA KAS KAVA KDA KLAY KMNO KSM LAYER LINEA LISTA LIT LSK LTC LUNA LUNA2 LUNC MAGIC MANTA
MELANIA ME MERL MET MEW MINA MON MOODENG MOVR MUBARAK MYRO NEAR NEO NOT NTRN NULS OG ONE ONG ONT OP ORCA ORDI PENGU
PIPPIN PIXEL PLUME PNUT PONKE POPCAT PUMP PYTH QTUM QUICK RATS RAY RAYSOL REEF RENDER ROSE RUNE RVN S SAGA SATS SC
SCRT SEI SFP SLERF SLP SOL SOMI SRM STEEM STRK STX SUI SUN SWARMS TANSSI TAO THETA TIA TNSR TON TOSHI TRUMP TRX TST
TWT USTC VANA VANRY VELODROME VET VINE VIRTUAL W WAL WAVES WCT WEN WIF WLD XAI XEC XEM XLM XMR XRP XTZ XVG XVS ZEC ZEN
ZEREBRO ZETA ZIL ZK ZORA AI16Z AIXBT ACT CLANKER B3"""
OTHER_CHAIN = set(_OTHER_CHAIN.split())


def base_of(sym: str) -> tuple[str, float]:
    """Base symbol and price multiplier of a perpetual name (1000PEPEUSDT -> PEPE, 1000)."""
    b = sym[:-4]
    for pre, mult in (("1000000", 1e6), ("1M", 1e6), ("1000", 1e3)):
        if b.startswith(pre) and len(b) > len(pre):
            return b[len(pre) :], mult
    return b, 1.0


def parse(lines: list[str]) -> dict[str, dict[int, tuple[float, float]]]:
    """{base: {week: (active, supply)}}; supply carries forward within a contract's line."""
    out: dict[str, dict[int, tuple[float, float]]] = {}
    for line in lines:
        line = line.strip()
        if not line:
            continue
        base, _, ser = line.split("|", 2)
        d = out.setdefault(base, {})
        supply = np.nan
        for item in ser.split(";"):
            parts = item.split(":")
            if len(parts) == 3:
                supply = float(parts[2])
            w = int(parts[0])
            if w in d:
                raise ValueError(f"two contracts for {base} in week {w}")
            d[w] = (float(parts[1]), supply)
    return out


def week_of_sunday(day: int) -> int:
    """Week number (from WEEK0) of the Monday-to-Sunday week that ends on Sunday `day`."""
    d = date(day // 10000, day // 100 % 100, day % 100)
    return (d - timedelta(days=6) - WEEK0).days // 7


def onchain_arrays(
    days: np.ndarray, syms: list[str], series: dict[str, dict[int, tuple[float, float]]]
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(active, supply, mult) as (days x symbols) arrays filled on Sundays only (NaN elsewhere or unmapped)."""
    n, k = len(days), len(syms)
    act, sup = np.full((n, k), np.nan), np.full((n, k), np.nan)
    mult = np.ones(k)
    for j, s in enumerate(syms):
        b, m = base_of(s)
        mult[j] = m
        if b in SHARES or b in OTHER_CHAIN or b not in series:
            continue
        ser = series[b]
        for t in c14_sundays(days):
            v = ser.get(week_of_sunday(int(days[t])))
            if v is not None:
                act[t, j], sup[t, j] = v
    return act, sup, mult


def c14_sundays(days: np.ndarray) -> list[int]:
    return [t for t in range(len(days)) if c14.is_sunday(int(days[t]))]


def value(act: np.ndarray, sup: np.ndarray, pclose: np.ndarray, mult: np.ndarray) -> np.ndarray:
    """V = active addresses / (supply x price per token); NaN unless active > 0 and supply > 0."""
    with np.errstate(invalid="ignore", divide="ignore"):
        mv = sup * pclose / mult
        v = act / mv
    good = (act > 0) & (sup > 0) & np.isfinite(v) & (v > 0)
    return np.where(good, v, np.nan)


def thirds(cand: np.ndarray, score: np.ndarray, k: int) -> np.ndarray:
    """+1/k3 on the highest third of scores, -1/k3 on the lowest; zero if fewer than MIN_RANKED scored."""
    w = np.zeros(k)
    have = cand[np.isfinite(score[cand])]
    if len(have) < MIN_RANKED:
        return w
    order = have[np.argsort(-score[have], kind="stable")]  # highest value first; ties by column (symbol) order
    k3 = len(have) // 3
    w[order[:k3]] = 1.0 / k3
    w[order[-k3:]] = -1.0 / k3
    return w


def ranked(syms: list[str], ok_t: np.ndarray, v_t: np.ndarray, medv_t: np.ndarray) -> np.ndarray:
    """Columns ranked at a Sunday: eligible with a value, one perpetual per base (the larger 30-day median volume)."""
    best: dict[str, int] = {}
    for j in np.where(ok_t & np.isfinite(v_t))[0]:
        b = base_of(syms[j])[0]
        i = best.get(b)
        mj = medv_t[j] if np.isfinite(medv_t[j]) else -1.0
        if i is None or mj > (medv_t[i] if np.isfinite(medv_t[i]) else -1.0):
            best[b] = int(j)
    return np.array(sorted(best.values()), dtype=int)


def past_return(pclose: np.ndarray, look: int) -> np.ndarray:
    return c14.past_return(pclose, look)


def books(
    days: np.ndarray, syms: list[str], pclose: np.ndarray, pqvol: np.ndarray, count: np.ndarray, act: np.ndarray,
    sup: np.ndarray, mult: np.ndarray,
) -> tuple[np.ndarray, dict[str, np.ndarray]]:  # fmt: skip
    """Weights held over each day, and per-Sunday diagnostics (number ranked, rank correlations with -r7, -r364).

    A book read at Sunday t's close is traded at Monday's close and held over days t + 2 .. t + 8 (rule 1)."""
    n, k = pclose.shape
    ok = c14.eligible(syms, pclose, count)
    medv = pd.DataFrame(pqvol).rolling(c14.VOL_LOOK, min_periods=20).median().to_numpy()
    v = value(act, sup, pclose, mult)
    r7, r364 = past_return(pclose, 7), past_return(pclose, 364)
    w = np.zeros((n, k))
    diag = {"n_ranked": np.full(n, np.nan), "rho_rev7": np.full(n, np.nan), "rho_rev364": np.full(n, np.nan)}
    for t in c14_sundays(days):
        if t + 2 >= n:
            continue
        cand = ranked(syms, ok[t], v[t], medv[t])
        diag["n_ranked"][t] = len(cand)
        w[t + 2 : t + 9] = thirds(cand, v[t], k)
        for key, r in (("rho_rev7", r7), ("rho_rev364", r364)):
            both = cand[np.isfinite(r[t, cand])]
            if len(both) >= MIN_RANKED:
                diag[key][t] = pd.Series(v[t, both]).corr(pd.Series(-r[t, both]), method="spearman")
    return w, diag


def tds_lost(w: np.ndarray) -> np.ndarray:
    """1% TDS on the notional of every sale (a long reduced or a short opened), charged on the trade day."""
    dw = np.diff(np.vstack([np.zeros((1, w.shape[1])), w]), axis=0)
    sold = np.clip(-dw, 0, None).sum(axis=1)
    out = np.zeros(len(w))
    out[:-1] = sold[1:] * TDS
    return out


def versus(y: np.ndarray, x: np.ndarray) -> dict[str, float]:
    b = float(np.cov(y, x, ddof=1)[0, 1] / np.var(x, ddof=1)) if np.var(x) > 0 else 0.0
    e = y - b * x
    return {"corr": float(np.corrcoef(y, x)[0, 1]), "beta": b, "alpha_ann": float(e.mean() * 12),
            "alpha_t_nw": newey_west_t(e)}  # fmt: skip


def describe(
    days: np.ndarray, syms: list[str], price: np.ndarray, fund: np.ndarray, w: np.ndarray, diag: dict[str, np.ndarray],
    lo: int, hi: int,
) -> dict[str, Any]:  # fmt: skip
    m, net = monthly(days, c14.daily(price, fund, w), lo, hi)
    _, g = monthly(days, c14.daily(price, fund, w, gross=True), lo, hi)
    _, f = monthly(days, -(w * fund).sum(axis=1), lo, hi)
    _, p = monthly(days, (w * price).sum(axis=1), lo, hi)
    _, lng = monthly(days, c14.daily(price, fund, np.where(w > 0, w, 0.0)), lo, hi)
    _, sht = monthly(days, c14.daily(price, fund, np.where(w < 0, w, 0.0)), lo, hi)
    _, tds = monthly(days, c14.daily(price, fund, w) - tds_lost(w), lo, hi)
    btc = syms.index("BTCUSDT")
    _, bt = monthly(days, price[:, btc] - fund[:, btc], lo, hi)
    sel = (days >= lo) & (days <= hi)
    held = (w[sel] != 0).sum(axis=1)
    nr = diag["n_ranked"][sel]
    turnover = float(np.abs(np.diff(w, axis=0)).sum(axis=1)[sel[1:]].sum() / max(1, sel.sum()) * 365)
    return {"before_costs": summarise(m, g), "funding_part_ann": float(f.mean() * 12),
            "price_part_ann": float(p.mean() * 12), "long_side": summarise(m, lng), "short_side": summarise(m, sht),
            "avg_tokens_ranked_sundays": float(np.nanmean(nr)), "avg_tokens_held": float(held.mean()),
            "share_days_invested": float((held > 0).mean()), "turnover_a_year_gross": turnover,
            "tokens_ever_held": int((w[sel] != 0).any(axis=0).sum()),
            "versus_btc_perp": versus(net, bt),
            "after_tax_30pct_positive_months": summarise(m, c14.after_tax(net)),
            "after_tds_1pct_lost": summarise(m, tds),
            "after_tds_lost_and_30pct_tax": summarise(m, c14.after_tax(tds))}  # fmt: skip


def checks(days: np.ndarray, diag: dict[str, np.ndarray]) -> dict[str, Any]:
    sel = (days >= FIT[0]) & (days <= FIT[1]) & np.isfinite(diag["n_ranked"])
    nr = diag["n_ranked"][sel]
    r7 = diag["rho_rev7"][sel]
    s364 = sel & (days >= 20210101)
    r364 = diag["rho_rev364"][s364]
    tsel = (days >= TEST[0]) & (days <= TEST[1]) & np.isfinite(diag["n_ranked"])
    out = {"fit_sundays": int(sel.sum()), "avg_ranked_fit": float(nr.mean()), "min_ranked_fit": int(nr.min()),
           "max_ranked_fit": int(nr.max()), "share_fit_sundays_with_book": float((nr >= MIN_RANKED).mean()),
           "avg_ranked_test": float(diag["n_ranked"][tsel].mean()),
           "data_check_passes": bool(nr.mean() >= MIN_AVG_FIT),
           "rho_value_vs_minus_r7_mean": float(np.nanmean(r7)), "rho_sundays_r7": int(np.isfinite(r7).sum()),
           "rho_value_vs_minus_r364_mean": float(np.nanmean(r364)),
           "rho_sundays_r364": int(np.isfinite(r364).sum())}  # fmt: skip
    out["overlap_ok"] = bool(abs(out["rho_value_vs_minus_r7_mean"]) <= CUT
                             and abs(out["rho_value_vs_minus_r364_mean"]) <= CUT)  # fmt: skip
    return out


def load() -> tuple[np.ndarray, ...]:
    days, syms, pclose, pqvol, paid, _known, count = c14.load()
    series = parse(CACHE.read_text().splitlines())
    act, sup, mult = onchain_arrays(days, syms, series)
    return days, syms, pclose, pqvol, paid, count, act, sup, mult


def run(stage: str) -> None:
    days, syms, pclose, pqvol, paid, count, act, sup, mult = load()
    OUT.mkdir(parents=True, exist_ok=True)
    w, diag = books(days, syms, pclose, pqvol, count, act, sup, mult)
    if stage == "check":
        res = checks(days, diag)
        ever = sorted({base_of(syms[j])[0] for j in np.where((w != 0).any(axis=0))[0]})
        res["bases_ever_held"] = ever
        (OUT / "data_check.json").write_text(json.dumps(res, indent=1))
        print({k: v for k, v in res.items() if k != "bases_ever_held"}, len(ever))
        return
    chk = json.loads((OUT / "data_check.json").read_text())
    if not (chk["data_check_passes"] and chk["overlap_ok"]):
        raise SystemExit("data check or overlap check failed; no fit")
    price, fund = c14.legs(pclose, paid)
    if stage == "fit":
        m, r = monthly(days, c14.daily(price, fund, w), *FIT)
        sm = summarise(m, r)
        d = describe(days, syms, price, fund, w, diag, *FIT)
        out = {"fit": list(FIT), **sm, **d, "qualifies": qualifies(sm)}
        (OUT / "fit.json").write_text(json.dumps(out, indent=1))
        print(f"{sm['ann_return']:.3f} t {sm['t_nw']:.2f} sh {sm['sharpe']:.2f} {sm['years_up']}/{sm['years']}",
              f"gross {d['before_costs']['ann_return']:.3f} fund {d['funding_part_ann']:.3f}",
              f"long {d['long_side']['ann_return']:.3f} short {d['short_side']['ann_return']:.3f}",
              f"beta {d['versus_btc_perp']['beta']:.2f} ranked {d['avg_tokens_ranked_sundays']:.1f}",
              out["qualifies"])  # fmt: skip
        return
    f = json.loads((OUT / "fit.json").read_text())
    if not f["qualifies"]:
        raise SystemExit("did not qualify on the fit; no test")
    m, r = monthly(days, c14.daily(price, fund, w), *TEST)
    _, r15 = monthly(days, c14.daily(price, fund, w, scale=1.5), *TEST)
    _, r2 = monthly(days, c14.daily(price, fund, w, scale=2.0), *TEST)
    half = len(m) // 2
    res = {"idea": "onchain_value", "test": list(TEST), "crypto_tests": CRYPTO_N,
           **judge(m, r, r15, 0.05 / CRYPTO_N), "costs_x2": summarise(m, r2),
           "first_half": summarise(m[:half], r[:half]), "second_half": summarise(m[half:], r[half:]),
           **describe(days, syms, price, fund, w, diag, *TEST)}  # fmt: skip
    series = [[int(a), float(b)] for a, b in zip(m, r, strict=True)]
    (OUT / "test_onchain_value.json").write_text(json.dumps({**res, "monthly": series}, indent=1))
    print(f"{res['ann_return']:.3f} t {res['t_nw']:.2f} p {res['p_one_sided']:.5f} boot {res['p_bootstrap']:.4f}",
          res["checks"], res["passes"])  # fmt: skip


if __name__ == "__main__":
    run(sys.argv[1])
