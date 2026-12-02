"""Section 1 (CYCLE) must quote SOPR with its own date and divide same-day inputs only.

    python tests/test_pack_sopr.py     (or: python -m unittest tests.test_pack_sopr -v)
"""
import pathlib
import sys
import time
import unittest
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pack
import store


def _day(ts):
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d")


def _store(price_rows, mvrv_rows, sopr=None):
    con = store.connect(":memory:")
    store.put_onchain(con, "PriceUSD", price_rows)
    store.put_onchain(con, "CapMVRVCur", mvrv_rows)
    for metric, rows in (sopr or {}).items():
        store.put_onchain(con, metric, rows)
    return con


def _lines(con):
    return pack.section_cycle(con)["lines"]


class TestSOPRLines(unittest.TestCase):
    def setUp(self):
        self.t = int(time.time()) - 3600

    def test_quotes_blockhorizon_with_its_own_completed_date(self):
        con = _store([(self.t, 59600.0)], [(self.t, 1.126)], {
            "sopr": [(self.t, 0.983), (self.t - 86400, 0.979)],
            "asopr": [(self.t, 0.9638)],
            "lts_sopr": [(self.t, 0.714)],
            "sts_sopr": [(self.t, 0.993)],
        })
        body = "\n".join(_lines(con))
        self.assertIn(f"completed {_day(self.t)}", body)
        self.assertIn("SOPR 0.9830", body)
        self.assertIn("LTS 0.714", body)
        self.assertIn("STS 0.993", body)
        self.assertIn("agent-supplied", body)
        self.assertIn("SOPR (CoinMetrics): UNAVAILABLE", body)
        self.assertNotIn("- SOPR: UNAVAILABLE", body)

    def test_absent_series_is_named_not_invented(self):
        con = _store([(self.t, 59600.0)], [(self.t, 1.126)])
        self.assertIn("SOPR (Blockhorizon ledger): none in store", "\n".join(_lines(con)))

    def test_stale_series_is_loud(self):
        old = int(time.time()) - 10 * 86400
        con = _store([(self.t, 59600.0)], [(self.t, 1.126)], {"sopr": [(old, 1.01)]})
        body = "\n".join(_lines(con))
        self.assertIn("STALE", body)
        self.assertIn(_day(old), body)
        self.assertIn("10 days old", body)

    def test_partial_series_marks_the_missing_one(self):
        con = _store([(self.t, 59600.0)], [(self.t, 1.126)], {"sopr": [(self.t, 0.983)]})
        body = "\n".join(_lines(con))
        self.assertIn("SOPR 0.9830", body)
        self.assertIn("LTS UNAVAILABLE", body)


class TestSameDayRealised(unittest.TestCase):
    def setUp(self):
        self.t = int(time.time()) - 3600

    def test_realised_uses_mvrv_day_close_not_the_newer_one(self):
        # price advanced a day past MVRV; dividing across days was the bug
        con = _store([(self.t - 86400, 100.0), (self.t + 86400, 110.0)],
                     [(self.t - 86400, 2.0)])
        body = "\n".join(_lines(con))
        self.assertIn("- Realised price: $50.00", body)      # 100 / 2.0, not 110 / 2.0
        self.assertNotIn("$55.00", body)
        self.assertIn(f"as of {_day(self.t - 86400)}", body)
        self.assertIn("(same-day basis)", body)

    def test_no_price_on_mvrv_day_is_insufficient_not_approximated(self):
        con = _store([(self.t, 110.0)], [(self.t - 3 * 86400, 2.0)])
        body = "\n".join(_lines(con))
        self.assertIn("INSUFFICIENT — no same-day price for MVRV", body)
        self.assertNotIn("Realised price: $", body)


if __name__ == "__main__":
    unittest.main()
