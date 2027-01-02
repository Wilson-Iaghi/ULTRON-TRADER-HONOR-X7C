"""Conceitos limpos X-Bot: sessao, envelope, filtro veto, alertas."""
import pathlib
import unittest
from datetime import datetime, timezone

from ultron.signal_envelope import (SignalEnvelope, SignalEnvelopeError,
                                    SignalRegistry)
from ultron.session_filters import SessionFilter
from ultron.pending_alerts import PendingAlert, PendingAlerts
from ultron.session_dashboard import format_session

ROOT = pathlib.Path(__file__).resolve().parents[1]
MAIN = (ROOT / "main.py").read_text(encoding="utf-8")
ENGINE = (ROOT / "ultron/engine.py").read_text(encoding="utf-8")


class EnvelopeTests(unittest.TestCase):
    def test_idempotente_mesmo_candle(self):
        reg = SignalRegistry()
        a, created_a = reg.register(SignalEnvelope(
            "BTCUSDT", score=6, candle_id=123))
        b, created_b = reg.register(SignalEnvelope(
            "BTCUSDT", score=6, candle_id=123))
        self.assertTrue(created_a)
        self.assertFalse(created_b)
        self.assertEqual(a.idempotency_key, b.idempotency_key)
        self.assertEqual(len(reg), 1)
        self.assertFalse(a.to_dict()["execution_authority"])

    def test_sem_senha_e_sem_paper_rejeitados(self):
        with self.assertRaises(SignalEnvelopeError):
            SignalEnvelope.from_dict({"symbol": "BTCUSDT",
                                      "senha": "x", "paper_only": True})
        with self.assertRaises(SignalEnvelopeError):
            SignalEnvelope("BTCUSDT", paper_only=False)
        with self.assertRaises(SignalEnvelopeError):
            SignalEnvelope("BTCUSDT", direction="martingale")


class FilterTests(unittest.TestCase):
    def test_padrao_libera_e_janela_veta(self):
        noon = datetime(2027, 1, 2, 12, 0, tzinfo=timezone.utc)
        self.assertTrue(SessionFilter().evaluate(noon)["allowed"])
        f = SessionFilter(blocked_windows=[("11:00", "13:00")])
        decision = f.evaluate(noon)
        self.assertFalse(decision["allowed"])
        self.assertIn("veto_horario", decision["reason"])

    def test_evento_e_invalido_fail_closed(self):
        f = SessionFilter(events=[{"name": "CPI", "start": 100, "end": 200}])
        self.assertFalse(f.evaluate(150)["allowed"])
        self.assertTrue(f.evaluate(300)["allowed"])
        self.assertFalse(SessionFilter(
            blocked_windows=[("99:99", "10:00")]).evaluate(300)["allowed"])
        self.assertFalse(SessionFilter().evaluate("agora")["allowed"])


class AlertTests(unittest.TestCase):
    def test_nivel_dispara_uma_vez_sem_executar(self):
        alerts = PendingAlerts()
        alert = alerts.add(PendingAlert("BTCUSDT", level=100.0))
        self.assertEqual(alerts.evaluate_all({"BTCUSDT": 99.0}, now=1), [])
        fired = alerts.evaluate_all({"BTCUSDT": 101.0}, now=2)
        self.assertEqual([a.id for a in fired], [alert.id])
        self.assertEqual(alerts.evaluate_all({"BTCUSDT": 102.0}, now=3), [])
        self.assertFalse(alert.to_dict()["execution_authority"])

    def test_horario_expira_e_sem_preco_nao_dispara(self):
        alerts = PendingAlerts()
        alerts.add(PendingAlert("ETHUSDT", kind="time", trigger_at=50))
        self.assertEqual(len(alerts.evaluate_all({}, now=60)), 1)
        level = PendingAlert("SOLUSDT", level=10.0, expires_at=5)
        self.assertFalse(level.evaluate(price=None, now=3))
        self.assertFalse(level.evaluate(price=11.0, now=9))
        self.assertEqual(level.state, "expirado")


class SessionTests(unittest.TestCase):
    def test_format_session_ab(self):
        summary = {
            "A": {"equity": 51.0, "cash": 40.0, "pnl_day": 1.0,
                  "drawdown_day_pct": 2.0, "positions": {"BTCUSDT": {}},
                  "open_risk_pct": 0.5,
                  "trades": [{"pnl_liquido": 2.0}, {"pnl_liquido": -1.0}],
                  "blocks": [{}]},
            "B": {"equity": 49.0, "cash": 49.0, "pnl_day": -1.0,
                  "drawdown_day_pct": -2.0, "positions": {},
                  "open_risk_pct": 0.0, "trades": [], "blocks": []},
        }
        text = format_session(summary, filter_decision={
            "allowed": False, "reason": "veto_horario:11:00-13:00"},
            signals=3, alerts_pending=1)
        self.assertIn("Carteira A", text)
        self.assertIn("wins 1 / losses 1", text)
        self.assertIn("VETO de sessão", text)
        self.assertIn("Sem binárias, sem martingale", text)

    def test_integracao_dashboard_e_motor_paper(self):
        self.assertIn('id: tab_sessao', MAIN)
        self.assertIn('root.select_tab("sessao")', MAIN)
        self.assertIn("SignalRegistry", ENGINE)
        self.assertIn("veto de sessao", ENGINE)
        self.assertIn("pending_alerts.evaluate_all", ENGINE)
        for banned in ("martingale", "soros", "iqoption", "binaria"):
            self.assertNotIn(banned, ENGINE.lower())


if __name__ == "__main__":
    unittest.main()
