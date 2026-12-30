"""Dashboard roxo: snapshot real, sem valor inventado (paper only)."""
import json
import os
import tempfile
import unittest

from ultron.engine import UltronEngine
from ultron.portfolio import PaperPortfolio


def _sizing():
    return {
        "paper_only": True,
        "quantity": 100.0,
        "entry_fill": 0.10,
        "stop_price": 0.09,
        "target_price": 0.115,
        "entry_cost": 10.01,
        "estimated_loss_at_stop": 1.0,
        "risk_budget": 1.0,
        "fee": 0.001,
        "slippage": 0.0005,
    }


class DashboardSnapshotTests(unittest.TestCase):
    def test_sem_posicao_pnl_zero_e_risco_real(self):
        eng = UltronEngine(portfolio=PaperPortfolio())
        snap = eng.dashboard_snapshot(updated_at="07:45:00")
        self.assertTrue(snap["paper_only"])
        self.assertEqual(snap["cash"], 100.0)  # A+B consolidados
        self.assertEqual(snap["equity"], 100.0)
        self.assertEqual(snap["pnl_day"], 0.0)
        self.assertIsNone(snap["position"])
        self.assertEqual(snap["updated_at"], "07:45:00")
        self.assertEqual(snap["risk"]["initial_cash"], 100.0)
        self.assertEqual(snap["risk"]["wallets"]["A"]["risk"], 0.005)
        self.assertEqual(snap["risk"]["wallets"]["B"]["agg_cap"], 0.20)
        self.assertEqual(snap["risk"]["notional_fraction"], 0.20)
        self.assertEqual(snap["risk"]["scan_seconds"], 30)
        self.assertEqual(snap["risk"]["daily_loss_fraction"], 0.15)
        self.assertIn("A 0/10", snap["position_text"])
        self.assertEqual(snap["risk"]["fee"], 0.001)

    def test_posicao_aberta_reflete_caixa_ab(self):
        eng = UltronEngine(portfolio=PaperPortfolio())
        pos, outcome = eng.ab.open_position(
            "B", "PUMPUSDT", _sizing(), score=6, candle_id=1)
        self.assertIsNotNone(pos, outcome)
        eng._prices = {"PUMPUSDT": 0.11}
        snap = eng.dashboard_snapshot(updated_at="08:00:00")
        self.assertAlmostEqual(snap["ab"]["B"]["equity"],
                               snap["ab"]["B"]["cash"] + pos["qty"] * 0.11)
        self.assertAlmostEqual(snap["equity"],
                               snap["ab"]["A"]["equity"]
                               + snap["ab"]["B"]["equity"])
        self.assertIn("B 1/10", snap["position_text"])
        self.assertIn("PUMP", snap["position_text"])  # resumo compacto

    def test_export_diary_grava_json_e_csv(self):
        eng = UltronEngine(portfolio=PaperPortfolio())
        with tempfile.TemporaryDirectory() as tmp:
            paths = eng.export_diary(tmp)
            self.assertTrue(os.path.exists(paths["json"]))
            self.assertTrue(os.path.exists(paths["csv"]))
            with open(paths["json"], encoding="utf-8") as fh:
                doc = json.load(fh)
            self.assertTrue(doc["paper_only"])
            self.assertEqual(doc["cash"], 50.0)
            with open(paths["csv"], encoding="utf-8") as fh:
                self.assertIn("trade_id", fh.readline())


if __name__ == "__main__":
    unittest.main()
