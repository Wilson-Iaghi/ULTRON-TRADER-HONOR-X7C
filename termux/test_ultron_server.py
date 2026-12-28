"""Testes do backend do ULTRON (sem rede: tudo mockado)."""
import json
import os
import tempfile
import unittest
from unittest import mock

import ultron_server as srv


class TestBackend(unittest.TestCase):
    def setUp(self):
        self._state = json.loads(json.dumps(srv.STATE))
        self.tmp = tempfile.TemporaryDirectory()
        self._state_file = srv.STATE_FILE
        self._journal = srv.JOURNAL
        srv.STATE_FILE = os.path.join(self.tmp.name, "estado.json")
        srv.JOURNAL = os.path.join(self.tmp.name, "diario.json")

    def tearDown(self):
        srv.STATE.clear()
        srv.STATE.update(self._state)
        srv.STATE_FILE = self._state_file
        srv.JOURNAL = self._journal
        self.tmp.cleanup()

    def test_estado_sobrevive_reinicio(self):
        srv.STATE["balance"] = 47.5
        srv.STATE["pnl"] = -2.5
        srv.STATE["position"] = {"symbol": "BTCUSDT", "signal": "COMPRA_SIMULADA",
                                 "entry": 100.0, "stop": 90.0, "target": 115.0,
                                 "qty": 0.01, "opened_at": 123}
        srv.save_state()
        srv.STATE["balance"] = 50.0
        srv.STATE["position"] = None
        self.assertTrue(srv.load_state())
        self.assertEqual(srv.STATE["balance"], 47.5)
        self.assertEqual(srv.STATE["position"]["symbol"], "BTCUSDT")

    def test_retry_usa_host_reserva(self):
        rows = [[1, "1", "2", "0.5", "1.5", "10", 2, "0", 1, "0", "0", "0"]]
        calls = []

        def fake_urlopen(req, timeout=None):
            calls.append(req.full_url)
            if "binance.vision" in req.full_url:
                raise TimeoutError("handshake timed out")

            class R:
                def __enter__(self):
                    return self

                def __exit__(self, *a):
                    return False

                def read(self):
                    return json.dumps(rows).encode()
            return R()

        with mock.patch.object(srv.urllib.request, "urlopen", fake_urlopen), \
                mock.patch.object(srv.time, "sleep", lambda s: None):
            got = srv.fetch_klines_raw("BTCUSDT", "15m", 2)
        self.assertEqual(got, rows)
        self.assertEqual(len(calls), 3)  # vision 2x + reserva 1x

    def test_falha_de_uma_moeda_nao_derruba_ciclo(self):
        candle = {"t": 1, "open": 1.0, "high": 1.0, "low": 1.0,
                  "close": 1.0, "volume": 1.0}
        res = {"signal": "AGUARDAR", "score": 0, "patterns": [], "reasons": [],
               "price": 1.0, "candle_t": 1, "stop_reference": None,
               "target_reference": None, "risk_usdt": 0.0}

        def fake_fetch(symbol):
            if symbol == "PEPEUSDT":
                raise TimeoutError("handshake timed out")
            return [candle], dict(res)

        with mock.patch.object(srv, "fetch_and_analyze", fake_fetch):
            srv.run_cycle()
        self.assertIn("BTCUSDT", srv.STATE["markets"])
        self.assertNotIn("PEPEUSDT", srv.STATE["markets"])
        self.assertIn("PEPEUSDT", srv.STATE["errors"])
        self.assertIsNone(srv.STATE["error"])  # erro parcial não vira erro geral
        self.assertIsNotNone(srv.STATE["updated"])


if __name__ == "__main__":
    unittest.main()


class TestFaixaA(unittest.TestCase):
    def setUp(self):
        self._state = json.loads(json.dumps(srv.STATE))
        self.tmp = tempfile.TemporaryDirectory()
        self._stop = srv.STOP_FILE
        srv.STOP_FILE = os.path.join(self.tmp.name, "STOP")
        srv.STATE.update({"balance": 50.0, "peak_balance": 50.0, "daily_pnl": 0.0,
                          "daily_date": None, "weekly_pnl": 0.0, "weekly_key": None,
                          "trades_today": 0, "trades_date": None,
                          "cooldown_until": 0, "locked": False, "pair_blocks": {}})

    def tearDown(self):
        srv.STATE.clear(); srv.STATE.update(self._state)
        srv.STOP_FILE = self._stop
        self.tmp.cleanup()

    def test_kill_switch(self):
        self.assertNotIn("kill_switch_STOP", srv.protections())
        open(srv.STOP_FILE, "w").close()
        self.assertIn("kill_switch_STOP", srv.protections())

    def test_limites(self):
        srv.STATE["trades_today"] = srv.MAX_TRADES_DAY
        srv.STATE["trades_date"] = srv.time.strftime("%Y-%m-%d")
        self.assertIn("max_trades_dia", srv.protections())
        srv.STATE["balance"] = 44.0  # -12% do pico de 50
        self.assertIn("pausa_drawdown", srv.protections())

    def test_validate_candles(self):
        cs = [{"t": 0}, {"t": 900000}, {"t": 900000}, {"t": 3600000}]
        issues = srv.validate_candles(cs, 900000)
        self.assertIn("duplicado", issues)
        self.assertIn("buraco", issues)
