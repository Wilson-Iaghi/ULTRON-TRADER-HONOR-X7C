import unittest
from datetime import date

from ultron.ab_trading import ABPortfolios
from ultron.money_manager import (
    forex_report, format_money_manager, harris_report,
    masaniello_cycle, masaniello_stake, reconcile_wallet)


def sizing(cost=10.0, entry=100.0):
    return {"paper_only": True, "entry_fill": entry,
            "quantity": cost / entry, "stop_price": entry * 0.99,
            "target_price": entry * 1.02, "entry_cost": cost,
            "fee": 0.01, "slippage": 0.005, "risk_budget": 0.25,
            "estimated_loss_at_stop": 0.25}


def state_with_trades():
    ab = ABPortfolios(path=None, day="2026-12-30")
    ab.open_position("A", "BTCUSDT", sizing(), score=6,
                     ts="2026-12-29T12:00:00+00:00")
    ab.close_position("A", "BTCUSDT", 110.0, "alvo",
                      ts="2026-12-29T15:00:00+00:00")
    ab.open_position("A", "ETHUSDT", sizing(), score=5,
                     ts="2026-12-30T12:00:00+00:00")
    ab.close_position("A", "ETHUSDT", 90.0, "stop",
                      ts="2026-12-30T13:00:00+00:00")
    ab.open_position("B", "BTCUSDT", sizing(cost=10.0), score=6,
                     ts="2026-12-30T12:30:00+00:00")
    return ab.state


class ForexHarrisTest(unittest.TestCase):
    def test_reconciliacao_e_curva(self):
        state = state_with_trades()
        report = forex_report(state, prices={"BTCUSDT": 105.0})
        rec = report["A"]["reconciliation"]
        self.assertTrue(rec["reconciled"])
        self.assertEqual(rec["closed_trades"], 2)
        curve = report["A"]["equity_curve"]
        self.assertEqual(len(curve), 3)
        self.assertAlmostEqual(curve[-1]["equity"],
                               50.0 + rec["realized_pnl"])
        self.assertIn("2026-12-29", report["A"]["periods"]["dia"])
        self.assertIn("2026-12", report["A"]["periods"]["mes"])
        self.assertEqual(report["A"]["by_asset"]["BTCUSDT"]["wins"], 1)

    def test_harris_hoje_sem_autoridade(self):
        state = state_with_trades()
        report = harris_report(state, prices={"BTCUSDT": 105.0},
                               daily_goal=1.0, today=date(2026, 12, 30))
        self.assertEqual(report["A"]["ops_today"], 1)
        self.assertEqual(report["B"]["open_positions"], 1)
        self.assertGreater(report["A"]["distance_to_loss_limit"], 0)

    def test_formatacao(self):
        text = format_money_manager(state_with_trades(),
                                    prices={"BTCUSDT": 105.0})
        self.assertIn("Gestão Forex", text)
        self.assertIn("Gestão Harris", text)
        self.assertIn("Masaniello", text)
        self.assertIn("sem autoridade", text)

    def test_reconcile_detecta_divergencia(self):
        wallet = {"initial": 50.0, "cash": 49.0, "positions": {},
                  "trades": []}
        self.assertFalse(reconcile_wallet(wallet)["reconciled"])


class MasanielloTest(unittest.TestCase):
    def test_meta_atingida_lucro_alvo_independente_da_sequencia(self):
        for results in ([True] * 6, [False, True, True, False, True,
                                     True, True, True]):
            cycle = masaniello_cycle(50.0, 10, 6, 2.0, 5.0,
                                     results=results)
            self.assertTrue(cycle["goal_reached"])
            self.assertAlmostEqual(cycle["bankroll_final"], 55.0,
                                   places=6)

    def test_derrotas_consome_banca_sem_apostar_alem(self):
        cycle = masaniello_cycle(50.0, 10, 6, 2.0, 5.0,
                                 results=[False] * 10)
        for step in cycle["steps"]:
            if step.get("stake") is not None:
                self.assertLessEqual(step["stake"],
                                     step["bank_before"] + 1e-9)
        self.assertLess(cycle["bankroll_final"], 50.0)

    def test_casos_extremos(self):
        with self.assertRaises(ValueError):
            masaniello_cycle(50.0, 10, 11, 2.0, 5.0)
        with self.assertRaises(ValueError):
            masaniello_cycle(50.0, 10, 6, 1.0, 5.0)
        with self.assertRaises(ValueError):
            masaniello_cycle(0.0, 10, 6, 2.0, 5.0)
        self.assertIsNone(masaniello_stake(50.0, 3, 0, 2.0, 100.0))
        self.assertIsNone(masaniello_stake(50.0, 3, 4, 2.0, 100.0))

    def test_primeira_aposta_exemplo(self):
        cycle = masaniello_cycle(50.0, 10, 6, 2.0, 5.0)
        self.assertGreater(cycle["first_stake"], 0)
        self.assertLess(cycle["first_stake"], 50.0)


if __name__ == "__main__":
    unittest.main()
