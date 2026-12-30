import os
import tempfile
import unittest

from ultron.ab_trading import ABPortfolios, format_ab, scaled_risk_fraction
from ultron.risk_manager import size_position


def sizing(equity=50.0, risk=0.005, price=100.0, atr=2.0):
    return size_position(equity, price, atr, risk_fraction=risk,
                         fee=0.001, slippage=0.0005)


class ABTests(unittest.TestCase):
    def test_scaled_risk_proportional_capped(self):
        self.assertAlmostEqual(scaled_risk_fraction("A", 6), 0.005)
        self.assertAlmostEqual(scaled_risk_fraction("A", 3), 0.0025)
        self.assertAlmostEqual(scaled_risk_fraction("B", 6), 0.02)
        self.assertAlmostEqual(scaled_risk_fraction("B", 99), 0.02)

    def test_ten_positions_and_eleventh_blocked(self):
        ab = ABPortfolios()
        for i in range(10):
            pos, outcome = ab.open_position(
                "A", f"SYM{i}USDT", sizing(risk=0.001), score=6,
                candle_id=i)
            self.assertIsNotNone(pos, outcome)
        pos, outcome = ab.open_position(
            "A", "EXTRAUSDT", sizing(risk=0.001), score=6, candle_id=99)
        self.assertIsNone(pos)
        self.assertEqual(outcome, "max_posicoes")

    def test_duplicate_symbol_blocked(self):
        ab = ABPortfolios()
        ab.open_position("B", "BTCUSDT", sizing(risk=0.02), 6, candle_id=1)
        pos, outcome = ab.open_position(
            "B", "BTCUSDT", sizing(risk=0.02), 6, candle_id=2)
        self.assertIsNone(pos)
        self.assertEqual(outcome, "duplicado")

    def test_aggregate_caps_separate(self):
        # A: teto 10% de 50 = 5 USDT de risco aberto.
        ab = ABPortfolios()
        big = sizing(risk=0.005)
        big["estimated_loss_at_stop"] = 4.9
        big["risk_budget"] = 5.0
        pos, _ = ab.open_position("A", "BTCUSDT", big, 6, candle_id=1)
        self.assertIsNotNone(pos)
        pos, outcome = ab.open_position("A", "ETHUSDT", big, 6, candle_id=2)
        self.assertIsNone(pos)
        self.assertEqual(outcome, "teto_agregado")
        # B: teto 20% = 10 USDT; mesma perda cabe duas vezes.
        pos, _ = ab.open_position("B", "BTCUSDT", big, 6, candle_id=1)
        self.assertIsNotNone(pos)
        pos, _ = ab.open_position("B", "ETHUSDT", big, 6, candle_id=2)
        self.assertIsNotNone(pos)

    def test_daily_loss_blocks_after_restart(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "ab.json")
            ab = ABPortfolios(path=path)
            ab.state["wallets"]["A"]["cash"] = 40.0  # -20% no dia
            ab.flush()
            reopened = ABPortfolios(path=path)
            pos, outcome = reopened.open_position(
                "A", "BTCUSDT", sizing(), 6, candle_id=1)
            self.assertIsNone(pos)
            self.assertEqual(outcome, "perda_diaria")

    def test_stop_target_and_pnl_fees(self):
        ab = ABPortfolios()
        pos, _ = ab.open_position("A", "BTCUSDT", sizing(), 6, candle_id=1)
        trade = ab.close_position("A", "BTCUSDT", pos["target"], "TARGET")
        self.assertGreater(trade["pnl_liquido"], 0)
        self.assertGreater(trade["exit_fee"], 0)
        pos2, _ = ab.open_position("A", "ETHUSDT", sizing(price=50.0), 6,
                                   candle_id=2)
        trade2 = ab.close_position("A", "ETHUSDT", pos2["stop"], "STOP")
        self.assertLess(trade2["pnl_liquido"], 0)
        summary = ab.summary({"BTCUSDT": 110.0})
        self.assertEqual(summary["A"]["ops"], 2)

    def test_no_cash_and_idempotent_restart(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "ab.json")
            ab = ABPortfolios(path=path)
            pos, _ = ab.open_position("B", "SOLUSDT", sizing(risk=0.02), 6,
                                      candle_id=7)
            cash_after = ab.wallet("B")["cash"]
            reopened = ABPortfolios(path=path)
            self.assertIn("SOLUSDT", reopened.wallet("B")["positions"])
            self.assertAlmostEqual(reopened.wallet("B")["cash"], cash_after)
            text = format_ab(reopened.summary({"SOLUSDT": 101.0}),
                             prices={"SOLUSDT": 101.0},
                             universe="20 pares", ranking="SOLUSDT")
            self.assertIn("Carteira B", text)
            self.assertIn("ABERTA SOLUSDT", text)

    def test_legacy_migration_preserves_history(self):
        legacy = {"cash": 49.0, "day_start": 50.0, "day": "2026-12-30",
                  "trades": [{"symbol": "PEPEUSDT", "status": "fechada",
                              "pnl_liquido": -1.0}],
                  "audit": [], "position": None}
        ab = ABPortfolios(legacy=legacy)
        self.assertEqual(ab.wallet("A")["cash"], 49.0)
        self.assertEqual(len(ab.wallet("A")["trades"]), 1)
        self.assertEqual(ab.wallet("B")["cash"], 50.0)


if __name__ == "__main__":
    unittest.main()
