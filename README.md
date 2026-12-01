# HERMIT

A self-reliant BTC data engine. It fetches its own data, keeps its own history, computes its own metrics, and
publishes one pack for pasting into an AI.

**It depends on no other repository of ours.** That rule is enforced by a test, not by good intentions:
`tests/test_rules.py` fails the build if the string `aikeluargalee-tech.github.io` appears in the code.

```
prompt.md    the analysis prompt, versioned on line 1 (v2.0 — new engine, new era)
sources.py   one collector per supplier, each returns a result instead of raising
store.py     append-only SQLite — the database is the asset
compute.py   indicators computed from our own bars
pack.py      the six sections, flags and comparability
run.py       --once · --check · --probe
probe.py     asks every candidate endpoint what it actually returns from this host
SOURCES.md   the probe result, with the date it was measured
```

## Run it

```bash
python run.py --once     # collect → store → pack.md + pack.json
python run.py --check    # rule test, store sizes, last build
python probe.py          # what can this host reach?
```

No dependencies outside the standard library. Python 3.11+.

## Provenance tags

Every line in the pack carries one:

- `[S]` **supplied** by a venue or provider (CoinMetrics MVRV, FRED yields, OKX funding)
- `[C]` **computed** here from supplied series (SMA/EMA/ATR/ADX/RSI, percentiles, basis, correlation)
- `[M]` **modelled** — arithmetic on supplied values where the source series is unavailable (realised price)

A reviewer can audit what is ours and what is borrowed without reading the code.

## What it will not do

- No opinions, probabilities or verdicts. The AI you paste into decides.
- No estimated fill-ins. Missing data prints `UNAVAILABLE — <reason>` or `INSUFFICIENT HISTORY — n of N`.
- No cross-source averaging. Prices are only compared when sampled in the same session; otherwise `NOT COMPARABLE`.
- No writes upstream. Read-only against every supplier.

## Freshness

Per-section tolerances: structure 3h · derivs 2h · flows 48h · cycle 60h (CoinMetrics lags a day) · macro 96h.
A section outside tolerance makes the pack `PARTIAL` — the badge never flatters the data.

## Known gaps

ETF netflow, exchange netflow and liquidation data have no free source. They are printed as gaps. That is the price
of not depending on anyone, and it is cheaper than a subscription nobody has decided to buy.
