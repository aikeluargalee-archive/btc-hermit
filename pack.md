prompt v2.0 · built 2026-12-01 12:14:39 UTC / 2026-12-01 20:14:39 SGT · DO NOT edit without bumping the version line above; packs from different prompt versions or different engines are not comparable.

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

# PACK · as of 2026-11-30 00:00:00 UTC / 2026-11-30 08:00:00 SGT (oldest input) · hermit v0.1 · COMPLETE

## SOURCES
- cycle 2026-11-30 00:00:00 UTC / 2026-11-30 08:00:00 SGT OK · structure 2026-12-01 11:00:00 UTC / 2026-12-01 19:00:00 SGT OK · derivs 2026-12-01 12:14:33 UTC / 2026-12-01 20:14:33 SGT OK · macro 2026-11-30 00:00:00 UTC / 2026-11-30 08:00:00 SGT OK · flows 2026-12-01 12:14:38 UTC / 2026-12-01 20:14:38 SGT OK

## FLAGS
- Any derived value says so in its own line; no derived value is presented as a measured series
- Three flow inputs (ETF netflow, exchange netflow, liquidation map) have no free source; they are gaps, not zeros

## 1 CYCLE · CoinMetrics · daily
- Price (CoinMetrics 1D): $59,584.42 · 30d -23.0%
- MVRV: 1.126 · 30d -21.4%
- Realised price: $52,900.26 (derived: price / MVRV — the realised-cap series itself is not in the free tier)
- Price / realised: 1.13x
- Active addresses: 713,813 · 30d +21.2%
- Issuance to miners (USD): 24M · 30d -33.5%
- SOPR: UNAVAILABLE — the community tier rejects SOPR (measured 2026-12-01); not approximated from other series
- History in store: 400 daily rows (CoinMetrics lags ~1 day)

## 2 STRUCTURE · own klines · 1D/4H
- Last 1D close: $59,539.50 · bar 2026-11-30 00:00:00 UTC / 2026-11-30 08:00:00 SGT
- SMA50 / SMA200 / EMA21 (1D): $72,753.30 / $71,476.10 / $63,698.87
- Distance to SMA200: -16.70%
- ATR14 (1D): $3,087.34 · ADX14 (1D): 60.6 · RSI14 (1D): 29.5
- Realised vol 30d (1D closes): 53.2%
- 4H close $61,155.90 · ATR14 $1,165.86 · ADX14 17.9 · RSI14 61.9
- 4H range (20 bars): $57,756.50 – $61,457.40 · position 92%
- 1H close: $61,153.93 (last bar 2026-12-01 11:00:00 UTC / 2026-12-01 19:00:00 SGT)
- Convention: indicators use CLOSED UTC bars only; the forming day is excluded, so they will differ from feeds that include an unfinished bar

## 3 DERIVS · OKX + Deribit
- OKX funding (8h): +0.0077% · annualised +8.4%
- Funding percentile: INSUFFICIENT HISTORY — 2 samples in store, need 90
- OKX open interest: 34,737 BTC ($2.13B)
- Deribit ATM IV (11DEC26): 49.1% · wing IV spread (0.75x put − 1.25x call, not delta-based): +37.0 vol pts
- Deribit option OI: 362,461 contracts across all strikes
- Perp basis vs spot: -0.042% (perp $61,274.70)

## 4 MACRO · FRED · daily
- US 10Y yield %: 4.94 · 5d -1.98%
- US 10Y real yield %: 2.79 · 5d -3.12%
- Broad dollar index (DTWEXBGS — not DXY): 123.99 · 5d +0.37%
- VIX: 23.81 · 5d -33.66%
- S&P 500: 7,344.73 · 5d +6.29%
- BTC–SPX correlation (59d, own series): +0.78

## 5 FLOWS · DefiLlama · daily
- Stablecoin supply (pegged USD, DefiLlama): $280.95B · 7d UNAVAILABLE — needs 8 daily rows, store has 3 · 30d UNAVAILABLE — needs 31 daily rows, store has 3
- US spot ETF netflow: UNAVAILABLE — no free source (Farside blocks; providers paid). Not estimated from price.
- Exchange netflow: UNAVAILABLE — paid source only
- Liquidation heatmap: UNAVAILABLE — paid source only

## 6 COMPARABILITY
- Spot across venues: AGREE — spread 0.00% · same session · coinbase $61,230.47 @ 2026-12-01 12:14:32 UTC / 2026-12-01 20:14:32 SGT · kraken $61,230.80 @ 2026-12-01 12:14:33 UTC / 2026-12-01 20:14:33 SGT
- On-chain price vs venue spot: NOT COMPARABLE — CoinMetrics is a daily series lagging ~1 day; never read the difference as a premium.
- Funding: single venue (OKX) and single definition (8h %) — nothing to compare, do not annualise across venues.
