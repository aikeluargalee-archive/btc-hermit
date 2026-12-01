# SOURCES — what this host can actually reach

Measured, not assumed. Re-run `python probe.py` from any new host and replace this table; the venue list is a fact
about the machine, not a preference.

Probe run: **2026-12-01 11:46 UTC / 19:46 SGT**, from the WSL development host.

| venue | endpoint | status | latency | verdict |
|---|---|---|---|---|
| OKX | candles, funding, open interest, ticker | 200 | 430–630 ms | **primary** |
| Coinbase | candles, ticker | 200 | 348–544 ms | cross-check spot |
| Kraken | OHLC, ticker | 200 | 650 ms | cross-check spot |
| Deribit | index, option book summary | 200 | 381–717 ms | options |
| DefiLlama | stablecoins | 200 | 580 ms | stablecoin supply |
| CoinMetrics community | timeseries | 200 (partial) | 571 ms | on-chain, subset only |
| FRED | observations | 400 without key | 753 ms | macro, needs free key |
| Bybit | kline, funding | no response | 15 s timeout | **excluded** |
| Binance | klines | no response | 15 s timeout | **excluded** (451 from US runners) |
| Binance US | klines | 200 | 1 002 ms | not used — US venue, thin |

## CoinMetrics community tier — measured limits

Allowed at `frequency=1d`: `CapMVRVCur`, `CapMrktCurUSD`, `PriceUSD`, `AdrActCnt`, `IssTotUSD`.

Rejected with **403 forbidden**: `CapRealUSD`, `SOPR`.

Consequence, and it is a design constraint rather than a bug: realised price is *derived* as `PriceUSD / CapMVRVCur`
and labelled `[M] MODELLED`; SOPR is printed as `UNAVAILABLE` with no substitute. Nothing is approximated to fill
either hole.

## Permanently unavailable without payment

| metric | why | how the pack handles it |
|---|---|---|
| US spot ETF netflow | Farside returns 403; no free API | `UNAVAILABLE — no free source. Not estimated from price.` |
| Exchange netflow | paid providers only | `UNAVAILABLE — paid source only` |
| Liquidation heatmap / clusters | paid providers only | `UNAVAILABLE — paid source only` |

## Bar conventions

- Daily bars are `1Dutc` from OKX: aligned to 00:00 **UTC**, confirmed bars only.
- Intraday bars are UTC-aligned; the forming bar is dropped, so indicators never include an unfinished candle.
- CoinMetrics is a daily series lagging roughly one day; its stamp is the series date, never "now".
