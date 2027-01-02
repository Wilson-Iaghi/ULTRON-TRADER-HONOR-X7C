"""Modulos inteligencia Fase 2 isolados + crash/emoji LAB2."""
import pathlib
import unittest

from ultron.intelligence.candles import candle_imbalance
from ultron.intelligence.timing import closed_candle_status
from ultron.intelligence.trend import classify_trend
from ultron.intelligence.zones import price_zones
from ultron.layout_text import normalize_display_text

ROOT = pathlib.Path(__file__).resolve().parents[1]
MAIN = (ROOT / "main.py").read_text(encoding="utf-8")


def candle(ts, o, h, l, c):
    return [ts, o, h, l, c, 1.0]


class IntelligenceTests(unittest.TestCase):
    def test_trend_alta_e_insuficiente(self):
        closes = [100 + i * 0.5 for i in range(260)]
        r = classify_trend(closes)
        self.assertEqual(r["trend"], "ALTA")
        self.assertFalse(r["execution_authority"])
        self.assertEqual(classify_trend([1, 2])["trend"], "INDEFINIDA")

    def test_zones_swings(self):
        candles = [candle(i, 10, 10 + (5 if i == 5 else 0),
                          10 - (5 if i == 8 else 0), 10)
                   for i in range(12)]
        r = price_zones(candles)
        self.assertTrue(r["resistance"] and r["support"])
        self.assertFalse(r["execution_authority"])

    def test_candle_imbalance_e_doji_veto(self):
        ups = [candle(i, 10, 12, 9, 11) for i in range(3)]
        self.assertEqual(candle_imbalance(ups)["bias"], "BAIXA")
        doji = [candle(i, 10, 12, 8, 10.1) for i in range(3)]
        self.assertTrue(candle_imbalance(doji)["veto"])

    def test_timing_aberto_obsoleto_fresco(self):
        c = [candle(0, 10, 11, 9, 10)]
        self.assertEqual(closed_candle_status(c, 100)["reason"],
                         "candle_aberto")
        self.assertEqual(closed_candle_status(c, 10**9)["reason"],
                         "dado_obsoleto")
        self.assertFalse(closed_candle_status(c, 900000)["veto"])

    def test_emoji_tofu_removido(self):
        self.assertEqual(normalize_display_text("🏠 Início 📈"), "Início")
        self.assertNotIn("🏠", MAIN)

    def test_crash_android14_sem_foreground(self):
        # SDK>=34 nao inicia servico foreground sem tipo no manifesto.
        self.assertIn("SDK_INT >= 34", MAIN)
        self.assertIn("foregroundServiceType", MAIN)


if __name__ == "__main__":
    unittest.main()
