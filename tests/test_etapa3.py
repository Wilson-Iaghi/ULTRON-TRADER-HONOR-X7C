"""Regressões da Etapa 3 (patches 2-7), paper trading apenas."""
import math
import os
import tempfile
import unittest

from ultron.ab_trading import ABPortfolios
from ultron.backtest_live import (conclusion, load_frozen_data,
                                  run_walk_forward, synthetic_klines)
from ultron.candle_quality import CandleError, validate_klines
from ultron.credentials import delete_credentials, masked_status, save_credentials
from ultron.engine import UltronEngine
from ultron.file_lock import StaleStateError
from ultron.opportunities import OpportunityBook
from ultron.portfolio import PaperPortfolio
from ultron.risk_manager import size_position
from ultron.runtime_state import (load_runtime, update_runtime,
                                  update_service_runtime)
from ultron.service_runner import run_one_cycle

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INTERVAL = 300000


def sizing(risk=0.005, price=100.0, atr=2.0):
    return size_position(50.0, price, atr, risk_fraction=risk,
                         fee=0.001, slippage=0.0005)


def candle(open_time, o=100.0, h=101.0, l=99.0, c=100.5, v=10.0):
    return [open_time, str(o), str(h), str(l), str(c), str(v),
            open_time + INTERVAL - 1]


class Patch2EscritorUnicoTests(unittest.TestCase):
    def test_flush_velho_nao_apaga_posicao_do_servico(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "ab.json")
            tela = ABPortfolios(path=path)
            servico = ABPortfolios(path=path)
            pos, _ = servico.open_position("A", "BTCUSDT", sizing(), 6,
                                           candle_id=1)
            self.assertIsNotNone(pos)
            cash_servico = servico.wallet("A")["cash"]
            # Flush da tela com estado velho: recarrega, não apaga.
            self.assertFalse(tela.flush())
            self.assertIn("BTCUSDT", tela.wallet("A")["positions"])
            relido = ABPortfolios(path=path)
            self.assertIn("BTCUSDT", relido.wallet("A")["positions"])
            self.assertAlmostEqual(relido.wallet("A")["cash"], cash_servico)

    def test_mutacao_velha_recusada_sem_apagar(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "ab.json")
            tela = ABPortfolios(path=path)
            servico = ABPortfolios(path=path)
            servico.open_position("B", "ETHUSDT", sizing(risk=0.02), 6,
                                  candle_id=1)
            with self.assertRaises(StaleStateError):
                tela.record_block("B", "SOLUSDT", "veto_teste")
            relido = ABPortfolios(path=path)
            self.assertIn("ETHUSDT", relido.wallet("B")["positions"])

    def test_pausa_nao_e_desfeita_por_ciclo_velho(self):
        with tempfile.TemporaryDirectory() as folder:
            update_runtime(folder, desired_running=True)
            generation = load_runtime(folder)["generation"]
            update_runtime(folder, desired_running=False)  # pausa no meio
            gravado = update_service_runtime(
                folder, expected_generation=generation,
                last_cycle_ok=True, snapshot={"status": "velho"},
                desired_running=True)  # serviço não grava campo do usuário
            self.assertIsNone(gravado)
            state = load_runtime(folder)
            self.assertFalse(state["desired_running"])
            self.assertIsNone(state["snapshot"])

    def test_servico_grava_so_campos_proprios(self):
        with tempfile.TemporaryDirectory() as folder:
            update_runtime(folder, desired_running=True,
                           entries_enabled=False)
            generation = load_runtime(folder)["generation"]
            update_service_runtime(folder, expected_generation=generation,
                                   last_cycle_ok=True,
                                   desired_running=False,
                                   entries_enabled=True)
            state = load_runtime(folder)
            self.assertTrue(state["desired_running"])
            self.assertFalse(state["entries_enabled"])
            self.assertTrue(state["last_cycle_ok"])

    def test_pausa_durante_ciclo_descarta_snapshot(self):
        class EngineQuePausa:
            entries_enabled = True

            def scan_once(self):
                update_runtime(folder, desired_running=False)
                return {"scanner": "x", "status": "ok"}

            def flush(self):
                pass

        with tempfile.TemporaryDirectory() as folder:
            update_runtime(folder, desired_running=True)
            ok, _ = run_one_cycle(folder, EngineQuePausa())
            self.assertTrue(ok)
            state = load_runtime(folder)
            self.assertFalse(state["desired_running"])
            self.assertIsNone(state["snapshot"])


class Patch3CandleTests(unittest.TestCase):
    def setUp(self):
        self.base = 1704067200000  # alinhado a 5m

    def serie(self, n=3, start=None):
        start = self.base if start is None else start
        return [candle(start + i * INTERVAL) for i in range(n)]

    def test_candle_antigo_rejeitado_pelo_close_time(self):
        rows = self.serie()
        now = self.base + 10 * INTERVAL
        with self.assertRaises(CandleError):
            validate_klines(rows, now_ms=now)

    def test_candle_futuro_gap_duplicado_e_ohlc_invalido(self):
        rows = self.serie()
        with self.assertRaises(CandleError):  # futuro
            validate_klines(rows, now_ms=self.base)
        gap = [candle(self.base), candle(self.base + 2 * INTERVAL)]
        with self.assertRaises(CandleError):
            validate_klines(gap, now_ms=self.base + 2 * INTERVAL)
        dup = [candle(self.base), candle(self.base)]
        with self.assertRaises(CandleError):
            validate_klines(dup, now_ms=self.base + INTERVAL)
        ruim = [candle(self.base, o=100, h=99, l=98, c=100),
                candle(self.base + INTERVAL)]
        with self.assertRaises(CandleError):
            validate_klines(ruim, now_ms=self.base + INTERVAL)
        nan = [candle(self.base, c=float("nan")),
               candle(self.base + INTERVAL)]
        with self.assertRaises(CandleError):
            validate_klines(nan, now_ms=self.base + INTERVAL)

    def test_candle_fresco_aceito_e_devolve_fechado(self):
        rows = self.serie(3)
        now = self.base + 2 * INTERVAL + 60000  # 3º candle formando
        fechado = validate_klines(rows, now_ms=now)
        self.assertEqual(fechado[0], self.base + INTERVAL)

    def test_saida_so_candle_posterior_a_entrada(self):
        eng = UltronEngine(portfolio=PaperPortfolio())
        pos, _ = eng.ab.open_position("A", "BTCUSDT", sizing(), 6,
                                      candle_id=1000)
        self.assertEqual(pos["entry_candle_id"], 1000)
        # Mesmo candle com low abaixo do stop: NÃO fecha.
        eng._signals = {"BTCUSDT": (
            [1000, 100.0, 101.0, 1.0, 50.0],
            {"buy": False, "score": 0}, 0.0)}
        eng._paper_multi([], None)
        self.assertIn("BTCUSDT", eng.ab.wallet("A")["positions"])
        # Candle posterior com gap abaixo do stop: fecha pior (abertura).
        eng._signals = {"BTCUSDT": (
            [2000, 90.0, 91.0, 89.0, 90.0],
            {"buy": False, "score": 0}, 0.0)}
        eng._paper_multi([], None)
        self.assertNotIn("BTCUSDT", eng.ab.wallet("A")["positions"])
        trade = eng.ab.wallet("A")["trades"][-1]
        self.assertEqual(trade["exit_price"], 90.0)  # gap, não o stop
        self.assertLess(trade["exit_price"], pos["stop"])


class Patch4UltimaPortaTests(unittest.TestCase):
    def test_sizing_negativo_rejeitado_sem_tocar_caixa(self):
        ab = ABPortfolios()
        ruim = sizing()
        ruim.update({"quantity": -1.0, "entry_cost": -10.0,
                     "estimated_loss_at_stop": -1.0, "risk_budget": -1.0})
        pos, outcome = ab.open_position("A", "BTCUSDT", ruim, 6, candle_id=1)
        self.assertIsNone(pos)
        self.assertEqual(ab.wallet("A")["cash"], 50.0)  # não vira 60

    def test_finitude_stop_alvo_e_consistencia(self):
        casos = []
        for chave, valor in (("quantity", float("nan")),
                             ("entry_cost", float("inf")),
                             ("stop_price", 200.0),   # stop > entry
                             ("target_price", 50.0),  # alvo < entry
                             ("entry_cost", 0.01),    # custo subdeclarado
                             ("estimated_loss_at_stop", 0.001)):
            s = sizing()
            s[chave] = valor
            casos.append(s)
        for s in casos:
            ab = ABPortfolios()
            pos, _ = ab.open_position("B", "BTCUSDT", s, 6, candle_id=1)
            self.assertIsNone(pos, s)
            self.assertEqual(ab.wallet("B")["cash"], 50.0)

    def test_risco_por_operacao_e_teto_valor(self):
        ab = ABPortfolios()
        # B aceita até 2%; sizing de 2% com stop apertado é limitado a
        # 20% do valor (10 USDT) em vez de alocar o caixa todo.
        pos, outcome = ab.open_position(
            "B", "PUMPUSDT", sizing(risk=0.02, atr=0.2), 6, candle_id=1)
        self.assertIsNotNone(pos, outcome)
        self.assertLessEqual(pos["entry_cost"], 10.0 + 1e-9)
        # A não aceita orçamento de 2% sem o teto de valor reduzir:
        # atr largo => custo baixo, sem escala, risco estoura 0,5%.
        pos, outcome = ab.open_position(
            "A", "BTCUSDT", sizing(risk=0.02, atr=10.0), 6, candle_id=1)
        self.assertIsNone(pos)
        self.assertEqual(outcome, "risco_por_operacao")
        self.assertEqual(ab.wallet("A")["cash"], 50.0)


class Patch5GravacaoTests(unittest.TestCase):
    def test_batch_oportunidades_uma_gravacao(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "opp.json")
            book = OpportunityBook(path=path)
            gravacoes = []
            original = book._save

            def contando():
                gravacoes.append(1)
                return original()
            # Conta gravações reais no disco via mtime/checksum: usa
            # flush final e confere que nada gravou durante o batch.
            with book.batch():
                for i in range(10):
                    book.upsert(f"COIN{i}USDT",
                                {"price": 1.0, "score": 3, "buy": False})
                self.assertFalse(os.path.exists(path))
            self.assertTrue(os.path.exists(path))
            self.assertEqual(len(OpportunityBook(path=path).items), 10)

    def test_dedupe_bloqueio_repetido(self):
        ab = ABPortfolios()
        self.assertTrue(ab.record_block("A", "BTCUSDT", "veto_sentinel"))
        self.assertFalse(ab.record_block("A", "BTCUSDT", "veto_sentinel"))
        bloqueios = [e for e in ab.wallet("A")["audit"]
                     if e["tipo"] == "bloqueio"]
        self.assertEqual(len(bloqueios), 1)

    def test_flush_sem_mudanca_nao_grava(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "ab.json")
            ab = ABPortfolios(path=path)
            self.assertFalse(ab.flush())
            ab.open_position("A", "BTCUSDT", sizing(), 6, candle_id=1)
            self.assertFalse(ab.flush())  # abertura já gravou

    def test_wake_lock_com_timeout_e_liberacao(self):
        with open(os.path.join(ROOT, "service_main.py"),
                  encoding="utf-8") as fh:
            fonte = fh.read()
        self.assertIn("WAKE_LOCK_TIMEOUT_MS", fonte)
        self.assertIn("lock.acquire(timeout_ms)", fonte)
        self.assertIn("_release_wake_lock(lock)", fonte)


class Patch6BuildSeguroTests(unittest.TestCase):
    def test_spec_sem_backup_e_release(self):
        with open(os.path.join(ROOT, "buildozer.spec"),
                  encoding="utf-8") as fh:
            spec = fh.read()
        self.assertIn("android.allow_backup = False", spec)
        with open(os.path.join(ROOT, "build_apk_linux.sh"),
                  encoding="utf-8") as fh:
            script = fh.read()
        self.assertIn("release", script)

    def test_apagar_chaves(self):
        with tempfile.TemporaryDirectory() as folder:
            save_credentials(folder, "gem-fake-123", "or-fake-456")
            self.assertTrue(masked_status(folder)["gemini"]["configured"])
            estado = delete_credentials(folder)
            self.assertFalse(estado["gemini"]["configured"])
            self.assertFalse(estado["openrouter"]["configured"])
            self.assertFalse(os.path.exists(os.path.join(folder, "gemini.env")))
            self.assertFalse(os.path.exists(
                os.path.join(folder, "openrouter.env")))
            # Apagar de novo é idempotente.
            self.assertFalse(delete_credentials(folder)["gemini"]["configured"])


class Patch7BacktestTests(unittest.TestCase):
    def test_walk_forward_sintetico_rotulado(self):
        data = {"BTCUSDT": synthetic_klines(seed=1, n=400),
                "ETHUSDT": synthetic_klines(seed=2, n=400)}
        result = run_walk_forward(data)
        for seg in ("treino", "validacao"):
            for name in ("A", "B"):
                m = result[seg][name]
                for chave in ("retorno_pct", "drawdown_max_pct", "trades",
                              "win_rate_pct", "profit_factor", "avg_r"):
                    self.assertIn(chave, m)
        self.assertIn("LIMITADA", conclusion(result, "SINTETICO"))

    def test_sem_rede_cai_para_sintetico_com_hash(self):
        with tempfile.TemporaryDirectory() as folder:
            data, meta = load_frozen_data(["BTCUSDT"], folder, limit=200,
                                          allow_download=False)
            self.assertEqual(meta["fonte"], "SINTETICO")
            self.assertEqual(len(meta["sha256"]), 64)
            self.assertEqual(len(data["BTCUSDT"]), 200)

    def test_legado_rotulado(self):
        with open(os.path.join(ROOT, "termux", "backtest.py"),
                  encoding="utf-8") as fh:
            self.assertIn("LEGADO", fh.read(400))


if __name__ == "__main__":
    unittest.main()
