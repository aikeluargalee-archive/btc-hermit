"""HERMIT pack — prompt first, then six sections, then comparability. No opinions.

Every number here either comes from the store or is arithmetic on stored rows. Anything missing prints
UNAVAILABLE with a reason, or INSUFFICIENT HISTORY with a count. Nothing is estimated, averaged or filled.
"""
import json
import time
from datetime import datetime, timedelta, timezone

import compute
import store

PACK_VERSION = "hermit v0.3"

SOPR_SERIES = (("sopr", "SOPR", 4), ("asopr", "aSOPR", 4),
               ("lts_sopr", "LTS", 3), ("sts_sopr", "STS", 3))
SOPR_STALE_DAYS = 3

TOLERANCE_H = {"cycle": 60.0, "structure": 3.0, "derivs": 2.0, "macro": 96.0, "flows": 48.0}

SECTION_COLLECTORS = {
    "cycle": ("coinmetrics",),
    "structure": ("1D", "4H", "1H"),
    "derivs": ("okx-derivs", "deribit-options"),
    "macro": ("fred",),
    "flows": ("defillama",),
}


# ---------------------------------------------------------------- helpers

def now_utc():
    return datetime.now(timezone.utc)


def dual(dt=None, ts=None):
    if dt is None and ts:
        dt = datetime.fromtimestamp(ts, timezone.utc)
    if dt is None:
        return "unstamped"
    sgt = dt + timedelta(hours=8)
    return f"{dt.strftime('%Y-%m-%d %H:%M:%S')} UTC / {sgt.strftime('%Y-%m-%d %H:%M:%S')} SGT"


def f(v, dp=2, suffix=""):
    if v is None:
        return "UNAVAILABLE"
    if isinstance(v, str):
        return v
    if abs(v) >= 1e9:
        return f"{v / 1e9:,.{dp}f}B{suffix}"
    if abs(v) >= 1e6:
        return f"{v / 1e6:,.{dp}f}M{suffix}"
    if abs(v) >= 1e3:
        return f"{v:,.{dp}f}{suffix}"
    return f"{v:,.{dp}f}{suffix}"


def chg(series, periods=30):
    v = compute.pct_change(series, periods)
    return "UNAVAILABLE" if v is None else f"{v:+.1f}%"


def bars(con, interval, limit=400):
    """Bars for an interval from whichever venue currently holds the newest one.

    FAILOVER.md: OKX is primary; Kraken and Coinbase exist so a single venue outage cannot blank structure.
    """
    row = con.execute("SELECT venue, symbol, MAX(ts) FROM klines WHERE interval=? GROUP BY venue, symbol "
                      "ORDER BY MAX(ts) DESC LIMIT 1", (interval,)).fetchone()
    if not row:
        return []
    venue, symbol, _ = row
    rows = con.execute(
        "SELECT ts,o,h,l,c FROM klines WHERE venue=? AND symbol=? AND interval=? ORDER BY ts DESC LIMIT ?",
        (venue, symbol, interval, limit)).fetchall()
    return rows[::-1]


def last_ts(rows):
    return rows[-1][0] if rows else 0


def status_text(age_h, tol, carried=False):
    if age_h is None:
        return "MISSING"
    if age_h > tol:
        return "STALE"
    return "CARRIED" if carried else "OK"


def section_state(sec, extras, now_ts):
    """Compute per-section freshness, collector fetch status, and final status."""
    sid = sec["id"]
    tol = TOLERANCE_H.get(sid, 6.0)
    stamp = sec.get("stamp") or 0
    collectors = SECTION_COLLECTORS.get(sid, ())
    attempted = [k for k in collectors if k in extras]
    failed = [
        (k, ((extras[k] or {}).get("note") or "collector failed").strip())
        for k in attempted
        if not (extras[k] or {}).get("ok")
    ]
    fetched_this_run = bool(attempted) and not failed
    fetched_at = int(now_ts) if fetched_this_run else None
    raw_age_h = (now_ts - stamp) / 3600 if stamp else None
    age_h = round(raw_age_h, 1) if raw_age_h is not None else None
    status = status_text(raw_age_h, tol, carried=bool(failed))
    return {
        "status": status,
        "tol": tol,
        "raw_age_h": raw_age_h,
        "age_h": age_h,
        "fetched_this_run": fetched_this_run,
        "fetched_at": fetched_at,
        "failed": failed,
    }


# ---------------------------------------------------------------- sections

def day(ts):
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d")


def sopr_lines(con):
    """SOPR is supplied by an external daily collector (Blockhorizon ledger), not by a run.py feeder.

    It is quoted with its own completed date, it never sets fetched_this_run, and it never touches the
    COMPLETE/PARTIAL badge: a missing or stale series is named here, not hidden in the badge.
    """
    latest = {}
    for key, _label, _dp in SOPR_SERIES:
        rows = store.series(con, "onchain", "metric", key, "value")
        if rows:
            latest[key] = rows[-1]
    if not latest:
        return ["- SOPR (Blockhorizon ledger): none in store"]
    stamp = max(v[0] for v in latest.values())
    vals = " · ".join(f"{label} {f(latest[k][1], dp) if k in latest else 'UNAVAILABLE'}"
                      for k, label, dp in SOPR_SERIES)
    age_d = (int(time.time()) - stamp) / 86400.0
    state = (f"STALE — newest row {day(stamp)}, {age_d:.0f} days old" if age_d > SOPR_STALE_DAYS
             else f"completed {day(stamp)}")
    return [f"- SOPR (Blockhorizon ledger, {state}; agent-supplied, not fetched by run.py): {vals}"]


def section_cycle(con):
    mvrv = store.series(con, "onchain", "metric", "CapMVRVCur", "value")
    px = store.series(con, "onchain", "metric", "PriceUSD", "value")
    addr = store.series(con, "onchain", "metric", "AdrActCnt", "value")
    iss = store.series(con, "onchain", "metric", "IssTotUSD", "value")
    lines, missing = [], []
    stamp = max((s[-1][0] for s in (mvrv, px, addr, iss) if s), default=0)

    if px:
        lines.append(f"- Price (CoinMetrics 1D): ${f(px[-1][1])} · 30d {chg(px)}")
        if mvrv:
            m_ts, m_val = mvrv[-1]
            same_day = dict(px).get(m_ts)
            lines.append(f"- MVRV: {f(m_val, 3)} · 30d {chg(mvrv)} · as of {day(m_ts)}")
            # realised price is arithmetic, not a supplied series: realised = same-day close / MVRV.
            # The two inputs must share a ts; the feeds land a day apart, so never divide across days.
            if same_day and m_val:
                realised = same_day / m_val
                lines.append(f"- Realised price: ${f(realised)} (derived: {day(m_ts)} close / MVRV — the "
                             f"realised-cap series itself is not in the free tier)")
                lines.append(f"- Price / realised: {f(same_day / realised, 2)}x (same-day basis)")
            else:
                missing.append("same-day price for MVRV")
                lines.append(f"- Realised price: INSUFFICIENT — no same-day price for MVRV {day(m_ts)}")
        else:
            missing.append("MVRV")
            lines.append("- MVRV: UNAVAILABLE — no rows in store")
    else:
        missing.append("price")
        lines.append("- Price (CoinMetrics): UNAVAILABLE — no rows in store")

    if addr:
        lines.append(f"- Active addresses: {f(addr[-1][1], 0)} · 30d {chg(addr)}")
    if iss:
        lines.append(f"- Issuance to miners (USD): {f(iss[-1][1], 0, '')} · 30d {chg(iss)}")
    lines.append("- SOPR (CoinMetrics): UNAVAILABLE — the community tier rejects it (measured "
                 "2026-12-01); not approximated from other series")
    lines.extend(sopr_lines(con))
    lines.append(f"- History in store: {len(px)} daily rows (CoinMetrics lags ~1 day)")
    return {"id": "cycle", "title": "1 CYCLE · CoinMetrics · daily", "lines": lines,
            "stamp": stamp, "missing": missing}


def section_structure(con):
    d1 = bars(con, "1Dutc", 400)
    h4 = bars(con, "4H", 400)
    h1 = bars(con, "1H", 400)
    lines, missing = [], []
    stamp = max(last_ts(d1), last_ts(h4), last_ts(h1))

    if not d1:
        return {"id": "structure", "title": "2 STRUCTURE · own klines · 1D/4H",
                "lines": ["- UNAVAILABLE — no klines in store"], "stamp": 0, "missing": ["1D bars"]}

    closes = [b[4] for b in d1]
    lines.append(f"- Last 1D close: ${f(closes[-1])} · bar {dual(ts=d1[-1][0])}")
    sma50, sma200, ema21 = compute.sma(closes, 50), compute.sma(closes, 200), compute.ema(closes, 21)
    lines.append(f"- SMA50 / SMA200 / EMA21 (1D): ${f(sma50)} / ${f(sma200)} / ${f(ema21)}")
    if sma200:
        lines.append(f"- Distance to SMA200: {(closes[-1] / sma200 - 1) * 100:+.2f}%")
    a1, ad1, r1 = compute.atr(d1, 14), compute.adx(d1, 14), compute.rsi(closes, 14)
    lines.append(f"- ATR14 (1D): ${f(a1)} · ADX14 (1D): {f(ad1, 1)} · RSI14 (1D): {f(r1, 1)}")
    lines.append(f"- Realised vol 30d (1D closes): {f(compute.realized_vol(closes, 30), 1, '%')}")

    if h4:
        c4 = [b[4] for b in h4]
        a4, ad4, r4 = compute.atr(h4, 14), compute.adx(h4, 14), compute.rsi(c4, 14)
        hi20 = max(b[2] for b in h4[-20:])
        lo20 = min(b[3] for b in h4[-20:])
        lines.append(f"- 4H close ${f(c4[-1])} · ATR14 ${f(a4)} · ADX14 {f(ad4, 1)} · RSI14 {f(r4, 1)}")
        lines.append(f"- 4H range (20 bars): ${f(lo20)} – ${f(hi20)} · position "
                     f"{(c4[-1] - lo20) / (hi20 - lo20) * 100:.0f}%" if hi20 > lo20 else "- 4H range: flat")
    else:
        missing.append("4H bars")
        lines.append("- 4H: UNAVAILABLE — no rows in store")
    if h1:
        lines.append(f"- 1H close: ${f(h1[-1][4])} (last bar {dual(ts=h1[-1][0])})")
    lines.append("- Convention: indicators use CLOSED UTC bars only; the forming day is excluded, so they will "
                 "differ from feeds that include an unfinished bar")
    return {"id": "structure", "title": "2 STRUCTURE · own klines · 1D/4H", "lines": lines,
            "stamp": stamp, "missing": missing}


def section_derivs(con, extras):
    fr = store.series(con, "funding", "venue", "okx", "rate_pct")
    oi = con.execute("SELECT ts, oi_btc, oi_usd FROM open_interest WHERE venue='okx' ORDER BY ts ASC").fetchall()
    lines, missing = [], []
    stamp = max((fr[-1][0] if fr else 0), (oi[-1][0] if oi else 0))

    if fr:
        ann = fr[-1][1] * 3 * 365  # 8h funding, three per day
        lines.append(f"- OKX funding (8h): {fr[-1][1]:+.4f}% · annualised {ann:+.1f}%")
        if len(fr) >= 90:
            p = compute.percentile_of(fr, fr[-1][1])
            lines.append(f"- Funding 90-sample percentile: p{p:.0f} (n={len(fr)})")
        else:
            lines.append(f"- Funding percentile: INSUFFICIENT HISTORY — {len(fr)} samples in store, need 90")
    else:
        missing.append("funding")
        lines.append("- OKX funding: UNAVAILABLE — no rows in store")

    if oi:
        oi_btc, oi_usd = oi[-1][1], oi[-1][2]
        line = f"- OKX open interest: {f(oi_btc, 0)} BTC (${f(oi_usd)})"
        if len(oi) >= 7:
            prev = next((r for r in reversed(oi) if r[0] <= oi[-1][0] - 86400), None)
            if prev and prev[1]:
                line += f" · 24h {(oi_btc / prev[1] - 1) * 100:+.2f}%"
        lines.append(line)
    else:
        missing.append("open interest")
        lines.append("- OKX open interest: UNAVAILABLE — no rows in store")

    d = extras.get("deribit-options") or {}
    if d.get("ok"):
        e = d["extra"]
        lines.append(f"- Deribit ATM IV ({e['expiry']}): {e['atm_iv']:.1f}% · "
                     f"wing IV spread (0.75x put − 1.25x call, not delta-based): {e['skew25']:+.1f} vol pts")
        lines.append(f"- Deribit option OI: {e['oi_contracts']:,.0f} contracts across all strikes")
    else:
        missing.append("options")
        lines.append(f"- Deribit options: UNAVAILABLE — {d.get('note') or 'collector failed'}")

    o = extras.get("okx-derivs") or {}
    if o.get("ok"):
        lines.append(f"- Perp basis vs spot: {o['extra']['basis_pct']:+.3f}% "
                     f"(perp ${f(o['extra']['perp'])})")
    return {"id": "derivs", "title": "3 DERIVS · OKX + Deribit", "lines": lines,
            "stamp": stamp, "missing": missing}


MACRO_LABELS = {
    "DGS10": "US 10Y yield %", "DFII10": "US 10Y real yield %",
    "DTWEXBGS": "Broad dollar index (DTWEXBGS — not DXY)", "VIXCLS": "VIX", "SP500": "S&P 500",
}


def section_macro(con, extras):
    lines, missing = [], []
    stamp = 0
    any_rows = False
    for sid, label in MACRO_LABELS.items():
        s = store.series(con, "macro", "series_id", sid, "value")
        if not s:
            missing.append(label)
            continue
        any_rows = True
        stamp = max(stamp, s[-1][0])
        last = s[-1][1]
        five = compute.pct_change(s, 5)
        lines.append(f"- {label}: {f(last, 2)} · 5d {'UNAVAILABLE' if five is None else f'{five:+.2f}%'}")

    if not any_rows:
        res = extras.get("fred") or {}
        reason = res.get("note") or "FRED_API_KEY not set"
        return {"id": "macro", "title": "4 MACRO · FRED · daily",
                "lines": [f"- UNAVAILABLE — {reason}",
                          "- No macro proxy is substituted. Without FRED the pack cannot speak to rates or the dollar."],
                "stamp": 0, "missing": list(MACRO_LABELS.values())}

    spx = store.series(con, "macro", "series_id", "SP500", "value")
    px = store.series(con, "onchain", "metric", "PriceUSD", "value")
    if len(spx) >= 30 and len(px) >= 30:
        n = min(len(spx), len(px), 60)
        corr = compute.correlation([v for _, v in px[-n:]], [v for _, v in spx[-n:]])
        if corr is not None:
            lines.append(f"- BTC–SPX correlation ({n}d, own series): {corr:+.2f}")
    return {"id": "macro", "title": "4 MACRO · FRED · daily", "lines": lines,
            "stamp": stamp, "missing": missing}


def section_flows(con, extras):
    sc = store.series(con, "stablecoin", "asset", "USDT+USDC+DAI+others", "supply_usd")
    lines, missing = [], []
    stamp = sc[-1][0] if sc else 0
    if sc:
        line = f"- Stablecoin supply (pegged USD, DefiLlama): ${f(sc[-1][1])}"
        w, m = compute.pct_change(sc, 7), compute.pct_change(sc, 30)
        line += (f" · 7d {w:+.2f}%" if w is not None else
                 f" · 7d UNAVAILABLE — needs 8 daily rows, store has {len(sc)}")
        line += (f" · 30d {m:+.2f}%" if m is not None else
                 f" · 30d UNAVAILABLE — needs 31 daily rows, store has {len(sc)}")
        lines.append(line)
    else:
        missing.append("stablecoins")
        lines.append("- Stablecoin supply: UNAVAILABLE — no rows in store")
    lines.append("- US spot ETF netflow: UNAVAILABLE — no free source (Farside blocks; providers paid). "
                 "Not estimated from price.")
    lines.append("- Exchange netflow: UNAVAILABLE — paid source only")
    lines.append("- Liquidation heatmap: UNAVAILABLE — paid source only")
    return {"id": "flows", "title": "5 FLOWS · DefiLlama · daily", "lines": lines,
            "stamp": stamp, "missing": missing + ["ETF netflow", "exchange netflow", "liquidation map"]}


# ---------------------------------------------------------------- assembly

def spot_comparability(con, extras):
    pts = {}
    for venue, sym in (("okx", "BTC-USDT"), ("coinbase", "BTC-USD"), ("kraken", "XBTUSD")):
        row = con.execute("SELECT ts,c FROM klines WHERE venue=? AND symbol=? AND interval='spot' "
                          "ORDER BY ts DESC LIMIT 1", (venue, sym)).fetchone()
        if row:
            pts[venue] = row
    if len(pts) < 2:
        return ["- Spot across venues: UNAVAILABLE — fewer than two venues in store"]
    ts = [p[0] for p in pts.values()]
    gap_min = (max(ts) - min(ts)) / 60
    detail = " · ".join(f"{k} ${f(v[1])} @ {dual(ts=v[0])}" for k, v in pts.items())
    if gap_min > 30:
        return [f"- Spot across venues: NOT COMPARABLE — samples {gap_min:.0f} min apart. {detail}"]
    lo = min(v[1] for v in pts.values())
    hi = max(v[1] for v in pts.values())
    spread = (hi - lo) / lo * 100
    word = "CONFLICT" if spread > 0.5 else "AGREE"
    return [f"- Spot across venues: {word} — spread {spread:.2f}% · same session · {detail}"]


def comparability(con, extras):
    out = spot_comparability(con, extras)
    out.append("- On-chain price vs venue spot: NOT COMPARABLE — CoinMetrics is a daily series lagging ~1 day; "
               "never read the difference as a premium.")
    out.append("- Funding: single venue (OKX) and single definition (8h %) — nothing to compare, do not annualise "
               "across venues.")
    return out


def flags(secs, states=None):
    out = []
    if states is None:
        now_ts = time.time()
        states = [section_state(s, {}, now_ts) for s in secs]
    for s, st in zip(secs, states):
        failed_str = "; ".join(f"{k}: {note}" for k, note in st["failed"])
        if st["status"] == "MISSING":
            out.append(f"- {s['id']}: MISSING — no data (see section)")
        elif st["status"] == "STALE":
            line = f"- {s['id']}: STALE — {st['raw_age_h']:.1f}h old (tolerance {st['tol']:.0f}h)"
            if failed_str:
                line += f"; collector failed this run ({failed_str})"
            out.append(line)
        elif st["status"] == "CARRIED":
            out.append(
                f"- {s['id']}: CARRIED — collector failed this run ({failed_str}); "
                f"serving stored rows ({st['raw_age_h']:.1f}h old, tolerance {st['tol']:.0f}h)"
            )
    out.append("- Any derived value says so in its own line; no derived value is presented as a measured series")
    out.append("- Three flow inputs (ETF netflow, exchange netflow, liquidation map) have no free source; "
               "they are gaps, not zeros")
    return out


def build(con, extras, progress=None):
    extras = extras or {}
    now_ts = time.time()
    secs = [section_cycle(con), section_structure(con), section_derivs(con, extras),
            section_macro(con, extras), section_flows(con, extras)]
    if progress:
        progress(f"sections built: {len(secs)}")

    states = [section_state(s, extras, now_ts) for s in secs]
    stamps = [s["stamp"] for s in secs if s["stamp"]]
    oldest = min(stamps) if stamps else int(now_ts)
    complete = all(st["status"] == "OK" for st in states)
    flag_lines = flags(secs, states)

    head = [f"# PACK · as of {dual(ts=oldest)} (oldest input) · {PACK_VERSION} · "
            f"{'COMPLETE' if complete else 'PARTIAL'}", ""]
    src = []
    for s, st in zip(secs, states):
        if not s.get("stamp"):
            src.append(f"{s['id']} unstamped {st['status']}")
        else:
            src.append(f"{s['id']} {dual(ts=s['stamp'])} {st['status']}")
    head += ["## SOURCES", "- " + " · ".join(src), ""]
    head += ["## FLAGS"] + flag_lines + [""]

    body = []
    for s in secs:
        body += [f"## {s['title']}"] + s["lines"] + [""]
    body += ["## 6 COMPARABILITY"] + comparability(con, extras) + [""]

    md = "\n".join(head + body)
    meta = {"pack_version": PACK_VERSION, "as_of": dual(ts=oldest), "as_of_ts": oldest,
            "complete": complete, "sections": [
                {"id": s["id"], "title": s["title"], "stamp": s["stamp"],
                 "age_h": st["age_h"],
                 "status": st["status"],
                 "fetched_this_run": st["fetched_this_run"],
                 "fetched_at": st["fetched_at"],
                 "missing": s.get("missing", [])} for s, st in zip(secs, states)],
            "flags": flag_lines, "store": store.counts(con)}
    return md, meta
