# HERMIT — specification

A self-reliant BTC data engine. It collects its own data, keeps its own history, computes its own metrics, and
publishes one pack. It depends on no other aikeluargalee-tech repository, and on no page we own.

**Status: v0.3 built and live** — `https://aikeluargalee-tech.github.io/btc-hermit/` · repo `btc-hermit` · this document
now describes what exists, with the measured facts that shaped it. Sections marked **not built** are deferred, not
forgotten.

---

## 1 · The one rule

**HERMIT makes no HTTP request to any `aikeluargalee-tech.github.io` URL, and reads no artifact produced by another of
our repos.** Third-party data APIs are its suppliers; our other repos are not.

Enforced by `tests/test_rules.py::test_no_own_artifacts`, which fails the build if the string appears in any `.py`,
`.yml`, `.html` file. The forbidden host is assembled from parts in the checker so the checker does not flag itself.

## 2 · Non-goals

- Not a desk. No opinions, no probabilities, no verdicts.
- Not a backtester.
- Not a replacement for the AI you paste into — it feeds it.
- No writes upstream. Read-only against every supplier.

## 3 · Hosting

Stage 1: **GitHub Actions**, hourly at `:11`, plus manual dispatch. Stage 2 (VPS) is deferred; nothing in the code
assumes GitHub, but the scheduler does.

Measured consequences, 2026-12-01, from `probe.py` on both hosts (recorded in `SOURCES.md`):

| fact | measured |
|---|---|
| Binance klines | **451** on GitHub runners (US) — excluded by design |
| Bybit | 403 from both hosts (CloudFront block) — excluded |
| OKX, Coinbase, Kraken, Deribit, DefiLlama | 200 on both — used |
| CoinMetrics community | 200 for a subset; **403 for `SOPR` and `CapRealUSD`** |
| FRED | 400 without a key — needs `FRED_API_KEY` |

GitHub throttles cron on quiet repos. HERMIT does not fight that: it labels staleness and degrades to `PARTIAL`.

## 4 · What v0.1 collects

| domain | supplier | fields |
|---|---|---|
| price / structure | OKX (`1Dutc`, `4H`, `1H`, confirmed bars only) | klines; failover to Coinbase (1D, 1H) and Kraken (4H) |
| cross-check | Coinbase, Kraken | spot tickers, same-session comparison |
| derivatives | OKX + Deribit | funding, open interest, perp basis, ATM IV, wing IV spread, option OI |
| macro | FRED | `DGS10`, `DFII10`, `DTWEXBGS`, `VIXCLS`, `SP500` |
| stablecoins | DefiLlama | total pegged-USD supply, accumulating |
| on-chain | CoinMetrics community | `CapMVRVCur`, `CapMrktCurUSD`, `PriceUSD`, `AdrActCnt`, `IssTotUSD` |
| ETF netflow | none | `UNAVAILABLE — no free source`. Not synthesised. |
| exchange netflow | none | `UNAVAILABLE — paid source only` |
| liquidation heatmap | none | `UNAVAILABLE — paid source only` |
| SOPR, realised cap | refused by free tier | `UNAVAILABLE`; realised price is **derived** as price ÷ MVRV and labelled |

Three permanent gaps, printed as gaps. That is the price of independence.

**Failover is tested, not hoped for:** `HERMIT_FORCE_FAIL=okx python run.py --once` routes 1D/1H to Coinbase and 4H to
Kraken and still publishes. Failover venues drop their unfinished candle — Coinbase and Kraken always return one, and an
unclosed bar in ATR or RSI is the exact silent error this project exists to avoid.

## 5 · Store

SQLite, one file (`hermit.db`), committed each build. Append-only. Times are Unix seconds (UTC).

```
klines         venue, symbol, interval, ts, o, h, l, c, v     PK(venue,symbol,interval,ts)
funding        venue, symbol, ts, rate_pct                    PK(venue,symbol,ts)
open_interest  venue, symbol, ts, oi_btc, oi_usd              PK(venue,symbol,ts)
macro          series_id, ts, value                           PK(series_id,ts)
stablecoin     asset, ts, supply_usd                          PK(asset,ts)
onchain        metric, ts, value                              PK(metric,ts)
builds         ts, status, pack_bytes, notes                  PK(ts)
```

Rules: no UPDATE of a historical row; a correction is a new row with a later `ts`. A row stamped in the future is a bug,
not a prediction — `test_no_future_stamps` fails the build on one (this caught OKX's `fundingTime`, which is the *next*
settlement and produced a negative age).

## 6 · What is computed here

- **Indicators** from own bars: SMA50, SMA200, EMA21, ATR14 (Wilder), ADX14 (Wilder), RSI14 (Wilder), realised vol 30d, 20-bar range.
  - **v0.2 note (2026-12-01):** `ATR14`, `ADX14`, and `RSI14` moved from SMA-variants (`v0.1`) to true Wilder (RMA)
    smoothing across the series (`ADX_0 = mean(DX_1..DX_n)`, `ADX_t = (ADX_{t-1} * (n - 1) + DX_t) / n`). Old `v0.1`
    packs are **not comparable** with `v0.2+` packs on ADX14, RSI14, or ATR14.
  - **v0.3 note (2026-12-02):** realised price is now `same-day close / MVRV`. The CoinMetrics feeds land a day
    apart, so the old `latest price / latest MVRV` divided across days ($52,911 vs $52,900 on a matched day). When
    MVRV's day has no price row the line reads `INSUFFICIENT` instead of approximating. Old packs are not
    comparable with `v0.3+` on realised price and price/realised only.
- **SOPR**: CoinMetrics' community tier rejects SOPR, so the pack prints that gap and then quotes a second ledger:
  `sopr`, `asopr`, `lts_sopr`, `sts_sopr` from the `onchain` table, written by an external daily collector
  (Blockhorizon's free charts, one completed UTC day per row). Those rows are agent-supplied: they carry their own
  completed date, they never set `fetched_this_run`, and they never change the COMPLETE/PARTIAL badge. A newest row
  older than 3 days prints `STALE`, and an empty series prints `none in store`.
- **Derivatives context**: funding annualised and its percentile once 90 samples exist, OI 24h change, perp basis.
- **Macro**: 5-day changes; BTC–SPX correlation computed from own price and SPX series; broad dollar labelled
  `DTWEXBGS — not DXY` because the two indices differ by ~20 points and would otherwise read as a false conflict.
- **Convention**: indicators use **closed UTC bars only**. The forming day is excluded, which is why HERMIT's 1D RSI
  (29.4) differs from a feed that includes an unfinished candle (35.3). Stated in the pack so a reviewer can explain the
  gap rather than suspect a fault.

Anything needing more history than the store holds prints `INSUFFICIENT HISTORY — n samples, need N`. Never
extrapolated, never backfilled silently.

## 7 · Pack

Prompt first, then five data sections, then comparability, one as-of stamp set to the **oldest** input.

```
1 CYCLE     · CoinMetrics · daily
2 STRUCTURE · own klines · 1D/4H
3 DERIVS    · OKX + Deribit
4 MACRO     · FRED · daily
5 FLOWS     · DefiLlama · daily   (three gaps named, not zeroed)
6 COMPARABILITY
```

Prompt is **v2.0**: new engine, new provenance, so verdicts are not comparable with MONOCLE v1.x.

Comparability rules: spot across venues only when sampled within 30 minutes (`AGREE`/`CONFLICT`); on-chain daily price
never compared against intraday spot; funding never compared across venues. Per-section statuses are `OK`, `CARRIED`
(collector failed this run while stored rows remain inside freshness tolerance), `STALE`, or `MISSING`, alongside
`fetched_this_run` and `fetched_at` in `pack.json`. Badge reads `COMPLETE` only when **every** section is `OK` (never
`CARRIED`, `STALE`, or `MISSING`); otherwise it reads `PARTIAL` and `FLAGS` names every carried or stale section with
its collector error note verbatim — a stale or unfetched feed under a `COMPLETE` badge is the quiet lie this project
exists to prevent.

## 8 · Operations

| file | role |
|---|---|
| `sources.py` | collectors, one function per supplier, plus failover (note: the spec's original `collect/` became `sources.py`) |
| `store.py` | append-only SQLite |
| `compute.py` | indicators from stored bars |
| `pack.py` | sections, flags, comparability |
| `run.py` | `--once` · `--check` · `--probe` |
| `probe.py` | what the host can actually reach |
| `tests/test_rules.py` | six rules, run in CI before the commit step |
| `PROMPT2-plan.md` | the second prompt: preparation, conditional triggers, traceability |

**Not built:** `install.sh`, `run.py --serve`, `systemd/` units — all belong to the VPS stage and are written then, not
now, so there is no dead scaffolding to maintain.

## 9 · Acceptance — state at v0.1

| criterion | state |
|---|---|
| probe output recorded with a date | **met** — `SOURCES.md`, 2026-12-01, both hosts |
| two builds with unchanged inputs are identical | **met** — `test_pack_deterministic` (body, not the build stamp) |
| test forbids our own published hosts | **met** |
| every `UNAVAILABLE` states a reason | **met** |
| fresh clone + backfill reproduces the pack | **not met** — the store is committed, so this path is untested |
| page renders with chips and copy | **met** — Pages, verified live |

## 10 · Migration to canonical

`PARALLEL.md` is the clock. MONOCLE keeps publishing until HERMIT has seven consecutive days and: no `UNAVAILABLE` in
CYCLE/STRUCTURE/DERIVS/MACRO, no rule failure, and at least one day where a supplier failed and the pack still
published correctly. Then MONOCLE is frozen — repo and page kept, README marked.

## 11 · Open

- **VPS** (region non-US, for Binance and for independence from GitHub's scheduler).
- **One paid feed** for ETF netflow — the only gap that materially changes a cycle read.
- **Page hosting** moves with the VPS, or stays on Pages as a static host.
