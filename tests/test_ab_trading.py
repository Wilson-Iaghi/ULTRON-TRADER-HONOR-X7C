import os
import tempfile
import unittest

from ultron.ab_trading import (ABPortfolios, cap_position_sizing,
                               format_ab, local_time_text,
                               scaled_risk_fraction)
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
        # Etapa 3: sizing inflado (perda 4.9) não passa mais na última
        # porta — risco por operação rejeita antes do teto agregado.
        ab = ABPortfolios()
        big = sizing(risk=0.005)
        big["estimated_loss_at_stop"] = 4.9
        big["risk_budget"] = 5.0
        for name in ("A", "B"):
            pos, outcome = ab.open_position(name, "BTCUSDT", big, 6,
                                            candle_id=1)
            self.assertIsNone(pos)
            self.assertEqual(outcome, "risco_por_operacao")
            self.assertEqual(ab.wallet(name)["cash"], 50.0)
        # Teto agregado continua valendo com risco aberto preexistente
        # (ex.: posições legadas): A teto 10% de 50 = 5; B teto 20% = 10.
        for name, aberto in (("A", 4.9), ("B", 9.9)):
            ab.state["wallets"][name]["cash"] = 49.0
            ab.state["wallets"][name]["positions"]["LEGADOUSDT"] = {
                "symbol": "LEGADOUSDT", "qty": 0.01, "entry": 100.0,
                "stop": 90.0, "target": 120.0, "entry_cost": 1.0,
                "estimated_loss_at_stop": aberto, "paper_only": True}
            pos, outcome = ab.open_position(
                name, "ETHUSDT", sizing(risk=0.005), 6, candle_id=2)
            self.assertIsNone(pos)
            self.assertEqual(outcome, "teto_agregado")

    def test_daily_loss_collection_mode_after_restart(self):
        # Coleta temporária: -20% não bloqueia; referência preservada.
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "ab.json")
            ab = ABPortfolios(path=path)
            ab.state["wallets"]["A"]["cash"] = 40.0  # -20% no dia
            ab.flush()
            reopened = ABPortfolios(path=path)
            self.assertEqual(
                reopened.wallet("A")["daily_loss_reference"], 50.0)
            pos, outcome = reopened.open_position(
                "A", "BTCUSDT", sizing(equity=40.0), 6, candle_id=1)
            self.assertIsNotNone(pos, outcome)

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

    def test_notional_cap_20pct_tight_stop_preserves_cash(self):
        # Stop apertado: sem teto, B alocaria quase todo o caixa.
        tight = sizing(risk=0.02, atr=0.2)
        self.assertGreater(tight["entry_cost"], 10.0)
        capped = cap_position_sizing(tight, equity=50.0)
        self.assertAlmostEqual(capped["entry_cost"], 10.0)
        self.assertTrue(capped["notional_capped"])
        self.assertLess(capped["estimated_loss_at_stop"],
                        tight["estimated_loss_at_stop"])
        for name in ("A", "B"):
            ab = ABPortfolios()
            pos, outcome = ab.open_position(
                name, "PUMPUSDT", sizing(risk=0.02, atr=0.2), 6,
                candle_id=1, ts="2026-12-30T12:36:00+00:00")
            self.assertIsNotNone(pos, outcome)
            self.assertLessEqual(pos["entry_cost"], 10.0 + 1e-9)
            self.assertGreaterEqual(ab.wallet(name)["cash"], 40.0 - 1e-9)
            text = format_ab(ab.summary({"PUMPUSDT": 100.0}),
                             prices={"PUMPUSDT": 100.0})
            self.assertIn("valor máx 20%/posição", text)
            self.assertIn("risco inicial", text)
            self.assertIn("risco atual até stop", text)
            self.assertIn("30/12 09:36 (local)", text)

    def test_existing_position_not_closed_by_notional_cap(self):
        ab = ABPortfolios()
        pos, _ = ab.open_position("B", "PUMPUSDT", sizing(risk=0.02), 6,
                                  candle_id=1)
        # Simula posição antiga acima do teto: migração não fecha.
        ab.state["wallets"]["B"]["positions"]["PUMPUSDT"]["entry_cost"] = 50.0
        ab.flush()
        self.assertIn("PUMPUSDT", ab.wallet("B")["positions"])

    def test_local_time_fortaleza(self):
        self.assertEqual(local_time_text("2026-12-30T12:36:00+00:00"),
                         "30/12 09:36 (local)")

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
