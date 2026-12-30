import os
import threading
import time

from kivy.app import App
from kivy.clock import Clock
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import StringProperty, BooleanProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.core.window import Window

from ultron.engine import UltronEngine
from ultron.ai_coordinator import coordinate
from ultron.gemini_client import analyze as gemini_analyze
from ultron.openrouter_client import analyze as openrouter_analyze
from ultron.credentials import save_credentials, configured_status


KV = """
<SectionTitle@Label>:
    size_hint_y: None
    height: "30dp"
    color: (0.25, 0.95, 0.55, 1)
    bold: True
    font_size: "15sp"
    halign: "left"
    valign: "middle"
    text_size: self.size

<InfoCard@BoxLayout>:
    orientation: "vertical"
    padding: "12dp"
    spacing: "4dp"
    size_hint_y: None
    height: "82dp"
    canvas.before:
        Color:
            rgba: (0.08, 0.11, 0.16, 1)
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(10)]

<RootUI>:
    orientation: "vertical"
    padding: "12dp"
    canvas.before:
        Color:
            rgba: (0.035, 0.055, 0.085, 1)
        Rectangle:
            pos: self.pos
            size: self.size

    ScrollView:
        id: page_scroll
        do_scroll_x: False
        do_scroll_y: True
        bar_width: dp(4)
        scroll_type: ["bars", "content"]
        GridLayout:
            id: page_content
            cols: 1
            spacing: dp(12)
            padding: dp(2), dp(4), dp(2), dp(24)
            size_hint_y: None
            height: self.minimum_height

            Label:
                text: "ULTRON TRADER"
                font_size: "26sp"
                bold: True
                color: (0.25, 0.95, 0.55, 1)
                size_hint_y: None
                height: dp(42)

            Label:
                text: "BINANCE SPOT  •  PAPER TRADING"
                font_size: "11sp"
                color: (0.65, 0.75, 0.85, 1)
                size_hint_y: None
                height: dp(20)

            GridLayout:
                cols: 2
                spacing: dp(8)
                size_hint_y: None
                height: dp(172)
                InfoCard:
                    Label:
                        text: "PATRIMÔNIO"
                        color: (0.68, 0.76, 0.85, 1)
                        font_size: "11sp"
                        halign: "left"
                    Label:
                        text: root.equity
                        color: (1, 1, 1, 1)
                        bold: True
                        font_size: "17sp"
                        halign: "left"
                InfoCard:
                    Label:
                        text: "SALDO DISPONÍVEL"
                        color: (0.68, 0.76, 0.85, 1)
                        font_size: "11sp"
                        halign: "left"
                    Label:
                        text: root.cash
                        color: (1, 1, 1, 1)
                        bold: True
                        font_size: "17sp"
                        halign: "left"
                InfoCard:
                    Label:
                        text: "PAR"
                        color: (0.68, 0.76, 0.85, 1)
                        font_size: "11sp"
                        halign: "left"
                    Label:
                        text: "PEPE/USDT"
                        color: (0.25, 0.95, 0.55, 1)
                        bold: True
                        font_size: "17sp"
                        halign: "left"
                    Label:
                        text: root.pepe_price
                        color: (0.85, 0.92, 0.96, 1)
                        font_size: "12sp"
                        halign: "left"
                InfoCard:
                    Label:
                        text: "SINAL PEPE"
                        color: (0.68, 0.76, 0.85, 1)
                        font_size: "11sp"
                        halign: "left"
                    Label:
                        text: root.pepe_signal
                        color: (1, 1, 1, 1)
                        bold: True
                        font_size: "17sp"
                        halign: "left"

            BoxLayout:
                size_hint_y: None
                height: dp(48)
                spacing: dp(10)
                Button:
                    text: "INICIAR"
                    on_release: root.start_bot()
                    background_normal: ""
                    background_color: (0.05, 0.48, 0.25, 1)
                Button:
                    text: "PAUSAR"
                    on_release: root.stop_bot()
                    background_normal: ""
                    background_color: (0.55, 0.14, 0.16, 1)

            SectionTitle:
                text: "SCANNER MULTIMOEDAS"

            BoxLayout:
                orientation: "vertical"
                size_hint_y: None
                height: dp(190)
                padding: dp(10)
                canvas.before:
                    Color:
                        rgba: (0.08, 0.11, 0.16, 1)
                    RoundedRectangle:
                        pos: self.pos
                        size: self.size
                        radius: [dp(10)]
                ScrollView:
                    do_scroll_x: True
                    do_scroll_y: True
                    Label:
                        text: root.scanner_text
                        markup: True
                        size_hint: None, None
                        size: max(self.texture_size[0], self.parent.width), max(self.texture_size[1], self.parent.height)
                        text_size: None, None
                        halign: "left"
                        valign: "top"
                        color: (0.88, 0.92, 0.96, 1)
                        font_size: "13sp"

            SectionTitle:
                text: "CENTRAL MULTI-IA"

            BoxLayout:
                orientation: "vertical"
                size_hint_y: None
                height: dp(112)
                padding: dp(12)
                canvas.before:
                    Color:
                        rgba: (0.08, 0.11, 0.16, 1)
                    RoundedRectangle:
                        pos: self.pos
                        size: self.size
                        radius: [dp(10)]
                Label:
                    text: root.ai_status
                    color: (0.88, 0.92, 0.96, 1)
                    font_size: "12sp"
                    halign: "left"
                    valign: "middle"
                    text_size: self.width, self.height

            SectionTitle:
                text: "CONFIGURAÇÕES DE INTELIGÊNCIA ARTIFICIAL"

            Label:
                text: "As chaves são armazenadas no espaço privado do aplicativo."
                color: (0.65, 0.75, 0.85, 1)
                font_size: "11sp"
                size_hint_y: None
                height: dp(28)
                halign: "left"
                text_size: self.size

            TextInput:
                id: gemini_key
                hint_text: "Chave Gemini (opcional)"
                password: True
                multiline: False
                use_bubble: True
                use_handles: True
                write_tab: False
                size_hint_y: None
                height: dp(50)
                padding: dp(12), dp(14)
                on_focus: root.ensure_visible(self) if self.focus else None

            TextInput:
                id: openrouter_key
                hint_text: "Chave OpenRouter (opcional)"
                password: True
                multiline: False
                use_bubble: True
                use_handles: True
                write_tab: False
                size_hint_y: None
                height: dp(50)
                padding: dp(12), dp(14)
                on_focus: root.ensure_visible(self) if self.focus else None

            Button:
                text: "SALVAR CHAVES NO CELULAR"
                size_hint_y: None
                height: dp(50)
                background_normal: ""
                background_color: (0.20, 0.25, 0.32, 1)
                on_release: root.save_provider_keys(gemini_key.text, openrouter_key.text)

            Label:
                text: root.status
                size_hint_y: None
                height: dp(66)
                text_size: self.width - dp(12), self.height
                halign: "left"
                valign: "middle"
                color: (0.70, 0.80, 0.90, 1)
                font_size: "11sp"

            Widget:
                id: keyboard_spacer
                size_hint_y: None
                height: dp(24)
"""


class RootUI(BoxLayout):
    equity = StringProperty("50.0000 USDT")
    cash = StringProperty("50.0000 USDT")
    pepe_price = StringProperty("Aguardando")
    pepe_signal = StringProperty("Aguardando")
    scanner_text = StringProperty("Toque em INICIAR para analisar os mercados.")
    status = StringProperty("Paper Trading ativo. Nenhuma ordem real será enviada.")
    ai_status = StringProperty(
        "Gemini: NÃO CONFIGURADO\nOpenRouter: NÃO CONFIGURADO\nConsenso: AGUARDAR"
    )
    running = BooleanProperty(False)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        base = App.get_running_app().user_data_dir
        self.config_dir = os.path.join(base, "private_config")
        os.makedirs(self.config_dir, mode=0o700, exist_ok=True)
        os.environ["ULTRON_CONFIG_DIR"] = self.config_dir
        self.engine = UltronEngine(
            portfolio_path=os.path.join(base, "paper_portfolio.json")
        )
        self.worker = None
        Window.bind(keyboard_height=self._on_keyboard_height)
        self._refresh_key_status()

    def _on_keyboard_height(self, _window, height):
        try:
            self.ids.keyboard_spacer.height = dp(24) + max(0, height or 0)
        except Exception:
            pass

    def ensure_visible(self, widget):
        def _scroll(_dt):
            try:
                self.ids.page_scroll.scroll_to(
                    widget, padding=dp(28), animate=True
                )
            except Exception:
                pass
        Clock.schedule_once(_scroll, 0.25)
        Clock.schedule_once(_scroll, 0.65)

    def _refresh_key_status(self):
        state = configured_status(self.config_dir)
        self.status = (
            "Chaves locais: Gemini "
            + ("configurada" if state["gemini_configured"] else "ausente")
            + " | OpenRouter "
            + ("configurada" if state["openrouter_configured"] else "ausente")
            + ". Campos vazios preservam chaves salvas."
        )

    def save_provider_keys(self, gemini_key, openrouter_key):
        try:
            state = save_credentials(self.config_dir, gemini_key, openrouter_key)
            self.ids.gemini_key.text = ""
            self.ids.openrouter_key.text = ""
            self.status = (
                "Chaves salvas no armazenamento privado do app. Gemini "
                + ("OK" if state["gemini_configured"] else "ausente")
                + " | OpenRouter "
                + ("OK" if state["openrouter_configured"] else "ausente")
                + ". Não são exibidas nem registradas em logs."
            )
        except Exception:
            self.status = (
                "Não foi possível salvar as chaves. Verifique os campos e tente novamente."
            )

    def start_bot(self):
        if self.running:
            return
        self.running = True
        self.status = (
            "Conectando aos dados públicos da Binance e consultando provedores configurados..."
        )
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
                    "symbol": "PEPEUSDT",
                    "price": snapshot.get("pepe_price"),
                    "signal": snapshot.get("pepe_signal"),
                    "scanner": snapshot.get("scanner", "")[:5000],
                    "paper_only": True,
                }
                ai = coordinate(
                    ai_snapshot, gemini_analyze, openrouter_analyze, timeout=35
                )
                def provider_line(label, result):
                    line = (
                        label + ": "
                        + result.get("status", "ABSTENCAO")
                        + " / " + result.get("decision", "AGUARDAR")
                        + " (" + str(result.get("latency_ms", 0)) + " ms)"
                    )
                    diagnostic = result.get("diagnostic") or result.get("error_stage")
                    if diagnostic:
                        line += " | " + str(diagnostic)[:100]
                    return line

                snapshot["ai_status"] = (
                    provider_line("Gemini", ai["gemini"])
                    + "\\n"
                    + provider_line("OpenRouter", ai["openrouter"])
                    + "\\nConsenso: " + ai["consensus"]
                )
                Clock.schedule_once(lambda dt, s=snapshot: self._update_ui(s))
            except Exception as exc:
                detail = str(exc).replace("\n", " ").replace("\r", " ").strip()
                detail = detail[:100] if detail else "sem detalhes"
                diagnostic = (
                    "Falha na consulta de mercado ["
                    + type(exc).__name__
                    + "]: "
                    + detail
                    + ". Nova tentativa em 30s; Paper Trading bloqueado."
                )
                Clock.schedule_once(
                    lambda dt, msg=diagnostic: setattr(self, "status", msg)
                )
            for _ in range(30):
                if not self.running:
                    break
                time.sleep(1)
        Clock.schedule_once(lambda dt: setattr(self, "status", "Robô pausado."))

    @staticmethod
    def _format_scanner(text):
        out = []
        for line in (text or "").replace("\\n", "\n").splitlines():
            esc = line.replace("&", "&amp;").replace("[", "&bl;").replace("]", "&br;")
            if "COMPRA" in line:
                esc = "[color=3ddc84][b]" + esc + "[/b][/color]"
            elif "%" in line and "+" in line:
                esc = "[color=a7e8bd]" + esc + "[/color]"
            elif "%" in line and "-" in line:
                esc = "[color=f2b8b5]" + esc + "[/color]"
            out.append(esc)
        return "\n".join(out)

    def _update_ui(self, snapshot):
        self.equity = f'{snapshot["equity"]:.4f} USDT'
        self.cash = f'{snapshot["cash"]:.4f} USDT'
        self.pepe_price = snapshot["pepe_price"]
        self.pepe_signal = snapshot["pepe_signal"]
        self.scanner_text = self._format_scanner(snapshot["scanner"])
        self.status = snapshot["status"]
        self.ai_status = snapshot.get(
            "ai_status",
            "Gemini: AGUARDAR\nOpenRouter: AGUARDAR\nConsenso: AGUARDAR",
        )


class UltronAndroidApp(App):
    def build(self):
        # Resize the activity for the Android keyboard and keep the focused field visible.
        Window.softinput_mode = "below_target"
        Builder.load_string(KV)
        return RootUI()


if __name__ == "__main__":
    UltronAndroidApp().run()
