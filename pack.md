prompt v2.0 · built 2026-12-02 03:00:36 UTC / 2026-12-02 11:00:36 SGT · DO NOT edit without bumping the version line above; packs from different prompt versions or different engines are not comparable.

# Analysis Instructions

## Self-directed, methodology-agnostic analysis

You independently determine how best to investigate, interpret and analyse the information below; no methodology, framework or sequence is prescribed. Use your own judgement on the supplied data. Standardise the data, never the thinking. The objective is prescribed; the thinking is yours.

- Work only from this pack. Do not fetch, browse or recall outside prices, flows or news; if something is missing, say so in section 7 rather than filling it.
- The eight sections below are the required output shape, not a method. Choose your own reasoning inside them.
- Respect the Flags: stale, partial or disputed data must lower your stated confidence.

## What to do with this snapshot

Produce an independent, intellectually honest, and sceptical assessment of Bitcoin's market conditions from the snapshot below (covering on-chain, price/market structure, derivatives, liquidity, and macro where available).
- Distinguish direct data observations from interpretations/hypotheses, and separate short-term, intermediate-term, and longer-term structure.
- Respect the timestamps and provisional bar status below; treat "-" or omitted feeds as unavailable (not zero).
- Prioritise evidence by relevance and reliability, examine cross-domain relationships and contradictions, consider alternative explanations, and state explicitly what material evidence is missing (exchange reserves, order flow, liquidation depth, anything the pack omits).
- Calibrate your confidence for major conclusions with supporting and weakening evidence, and do not force a trading recommendation.

Address: (1) what is actually happening, (2) what on-chain data suggests about investor behaviour/valuation, (3) what price structure reveals about the regime, (4) what derivatives positioning and liquidity/macro conditions suggest, (5) where domains confirm or contradict each other, (6) the most plausible explanation and credible alternatives, (7) missing evidence, and (8) calibrated confidence + regime outlook (short/intermediate/long-term).

Return exactly sections 1–8 in that order, no preamble, no summary before section 1, no restating these instructions.

---

# PACK · as of 2026-11-30 00:00:00 UTC / 2026-11-30 08:00:00 SGT (oldest input) · hermit v0.3 · COMPLETE

## SOURCES
- cycle 2026-12-01 00:00:00 UTC / 2026-12-01 08:00:00 SGT OK · structure 2026-12-02 02:00:00 UTC / 2026-12-02 10:00:00 SGT OK · derivs 2026-12-02 03:00:25 UTC / 2026-12-02 11:00:25 SGT OK · macro 2026-11-30 00:00:00 UTC / 2026-11-30 08:00:00 SGT OK · flows 2026-12-02 03:00:36 UTC / 2026-12-02 11:00:36 SGT OK

## FLAGS
- Any derived value says so in its own line; no derived value is presented as a measured series
- Three flow inputs (ETF netflow, exchange netflow, liquidation map) have no free source; they are gaps, not zeros

## 1 CYCLE · CoinMetrics · daily
- Price (CoinMetrics 1D): $59,596.64 · 30d -23.7%
- MVRV: 1.126 · 30d -21.4% · as of 2026-11-30
- Realised price: $52,900.26 (derived: 2026-11-30 close / MVRV — the realised-cap series itself is not in the free tier)
- Price / realised: 1.13x (same-day basis)
- Active addresses: 793,208 · 30d +31.2%
- Issuance to miners (USD): 26M · 30d -27.8%
- SOPR (CoinMetrics): UNAVAILABLE — the community tier rejects it (measured 2026-12-01); not approximated from other series
- SOPR (Blockhorizon ledger): none in store
- History in store: 401 daily rows (CoinMetrics lags ~1 day)

## 2 STRUCTURE · own klines · 1D/4H
- Last 1D close: $59,690.40 · bar 2026-12-01 00:00:00 UTC / 2026-12-01 08:00:00 SGT
- SMA50 / SMA200 / EMA21 (1D): $72,490.85 / $71,464.29 / $63,477.43
- Distance to SMA200: -16.48%
- ATR14 (1D): $2,825.75 · ADX14 (1D): 48.8 · RSI14 (1D): 28.4
- Realised vol 30d (1D closes): 45.5%
- 4H close $59,690.40 · ATR14 $1,068.63 · ADX14 15.6 · RSI14 47.2
- 4H range (20 bars): $57,873.00 – $61,500.00 · position 50%
- 1H close: $59,794.90 (last bar 2026-12-02 02:00:00 UTC / 2026-12-02 10:00:00 SGT)
- Convention: indicators use CLOSED UTC bars only; the forming day is excluded, so they will differ from feeds that include an unfinished bar

## 3 DERIVS · OKX + Deribit
- OKX funding (8h): +0.0074% · annualised +8.1%
- Funding percentile: INSUFFICIENT HISTORY — 5 samples in store, need 90
- OKX open interest: 33,044 BTC ($1.97B)
- Deribit ATM IV (11DEC26): 48.0% · wing IV spread (0.75x put − 1.25x call, not delta-based): +29.3 vol pts
- Deribit option OI: 374,119 contracts across all strikes
- Perp basis vs spot: -0.046% (perp $59,744.60)

## 4 MACRO · FRED · daily
- US 10Y yield %: 4.93 · 5d +0.20%
- US 10Y real yield %: 2.78 · 5d +0.36%
- Broad dollar index (DTWEXBGS — not DXY): 123.99 · 5d +0.37%
- VIX: 21.96 · 5d -17.51%
- S&P 500: 7,344.73 · 5d +6.29%
- BTC–SPX correlation (59d, own series): +0.75

## 5 FLOWS · DefiLlama · daily
- Stablecoin supply (pegged USD, DefiLlama): $281.72B · 7d UNAVAILABLE — needs 8 daily rows, store has 7 · 30d UNAVAILABLE — needs 31 daily rows, store has 7
- US spot ETF netflow: UNAVAILABLE — no free source (Farside blocks; providers paid). Not estimated from price.
- Exchange netflow: UNAVAILABLE — paid source only
- Liquidation heatmap: UNAVAILABLE — paid source only

## 6 COMPARABILITY
- Spot across venues: AGREE — spread 0.00% · same session · coinbase $59,693.77 @ 2026-12-02 03:00:25 UTC / 2026-12-02 11:00:25 SGT · kraken $59,696.10 @ 2026-12-02 03:00:25 UTC / 2026-12-02 11:00:25 SGT
- On-chain price vs venue spot: NOT COMPARABLE — CoinMetrics is a daily series lagging ~1 day; never read the difference as a premium.
- Funding: single venue (OKX) and single definition (8h %) — nothing to compare, do not annualise across venues.
