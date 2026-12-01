# HERMIT — specification v0.1

A self-reliant BTC data engine. It collects its own data, keeps its own history, computes its own metrics, and
publishes one pack. It depends on no other aikeluargalee-tech repository, and on no page we own.

Status: spec only. No code until this is agreed.

---

## 1 · The one rule

**HERMIT makes no HTTP request to any `aikeluargalee-tech.github.io` URL, and reads no artifact produced by another of
our repos.** Third-party data APIs are its suppliers; our other repos are not.

This is enforced by a test that greps the tree for the string `aikeluargalee-tech.github.io` and fails the build if it
appears anywhere outside this document. A hermit that phones home is not a hermit.

## 2 · Non-goals

- Not a desk. No opinions, no probabilities, no verdicts.
- Not a backtester.
- Not a replacement for the AI you paste into — it feeds it.
- No writes upstream. HERMIT is read-only against every supplier.

## 3 · Hosting, stage 1: GitHub Actions

Runs from GitHub now, moves to a VPS later without code changes. Consequences to accept and record:

- **GitHub throttles cron on quiet repos** — proven on two of our own. Freshness will drift; the pack must label it
  rather than hide it (it already has the mechanism: per-source status, drift flag, PARTIAL badge).
- **Binance returns 451 to US runners.** So Binance is *not* a stage-1 supplier. Venues that answer from GitHub are
  used instead; the set is discovered by probe, not assumed.

### The probe (first thing built)

`probe.py` prints, for each candidate endpoint: HTTP status, latency, and a one-line sample. It answers "what can this
host actually reach" with evidence. Stage-1 venue list is then chosen from the probe's output, and recorded in
`SOURCES.md` with the date it was measured.

Candidates: OKX · Coinbase · Kraken · Bybit · Deribit · FRED · DefiLlama · CoinMetrics community · Binance (expected 451).

## 4 · What v0.1 collects

| domain | supplier | fields | notes |
|---|---|---|---|
| price / structure | one spot venue + one perp venue | 1D/4H/1H klines | own EMA/SMA/ATR/ADX/RSI computed, not borrowed |
| derivatives | perp venue + Deribit | funding, OI, basis, IV, 25d skew | funding percentiles need own history → start accumulating on day 1 |
| macro | FRED | DGS10, DFII10, DTWEXBGS, VIXCLS, SP500 | free key, one env var |
| stablecoins | DefiLlama | total supply, 7d/30d change | free |
| on-chain | CoinMetrics community | CapRealUSD, CapMVRVCur, SOPR, AdrActCnt, IssTotUSD | free, lags ~1 day; label the lag |
| ETF netflow | none | — | `UNAVAILABLE — no free source`. Not synthesised. |
| liquidation heatmap | none | — | `UNAVAILABLE — paid source`. Not synthesised. |
| exchange netflow | none | — | `UNAVAILABLE — paid source`. Not synthesised. |

Three permanent gaps, printed as gaps. That is the price of independence, and it is cheaper than a subscription you
have not decided to buy.

## 5 · Store

SQLite, one file, append-only. Every row carries `ts_utc` (ISO, second precision) and `source`.

```
klines        venue, symbol, interval, ts_utc, o,h,l,c,v      PK(venue,symbol,interval,ts_utc)
funding       venue, symbol, ts_utc, rate_pct                  PK(venue,symbol,ts_utc)
open_interest venue, symbol, ts_utc, oi_btc, oi_usd            PK(venue,symbol,ts_utc)
macro         series_id, ts_utc, value                         PK(series_id,ts_utc)
stablecoin    asset, ts_utc, supply                            PK(asset,ts_utc)
onchain       metric, ts_utc, value                            PK(metric,ts_utc)
deribit       kind, ts_utc, payload_json                       PK(kind,ts_utc)
builds        ts_utc, pack_bytes, status, notes
```

Rules: never UPDATE a historical row; a corrected value is a new row with a later `ts_utc` and a note. Deletes are not
part of the design. The database is the asset — backed up on every build to a dated file, and the backup is part of the
repo's release artifacts, not the repo.

## 6 · What is computed, not borrowed

- **Indicators** from own klines: SMA/EMA (21/50/200), ATR14, ADX14, RSI14, realised vol 30d, range high/low.
- **Derivatives context** from own rows: funding 90-day percentile, OI change 24h/7d, basis.
- **Macro deltas** from FRED series directly: 10Y level and 5d change, real yield, DXY 5d change, BTC–SPX correlation
  computed from own price + SPX series.
- **On-chain** as supplied by CoinMetrics, with its lag stated. No derived "cycle score" — that would be an opinion.

Anything that needs history longer than the store holds is either backfilled explicitly (one dated backfill script,
recorded in `SOURCES.md`) or printed as `INSUFFICIENT HISTORY — n days in store, need N`. Never extrapolated.

## 7 · Pack

Same shape you already paste: prompt first, then sections, then COMPARABILITY, with one as-of stamp set to the oldest
input. Section names change to reflect the new suppliers:

```
1 CYCLE     · CoinMetrics · daily
2 STRUCTURE · own klines · 1D/4H
3 DERIVS    · own funding/OI + Deribit · 8h
4 MACRO     · FRED · daily
5 FLOWS     · DefiLlama · daily   (ETF/liquidations/netflow: UNAVAILABLE — reason)
6 COMPARABILITY
```

Prompt starts at **v2.0**: data provenance changed materially, so verdicts are not comparable with MONOCLE v1.x.

## 8 · Operations

- `install.sh` — venv, deps (stdlib + requests), `.env` template, cron/Task Scheduler snippet.
- `run.py --once` — one collect → compute → pack cycle. Idempotent.
- `run.py --serve` — small HTTP server for the VPS stage (not used on GitHub).
- `systemd/` units for the VPS stage, unused now but written now so the move is a copy, not a rewrite.
- Health: `run.py --check` prints source statuses, store sizes, last build, and fails if any supplier was skipped
  without being labelled.

## 9 · Acceptance for v0.1

1. `probe.py` output committed to `SOURCES.md` with a date.
2. `run.py --once` produces `pack.md` twice in a row, byte-identical when the suppliers have not changed.
3. A test asserts no `aikeluargalee-tech.github.io` string in the tree.
4. A test asserts every `UNAVAILABLE` line carries a reason.
5. The store survives a fresh clone + backfill and produces the same pack as the original store for the same inputs.
6. Pack renders on Pages with status chips and a copy button, as MONOCLE does.

## 10 · Migration

MONOCLE keeps running. HERMIT publishes beside it. When HERMIT has produced a pack on its own for **seven consecutive
days**, MONOCLE is retired — repo kept, page kept, declared frozen. Until then, neither is canonical, and the pack
carries its engine name so a paste is never ambiguous.

## 11 · Open, to be decided later

- VPS region and provider (needs a non-US IP for Binance, and for independence from GitHub's scheduler).
- Whether to buy one paid feed for ETF netflow — the only gap that materially changes the cycle read.
- Whether PAGE hosting moves from GitHub Pages to the VPS once it exists.
