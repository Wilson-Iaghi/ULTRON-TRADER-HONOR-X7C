import os
import threading
import time

from kivy.app import App
from kivy.clock import Clock
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import (
    BooleanProperty,
    ListProperty,
    StringProperty,
)
from kivy.uix.boxlayout import BoxLayout
from kivy.core.window import Window

from ultron.engine import UltronEngine
from ultron.ai_coordinator import coordinate
from ultron.gemini_client import analyze as gemini_analyze
from ultron.openrouter_client import analyze as openrouter_analyze
from ultron.credentials import save_credentials, configured_status


# Dashboard roxo Iaghi (modelo do app Java), dados reais do motor.
# Radar/Smart Money/DEX Trending ainda nao tem modulo neste app:
# as abas mostram estado honesto, sem numero inventado.
KV = """
<SectionTitle@Label>:
    size_hint_y: None
    height: "30dp"
    color: (0.72, 0.55, 1, 1)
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
            rgba: (0.11, 0.07, 0.20, 1)
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(10)]
        Color:
            rgba: (0.45, 0.25, 0.85, 0.55)
        Line:
            rounded_rectangle: (self.x, self.y, self.width, self.height, dp(10))
            width: 1

<CardTitle@Label>:
    color: (0.78, 0.72, 0.92, 1)
    font_size: "11sp"
    halign: "left"
    text_size: self.size

<CardValue@Label>:
    color: (1, 1, 1, 1)
    bold: True
    font_size: "17sp"
    halign: "left"
    text_size: self.size

<TabButton@Button>:
    background_normal: ""
    font_size: "12sp"
    bold: True

<RootUI>:
    orientation: "vertical"
    padding: "12dp"
    canvas.before:
        Color:
            rgba: (0.05, 0.03, 0.10, 1)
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

            BoxLayout:
                size_hint_y: None
                height: dp(64)
                spacing: dp(12)
                Image:
                    source: "assets/ultron_icon.png"
                    size_hint: None, None
                    size: dp(60), dp(60)
                    allow_stretch: True
                    keep_ratio: True
                BoxLayout:
                    orientation: "vertical"
                    Label:
                        text: "[color=b18cff]ULTRON[/color] [color=4dd8e6]TRADER[/color]"
                        markup: True
                        font_size: "26sp"
                        bold: True
                        halign: "left"
                        valign: "middle"
                        text_size: self.size
                    Label:
                        text: "IAGHI INVESTIMENTO"
                        font_size: "11sp"
                        color: (0.30, 0.85, 0.90, 1)
                        halign: "left"
                        valign: "middle"
                        text_size: self.size

            Label:
                text: "PAPER TRADING  •  dados públicos da Binance  •  nenhuma ordem real"
                font_size: "11sp"
                color: (0.78, 0.72, 0.92, 1)
                size_hint_y: None
                height: dp(20)
                halign: "left"
                text_size: self.size

            Label:
                text: root.state_badge
                color: root.badge_color
                bold: True
                font_size: "13sp"
                size_hint_y: None
                height: dp(34)
                halign: "left"
                valign: "middle"
                text_size: self.width - dp(24), self.height
                padding: dp(12), 0
                canvas.before:
                    Color:
                        rgba: (0.11, 0.07, 0.20, 1)
                    RoundedRectangle:
                        pos: self.pos
                        size: self.size
                        radius: [dp(17)]
                    Color:
                        rgba: (0.45, 0.25, 0.85, 0.55)
                    Line:
                        rounded_rectangle: (self.x, self.y, self.width, self.height, dp(17))
                        width: 1

            GridLayout:
                cols: 2
                spacing: dp(8)
                size_hint_y: None
                height: dp(262)
                InfoCard:
                    CardTitle:
                        text: "SALDO SIMULADO"
                    CardValue:
                        text: root.cash
                InfoCard:
                    CardTitle:
                        text: "PNL DO DIA"
                    CardValue:
                        text: root.pnl_day
                        color: root.pnl_color
                InfoCard:
                    CardTitle:
                        text: "POSIÇÃO"
                    Label:
                        text: root.position_text
                        color: (1, 1, 1, 1)
                        bold: True
                        font_size: "13sp"
                        halign: "left"
                        valign: "top"
                        text_size: self.size
                InfoCard:
                    CardTitle:
                        text: "ATUALIZADO"
                    CardValue:
                        text: root.updated_at
                InfoCard:
                    CardTitle:
                        text: "PATRIMÔNIO"
                    CardValue:
                        text: root.equity
                InfoCard:
                    CardTitle:
                        text: "PEPE/USDT"
                    Label:
                        text: root.pepe_price
                        color: (0.30, 0.85, 0.90, 1)
                        bold: True
                        font_size: "14sp"
                        halign: "left"
                        text_size: self.size
                    Label:
                        text: "Sinal: " + root.pepe_signal
                        color: (0.88, 0.85, 0.96, 1)
                        font_size: "12sp"
                        halign: "left"
                        text_size: self.size

            BoxLayout:
                orientation: "vertical"
                size_hint_y: None
                height: dp(92) if root.error_text else dp(0)
                opacity: 1 if root.error_text else 0
                padding: dp(12)
                spacing: dp(4)
                canvas.before:
                    Color:
                        rgba: (0.28, 0.08, 0.14, 1)
                    RoundedRectangle:
                        pos: self.pos
                        size: self.size
                        radius: [dp(10)]
                Label:
                    text: root.error_text
                    color: (1, 0.85, 0.85, 1)
                    font_size: "12sp"
                    halign: "left"
                    valign: "middle"
                    text_size: self.size
                Label:
                    text: root.error_detail
                    color: (0.85, 0.70, 0.72, 1)
                    font_size: "10sp"
                    halign: "left"
                    valign: "middle"
                    text_size: self.size

            Button:
                text: "TENTAR NOVAMENTE"
                size_hint_y: None
                height: dp(46) if root.error_text else dp(0)
                opacity: 1 if root.error_text else 0
                background_normal: ""
                background_color: (0.45, 0.20, 0.85, 1)
                bold: True
                on_release: root.retry()

            BoxLayout:
                size_hint_y: None
                height: dp(52)
                spacing: dp(10)
                Button:
                    text: "INICIAR"
                    bold: True
                    on_release: root.start_bot()
                    background_normal: ""
                    background_color: (0.38, 0.16, 0.78, 1)
                Button:
                    text: "PAUSAR"
                    bold: True
                    on_release: root.stop_bot()
                    background_normal: ""
                    background_color: (0.55, 0.14, 0.30, 1)

            Button:
                text: "Exportar diário da simulação"
                size_hint_y: None
                height: dp(50)
                bold: True
                background_normal: ""
                background_color: (0.20, 0.45, 0.75, 1)
                on_release: root.export_diary()

            GridLayout:
                cols: 3
                spacing: dp(8)
                size_hint_y: None
                height: dp(100)
                TabButton:
                    text: "Mercados"
                    background_color: (0.45, 0.20, 0.85, 1) if root.active_tab == "mercados" else (0.13, 0.10, 0.24, 1)
                    on_release: root.select_tab("mercados")
                TabButton:
                    text: "Radar"
                    background_color: (0.45, 0.20, 0.85, 1) if root.active_tab == "radar" else (0.13, 0.10, 0.24, 1)
                    on_release: root.select_tab("radar")
                TabButton:
                    text: "Smart Money"
                    background_color: (0.45, 0.20, 0.85, 1) if root.active_tab == "smart" else (0.13, 0.10, 0.24, 1)
                    on_release: root.select_tab("smart")
                TabButton:
                    text: "DEX Trending"
                    background_color: (0.45, 0.20, 0.85, 1) if root.active_tab == "dex" else (0.13, 0.10, 0.24, 1)
                    on_release: root.select_tab("dex")
                TabButton:
                    text: "ULTRON IA"
                    background_color: (0.45, 0.20, 0.85, 1) if root.active_tab == "ia" else (0.13, 0.10, 0.24, 1)
                    on_release: root.select_tab("ia")

            BoxLayout:
                id: tab_panel
                orientation: "vertical"
                size_hint_y: None
                height: dp(104)
                padding: dp(12)
                spacing: dp(4)
                canvas.before:
                    Color:
                        rgba: (0.11, 0.07, 0.20, 1)
                    RoundedRectangle:
                        pos: self.pos
                        size: self.size
                        radius: [dp(10)]
                    Color:
                        rgba: (0.45, 0.25, 0.85, 0.55)
                    Line:
                        rounded_rectangle: (self.x, self.y, self.width, self.height, dp(10))
                        width: 1
                Label:
                    text: root.tab_title
                    color: (0.72, 0.55, 1, 1)
                    bold: True
                    font_size: "14sp"
                    halign: "left"
                    text_size: self.size
                Label:
                    text: root.tab_text
                    color: (0.88, 0.85, 0.96, 1)
                    font_size: "12sp"
                    halign: "left"
                    valign: "top"
                    text_size: self.size

            SectionTitle:
                id: sec_mercados
                text: "SCANNER MULTIMOEDAS"

            BoxLayout:
                orientation: "vertical"
                size_hint_y: None
                height: dp(190)
                padding: dp(10)
                canvas.before:
                    Color:
                        rgba: (0.11, 0.07, 0.20, 1)
                    RoundedRectangle:
                        pos: self.pos
                        size: self.size
                        radius: [dp(10)]
                    Color:
                        rgba: (0.45, 0.25, 0.85, 0.55)
                    Line:
                        rounded_rectangle: (self.x, self.y, self.width, self.height, dp(10))
                        width: 1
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
                        color: (0.90, 0.88, 0.97, 1)
                        font_size: "13sp"

            SectionTitle:
                id: sec_risco
                text: "RISCO E VARREDURA  •  SIMULAÇÃO"

            BoxLayout:
                orientation: "vertical"
                size_hint_y: None
                height: dp(128)
                padding: dp(12)
                canvas.before:
                    Color:
                        rgba: (0.11, 0.07, 0.20, 1)
                    RoundedRectangle:
                        pos: self.pos
                        size: self.size
                        radius: [dp(10)]
                    Color:
                        rgba: (0.45, 0.25, 0.85, 0.55)
                    Line:
                        rounded_rectangle: (self.x, self.y, self.width, self.height, dp(10))
                        width: 1
                Label:
                    text: root.risk_text
                    color: (0.88, 0.85, 0.96, 1)
                    font_size: "12sp"
                    halign: "left"
                    valign: "top"
                    text_size: self.size

            SectionTitle:
                id: sec_ia
                text: "CENTRAL MULTI-IA  •  CONSULTIVA"

            BoxLayout:
                orientation: "vertical"
                size_hint_y: None
                height: dp(112)
                padding: dp(12)
                canvas.before:
                    Color:
                        rgba: (0.11, 0.07, 0.20, 1)
                    RoundedRectangle:
                        pos: self.pos
                        size: self.size
                        radius: [dp(10)]
                    Color:
                        rgba: (0.45, 0.25, 0.85, 0.55)
                    Line:
                        rounded_rectangle: (self.x, self.y, self.width, self.height, dp(10))
                        width: 1
                Label:
                    text: root.ai_status
                    color: (0.90, 0.88, 0.97, 1)
                    font_size: "12sp"
                    halign: "left"
                    valign: "middle"
                    text_size: self.width, self.height

            SectionTitle:
                text: "CONFIGURAÇÕES DE INTELIGÊNCIA ARTIFICIAL"

            Label:
                text: "As chaves são armazenadas no espaço privado do aplicativo."
                color: (0.78, 0.72, 0.92, 1)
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
                background_color: (0.25, 0.18, 0.45, 1)
                on_release: root.save_provider_keys(gemini_key.text, openrouter_key.text)

            Label:
                text: root.status
                size_hint_y: None
                height: dp(66)
                text_size: self.width - dp(12), self.height
                halign: "left"
                valign: "middle"
                color: (0.78, 0.72, 0.92, 1)
                font_size: "11sp"

            Widget:
                id: keyboard_spacer
                size_hint_y: None
                height: dp(24)
"""


TAB_CONTENT = {
    "mercados": (
        "Mercados",
        "Scanner multimoedas real logo abaixo, com dados públicos da "
        "Binance. Toque em INICIAR para analisar os mercados.",
    ),
    "radar": (
        "Radar de memecoins",
        "Módulo não implantado nesta versão. Ainda não há fonte de "
        "memecoins integrada neste app, por isso nenhum dado é "
        "exibido aqui. Nada é simulado nesta aba por enquanto.",
    ),
    "smart": (
        "Smart Money",
        "Módulo não implantado nesta versão. Ainda não há "
        "acompanhamento de carteiras integrado neste app, por isso "
        "nenhum dado é exibido aqui.",
    ),
    "dex": (
        "DEX Trending",
        "Módulo não implantado nesta versão. Ainda não há fonte DEX "
        "integrada neste app, por isso nenhum dado é exibido aqui.",
    ),
    "ia": (
        "ULTRON IA",
        "Gemini + OpenRouter consultivos, sem autoridade de execução. "
        "Quem pode bloquear entrada simulada é o Sentinel e o Risk. "
        "Central e configuração logo abaixo.",
    ),
}


class RootUI(BoxLayout):
    equity = StringProperty("Indisponível")
    cash = StringProperty("50.00 USDT")
    pnl_day = StringProperty("Indisponível")
    pnl_color = ListProperty([1, 1, 1, 1])
    position_text = StringProperty("Nenhuma")
    updated_at = StringProperty("—")
    pepe_price = StringProperty("Aguardando")
    pepe_signal = StringProperty("Aguardando")
    scanner_text = StringProperty("Toque em INICIAR para analisar os mercados.")
    status = StringProperty("Paper Trading ativo. Nenhuma ordem real será enviada.")
    ai_status = StringProperty(
        "Gemini: NÃO CONFIGURADO\nOpenRouter: NÃO CONFIGURADO\nConsenso: AGUARDAR"
    )
    state_badge = StringProperty("• Pausado — toque em INICIAR")
    badge_color = ListProperty([0.78, 0.72, 0.92, 1])
    error_text = StringProperty("")
    error_detail = StringProperty("")
    active_tab = StringProperty("mercados")
    tab_title = StringProperty(TAB_CONTENT["mercados"][0])
    tab_text = StringProperty(TAB_CONTENT["mercados"][1])
    risk_text = StringProperty("")
    running = BooleanProperty(False)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        base = App.get_running_app().user_data_dir
        self.base_dir = base
        self.config_dir = os.path.join(base, "private_config")
        os.makedirs(self.config_dir, mode=0o700, exist_ok=True)
        os.environ["ULTRON_CONFIG_DIR"] = self.config_dir
        self.engine = UltronEngine(
            portfolio_path=os.path.join(base, "paper_portfolio.json")
        )
        self.worker = None
        self._generation = 0
        Window.bind(keyboard_height=self._on_keyboard_height)
        self._apply_dashboard(self.engine.dashboard_snapshot())
        self._refresh_key_status()

    # ---------- formatação dos cards ----------
    @staticmethod
    def _fmt_usdt(value):
        return "Indisponível" if value is None else f"{value:.2f} USDT"

    def _apply_dashboard(self, dash):
        self.cash = self._fmt_usdt(dash.get("cash"))
        self.equity = self._fmt_usdt(dash.get("equity"))
        pnl = dash.get("pnl_day")
        if pnl is None:
            self.pnl_day = "Indisponível"
            self.pnl_color = [1, 1, 1, 1]
        else:
            self.pnl_day = f"{pnl:+.2f} USDT"
            if pnl > 0:
                self.pnl_color = [0.25, 0.95, 0.55, 1]
            elif pnl < 0:
                self.pnl_color = [1, 0.45, 0.45, 1]
            else:
                self.pnl_color = [1, 1, 1, 1]
        pos = dash.get("position")
        if not pos:
            self.position_text = "Nenhuma"
        else:
            self.position_text = (
                f"{pos.get('symbol') or 'PEPEUSDT'}\n"
                f"entrada {pos.get('entry'):.8g}\n"
                f"stop {pos.get('stop'):.8g}  alvo {pos.get('target'):.8g}"
            )
        if dash.get("updated_at"):
            self.updated_at = dash["updated_at"]
        risk = dash.get("risk") or {}
        if risk:
            self.risk_text = (
                f"Capital inicial {risk['initial_cash']:.0f} USDT  •  "
                "Spot público, sem chaves e sem ordens reais.\n"
                f"Risco por operação: {risk['risk_fraction'] * 100:.1f}%  •  "
                f"Varredura: {risk['scan_seconds']} segundos\n"
                f"Trava de perda diária: {risk['daily_loss_limit']:.2f} USDT  •  "
                f"Taxa estimada: {risk['fee'] * 100:.2f}%/lado\n"
                f"Slippage estimado: {risk['slippage'] * 100:.2f}%/lado  •  "
                "Sentinel e Risk podem vetar qualquer entrada simulada."
            )

    # ---------- teclado / rolagem (preservado) ----------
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

    # ---------- abas ----------
    def select_tab(self, name):
        if name not in TAB_CONTENT:
            return
        self.active_tab = name
        self.tab_title, self.tab_text = TAB_CONTENT[name]
        target = {
            "mercados": "sec_mercados",
            "ia": "sec_ia",
        }.get(name, "tab_panel")
        widget = self.ids.get(target)
        if widget is not None:
            self.ensure_visible(widget)

    # ---------- chaves (preservado) ----------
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

    # ---------- exportar diário ----------
    def export_diary(self):
        try:
            paths = self.engine.export_diary(
                os.path.join(self.base_dir, "exportacoes"))
        except Exception as exc:
            self.status = (
                "Não foi possível exportar o diário: "
                + type(exc).__name__ + ". Nenhum arquivo foi prometido."
            )
            return
        self.status = (
            "Diário exportado no armazenamento privado do app: "
            + os.path.basename(paths["json"]) + " e "
            + os.path.basename(paths["csv"])
            + ". Compartilhar/salvar fora do app ainda não está ligado."
        )

    # ---------- loop de varredura ----------
    def start_bot(self):
        if self.running:
            return
        self.running = True
        self._generation += 1
        generation = self._generation
        self.error_text = ""
        self.error_detail = ""
        self.state_badge = "• Conectando aos mercados..."
        self.badge_color = [0.30, 0.85, 0.90, 1]
        self.status = (
            "Conectando aos dados públicos da Binance e consultando provedores configurados..."
        )
        self.worker = threading.Thread(
            target=self._loop, args=(generation,), daemon=True)
        self.worker.start()

    def stop_bot(self):
        if not self.running:
            self.state_badge = "• Pausado — toque em INICIAR"
            self.badge_color = [0.78, 0.72, 0.92, 1]
            return
        self.running = False
        self._generation += 1
        self.state_badge = "• Pausado"
        self.badge_color = [0.78, 0.72, 0.92, 1]
        self.status = "Robô pausado. Nenhuma ordem real é enviada."

    def retry(self):
        # Reinicia o loop já, sem esperar o ciclo de 30s terminar.
        self.running = False
        self._generation += 1
        self.start_bot()

    def _loop(self, generation):
        while self.running and generation == self._generation:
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
                snapshot["ai_status"] = (
                    "Gemini: "
                    + ai["gemini"].get("status", "ABSTENCAO")
                    + " / "
                    + ai["gemini"].get("decision", "AGUARDAR")
                    + " ("
                    + str(ai["gemini"].get("latency_ms", 0))
                    + " ms)\nOpenRouter: "
                    + ai["openrouter"].get("status", "ABSTENCAO")
                    + " / "
                    + ai["openrouter"].get("decision", "AGUARDAR")
                    + " ("
                    + str(ai["openrouter"].get("latency_ms", 0))
                    + " ms)\nConsenso: "
                    + ai["consensus"]
                )
                if generation == self._generation:
                    Clock.schedule_once(lambda dt, s=snapshot: self._update_ui(s))
            except Exception as exc:
                detail = str(exc).replace("\n", " ").replace("\r", " ").strip()
                detail = detail[:120] if detail else "sem detalhes"
                friendly = (
                    "Sem conexão com os dados de mercado. Verifique a "
                    "internet do celular e toque em TENTAR NOVAMENTE. "
                    "Nenhuma operação simulada é aberta sem dados."
                )
                technical = (
                    "Detalhe técnico: " + type(exc).__name__ + ": " + detail
                )
                if generation == self._generation:
                    Clock.schedule_once(
                        lambda dt, f=friendly, t=technical:
                        self._show_network_error(f, t)
                    )
            for _ in range(30):
                if not self.running or generation != self._generation:
                    break
                time.sleep(1)

    def _show_network_error(self, friendly, technical):
        self.error_text = friendly
        self.error_detail = technical
        self.state_badge = "• Falha de rede — tentando de novo em até 30s"
        self.badge_color = [1, 0.55, 0.45, 1]
        self.status = friendly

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
        self._apply_dashboard(snapshot)
        self.pepe_price = snapshot["pepe_price"]
        self.pepe_signal = snapshot["pepe_signal"]
        self.scanner_text = self._format_scanner(snapshot["scanner"])
        self.status = snapshot["status"]
        self.error_text = ""
        self.error_detail = ""
        if self.running:
            self.state_badge = "• Monitorando os mercados"
            self.badge_color = [0.25, 0.95, 0.55, 1]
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
