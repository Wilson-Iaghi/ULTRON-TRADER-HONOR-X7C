import errno
import io
import json
import socket
import time
import unittest
import urllib.error
from unittest.mock import patch

from ultron.ab_trading import cap_position_sizing
from ultron.engine import UltronEngine
from ultron.market_network import (MarketNetworkError, backoff_seconds,
                                   classify_error, get_json)
from ultron.portfolio import PaperPortfolio
from ultron.risk_manager import size_position


class Resp:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return json.dumps(self.payload).encode()


def http_error(code, retry_after=None):
    headers = {"Retry-After": str(retry_after)} if retry_after else {}
    return urllib.error.HTTPError(
        "https://api.binance.com/api/v3/ticker/24hr", code, "x",
        headers, io.BytesIO(b"{}"))


class NetworkTests(unittest.TestCase):
    def test_errno103_classificado_conexao_interrompida(self):
        exc = urllib.error.URLError(OSError(
            errno.ECONNABORTED, "Software caused connection abort"))
        self.assertEqual(classify_error(exc), "conexao_interrompida")
        self.assertEqual(classify_error(urllib.error.URLError(
            socket.gaierror("dns"))), "sem_internet")
        self.assertEqual(classify_error(TimeoutError()), "timeout")
        self.assertEqual(classify_error(urllib.error.URLError(OSError(
            errno.ECONNREFUSED, "refused"))), "conexao_recusada")

    def test_fallback_host_oficial_apos_transporte(self):
        calls = []

        def opener(req, timeout=None, context=None):
            calls.append(req.full_url)
            if len(calls) == 1:
                raise urllib.error.URLError(OSError(
                    errno.ECONNABORTED, "Software caused connection abort"))
            return Resp({"ok": True})

        self.assertEqual(get_json("/api/v3/ping", opener=opener), {"ok": True})
        self.assertEqual(len(calls), 2)
        self.assertIn("data-api.binance.vision", calls[0])
        self.assertIn("api.binance.com", calls[1])

    def test_429_nao_gira_host_e_respeita_retry_after(self):
        calls = []

        def opener(req, timeout=None, context=None):
            calls.append(req.full_url)
            raise http_error(429, retry_after=180)

        with self.assertRaises(MarketNetworkError) as ctx:
            get_json("/api/v3/ticker/24hr", opener=opener)
        self.assertEqual(len(calls), 1)  # sem contornar limite por IP
        self.assertEqual(ctx.exception.category, "rate_limit")
        self.assertEqual(ctx.exception.retry_after, 180)
        self.assertGreaterEqual(
            backoff_seconds(1, retry_after=180, jitter=0), 180)

    def test_418_bloqueio_sem_fallback(self):
        calls = []

        def opener(req, timeout=None, context=None):
            calls.append(1)
            raise http_error(418, retry_after=120)

        with self.assertRaises(MarketNetworkError) as ctx:
            get_json("/api/v3/ping", opener=opener)
        self.assertEqual(len(calls), 1)
        self.assertEqual(ctx.exception.category, "ip_bloqueado")

    def test_backoff_controlado_com_teto(self):
        waits = [backoff_seconds(n, jitter=0) for n in range(1, 8)]
        self.assertEqual(waits, [30, 60, 120, 240, 300, 300, 300])

    def test_dado_obsoleto_bloqueia_e_fresco_libera(self):
        eng = UltronEngine(portfolio=PaperPortfolio())
        self.assertFalse(eng.data_is_fresh())
        eng.last_market_success_at = time.time() - 91
        self.assertFalse(eng.data_is_fresh())
        self.assertGreater(eng.network_status()["age_seconds"], 90)
        eng.last_market_success_at = time.time()
        self.assertTrue(eng.data_is_fresh())

    def test_falha_scan_preserva_posicoes_saldos_historico(self):
        eng = UltronEngine(portfolio=PaperPortfolio())
        sizing = size_position(50, 100, 2, risk_fraction=0.005)
        for wallet in ("A", "B"):
            pos, outcome = eng.ab.open_position(
                wallet, "BTCUSDT", sizing, score=6, candle_id=1)
            self.assertIsNotNone(pos, outcome)
        before = eng.dashboard_snapshot()
        err = MarketNetworkError("conexao_interrompida", "Errno 103")
        with patch("ultron.engine.get_json", side_effect=err):
            with self.assertRaises(MarketNetworkError):
                eng.scan_once()
        after = eng.dashboard_snapshot()
        self.assertEqual(after["cash"], before["cash"])
        self.assertEqual(after["equity"], before["equity"])
        self.assertEqual(len(after["ab"]["A"]["positions"]), 1)
        self.assertEqual(len(after["ab"]["B"]["positions"]), 1)
        self.assertEqual(after["network"]["error_category"],
                         "conexao_interrompida")

    def test_teto_valor_iguala_ab_stop_apertado_mas_nao_largo(self):
        # Stop apertado (ATR 0,2 em 100): custo sem teto >> 10 USDT
        # nas duas; teto 20% iguala valor e risco efetivo.
        a = cap_position_sizing(
            size_position(50, 100, 0.2, risk_fraction=0.005), 50)
        b = cap_position_sizing(
            size_position(50, 100, 0.2, risk_fraction=0.02), 50)
        self.assertTrue(a["notional_capped"] and b["notional_capped"])
        self.assertAlmostEqual(a["entry_cost"], b["entry_cost"])
        self.assertAlmostEqual(a["estimated_loss_at_stop"],
                               b["estimated_loss_at_stop"])
        # Stop largo (ATR 10): teto não morde; B arrisca ~4x A.
        a2 = cap_position_sizing(
            size_position(50, 100, 10, risk_fraction=0.005), 50)
        b2 = cap_position_sizing(
            size_position(50, 100, 10, risk_fraction=0.02), 50)
        self.assertFalse(a2["notional_capped"] or b2["notional_capped"])
        self.assertAlmostEqual(
            b2["estimated_loss_at_stop"] / a2["estimated_loss_at_stop"],
            4.0, places=1)

    def test_card_posicoes_resumo_sem_overflow_e_exposicao(self):
        eng = UltronEngine(portfolio=PaperPortfolio())
        sizing = size_position(50, 100, 2, risk_fraction=0.005)
        for i in range(5):
            for wallet in ("A", "B"):
                pos, outcome = eng.ab.open_position(
                    wallet, f"COIN{i}USDT", sizing, score=6, candle_id=i)
                self.assertIsNotNone(pos, outcome)
        snap = eng.dashboard_snapshot()
        self.assertIn("+3 outras", snap["position_text"])
        self.assertNotIn("COIN4", snap["position_text"])
        self.assertGreater(snap["exposure_pct"], 70)
        self.assertLess(snap["cash_pct"], 30)
        self.assertAlmostEqual(
            snap["cash"] + snap["exposure"], snap["equity"], places=6)


if __name__ == "__main__":
    unittest.main()
