"""HERMIT collectors — one function per supplier. Each returns a CollectResult and never raises.

A failed supplier is data, not an exception: the pack must still build and must say what is missing.
"""
import calendar
import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field

UA = {"User-Agent": "hermit/0.1"}
TIMEOUT = 25


@dataclass
class CollectResult:
    name: str
    ok: bool
    stamp: int = 0              # unix ts of the data's own timestamp, 0 when unknown
    rows: int = 0
    note: str = ""
    extra: dict = field(default_factory=dict)


def _get(url, timeout=TIMEOUT):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def _ms(v):
    return int(int(v) / 1000)


# ---------------------------------------------------------------- venues: klines

def okx_klines(con, interval, limit=300):
    """OKX candles, oldest→newest. Bars: 1Dutc (UTC daily), 4H, 1H. Unconfirmed bars are dropped."""
    from store import put_klines
    try:
        d = _get(f"https://www.okx.com/api/v5/market/candles?instId=BTC-USDT&bar={interval}&limit={limit}")
        if d.get("code") != "0":
            return CollectResult("okx-klines", False, note=f"okx code {d.get('code')}")
        rows = [(_ms(c[0]), float(c[1]), float(c[2]), float(c[3]), float(c[4]), float(c[5]))
                for c in d["data"] if len(c) < 9 or str(c[8]) == "1"][::-1]
        put_klines(con, "okx", "BTC-USDT", interval, rows)
        return CollectResult("okx-klines", True, rows[-1][0], len(rows),
                             extra={"last_close": rows[-1][4]})
    except Exception as e:
        return CollectResult("okx-klines", False, note=f"{type(e).__name__}: {e}")


def coinbase_klines(con, granularity, interval, limit=300):
    """Coinbase candles: [time, LOW, HIGH, OPEN, CLOSE, volume] — note the non-standard order."""
    from store import put_klines
    try:
        d = _get(f"https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity={granularity}")
        rows = []
        for r in d:
            ts, lo, hi, op, cl, vol = int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5])
            rows.append((ts, op, hi, lo, cl, vol))
        rows.sort()
        # Coinbase always includes the current, unfinished candle: drop it, or indicators include a forming bar
        cutoff = int(time.time())
        rows = [r for r in rows if r[0] + int(granularity) <= cutoff]
        if not rows:
            return CollectResult(f"coinbase-{interval}", False, note="only an unfinished candle returned")
        put_klines(con, "coinbase", "BTC-USD", interval, rows[-limit:])
        return CollectResult(f"coinbase-{interval}", True, rows[-1][0], len(rows[-limit:]),
                             extra={"last_close": rows[-1][4]})
    except Exception as e:
        return CollectResult(f"coinbase-{interval}", False, note=f"{type(e).__name__}: {e}")


def kraken_ohlc(con, minutes, interval, limit=300):
    """Kraken OHLC: [time, open, high, low, close, vwap, volume, count]."""
    from store import put_klines
    try:
        d = _get(f"https://api.kraken.com/0/public/OHLC?pair=XBTUSD&interval={minutes}")
        res = next(iter(d["result"].values()))
        if not isinstance(res, list):
            return CollectResult(f"kraken-{interval}", False, note="unexpected payload")
        rows = [(int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[6])) for r in res]
        rows.sort()
        cutoff = int(time.time())
        rows = [r for r in rows if r[0] + minutes * 60 <= cutoff]
        if not rows:
            return CollectResult(f"kraken-{interval}", False, note="only an unfinished candle returned")
        put_klines(con, "kraken", "XBTUSD", interval, rows[-limit:])
        return CollectResult(f"kraken-{interval}", True, rows[-1][0], len(rows[-limit:]),
                             extra={"last_close": rows[-1][4]})
    except Exception as e:
        return CollectResult(f"kraken-{interval}", False, note=f"{type(e).__name__}: {e}")


def klines_with_failover(con, interval, progress=None):
    """Try each venue in order; the first that answers wins. A venue outage must not blank a section."""
    plan = {
        "1Dutc": [("okx", lambda: okx_klines(con, "1Dutc", 400)),
                  ("coinbase", lambda: coinbase_klines(con, 86400, "1Dutc", 400))],
        "4H": [("okx", lambda: okx_klines(con, "4H", 400)),
               ("kraken", lambda: kraken_ohlc(con, 240, "4H", 400))],
        "1H": [("okx", lambda: okx_klines(con, "1H", 400)),
               ("coinbase", lambda: coinbase_klines(con, 3600, "1H", 400))],
    }[interval]
    blocked = {v.strip() for v in os.environ.get("HERMIT_FORCE_FAIL", "").split(",") if v.strip()}
    tried = []
    for venue, fn in plan:
        if venue in blocked:
            tried.append(f"{venue}: forced fail")
            continue
        r = fn()
        if r.ok:
            if progress and tried:
                progress(f"  failover: {interval} served by {venue} ({'; '.join(tried)})")
            return r
        tried.append(f"{venue}: {r.note[:40]}")
    return CollectResult(f"klines-{interval}", False, note="; ".join(tried))


def coinbase_spot(con):
    from store import put_klines
    try:
        d = _get("https://api.exchange.coinbase.com/products/BTC-USD/ticker")
        px = float(d["price"])
        ts = int(time.time())
        put_klines(con, "coinbase", "BTC-USD", "spot", [(ts, px, px, px, px, 0.0)])
        return CollectResult("coinbase-spot", True, ts, 1, extra={"last_close": px})
    except Exception as e:
        return CollectResult("coinbase-spot", False, note=f"{type(e).__name__}: {e}")


def kraken_spot(con):
    from store import put_klines
    try:
        d = _get("https://api.kraken.com/0/public/Ticker?pair=XBTUSD")
        res = next(iter(d["result"].values()))
        px = float(res["c"][0])
        ts = int(time.time())
        put_klines(con, "kraken", "XBTUSD", "spot", [(ts, px, px, px, px, 0.0)])
        return CollectResult("kraken-spot", True, ts, 1, extra={"last_close": px})
    except Exception as e:
        return CollectResult("kraken-spot", False, note=f"{type(e).__name__}: {e}")


# ---------------------------------------------------------------- derivatives

def okx_funding_oi(con):
    from store import put_funding, put_oi
    try:
        f = _get("https://www.okx.com/api/v5/public/funding-rate?instId=BTC-USDT-SWAP")
        row = f["data"][0]
        fr = float(row["fundingRate"]) * 100.0
        # fundingTime is when the NEXT payment settles, i.e. in the future. Stamping with it produced a
        # negative age in the pack. Prefer the observation ts; otherwise the settled period started 8h before.
        if row.get("ts"):
            fts = _ms(row["ts"])
        else:
            fts = _ms(row["fundingTime"]) - 8 * 3600
        fts = min(fts, int(time.time()))   # an observation can never be in the future
        put_funding(con, "okx", "BTC-USDT-SWAP", fts, fr)

        o = _get("https://www.okx.com/api/v5/public/open-interest?instId=BTC-USDT-SWAP")
        d = o["data"][0]
        oi_btc = float(d.get("oiCcy") or 0)
        ots = _ms(d.get("ts") or int(time.time() * 1000))
        t = _get("https://www.okx.com/api/v5/market/ticker?instId=BTC-USDT-SWAP")
        perp_px = float(t["data"][0]["last"])
        s = _get("https://www.okx.com/api/v5/market/ticker?instId=BTC-USDT")
        spot_px = float(s["data"][0]["last"])
        put_oi(con, "okx", "BTC-USDT-SWAP", ots, oi_btc, oi_btc * perp_px)
        return CollectResult("okx-derivs", True, ots, 1,
                             extra={"funding_pct": fr, "oi_btc": oi_btc, "oi_usd": oi_btc * perp_px,
                                    "basis_pct": (perp_px / spot_px - 1) * 100, "perp": perp_px})
    except Exception as e:
        return CollectResult("okx-derivs", False, note=f"{type(e).__name__}: {e}")


def deribit_options(con):
    """Aggregate only: ATM IV, 25-delta skew, total option OI. No per-strike storage."""
    try:
        idx = _get("https://www.deribit.com/api/v2/public/get_index_price?index_name=btc_usd")
        spot = float(idx["result"]["index_price"])
        bs = _get("https://www.deribit.com/api/v2/public/get_book_summary_by_currency?currency=BTC&kind=option")
        def strike_of(r):
            parts = str(r.get("instrument_name", "")).split("-")
            try:
                return float(parts[2])
            except (IndexError, ValueError):
                return None

        rows = []
        for r in bs["result"]:
            if not r.get("mark_iv"):
                continue
            k = strike_of(r)
            if k is None:
                continue
            r = dict(r)
            r["strike"] = k
            rows.append(r)
        if not rows:
            return CollectResult("deribit-options", False, note="no option rows returned")
        expiries = sorted({r["instrument_name"].split("-")[1] for r in rows})
        near = expiries[0]
        near_rows = [r for r in rows if r["instrument_name"].split("-")[1] == near]
        atm = min(near_rows, key=lambda r: abs(float(r["strike"]) - spot))
        oi_total = sum(float(r.get("open_interest") or 0) for r in rows)
        # 25-delta proxy: nearest strikes to 0.75x and 1.25x spot in the same expiry
        put25 = min(near_rows, key=lambda r: abs(float(r["strike"]) - spot * 0.75) + (0 if r["instrument_name"].endswith("P") else 1e9))
        call25 = min(near_rows, key=lambda r: abs(float(r["strike"]) - spot * 1.25) + (0 if r["instrument_name"].endswith("C") else 1e9))
        skew = float(put25["mark_iv"]) - float(call25["mark_iv"])
        return CollectResult("deribit-options", True, int(time.time()), len(rows),
                             extra={"spot": spot, "atm_iv": float(atm["mark_iv"]), "skew25": skew,
                                    "oi_contracts": oi_total, "expiry": near})
    except Exception as e:
        return CollectResult("deribit-options", False, note=f"{type(e).__name__}: {e}")


# ---------------------------------------------------------------- macro

FRED_SERIES = {
    "DGS10": "US 10Y yield %",
    "DFII10": "US 10Y real yield %",
    "DTWEXBGS": "Broad dollar index",
    "VIXCLS": "VIX",
    "SP500": "S&P 500",
}


def fred(con):
    """FRED needs a free key in FRED_API_KEY. Without it, macro is a labelled gap, never a guess."""
    from store import put_macro
    key = os.environ.get("FRED_API_KEY", "").strip()
    if not key:
        return CollectResult("fred", False, note="no FRED_API_KEY set — macro unavailable by design")
    got, fails = 0, []
    stamp = 0
    for sid in FRED_SERIES:
        try:
            url = (f"https://api.stlouisfed.org/fred/series/observations?series_id={sid}"
                   f"&api_key={key}&file_type=json&sort_order=desc&limit=60")
            d = _get(url)
            rows = []
            for o in d.get("observations", []):
                if o["value"] in (".", ""):
                    continue
                ts = calendar.timegm(time.strptime(o["date"], "%Y-%m-%d"))
                rows.append((ts, float(o["value"])))
            if rows:
                rows.sort()
                put_macro(con, sid, rows)
                got += 1
                stamp = max(stamp, rows[-1][0])
            else:
                fails.append(f"{sid}: empty")
        except Exception as e:
            fails.append(f"{sid}: {type(e).__name__}")
    return CollectResult("fred", got > 0, stamp, got,
                         note="; ".join(fails) if fails else "")


# ---------------------------------------------------------------- flows

def defillama_stablecoins(con):
    from store import put_stablecoin
    try:
        d = _get("https://stablecoins.llama.fi/stablecoins?includePrices=true")
        ts = int(time.time())
        total = 0.0
        for a in d.get("peggedAssets", []):
            if a.get("pegType") != "peggedUSD":
                continue
            circ = (a.get("circulating") or {}).get("peggedUSD")
            if isinstance(circ, (int, float)) and circ > 0:
                total += float(circ)
        if total <= 0:
            return CollectResult("defillama", False, note="no peggedUSD circulating values")
        put_stablecoin(con, "USDT+USDC+DAI+others", ts, total)
        return CollectResult("defillama", True, ts, 1, extra={"supply_usd": total})
    except Exception as e:
        return CollectResult("defillama", False, note=f"{type(e).__name__}: {e}")


# ---------------------------------------------------------------- on-chain

CM_METRICS = ["CapMVRVCur", "CapMrktCurUSD", "PriceUSD", "AdrActCnt", "IssTotUSD"]
CM_FORBIDDEN = ["SOPR", "CapRealUSD"]   # community tier rejects these — measured 2026-12-01


def coinmetrics(con, days=400):
    from store import put_onchain
    try:
        url = ("https://community-api.coinmetrics.io/v4/timeseries/asset-metrics"
               f"?assets=btc&metrics={','.join(CM_METRICS)}&frequency=1d&page_size={days}"
               "&sort=time")
        d = _get(url)
        batch = d.get("data", [])
        counts, stamp = {}, 0
        for row in batch:
            ts = calendar.timegm(time.strptime(row["time"][:10], "%Y-%m-%d"))
            for m in CM_METRICS:
                if row.get(m) not in (None, ""):
                    put_onchain(con, m, [(ts, float(row[m]))])
                    counts[m] = counts.get(m, 0) + 1
                    stamp = max(stamp, ts)
        note = "" if counts else "no rows parsed"
        if counts and "SOPR" in CM_FORBIDDEN:
            note = "SOPR and realised cap are not in the community tier — SOPR is a labelled gap"
        return CollectResult("coinmetrics", bool(counts), stamp, sum(counts.values()),
                             note=note, extra={"counts": counts})
    except Exception as e:
        return CollectResult("coinmetrics", False, note=f"{type(e).__name__}: {e}")
