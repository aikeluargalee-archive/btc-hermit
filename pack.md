prompt v2.0 · built 2026-12-01 11:55:54 UTC / 2026-12-01 19:55:54 SGT · DO NOT edit without bumping the version line above; packs from different prompt versions or different engines are not comparable.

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

# PACK · as of 2026-11-30 00:00:00 UTC / 2026-11-30 08:00:00 SGT (oldest input) · hermit v0.1 · PARTIAL

## SOURCES
- cycle 2026-11-30 00:00:00 UTC / 2026-11-30 08:00:00 SGT OK · structure 2026-12-01 10:00:00 UTC / 2026-12-01 18:00:00 SGT OK · derivs 2026-12-01 16:00:00 UTC / 2026-12-02 00:00:00 SGT OK · macro unstamped · flows 2026-12-01 11:55:53 UTC / 2026-12-01 19:55:53 SGT OK

## FLAGS
- macro: no data — see section
- Derived values are labelled MODELLED; no derived value is presented as a measured series
- Three flow inputs (ETF netflow, exchange netflow, liquidation map) have no free source; they are gaps, not zeros

## 1 CYCLE · CoinMetrics · daily
[S] - Price (CoinMetrics 1D): $59,584.42 · 30d -23.0%
[S] - MVRV: 1.126 · 30d -21.4%
[M] - Realised price: $52,900.26 (MODELLED = price / MVRV; realised-cap series is not in the free tier)
[C] - Price / realised: 1.13x
[S] - Active addresses: 713,813 · 30d +21.2%
[S] - Issuance to miners (USD): 24M · 30d -33.5%
[S] - SOPR: UNAVAILABLE — the community tier rejects SOPR (measured 2026-12-01); not approximated from other series
[S] - History in store: 400 daily rows (CoinMetrics lags ~1 day)

## 2 STRUCTURE · own klines · 1D/4H
[C] - Last 1D close: $59,616.00 · bar 2026-11-30 00:00:00 UTC / 2026-11-30 08:00:00 SGT
[C] - SMA50 / SMA200 / EMA21 (1D): $72,934.11 / $71,561.42 / $63,856.14
[C] - Distance to SMA200: -16.69%
[C] - ATR14 (1D): $3,094.09 · ADX14 (1D): 61.1 · RSI14 (1D): 29.4
[C] - Realised vol 30d (1D closes): 45.9%
[C] - 4H close $60,697.20 · ATR14 $1,122.18 · ADX14 19.0 · RSI14 58.6
[C] - 4H range (20 bars): $57,873.00 – $60,999.20 · position 90%
[C] - 1H close: $61,301.40 (last bar 2026-12-01 10:00:00 UTC / 2026-12-01 18:00:00 SGT)
[C] - Convention: indicators use CLOSED UTC bars only; the forming day is excluded, so they will differ from feeds that include an unfinished bar

## 3 DERIVS · OKX + Deribit
[S] - OKX funding (8h): +0.0067% · annualised +7.3%
[S] - Funding percentile: INSUFFICIENT HISTORY — 1 samples in store, need 90
[S] - OKX open interest: 34,677 BTC ($2.12B)
[S] - Deribit ATM IV (11DEC26): 49.0% · wing IV spread (0.75x put − 1.25x call, not delta-based): +36.3 vol pts
[S] - Deribit option OI: 362,451 contracts across all strikes
[C] - Perp basis vs spot: -0.029% (perp $61,238.30)

## 4 MACRO · FRED · daily
[S] - UNAVAILABLE — no FRED_API_KEY set — macro unavailable by design
[S] - No macro proxy is substituted. Without FRED the pack cannot speak to rates or the dollar.

## 5 FLOWS · DefiLlama · daily
[S] - Stablecoin supply (pegged USD, DefiLlama): $280.98B · 7d UNAVAILABLE — needs 8 daily rows, store has 6 · 30d UNAVAILABLE — needs 31 daily rows, store has 6
[S] - US spot ETF netflow: UNAVAILABLE — no free source (Farside blocks; providers paid). Not estimated from price.
[S] - Exchange netflow: UNAVAILABLE — paid source only
[S] - Liquidation heatmap: UNAVAILABLE — paid source only

## 6 COMPARABILITY
[C] - Spot across venues: AGREE — spread 0.00% · same session · coinbase $61,187.01 @ 2026-12-01 11:55:50 UTC / 2026-12-01 19:55:50 SGT · kraken $61,187.80 @ 2026-12-01 11:55:50 UTC / 2026-12-01 19:55:50 SGT
[C] - On-chain price vs venue spot: NOT COMPARABLE — CoinMetrics is a daily series lagging ~1 day; never read the difference as a premium.
[C] - Funding: single venue (OKX) and single definition (8h %) — nothing to compare, do not annualise across venues.
