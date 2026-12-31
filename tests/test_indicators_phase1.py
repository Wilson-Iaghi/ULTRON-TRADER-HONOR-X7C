"""Fase 1: SuperTrend, RSI, EMA200, ADX, ATR e MarketState."""
import math
import unittest

from ultron.engine import UltronEngine, indicators
from ultron.indicators import evaluate_market_state, format_dashboard
from ultron.indicators.adx import adx_series, evaluate_adx
from ultron.indicators.atr import atr_series, evaluate_atr
from ultron.indicators.ema import ema_series, evaluate_ema200
from ultron.indicators.rsi import rsi_series, evaluate_rsi
from ultron.indicators.supertrend import supertrend_series, evaluate_supertrend
from ultron.portfolio import PaperPortfolio


def candles(n=280, start=100.0, drift=0.08):
    rows = []
    price = start
    for i in range(n):
        # Tendência com respiros: RSI saudável, ADX forte, sem reta perfeita.
        step = drift + 0.22 * math.sin(i / 3.0)
        open_ = price
        close = max(1.0, price + step)
        high = max(open_, close) + 0.35
        low = min(open_, close) - 0.35
        rows.append([i, open_, high, low, close, 1000.0 + i])
        price = close
    return rows


def down_candles(n=280):
    return candles(n=n, start=180.0, drift=-0.10)


class TestModules(unittest.TestCase):
    def test_ema200_exige_historico_e_detecta_regime(self):
        closes = [row[4] for row in candles()]
        self.assertIsNone(ema_series(closes[:199], 200)[-1])
        result = evaluate_ema200(closes)
        self.assertTrue(result["available"])
        self.assertEqual(result["state"], "ACIMA")
        self.assertFalse(result["veto"])
        self.assertTrue(evaluate_ema200(closes[:100])["veto"])

    def test_rsi_wilder_e_faixas(self):
        closes = [row[4] for row in candles()]
        value = rsi_series(closes)[-1]
        self.assertTrue(0 <= value <= 100)
        self.assertTrue(evaluate_rsi([100 + i for i in range(40)])["veto"])
        self.assertEqual(
            evaluate_rsi([100 + i for i in range(40)])["state"],
            "SOBRECOMPRADO")

    def test_atr_wilder(self):
        rows = candles()
        value = atr_series(rows)[-1]
        self.assertGreater(value, 0)
        result = evaluate_atr(rows)
        self.assertTrue(result["available"])
        self.assertFalse(result["veto"])
        self.assertGreater(result["atr_pct"], 0)

    def test_adx_direcao(self):
        up = evaluate_adx(candles())
        self.assertTrue(up["available"])
        self.assertGreater(up["plus_di"], up["minus_di"])
        down = evaluate_adx(down_candles())
        self.assertGreater(down["minus_di"], down["plus_di"])
        self.assertTrue(down["veto"])

    def test_supertrend_direcao(self):
        up = evaluate_supertrend(candles())
        self.assertEqual(up["state"], "ALTA")
        self.assertFalse(up["veto"])
        down = evaluate_supertrend(down_candles())
        self.assertEqual(down["state"], "BAIXA")
        self.assertTrue(down["veto"])


class TestMarketState(unittest.TestCase):
    def test_estado_completo_sem_autoridade_execucao(self):
        state = evaluate_market_state(candles())
        self.assertTrue(state["paper_only"])
        self.assertTrue(state["consultive_only"])
        self.assertFalse(state["execution_authority"])
        self.assertEqual(set(state["indicators"]),
                         {"supertrend", "rsi", "ema200", "adx", "atr"})
        text = format_dashboard(state)
        for label in ("SuperTrend [LIGADO]", "RSI [LIGADO]",
                      "EMA200 [LIGADO]", "ADX [LIGADO]", "ATR [LIGADO]",
                      "Sentinel/Risk soberanos"):
            self.assertIn(label, text)

    def test_desligado_nao_veta_mas_todos_desligados_falha_fechado(self):
        config = {"supertrend": False, "rsi": False, "ema200": False,
                  "adx": False, "atr": False}
        state = evaluate_market_state(down_candles(), config=config)
        self.assertFalse(state["permissive"])
        self.assertIn("sem_indicadores_ligados", state["reason"])
        self.assertIn("DESLIGADO", format_dashboard(state))

        only_atr = evaluate_market_state(
            candles(), config={"supertrend": False, "rsi": False,
                               "ema200": False, "adx": False, "atr": True})
        self.assertTrue(only_atr["permissive"])

    def test_insuficiente_e_invalido_fail_closed(self):
        short = evaluate_market_state(candles(40))
        self.assertFalse(short["permissive"])
        self.assertTrue(short["indicators"]["ema200"]["veto"])
        invalid = evaluate_market_state([[0, 1, 0.5, 2, 1, 10]])
        self.assertFalse(invalid["permissive"])
        self.assertIn("dados_invalidos", invalid["reason"])

    def test_sem_repaint_prefixo_estavel(self):
        rows = candles(280)
        prefix = rows[:250]
        # Valores no fim do prefixo não mudam quando o futuro é anexado.
        self.assertEqual(ema_series([r[4] for r in prefix], 200)[-1],
                         ema_series([r[4] for r in rows], 200)[249])
        self.assertEqual(rsi_series([r[4] for r in prefix])[-1],
                         rsi_series([r[4] for r in rows])[249])
        self.assertEqual(atr_series(prefix)[-1], atr_series(rows)[249])
        self.assertEqual(adx_series(prefix)[-1], adx_series(rows)[249])
        self.assertEqual(supertrend_series(prefix)[-1],
                         supertrend_series(rows)[249])


class TestEngineIntegration(unittest.TestCase):
    def test_engine_ignora_candle_em_formacao(self):
        rows = candles(280)
        unfinished = [999, 1.0, 10000.0, 0.01, 9999.0, 999999.0]
        sig = indicators(rows + [unfinished])
        self.assertEqual(sig["price"], rows[-1][4])
        self.assertEqual(sig["market_state"]["closed_candles"], 280)
        self.assertIn("indicators_text", sig)
        self.assertFalse(sig["market_state"]["execution_authority"])

    def test_dashboard_snapshot_expoe_indicadores(self):
        eng = UltronEngine(portfolio=PaperPortfolio())
        snap = eng.dashboard_snapshot()
        self.assertIn("indicators", snap)
        self.assertIn("MarketState", snap["indicators_text"])
        self.assertFalse(snap["market_state"]["permissive"])


if __name__ == "__main__":
    unittest.main()
