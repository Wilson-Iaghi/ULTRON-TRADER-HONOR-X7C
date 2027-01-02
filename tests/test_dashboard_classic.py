"""Dashboard classico: ordem visual sem remover modulos (paper only)."""
import pathlib
import unittest

MAIN = pathlib.Path(__file__).resolve().parents[1].joinpath(
    "main.py").read_text(encoding="utf-8")


class DashboardClassicTests(unittest.TestCase):
    def test_topo_tabela_informacoes_e_botoes(self):
        for label in ("INFORMAÇÕES DA SESSÃO", "Saldo simulado A+B", "PNL do dia", "Posição",
                      "Atualizado", "TableCell", "ultron_logo.png", "Exportar diário da simulação",
                      "Pausar monitoramento", "Iniciar monitoramento"):
            self.assertIn(label, MAIN)
        # Exportar saiu do topo: agora vive na aba Relatórios.
        self.assertLess(MAIN.index("id: tab_relatorios"),
                        MAIN.index("Exportar diário da simulação"))
        self.assertNotIn("CAIXA A+B SIMULADO", MAIN)

    def test_abas_classicas_e_secoes_preservadas(self):
        for label in ("Mercados", "Radar", "Smart Money", "DEX",
                      "ULTRON IA", "Multiativos", "Carteiras A/B",
                      "Money Mgr", "Indicadores",
                      "RISCO E VARREDURA", "CENTRAL MULTI-IA",
                      "INDICADORES FASE 1", "MULTIATIVOS B3/ETF"):
            self.assertIn(label, MAIN)
        # Risco tem aba propria, depois da Central Multi-IA.
        self.assertLess(MAIN.index("id: tab_risco"),
                        MAIN.index("id: sec_risco"))

    def test_sem_modulo_honesto_e_paper_only(self):
        self.assertIn("ainda nao tem modulo", MAIN)
        self.assertIn("nenhuma ordem real", MAIN)
        self.assertIn("Sentinel e Risk", MAIN)


if __name__ == "__main__":
    unittest.main()
