"""Dashboard moderno em abas: organização sem mudar motor/risco."""
import pathlib
import unittest

from ultron.dashboard_tabs import TAB_DEFS, TAB_ORDER, normalize_tab, tab_content

ROOT = pathlib.Path(__file__).resolve().parents[1]
MAIN = (ROOT / "main.py").read_text(encoding="utf-8")
SPEC = (ROOT / "buildozer.spec").read_text(encoding="utf-8")


class DashboardTabsTests(unittest.TestCase):
    def test_oito_abas_na_ordem_pedida(self):
        self.assertEqual(
            TAB_ORDER,
            ("inicio", "sessao", "cripto", "multiativos", "ia", "risco",
             "config", "relatorios"))
        self.assertEqual(
            [TAB_DEFS[name]["label"] for name in TAB_ORDER],
            ["Início", "Sessão", "Cripto", "Multiativos", "IA", "Risco",
             "Config", "Relatórios"])
        for name in TAB_ORDER:
            self.assertIn(f'id: tab_{name}', MAIN)
            self.assertIn(f'root.select_tab("{name}")', MAIN)
            title, text = tab_content(name)
            self.assertTrue(title)
            self.assertIn("Status:", text)

    def test_cada_caixa_na_sua_aba(self):
        pos = {name: MAIN.index(f'id: tab_{name}') for name in TAB_ORDER}
        # Ordem física das páginas no KV (Config pode vir após
        # Relatórios; visibilidade é pela aba ativa, não pela ordem).
        self.assertLess(pos["inicio"], MAIN.index("Saldo simulado A+B"))
        self.assertLess(MAIN.index("Saldo simulado A+B"), pos["sessao"])
        self.assertLess(pos["sessao"], MAIN.index("id: sec_sessao"))
        self.assertLess(MAIN.index("id: sec_sessao"), pos["cripto"])
        self.assertLess(pos["cripto"], MAIN.index("id: sec_mercados"))
        self.assertLess(MAIN.index("id: sec_indicadores"),
                        MAIN.index("id: sec_tokens"))
        self.assertLess(MAIN.index("id: sec_tokens"),
                        pos["multiativos"])
        self.assertIn("TOKENS/MEMECOIN", MAIN)
        self.assertIn("root.refresh_tokens()", MAIN)
        self.assertIn("root.tokens_text", MAIN)
        self.assertEqual(normalize_tab("tokens"), "cripto")
        self.assertLess(pos["multiativos"], MAIN.index("id: sec_ia"))
        self.assertLess(pos["ia"], pos["risco"])
        self.assertLess(pos["risco"], MAIN.index("id: sec_risco"))
        self.assertLess(pos["relatorios"],
                        MAIN.index("Exportar diário da simulação"))
        self.assertLess(pos["config"], MAIN.index("id: gemini_key"))
        self.assertLess(pos["config"], MAIN.index("id: fred_key"))

    def test_abas_antigas_sessao_traduzidas(self):
        self.assertEqual(normalize_tab("mercados"), "cripto")
        self.assertEqual(normalize_tab("operacoes"), "cripto")
        self.assertEqual(normalize_tab("historico"), "relatorios")
        self.assertEqual(normalize_tab("desconhecida"), "inicio")
        self.assertEqual(normalize_tab(None), "inicio")

    def test_chaves_persistentes_mascaradas_sem_segredo_embutido(self):
        self.assertIn("CHAVES DE API REGISTRADAS NESTE APARELHO", MAIN)
        self.assertIn("Cole uma vez", MAIN)
        self.assertIn("autosave_pending_keys", MAIN)
        self.assertIn("masked_status", MAIN)
        self.assertIn("password: True", MAIN)
        # Nenhum valor de chave no código/spec desta entrega.
        for marker in ("sk-", "gsk_", "AIza"):
            self.assertNotIn(marker, MAIN)
            self.assertNotIn(marker, SPEC)

    def test_botoes_sem_camada_invisivel_de_aba_inativa(self):
        # Regressao 1.4.7/1.4.8: pagina inativa height=0/disabled
        # mantinha filhos em tamanho cheio sobre a tela e widget
        # disabled que colide consome o toque no Kivy, bloqueando
        # todos os botoes. So a pagina ativa fica na arvore.
        self.assertNotIn("disabled: root.active_tab", MAIN)
        self.assertNotIn('else dp(0)\n                opacity: 1 if root.active_tab', MAIN)
        self.assertIn("def _sync_tab_pages(self):", MAIN)
        self.assertIn("def on_active_tab(self, *_args):", MAIN)
        self.assertIn("remove_widget(widget)", MAIN)
        self.assertIn("content.add_widget(active, index=1)", MAIN)
        for handler in ("root.toggle_monitoring()",
                        "root.refresh_multiativos()",
                        "root.refresh_tokens()",
                        "root.export_diary()",
                        "root.save_provider_keys("):
            self.assertIn(handler, MAIN)

    def test_paper_risco_e_tls_preservados(self):
        self.assertIn("nenhuma ordem real", MAIN)
        self.assertIn("Sentinel e Risk", MAIN)
        self.assertIn("certifi", SPEC)
        self.assertIn("version = 1.5.2", SPEC)
        self.assertIn("assets/ultron_logo.png", MAIN)
        self.assertIn("INFORMAÇÕES DA SESSÃO", MAIN)
        self.assertIn("TableCell", MAIN)
        self.assertIn("package.name = ultronlab2", SPEC)


if __name__ == "__main__":
    unittest.main()
