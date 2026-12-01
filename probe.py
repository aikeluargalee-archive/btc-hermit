#!/usr/bin/env python3
"""HERMIT probe — what can THIS host actually reach?

Prints, per candidate endpoint: HTTP status, bytes, latency and a one-line shape sample.
Run from the machine that will host the collector; GitHub runners are in the US and Binance
answers 451 there, which is exactly the kind of fact this is built to discover rather than assume.

    python probe.py            # probe everything
    python probe.py --json     # machine-readable
"""
import json
import sys
import time
import urllib.error
import urllib.request

UA = {"User-Agent": "hermit-probe/0.1"}

CANDIDATES = [
    ("okx", "candles", "https://www.okx.com/api/v5/market/candles?instId=BTC-USDT&bar=1D&limit=3"),
    ("okx", "funding", "https://www.okx.com/api/v5/public/funding-rate?instId=BTC-USDT-SWAP"),
    ("okx", "open-interest", "https://www.okx.com/api/v5/public/open-interest?instId=BTC-USDT-SWAP"),
    ("okx", "ticker", "https://www.okx.com/api/v5/market/ticker?instId=BTC-USDT"),
    ("coinbase", "candles", "https://api.exchange.coinbase.com/products/BTC-USD/candles?granularity=3600"),
    ("coinbase", "ticker", "https://api.exchange.coinbase.com/products/BTC-USD/ticker"),
    ("kraken", "ohlc", "https://api.kraken.com/0/public/OHLC?pair=XBTUSD&interval=240"),
    ("bybit", "kline", "https://api.bybit.com/v5/market/kline?category=spot&symbol=BTCUSDT&interval=240&limit=3"),
    ("bybit", "funding", "https://api.bybit.com/v5/market/funding/history?category=linear&symbol=BTCUSDT&limit=2"),
    ("deribit", "index", "https://www.deribit.com/api/v2/public/get_index_price?index_name=btc_usd"),
    ("deribit", "book-summary", "https://www.deribit.com/api/v2/public/get_book_summary_by_currency?currency=BTC&kind=option"),
    ("defillama", "stablecoins", "https://stablecoins.llama.fi/stablecoins?includePrices=true"),
    ("coinmetrics", "community", "https://community-api.coinmetrics.io/v4/timeseries/asset-metrics"
                                 "?assets=btc&metrics=CapMVRVCur,PriceUSD,AdrActCnt&frequency=1d&page_size=3"),
    ("fred", "no-key", "https://api.stlouisfed.org/fred/series/observations?series_id=DGS10&file_type=json"),
    ("binance", "klines", "https://api.binance.com/api/v3/klines?symbol=BTCUSDT&interval=4h&limit=2"),
    ("binance-us", "klines", "https://api.binance.us/api/v3/klines?symbol=BTCUSDT&interval=4h&limit=2"),
]


def probe(name, kind, url, timeout=15):
    t0 = time.time()
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read()
            ms = (time.time() - t0) * 1000
            return {"venue": name, "kind": kind, "status": r.status, "bytes": len(body),
                    "ms": round(ms), "sample": body[:120].decode("utf-8", "replace").replace("\n", " ")}
    except urllib.error.HTTPError as e:
        ms = (time.time() - t0) * 1000
        body = b""
        try:
            body = e.read()[:200]
        except Exception:
            pass
        return {"venue": name, "kind": kind, "status": e.code, "bytes": 0, "ms": round(ms),
                "sample": body.decode("utf-8", "replace").replace("\n", " ")[:120],
                "error": e.reason}
    except Exception as e:
        ms = (time.time() - t0) * 1000
        return {"venue": name, "kind": kind, "status": None, "bytes": 0, "ms": round(ms),
                "sample": "", "error": f"{type(e).__name__}: {e}"}


def main():
    results = [probe(*c) for c in CANDIDATES]
    if "--json" in sys.argv:
        print(json.dumps(results, indent=2))
        return 0
    print(f"{'venue':12s} {'kind':14s} {'status':>6s} {'bytes':>9s} {'ms':>6s}  sample")
    for r in results:
        st = str(r["status"]) if r["status"] else "ERR"
        print(f"{r['venue']:12s} {r['kind']:14s} {st:>6s} {r['bytes']:>9,d} {r['ms']:>6d}  {r['sample'][:60]}")
    ok = [r for r in results if r["status"] == 200]
    print(f"\n{len(ok)}/{len(results)} reachable from this host")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
