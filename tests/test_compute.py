"""Golden tests for Wilder smoothing in compute.py and CARRIED/PARTIAL semantics in pack.py.

    python tests/test_compute.py     (or: python -m unittest tests/test_compute.py -v)
"""
import pathlib
import sys
import time
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import compute
import pack
import store


def _synthetic_bars(count=36):
    """Deterministic OHLC series [(ts, o, h, l, c)] with mixed regimes and ranges."""
    bars = []
    base = 100.0
    for i in range(count):
        delta = ((i * 7) % 11) - 5.0 + (0.6 if i < 20 else -0.8)
        o = round(base, 4)
        c = round(base + delta, 4)
        wick_up = round(1.5 + (i % 4) * 0.75, 4)
        wick_dn = round(1.25 + ((i + 2) % 3) * 0.8, 4)
        h = round(max(o, c) + wick_up, 4)
        l = round(min(o, c) - wick_dn, 4)
        bars.append((1700000000 + i * 86400, o, h, l, c))
        base = c
    return bars


def _fresh_memory_store(now_ts):
    """Build an in-memory store with fresh rows across all five HERMIT sections."""
    con = store.connect(":memory:")
    t = int(now_ts) - 1800

    # 1. cycle
    store.put_onchain(con, "PriceUSD", [(t - 86400, 95000.0), (t, 96000.0)])
    store.put_onchain(con, "CapMVRVCur", [(t - 86400, 2.0), (t, 2.1)])

    # 2. structure (1Dutc >= 29 bars, 4H >= 20 bars, 1H)
    d1_bars = [
        (t - (35 - i) * 86400, b[1] + 95000.0, b[2] + 95000.0, b[3] + 95000.0, b[4] + 95000.0, 10.0)
        for i, b in enumerate(_synthetic_bars(36))
    ]
    h4_bars = [
        (t - (24 - i) * 14400, 96000.0, 96200.0, 95800.0, 96100.0, 5.0)
        for i in range(25)
    ]
    h1_bars = [(t, 96050.0, 96150.0, 95950.0, 96100.0, 1.0)]
    store.put_klines(con, "okx", "BTC-USDT", "1Dutc", d1_bars)
    store.put_klines(con, "okx", "BTC-USDT", "4H", h4_bars)
    store.put_klines(con, "okx", "BTC-USDT", "1H", h1_bars)
    store.put_klines(con, "okx", "BTC-USDT", "spot", [(t, 96100.0, 96100.0, 96100.0, 96100.0, 0.0)])
    store.put_klines(con, "coinbase", "BTC-USD", "spot", [(t, 96110.0, 96110.0, 96110.0, 96110.0, 0.0)])

    # 3. derivs
    store.put_funding(con, "okx", "BTC-USDT-SWAP", t, 0.01)
    store.put_oi(con, "okx", "BTC-USDT-SWAP", t, 25000.0, 2.4e9)

    # 4. macro
    for sid, val in (("DGS10", 4.2), ("DFII10", 1.9), ("DTWEXBGS", 125.0), ("VIXCLS", 14.5), ("SP500", 6000.0)):
        store.put_macro(con, sid, [(t - 86400, val - 0.1), (t, val)])

    # 5. flows
    store.put_stablecoin(con, "USDT+USDC+DAI+others", t, 1.9e11)
    return con


class TestComputeWilder(unittest.TestCase):
    def test_wilder_golden_values(self):
        # Independently hand-verified Wilder recurrence over _synthetic_bars(36) with n=14:
        #   RSI14 = 39.33459198 -> 39.33
        #   ATR14 = 7.51165805  -> 7.51
        #   ADX14 = 24.23777222 -> 24.24
        bars = _synthetic_bars(36)
        closes = [b[4] for b in bars]

        rsi_val = compute.rsi(closes, 14)
        atr_val = compute.atr(bars, 14)
        adx_val = compute.adx(bars, 14)

        self.assertIsInstance(rsi_val, float)
        self.assertIsInstance(atr_val, float)
        self.assertIsInstance(adx_val, float)

        self.assertAlmostEqual(rsi_val, 39.33459198, places=6)
        self.assertAlmostEqual(atr_val, 7.51165805, places=6)
        self.assertAlmostEqual(adx_val, 24.23777222, places=6)

        self.assertEqual(round(rsi_val, 2), 39.33)
        self.assertEqual(round(atr_val, 2), 7.51)
        self.assertEqual(round(adx_val, 2), 24.24)

    def test_insufficient_history_returns_none(self):
        bars = _synthetic_bars(36)
        closes = [b[4] for b in bars]

        self.assertIsNone(compute.rsi(closes[:14], 14))
        self.assertIsNotNone(compute.rsi(closes[:15], 14))

        self.assertIsNone(compute.atr(bars[:14], 14))
        self.assertIsNotNone(compute.atr(bars[:15], 14))

        self.assertIsNone(compute.adx(bars[:28], 14))
        self.assertIsNotNone(compute.adx(bars[:29], 14))

    def test_flat_bars_do_not_crash_or_drop_dx(self):
        # 15 identical bars in the middle create tr=0 / directional zeros; ADX must still smooth cleanly.
        bars = _synthetic_bars(36)
        flat_close = bars[14][4]
        flat = [(1700000000 + (15 + i) * 86400, flat_close, flat_close, flat_close, flat_close) for i in range(15)]
        tail = [(1700000000 + (30 + i) * 86400, b[1], b[2], b[3], b[4]) for i, b in enumerate(_synthetic_bars(10))]
        combined = bars[:15] + flat + tail

        adx_val = compute.adx(combined, 14)
        self.assertIsInstance(adx_val, float)
        self.assertGreaterEqual(adx_val, 0.0)
        self.assertLessEqual(adx_val, 100.0)

        # Completely flat closes produce neutral 50.0 RSI (zero gain and zero loss)
        self.assertEqual(compute.rsi([100.0] * 20, 14), 50.0)


class TestPackCarriedAndBadge(unittest.TestCase):
    def test_complete_vs_carried_partial(self):
        now_ts = time.time()
        con = _fresh_memory_store(now_ts)
        try:
            all_ok = {
                "coinmetrics": {"ok": True, "stamp": int(now_ts), "rows": 2, "note": "ok", "extra": None},
                "1D": {"ok": True, "stamp": int(now_ts), "rows": 36, "note": "ok", "extra": None},
                "4H": {"ok": True, "stamp": int(now_ts), "rows": 25, "note": "ok", "extra": None},
                "1H": {"ok": True, "stamp": int(now_ts), "rows": 1, "note": "ok", "extra": None},
                "okx-derivs": {"ok": True, "stamp": int(now_ts), "rows": 1, "note": "ok", "extra": {"basis_pct": 0.05, "perp": 96150.0}},
                "deribit-options": {"ok": True, "stamp": int(now_ts), "rows": 1, "note": "ok", "extra": {"expiry": "26DEC26", "atm_iv": 55.0, "skew25": -2.0, "oi_contracts": 10000}},
                "fred": {"ok": True, "stamp": int(now_ts), "rows": 2, "note": "ok", "extra": None},
                "defillama": {"ok": True, "stamp": int(now_ts), "rows": 1, "note": "ok", "extra": None},
            }
            md_ok, meta_ok = pack.build(con, all_ok)
            self.assertEqual(meta_ok["pack_version"], "hermit v0.2")
            self.assertTrue(meta_ok["complete"])
            self.assertIn("hermit v0.2 · COMPLETE", md_ok.splitlines()[0])
            for sec in meta_ok["sections"]:
                self.assertEqual(sec["status"], "OK")
                self.assertTrue(sec["fetched_this_run"])
                self.assertIsNotNone(sec["fetched_at"])

            # Simulate FRED collector failing while DB still holds fresh stored rows -> CARRIED + PARTIAL
            fred_fail = dict(all_ok)
            fred_fail["fred"] = {"ok": False, "stamp": None, "rows": 0, "note": "no FRED_API_KEY set", "extra": None}
            md_part, meta_part = pack.build(con, fred_fail)
            self.assertFalse(meta_part["complete"])
            self.assertIn("hermit v0.2 · PARTIAL", md_part.splitlines()[0])

            by_id = {s["id"]: s for s in meta_part["sections"]}
            self.assertEqual(by_id["macro"]["status"], "CARRIED")
            self.assertFalse(by_id["macro"]["fetched_this_run"])
            self.assertIsNone(by_id["macro"]["fetched_at"])

            flags_block = "\n".join(meta_part["flags"])
            self.assertIn("macro: CARRIED", flags_block)
            self.assertIn("no FRED_API_KEY set", flags_block)
        finally:
            con.close()

    def test_stale_section_forces_partial(self):
        now_ts = time.time()
        con = _fresh_memory_store(now_ts)
        try:
            # Overwrite macro with only a 200h-old row (tolerance is 96h -> STALE)
            con.execute("DELETE FROM macro")
            old_ts = int(now_ts) - 200 * 3600
            for sid, val in (("DGS10", 4.2), ("DFII10", 1.9), ("DTWEXBGS", 125.0), ("VIXCLS", 14.5), ("SP500", 6000.0)):
                store.put_macro(con, sid, [(old_ts - 86400, val - 0.1), (old_ts, val)])

            extras = {
                "coinmetrics": {"ok": True, "stamp": int(now_ts), "rows": 2, "note": "ok", "extra": None},
                "1D": {"ok": True, "stamp": int(now_ts), "rows": 36, "note": "ok", "extra": None},
                "4H": {"ok": True, "stamp": int(now_ts), "rows": 25, "note": "ok", "extra": None},
                "1H": {"ok": True, "stamp": int(now_ts), "rows": 1, "note": "ok", "extra": None},
                "okx-derivs": {"ok": True, "stamp": int(now_ts), "rows": 1, "note": "ok", "extra": {"basis_pct": 0.05, "perp": 96150.0}},
                "deribit-options": {"ok": True, "stamp": int(now_ts), "rows": 1, "note": "ok", "extra": {"expiry": "26DEC26", "atm_iv": 55.0, "skew25": -2.0, "oi_contracts": 10000}},
                "fred": {"ok": False, "stamp": None, "rows": 0, "note": "no FRED_API_KEY set", "extra": None},
                "defillama": {"ok": True, "stamp": int(now_ts), "rows": 1, "note": "ok", "extra": None},
            }
            md_stale, meta_stale = pack.build(con, extras)
            self.assertFalse(meta_stale["complete"])
            self.assertIn("PARTIAL", md_stale.splitlines()[0])
            by_id = {s["id"]: s for s in meta_stale["sections"]}
            self.assertEqual(by_id["macro"]["status"], "STALE")
        finally:
            con.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
