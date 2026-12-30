import os
import tempfile
import unittest

from ultron.credentials import masked_status, save_credentials
from ultron.engine import UltronEngine
from ultron.portfolio import PaperPortfolio
from ultron.session_state import (
    format_history, load_session, migrate_legacy, save_session)


def sizing():
    return {
        "paper_only": True, "quantity": 1000.0, "entry_fill": 0.01,
        "stop_price": 0.009, "target_price": 0.0115,
        "entry_cost": 10.01, "fee": 0.001, "slippage": 0.0005,
        "risk_budget": 0.25, "estimated_loss_at_stop": 0.2,
    }


class PersistenceRestartTests(unittest.TestCase):
    def test_key_survives_restart_masked(self):
        with tempfile.TemporaryDirectory() as folder:
            cfg = os.path.join(folder, "private_config")
            save_credentials(cfg, "gem-fake-123", "")
            # Nova "instância": relê do disco, sem devolver o segredo.
            state = masked_status(cfg)
            self.assertTrue(state["gemini"]["configured"])
            self.assertFalse(state["openrouter"]["configured"])
            self.assertTrue(state["gemini"]["saved_at"])
            self.assertNotIn("gem-fake-123", str(state))

    def test_entry_history_survives_restart(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "paper_portfolio.json")
            p = PaperPortfolio(path=path)
            p.open_position("PEPEUSDT", sizing(), candle_id=111)
            p.close_position(0.0115, "TARGET")
            p.record_decision({"entrada_simulada": False,
                               "responsavel": "risk",
                               "detalhe": "fora_dos_limites"})
            p.flush()
            reopened = PaperPortfolio(path=path)
            self.assertEqual(len(reopened.history()), 1)
            self.assertEqual(reopened.history()[0]["reason"], "TARGET")
            self.assertIsNone(reopened.position)
            text = format_history(reopened.history(), reopened.position,
                                  reopened.audit_log())
            self.assertIn("PEPEUSDT", text)
            self.assertIn("Último bloqueio", text)

    def test_open_position_survives_restart_via_engine(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "paper_portfolio.json")
            engine = UltronEngine(portfolio_path=path)
            engine.portfolio.open_position("PEPEUSDT", sizing(),
                                           candle_id=222)
            engine.flush()
            reopened = UltronEngine(portfolio_path=path)
            self.assertIsNotNone(reopened.position)
            self.assertEqual(reopened.position["entry"], 0.01)
            snap = reopened.history_snapshot()
            self.assertEqual(snap["position"]["symbol"], "PEPEUSDT")

    def test_session_survives_restart_without_keys(self):
        with tempfile.TemporaryDirectory() as folder:
            save_session(folder, {
                "active_tab": "ia", "ai_status": "Gemini: AGUARDAR",
                "scanner_text": "BTCUSDT 1 +1% 5/6",
                "updated_at": "08:50:20", "gemini_key": "segredo"})
            data = load_session(folder)
            self.assertEqual(data["active_tab"], "ia")
            self.assertEqual(data["updated_at"], "08:50:20")
            self.assertNotIn("segredo", str(data))

    def test_legacy_migration_preserves_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as folder:
            legacy = os.path.join(folder, "legacy")
            base = os.path.join(folder, "base")
            os.makedirs(legacy)
            PaperPortfolio(path=os.path.join(
                legacy, "paper_portfolio.json")).flush()
            save_credentials(os.path.join(legacy, "private_config"),
                             "gem-fake-999", "")
            migrated = migrate_legacy(base, [legacy])
            self.assertIn("paper_portfolio.json", migrated)
            self.assertTrue(masked_status(
                os.path.join(base, "private_config"))["gemini"]["configured"])
            # Segunda vez não sobrescreve nem duplica.
            self.assertEqual(migrate_legacy(base, [legacy]), [])
            self.assertTrue(os.path.exists(
                os.path.join(legacy, "paper_portfolio.json")))


if __name__ == "__main__":
    unittest.main()


class ProviderStateTests(unittest.TestCase):
    def test_masked_state_words_and_error(self):
        with tempfile.TemporaryDirectory() as folder:
            cfg = os.path.join(folder, "private_config")
            self.assertEqual(masked_status(cfg)["gemini"]["state"], "AUSENTE")
            save_credentials(cfg, "gem-fake-123", "")
            self.assertEqual(masked_status(cfg)["gemini"]["state"],
                             "CONFIGURADA")
            with open(os.path.join(cfg, "openrouter.env"), "w") as fh:
                fh.write("formato-invalido-sem-igual\n")
            self.assertEqual(masked_status(cfg)["openrouter"]["state"],
                             "ERRO")

    def test_classify_failure_without_secret(self):
        from ultron.ai_coordinator import classify_failure
        self.assertEqual(classify_failure(RuntimeError("HTTP 429 x")),
                         "HTTP_429")
        self.assertEqual(classify_failure(TimeoutError("timed out")),
                         "TIMEOUT")
        self.assertEqual(
            classify_failure(RuntimeError("GEMINI_API_KEY não configurada")),
            "SEM_CHAVE")
