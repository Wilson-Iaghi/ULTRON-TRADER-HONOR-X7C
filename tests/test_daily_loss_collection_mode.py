"""Trava diária temporária de coleta: 100% da referência do dia."""
import os
import tempfile
import unittest

from ultron.ab_trading import (ABPortfolios, DAILY_LOSS_LIMIT,
                               DAILY_LOSS_MODE)
from ultron.risk_manager import size_position
from ultron.sentinel import check as sentinel_check

SIG = {"price": 100.0, "atr": 2.0, "score": 6, "buy": True}


def sizing(equity=50.0, risk=0.005):
    return size_position(equity, 100.0, 2.0, risk_fraction=risk,
                         fee=0.001, slippage=0.0005)


class DailyLossCollectionModeTests(unittest.TestCase):
    def test_constants_and_state_record_mode(self):
        self.assertEqual(DAILY_LOSS_LIMIT, 1.0)
        ab = ABPortfolios(day="2026-12-30")
        for name in ("A", "B"):
            wallet = ab.wallet(name)
            self.assertEqual(wallet["daily_loss_limit_fraction"], 1.0)
            self.assertEqual(wallet["daily_loss_mode"], DAILY_LOSS_MODE)
            self.assertEqual(wallet["daily_loss_reference"], 50.0)
            self.assertTrue(any(
                e.get("event_id") == "trava-diaria-coleta-100pct"
                for e in wallet["audit"]))
        summary = ab.summary()
        self.assertEqual(summary["A"]["daily_loss_limit_value"], 50.0)

    def test_loss_below_100pct_does_not_block_by_daily_lock(self):
        ab = ABPortfolios(day="2026-12-30")
        ab.state["wallets"]["A"]["cash"] = 0.01  # perda de 99,98%
        self.assertIsNone(ab.entry_block_reason("A", "BTCUSDT", 0.01))
        self.assertTrue(sentinel_check(SIG, 0.01, 50.0)["liberado"])

    def test_loss_equal_or_greater_than_100pct_blocks(self):
        ab = ABPortfolios(day="2026-12-30")
        for equity in (0.0, -1.0):
            self.assertEqual(
                ab.entry_block_reason("A", "BTCUSDT", equity),
                "perda_diaria")
            result = sentinel_check(SIG, equity, 50.0)
            self.assertFalse(result["liberado"])
            self.assertEqual(result["motivo"], "trava_perda_diaria")
        ab.state["wallets"]["A"]["cash"] = 0.0
        pos, outcome = ab.open_position("A", "BTCUSDT", sizing(equity=40.0), 6,
                                        candle_id=1)
        self.assertIsNone(pos)
        self.assertEqual(outcome, "perda_diaria")
        self.assertEqual(ab.wallet("A")["cash"], 0.0)

    def test_day_roll_and_restart_preserve_reference(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "ab.json")
            ab = ABPortfolios(path=path, day="2026-12-30")
            ab.state["wallets"]["A"]["cash"] = 40.0
            ab.flush()
            reopened = ABPortfolios(path=path, day="2026-12-30")
            self.assertEqual(
                reopened.wallet("A")["daily_loss_reference"], 50.0)
            self.assertIsNone(
                reopened.entry_block_reason("A", "BTCUSDT", 40.0))
            reopened.roll_day("2026-12-31")
            self.assertEqual(reopened.wallet("A")["day"], "2026-12-31")
            self.assertEqual(
                reopened.wallet("A")["daily_loss_reference"], 40.0)
            again = ABPortfolios(path=path, day="2026-12-31")
            self.assertEqual(
                again.wallet("A")["daily_loss_reference"], 40.0)

    def test_other_locks_still_block(self):
        ab = ABPortfolios(day="2026-12-30")
        ab.state["wallets"]["A"]["cash"] = 40.0  # perda diária de 20%
        pos, outcome = ab.open_position("A", "BTCUSDT", sizing(equity=40.0), 6,
                                        candle_id=1)
        self.assertIsNotNone(pos, outcome)
        pos, outcome = ab.open_position("A", "BTCUSDT", sizing(equity=40.0), 6,
                                        candle_id=2)
        self.assertIsNone(pos)
        self.assertEqual(outcome, "duplicado")
        inflated = sizing()
        inflated["estimated_loss_at_stop"] = 4.9
        inflated["risk_budget"] = 5.0
        pos, outcome = ab.open_position("A", "ETHUSDT", inflated, 6,
                                        candle_id=3)
        self.assertIsNone(pos)
        self.assertEqual(outcome, "risco_por_operacao")
        self.assertFalse(sentinel_check(
            dict(SIG, atr=100.0), 40.0, 50.0)["liberado"])


if __name__ == "__main__":
    unittest.main()
