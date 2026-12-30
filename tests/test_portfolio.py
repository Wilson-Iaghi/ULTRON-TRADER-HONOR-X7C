"""Fase 2: Paper Portfolio/Ledger persistente, recuperação e integridade."""
import json
import os
import tempfile
import unittest
from unittest import mock

from ultron.engine import UltronEngine
from ultron.portfolio import PaperPortfolio, PortfolioCorrompido
from ultron.risk_manager import size_position

SIG = {"price": 0.00001, "atr": 0.0000005, "score": 6, "buy": True}


def row(cid, high="0.0000105", low="0.0000095"):
    return [cid, "0.00001", high, low, "0.00001"]


class TestPortfolio(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "paper.json")

    def tearDown(self):
        self.tmp.cleanup()

    def test_abertura_fechamento_e_integridade(self):
        pf = PaperPortfolio(path=self.path)
        sizing = size_position(50.0, SIG["price"], SIG["atr"])
        pos = pf.open_position("PEPEUSDT", sizing, candle_id=1)
        self.assertAlmostEqual(pf.cash, 50.0 - sizing["entry_cost"])
        trade = pf.close_position(pos["target"], "TARGET")
        self.assertEqual(trade["status"], "fechada")
        self.assertAlmostEqual(pf.cash, 50.0 + trade["pnl_liquido"])
        self.assertAlmostEqual(pf.realized_pnl(), trade["pnl_liquido"])
        self.assertIsNone(pf.position)
        tipos = [e["tipo"] for e in pf.audit_log()]
        self.assertEqual(tipos, ["abertura", "fechamento"])

    def test_reinicializacao_com_posicao_aberta(self):
        e = UltronEngine(portfolio_path=self.path)
        self.assertEqual(e._paper_pepe(row(1), dict(SIG)),
                         "Compra PEPE simulada")
        caixa, pos = e.cash, e.position
        e2 = UltronEngine(portfolio_path=self.path)  # "reinicia o app"
        self.assertAlmostEqual(e2.cash, caixa)
        self.assertEqual(e2.position["trade_id"], pos["trade_id"])
        self.assertEqual(e2.last_pepe_candle, 1)
        # Mesmo candle após reinício: não duplica entrada.
        self.assertIsNone(e2._paper_pepe(row(1), dict(SIG)))
        self.assertAlmostEqual(e2.cash, caixa)
        # Stop no candle seguinte fecha e persiste.
        status = e2._paper_pepe(row(2, low="0.000001"), dict(SIG))
        self.assertEqual(status, "Posição fechada: STOP")
        e3 = UltronEngine(portfolio_path=self.path)
        self.assertIsNone(e3.position)
        self.assertEqual(len(e3.portfolio.history()), 1)
        self.assertAlmostEqual(
            e3.cash, 50.0 + e3.portfolio.history()[0]["pnl_liquido"])

    def test_bloqueio_registrado_e_decisao_restaurada(self):
        e = UltronEngine(
            portfolio_path=self.path,
            sentinel_fn=lambda *a, **k: {"liberado": False,
                                         "motivo": "trava_perda_diaria"})
        self.assertIn("Bloqueado", e._paper_pepe(row(1), dict(SIG)))
        e2 = UltronEngine(portfolio_path=self.path)
        self.assertFalse(e2.last_decision["entrada_simulada"])
        bloqueios = [x for x in e2.portfolio.audit_log()
                     if x["tipo"] == "bloqueio"]
        self.assertEqual(len(bloqueios), 1)
        self.assertEqual(e2.cash, 50.0)

    def test_duplicidade_nao_duplica(self):
        pf = PaperPortfolio(path=self.path)
        sizing = size_position(50.0, SIG["price"], SIG["atr"])
        pf.open_position("PEPEUSDT", sizing, candle_id=7)
        caixa = pf.cash
        pf.open_position("PEPEUSDT", sizing, candle_id=7)  # repetição
        self.assertAlmostEqual(pf.cash, caixa)
        trade = pf.close_position(0.00002, "TARGET")
        caixa = pf.cash
        de_novo = pf.close_position(0.00002, "TARGET")  # repetição
        self.assertEqual(de_novo["trade_id"], trade["trade_id"])
        self.assertAlmostEqual(pf.cash, caixa)
        self.assertEqual(len(pf.history()), 1)

    def test_arquivo_corrompido_fail_closed(self):
        pf = PaperPortfolio(path=self.path)
        sizing = size_position(50.0, SIG["price"], SIG["atr"])
        pf.open_position("PEPEUSDT", sizing, candle_id=1)
        pf.close_position(0.00002, "TARGET")
        # Adultera o principal: checksum detecta, backup íntegro restaura.
        with open(self.path, encoding="utf-8") as fh:
            doc = json.load(fh)
        doc["payload"]["cash"] = 999999.0
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(doc, fh)
        pf2 = PaperPortfolio(path=self.path)
        self.assertTrue(pf2.recovered_from_backup)
        self.assertNotEqual(pf2.cash, 999999.0)
        self.assertTrue(any(e["tipo"] == "recuperacao_backup"
                            for e in pf2.audit_log()))
        # Corrompe principal e backup: erro claro, arquivos preservados.
        for alvo in (self.path, self.path + ".bak"):
            with open(alvo, "w", encoding="utf-8") as fh:
                fh.write("{quebrado")
        with self.assertRaises(PortfolioCorrompido):
            PaperPortfolio(path=self.path)
        self.assertTrue(os.path.exists(self.path))

    def test_falha_de_gravacao_sem_registro_incompleto(self):
        pf = PaperPortfolio(path=self.path)
        sizing = size_position(50.0, SIG["price"], SIG["atr"])
        with mock.patch("ultron.portfolio.os.replace",
                        side_effect=OSError("disco cheio")):
            with self.assertRaises(OSError):
                pf.open_position("PEPEUSDT", sizing, candle_id=1)
        self.assertIsNone(pf.position)       # memória desfeita
        self.assertEqual(pf.cash, 50.0)
        pf2 = PaperPortfolio(path=self.path)  # disco sem meia operação
        self.assertIsNone(pf2.position)
        self.assertEqual(pf2.cash, 50.0)

    def test_virada_de_dia(self):
        pf = PaperPortfolio(path=self.path, day="2026-12-29")
        self.assertTrue(pf.roll_day("2026-12-30", 47.5))
        self.assertEqual(pf.day_start, 47.5)
        self.assertFalse(pf.roll_day("2026-12-30", 99.0))  # mesmo dia
        pf2 = PaperPortfolio(path=self.path, day="2026-12-30")
        self.assertEqual(pf2.day_start, 47.5)

    def test_registro_encerrado_imutavel_e_exportacao(self):
        pf = PaperPortfolio(path=self.path)
        sizing = size_position(50.0, SIG["price"], SIG["atr"])
        pf.open_position("PEPEUSDT", sizing, candle_id=1)
        trade = pf.close_position(0.00002, "TARGET")
        self.assertTrue(pf.add_audit_event(
            "corr-1", "correcao", "conferido manualmente"))
        self.assertFalse(pf.add_audit_event(
            "corr-1", "correcao", "duplicado"))
        self.assertEqual(pf.history()[0]["pnl_liquido"],
                         trade["pnl_liquido"])  # intacto
        dados = json.loads(pf.export_json())
        self.assertTrue(dados["paper_only"])
        self.assertEqual(len(dados["trades"]), 1)
        csv_texto = pf.export_csv()
        self.assertIn("trade_id", csv_texto.splitlines()[0])
        self.assertIn(trade["trade_id"], csv_texto)

    def test_pnl_nao_realizado(self):
        pf = PaperPortfolio(path=self.path)
        sizing = size_position(50.0, SIG["price"], SIG["atr"])
        pos = pf.open_position("PEPEUSDT", sizing, candle_id=1)
        self.assertAlmostEqual(
            pf.unrealized_pnl(pos["entry"]),
            pos["qty"] * pos["entry"] - pos["entry_cost"])
        self.assertAlmostEqual(pf.equity(pos["entry"]),
                               pf.cash + pos["qty"] * pos["entry"])


if __name__ == "__main__":
    unittest.main()
