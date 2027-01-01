"""Dashboard classico: ordem visual sem remover modulos (paper only)."""
import pathlib
import unittest

MAIN = pathlib.Path(__file__).resolve().parents[1].joinpath(
    "main.py").read_text(encoding="utf-8")


class DashboardClassicTests(unittest.TestCase):
    def test_topo_classico_quatro_cards_e_botoes(self):
        for label in ("SALDO SIMULADO A+B", "PNL DO DIA", "POSIÇÃO",
                      "ATUALIZADO", "Exportar diário da simulação",
                      "Pausar monitoramento", "Iniciar monitoramento"):
            self.assertIn(label, MAIN)
        self.assertLess(MAIN.index("Exportar diário da simulação"),
                        MAIN.index("root.monitor_label"))
        self.assertNotIn("CAIXA A+B SIMULADO", MAIN)

    def test_abas_classicas_e_secoes_preservadas(self):
        for label in ("Mercados", "Radar", "Smart Money", "DEX Trending",
                      "ULTRON IA", "Multiativos", "Carteiras A/B",
                      "Money Manager", "Indicadores",
                      "RISCO E VARREDURA", "CENTRAL MULTI-IA",
                      "INDICADORES FASE 1", "MULTIATIVOS B3/ETF"):
            self.assertIn(label, MAIN)
        # Risco logo apos painel das abas, antes do scanner.
        self.assertLess(MAIN.index("id: sec_risco"),
                        MAIN.index("id: sec_mercados"))

    def test_sem_modulo_honesto_e_paper_only(self):
        self.assertIn("ainda nao tem modulo", MAIN)
        self.assertIn("nenhuma ordem real", MAIN)
        self.assertIn("Sentinel e Risk", MAIN)


if __name__ == "__main__":
    unittest.main()
