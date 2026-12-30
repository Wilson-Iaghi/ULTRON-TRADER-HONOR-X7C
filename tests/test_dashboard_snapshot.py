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
        self.assertEqual(snap["cash"], 50.0)
        self.assertEqual(snap["equity"], 50.0)
        self.assertEqual(snap["pnl_day"], 0.0)
        self.assertIsNone(snap["position"])
        self.assertEqual(snap["updated_at"], "07:45:00")
        self.assertEqual(snap["risk"]["initial_cash"], 50.0)
        self.assertEqual(snap["risk"]["risk_fraction"], 0.005)
        self.assertEqual(snap["risk"]["scan_seconds"], 30)
        self.assertEqual(snap["risk"]["daily_loss_limit"], 1.50)
        self.assertEqual(snap["risk"]["fee"], 0.001)

    def test_posicao_aberta_com_marcacao(self):
        pf = PaperPortfolio()
        pf.open_position("PEPEUSDT", _sizing(), candle_id=1)
        eng = UltronEngine(portfolio=pf)
        snap = eng.dashboard_snapshot(mark_price=0.11,
                                      updated_at="08:00:00")
        self.assertAlmostEqual(snap["cash"], 39.99)
        self.assertAlmostEqual(snap["equity"], 39.99 + 11.0)
        self.assertAlmostEqual(snap["pnl_day"], snap["equity"] - 50.0)
        self.assertAlmostEqual(snap["unrealized_pnl"], 11.0 - 10.01)
        self.assertEqual(snap["position"]["symbol"], "PEPEUSDT")
        self.assertEqual(snap["position"]["stop"], 0.09)
        self.assertEqual(snap["position"]["target"], 0.115)

    def test_posicao_sem_marcacao_indisponivel_nao_inventa(self):
        pf = PaperPortfolio()
        pf.open_position("PEPEUSDT", _sizing(), candle_id=1)
        eng = UltronEngine(portfolio=pf)
        snap = eng.dashboard_snapshot(mark_price=None)
        self.assertIsNone(snap["equity"])
        self.assertIsNone(snap["pnl_day"])
        self.assertIsNone(snap["unrealized_pnl"])
        self.assertIsNotNone(snap["position"])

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
