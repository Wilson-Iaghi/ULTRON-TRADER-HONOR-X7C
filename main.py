import os
import threading
import time
from kivy.app import App
from kivy.clock import Clock
from kivy.lang import Builder
from kivy.properties import StringProperty, BooleanProperty
from kivy.uix.boxlayout import BoxLayout
from ultron.engine import UltronEngine
from ultron.ai_coordinator import coordinate
from ultron.gemini_client import analyze as gemini_analyze
from ultron.openrouter_client import analyze as openrouter_analyze
from ultron.credentials import save_credentials, configured_status

KV = """
<RootUI>:
    orientation: "vertical"
    padding: "14dp"
    spacing: "8dp"
    canvas.before:
        Color:
            rgba: (0.035, 0.055, 0.085, 1)
        Rectangle:
            pos: self.pos
            size: self.size
    Label:
        text: "ULTRON TRADER"
        font_size: "25sp"
        bold: True
        color: (0.25, 0.95, 0.55, 1)
        size_hint_y: None
        height: "38dp"
    Label:
        text: "BINANCE SPOT  •  PAPER TRADING"
        font_size: "11sp"
        color: (0.65, 0.75, 0.85, 1)
        size_hint_y: None
        height: "18dp"
    GridLayout:
        cols: 2
        size_hint_y: None
        height: "90dp"
        spacing: "8dp"
        Label:
            text: "PATRIMÔNIO\\n" + root.equity
            color: (1,1,1,1)
            font_size: "16sp"
            bold: True
        Label:
            text: "SALDO\\n" + root.cash
            color: (1,1,1,1)
            font_size: "16sp"
        Label:
            text: "PEPE/USDT\\n" + root.pepe_price
            color: (0.3,0.9,0.6,1)
            font_size: "15sp"
        Label:
            text: "SINAL PEPE\\n" + root.pepe_signal
            color: (1,1,1,1)
            font_size: "15sp"
    BoxLayout:
        size_hint_y: None
        height: "42dp"
        spacing: "8dp"
        Button:
            text: "INICIAR"
            on_release: root.start_bot()
            background_color: (0.05, 0.55, 0.28, 1)
        Button:
            text: "PAUSAR"
            on_release: root.stop_bot()
            background_color: (0.65, 0.18, 0.18, 1)
    Label:
        text: "SCANNER MULTIMOEDAS"
        size_hint_y: None
        height: "22dp"
        color: (0.25, 0.95, 0.55, 1)
        bold: True
    ScrollView:
        do_scroll_x: False
        size_hint_y: None
        height: "145dp"
        Label:
            text: root.scanner_text
            size_hint_y: None
            height: self.texture_size[1] + dp(20)
            text_size: self.width, None
            halign: "left"
            valign: "top"
            color: (0.88, 0.92, 0.96, 1)
            font_size: "12sp"
    Label:
        text: "CENTRAL MULTI-IA"
        size_hint_y: None
        height: "22dp"
        color: (0.25, 0.95, 0.55, 1)
        bold: True
    Label:
        text: root.ai_status
        size_hint_y: None
        height: "72dp"
        text_size: self.width - dp(8), None
        halign: "left"
        valign: "middle"
        color: (0.85, 0.9, 1, 1)
        font_size: "11sp"
    TextInput:
        id: gemini_key
        hint_text: "Chave Gemini (opcional)"
        password: True
        multiline: False
        size_hint_y: None
        height: "36dp"
    TextInput:
        id: openrouter_key
        hint_text: "Chave OpenRouter (opcional)"
        password: True
        multiline: False
        size_hint_y: None
        height: "36dp"
    Button:
        text: "SALVAR CHAVES NO CELULAR"
        size_hint_y: None
        height: "38dp"
        on_release: root.save_provider_keys(gemini_key.text, openrouter_key.text)
    Label:
        text: root.status
        size_hint_y: None
        height: "58dp"
        text_size: self.width - dp(8), None
        halign: "left"
        valign: "middle"
        color: (0.7, 0.8, 0.9, 1)
        font_size: "10sp"
"""

class RootUI(BoxLayout):
    equity = StringProperty("50.00 USDT")
    cash = StringProperty("50.00 USDT")
    pepe_price = StringProperty("Aguardando")
    pepe_signal = StringProperty("Aguardando")
    scanner_text = StringProperty("Toque em INICIAR para analisar os mercados.")
    status = StringProperty("Paper Trading ativo. Nenhuma ordem real será enviada.")
    ai_status = StringProperty("Gemini: NÃO CONFIGURADO  •  OpenRouter: NÃO CONFIGURADO\\nConsenso: AGUARDAR")
    running = BooleanProperty(False)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        base = App.get_running_app().user_data_dir
        self.config_dir = os.path.join(base, "private_config")
        os.makedirs(self.config_dir, mode=0o700, exist_ok=True)
        os.environ["ULTRON_CONFIG_DIR"] = self.config_dir
        self.engine = UltronEngine(portfolio_path=os.path.join(base, "paper_portfolio.json"))
        self.worker = None
        self._refresh_key_status()

    def _refresh_key_status(self):
        state = configured_status(self.config_dir)
        self.status = ("Chaves locais: Gemini " +
                       ("configurada" if state["gemini_configured"] else "ausente") +
                       " | OpenRouter " +
                       ("configurada" if state["openrouter_configured"] else "ausente") +
                       ". Campos vazios preservam chaves salvas.")

    def save_provider_keys(self, gemini_key, openrouter_key):
        try:
            state = save_credentials(self.config_dir, gemini_key, openrouter_key)
            self.ids.gemini_key.text = ""
            self.ids.openrouter_key.text = ""
            self.status = ("Chaves salvas no armazenamento privado do app. Gemini " +
                           ("OK" if state["gemini_configured"] else "ausente") +
                           " | OpenRouter " +
                           ("OK" if state["openrouter_configured"] else "ausente") +
                           ". Não são exibidas nem registradas em logs.")
        except Exception:
            self.status = "Não foi possível salvar as chaves. Verifique os campos e tente novamente."

    def start_bot(self):
        if self.running:
            return
        self.running = True
        self.status = "Conectando aos dados públicos da Binance e consultando provedores configurados..."
        self.worker = threading.Thread(target=self._loop, daemon=True)
        self.worker.start()

    def stop_bot(self):
        self.running = False
        self.status = "Solicitando pausa... nenhuma ordem real é enviada."

    def _loop(self):
        while self.running:
            try:
                snapshot = self.engine.scan_once()
                ai_snapshot = {
                    "symbol": "PEPEUSDT", "price": snapshot.get("pepe_price"),
                    "signal": snapshot.get("pepe_signal"),
                    "scanner": snapshot.get("scanner", "")[:5000], "paper_only": True,
                }
                ai = coordinate(ai_snapshot, gemini_analyze, openrouter_analyze, timeout=35)
                snapshot["ai_status"] = (
                    "Gemini: " + ai["gemini"].get("status", "ABSTENCAO")
                    + " / " + ai["gemini"].get("decision", "AGUARDAR")
                    + " (" + str(ai["gemini"].get("latency_ms", 0)) + " ms)\\n"
                    + "OpenRouter: " + ai["openrouter"].get("status", "ABSTENCAO")
                    + " / " + ai["openrouter"].get("decision", "AGUARDAR")
                    + " (" + str(ai["openrouter"].get("latency_ms", 0)) + " ms)\\n"
                    + "Consenso: " + ai["consensus"]
                )
                Clock.schedule_once(lambda dt, s=snapshot: self._update_ui(s))
            except Exception as exc:
                # Diagnóstico curto e sanitizado: nunca mostrar URLs, tokens ou chaves.
                detail = str(exc).replace("\n", " ").replace("\r", " ").strip()
                detail = detail[:100] if detail else "sem detalhes"
                diagnostic = (
                    "Falha na consulta de mercado [" + type(exc).__name__ + "]: "
                    + detail + ". Nova tentativa em 30s; Paper Trading bloqueado."
                )
                Clock.schedule_once(lambda dt, msg=diagnostic: setattr(
                    self, "status", msg))
            for _ in range(30):
                if not self.running:
                    break
                time.sleep(1)
        Clock.schedule_once(lambda dt: setattr(self, "status", "Robô pausado."))

    def _update_ui(self, s):
        self.equity = f'{s["equity"]:.4f} USDT'
        self.cash = f'{s["cash"]:.4f} USDT'
        self.pepe_price = s["pepe_price"]
        self.pepe_signal = s["pepe_signal"]
        self.scanner_text = s["scanner"]
        self.status = s["status"]
        self.ai_status = s.get("ai_status", "Gemini: AGUARDAR  •  OpenRouter: AGUARDAR\\nConsenso: AGUARDAR")

class UltronAndroidApp(App):
    def build(self):
        Builder.load_string(KV)
        return RootUI()

if __name__ == "__main__":
    UltronAndroidApp().run()
