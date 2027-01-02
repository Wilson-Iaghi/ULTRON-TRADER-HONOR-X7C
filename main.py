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
    NumericProperty,
    StringProperty,
)
from kivy.uix.boxlayout import BoxLayout
from kivy.core.window import Window

from ultron.engine import UltronEngine
from ultron.ai_coordinator import coordinate
from ultron.gemini_client import analyze as gemini_analyze
from ultron.openrouter_client import analyze as openrouter_analyze
from ultron.groq_client import analyze as groq_analyze
from ultron.ai_history import append_history
from ultron.credentials import (PLAINTEXT_WARNING, delete_credentials,
                                save_credentials, masked_status, read_credential)
from ultron.ab_trading import format_ab
from ultron.opportunities import format_opportunities
from ultron.money_manager import format_money_manager
from ultron.session_state import (
    format_history, load_session, migrate_legacy, save_session)
from ultron.layout_text import normalize_display_text, responsive_metrics
from ultron.market_network import MarketNetworkError, backoff_seconds
from ultron.runtime_state import cycle_lock, load_runtime, update_runtime
from ultron.multiativos.client import BrapiClient
from ultron.multiativos.cache import JsonCache
from ultron.multiativos.scanner import scan_universe
from ultron.multiativos.macro import macro_snapshot
from ultron.multiativos.dashboard import format_multiativos
from ultron.dashboard_tabs import TAB_DEFS, normalize_tab, tab_content
from ultron.token_analysis import (
    fetch_token_snapshots, format_token_scanner, rank_tokens)
from kivy.utils import platform as kivy_platform


# Dashboard moderno em abas (Início/Cripto/Multiativos/IA/Risco/
# Config/Relatórios), visual roxo Iaghi e dados reais do motor.
# Reorganização visual: motor A/B, Money Manager, Central Multi-IA,
# indicadores e Multiativos preservados, cada caixa na sua aba.
# Radar aponta para Oportunidades; Smart Money/DEX sem modulo mostram
# estado honesto, sem numero inventado.
KV = """
<WrapLabel@Label>:
    size_hint_y: None
    height: max(dp(18), self.texture_size[1])
    halign: "left"
    valign: "top"
    text_size: self.width, None

<SectionTitle@Label>:
    size_hint_y: None
    height: "26dp"
    color: (0.72, 0.55, 1, 1)
    bold: True
    font_size: "15sp"
    halign: "left"
    valign: "middle"
    text_size: self.size

<InfoCard@BoxLayout>:
    orientation: "vertical"
    padding: "10dp"
    spacing: "2dp"
    size_hint_y: None
    height: "74dp"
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
    size_hint_y: None
    height: "18dp"
    color: (0.78, 0.72, 0.92, 1)
    font_size: "11sp"
    halign: "left"
    valign: "top"
    text_size: self.size

<CardValue@Label>:
    size_hint_y: None
    height: "24dp"
    color: (1, 1, 1, 1)
    bold: True
    font_size: "16sp"
    halign: "left"
    valign: "top"
    text_size: self.size

<TabButton@Button>:
    background_normal: ""
    font_size: "12sp"
    bold: True

<TableCell@Label>:
    color: (0.82, 0.78, 0.94, 1)
    font_size: "12sp"
    bold: True
    halign: "left"
    valign: "middle"
    text_size: self.width - dp(16), None
    padding: dp(8), 0

<TableValue@Label>:
    color: (1, 1, 1, 1)
    font_size: "13sp"
    bold: True
    halign: "right"
    valign: "middle"
    text_size: self.width - dp(16), None
    padding: dp(8), 0

<ExplainLabel@WrapLabel>:
    color: (0.82, 0.78, 0.94, 1)
    font_size: "12sp"

<RootUI>:
    orientation: "vertical"
    padding: root.page_padding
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
            spacing: root.page_spacing
            padding: dp(2), dp(2), dp(2), dp(16)
            size_hint_y: None
            height: self.minimum_height

            BoxLayout:
                size_hint_y: None
                height: dp(68)
                spacing: dp(10)
                Image:
                    source: "assets/ultron_logo.png"
                    size_hint: None, None
                    size: dp(64), dp(64)
                    allow_stretch: True
                    keep_ratio: True
                BoxLayout:
                    orientation: "vertical"
                    Label:
                        text: "[color=b18cff]ULTRON[/color] [color=4dd8e6]TRADER[/color]"
                        markup: True
                        font_size: "23sp"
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

            WrapLabel:
                text: "PAPER TRADING  •  dados públicos da Binance  •  nenhuma ordem real"
                font_size: "11sp"
                color: (0.78, 0.72, 0.92, 1)

            GridLayout:
                cols: 4
                spacing: dp(6)
                size_hint_y: None
                height: dp(94)
                TabButton:
                    text: "Início"
                    background_color: (0.45, 0.20, 0.85, 1) if root.active_tab == "inicio" else (0.13, 0.10, 0.24, 1)
                    on_release: root.select_tab("inicio")
                TabButton:
                    text: "Sessão"
                    background_color: (0.45, 0.20, 0.85, 1) if root.active_tab == "sessao" else (0.13, 0.10, 0.24, 1)
                    on_release: root.select_tab("sessao")
                TabButton:
                    text: "Cripto"
                    background_color: (0.45, 0.20, 0.85, 1) if root.active_tab == "cripto" else (0.13, 0.10, 0.24, 1)
                    on_release: root.select_tab("cripto")
                TabButton:
                    text: "Multiativos"
                    background_color: (0.45, 0.20, 0.85, 1) if root.active_tab == "multiativos" else (0.13, 0.10, 0.24, 1)
                    on_release: root.select_tab("multiativos")
                TabButton:
                    text: "IA"
                    background_color: (0.45, 0.20, 0.85, 1) if root.active_tab == "ia" else (0.13, 0.10, 0.24, 1)
                    on_release: root.select_tab("ia")
                TabButton:
                    text: "Risco"
                    background_color: (0.45, 0.20, 0.85, 1) if root.active_tab == "risco" else (0.13, 0.10, 0.24, 1)
                    on_release: root.select_tab("risco")
                TabButton:
                    text: "Config"
                    background_color: (0.45, 0.20, 0.85, 1) if root.active_tab == "config" else (0.13, 0.10, 0.24, 1)
                    on_release: root.select_tab("config")
                TabButton:
                    text: "Relatórios"
                    background_color: (0.45, 0.20, 0.85, 1) if root.active_tab == "relatorios" else (0.13, 0.10, 0.24, 1)
                    on_release: root.select_tab("relatorios")

            BoxLayout:
                id: tab_panel
                orientation: "vertical"
                size_hint_y: None
                height: max(dp(64), self.minimum_height)
                padding: dp(10)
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
                WrapLabel:
                    text: root.tab_title
                    color: (0.72, 0.55, 1, 1)
                    bold: True
                    font_size: "14sp"
                WrapLabel:
                    text: root.tab_text
                    color: (0.88, 0.85, 0.96, 1)
                    font_size: "12sp"

            BoxLayout:
                id: tab_inicio
                orientation: "vertical"
                spacing: dp(8)
                size_hint_y: None
                height: self.minimum_height
                ExplainLabel:
                    text: "Visão geral do paper trading e controle do monitoramento. Nenhuma ordem real é enviada."
                Label:
                    text: root.state_badge
                    color: root.badge_color
                    bold: True
                    font_size: "13sp"
                    size_hint_y: None
                    height: max(dp(34), self.texture_size[1] + dp(14))
                    halign: "left"
                    valign: "middle"
                    text_size: self.width - dp(24), None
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

                SectionTitle:
                    text: "INFORMAÇÕES DA SESSÃO"
                GridLayout:
                    cols: 2
                    spacing: dp(2)
                    size_hint_y: None
                    height: dp(216)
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
                    TableCell:
                        text: "Saldo simulado A+B"
                    TableValue:
                        text: root.equity
                    TableCell:
                        text: "PNL do dia"
                    TableValue:
                        text: root.pnl_day
                        color: root.pnl_color
                    TableCell:
                        text: "Posição"
                    TableValue:
                        text: root.position_text
                    TableCell:
                        text: "Atualizado"
                    TableValue:
                        text: root.updated_at
                    TableCell:
                        text: "Modo"
                    TableValue:
                        text: "Paper trading — sem ordem real"
                    TableCell:
                        text: "Proteção"
                    TableValue:
                        text: "Sentinel + Risk soberanos"
                BoxLayout:
                    orientation: "vertical"
                    size_hint_y: None
                    height: self.minimum_height if root.error_text else dp(0)
                    opacity: 1 if root.error_text else 0
                    padding: dp(10)
                    spacing: dp(4)
                    canvas.before:
                        Color:
                            rgba: (0.28, 0.08, 0.14, 1)
                        RoundedRectangle:
                            pos: self.pos
                            size: self.size
                            radius: [dp(10)]
                    WrapLabel:
                        text: root.error_text
                        color: (1, 0.85, 0.85, 1)
                        font_size: "12sp"
                    WrapLabel:
                        text: root.error_detail
                        color: (0.85, 0.70, 0.72, 1)
                        font_size: "10sp"

                Button:
                    text: "TENTAR NOVAMENTE"
                    size_hint_y: None
                    height: dp(46) if root.error_text else dp(0)
                    opacity: 1 if root.error_text else 0
                    background_normal: ""
                    background_color: (0.45, 0.20, 0.85, 1)
                    bold: True
                    on_release: root.retry()

                Button:
                    text: root.monitor_label
                    size_hint_y: None
                    height: dp(54)
                    bold: True
                    font_size: "15sp"
                    background_normal: ""
                    background_color: (0.38, 0.16, 0.78, 1) if root.running else (0.16, 0.55, 0.65, 1)
                    on_release: root.toggle_monitoring()

                Button:
                    text: root.entries_label
                    size_hint_y: None
                    height: dp(42)
                    background_normal: ""
                    background_color: (0.35, 0.22, 0.55, 1)
                    on_release: root.toggle_entries()

            BoxLayout:
                id: tab_sessao
                orientation: "vertical"
                spacing: dp(8)
                size_hint_y: None
                height: self.minimum_height
                ExplainLabel:
                    text: "Sessão paper A/B consolidada. Alerta só avisa, filtro horário/evento só veta, nenhuma ordem real."
                SectionTitle:
                    id: sec_sessao
                    text: "SESSÃO A/B  •  PAPER"
                BoxLayout:
                    orientation: "vertical"
                    size_hint_y: None
                    height: self.minimum_height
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
                    WrapLabel:
                        text: root.session_text
                        color: (0.90, 0.88, 0.97, 1)
                        font_size: "12sp"

            BoxLayout:
                id: tab_cripto
                orientation: "vertical"
                spacing: dp(8)
                size_hint_y: None
                height: self.minimum_height
                ExplainLabel:
                    text: "Scanner, oportunidades, carteiras A/B, Money Manager e indicadores. Sinal não libera entrada sem Sentinel e Risk."
                GridLayout:
                    cols: 3
                    spacing: dp(6)
                    size_hint_y: None
                    height: root.tab_grid_height
                    TabButton:
                        text: "Mercados"
                        background_color: (0.45, 0.20, 0.85, 1) if root.active_subtab == "mercados" else (0.13, 0.10, 0.24, 1)
                        on_release: root.select_tab("mercados")
                    TabButton:
                        text: "Radar"
                        background_color: (0.45, 0.20, 0.85, 1) if root.active_subtab == "radar" else (0.13, 0.10, 0.24, 1)
                        on_release: root.select_tab("radar")
                    TabButton:
                        text: "Smart Money"
                        background_color: (0.45, 0.20, 0.85, 1) if root.active_subtab == "smart" else (0.13, 0.10, 0.24, 1)
                        on_release: root.select_tab("smart")
                    TabButton:
                        text: "DEX"
                        background_color: (0.45, 0.20, 0.85, 1) if root.active_subtab == "dex" else (0.13, 0.10, 0.24, 1)
                        on_release: root.select_tab("dex")
                    TabButton:
                        text: "ULTRON IA"
                        background_color: (0.45, 0.20, 0.85, 1) if root.active_subtab == "ia" else (0.13, 0.10, 0.24, 1)
                        on_release: root.select_tab("ia")
                    TabButton:
                        text: "Multiativos"
                        background_color: (0.45, 0.20, 0.85, 1) if root.active_subtab == "multiativos" else (0.13, 0.10, 0.24, 1)
                        on_release: root.select_tab("multiativos")

                GridLayout:
                    cols: 3
                    spacing: dp(6)
                    size_hint_y: None
                    height: dp(90)
                    TabButton:
                        text: "Carteiras A/B"
                        background_color: (0.13, 0.10, 0.24, 1)
                        on_release: root.select_tab("operacoes")
                    TabButton:
                        text: "Money Mgr"
                        background_color: (0.13, 0.10, 0.24, 1)
                        on_release: root.select_tab("money")
                    TabButton:
                        text: "Indicadores"
                        background_color: (0.13, 0.10, 0.24, 1)
                        on_release: root.select_tab("indicadores")
                    TabButton:
                        text: "Tokens"
                        background_color: (0.13, 0.10, 0.24, 1)
                        on_release: root.select_tab("tokens")

                SectionTitle:
                    id: sec_mercados
                    text: "SCANNER MULTIMOEDAS"

                BoxLayout:
                    orientation: "vertical"
                    size_hint_y: None
                    height: root.scanner_height
                    padding: dp(8)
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
                        scroll_y: 1
                        Label:
                            text: root.scanner_text
                            markup: True
                            size_hint: None, None
                            size: max(self.texture_size[0], self.parent.width), self.texture_size[1]
                            text_size: self.width, None
                            halign: "left"
                            valign: "top"
                            color: (0.90, 0.88, 0.97, 1)
                            font_size: "13sp"

                SectionTitle:
                    id: sec_oportunidades
                    text: "CAIXA DE OPORTUNIDADES  •  SIMULAÇÃO"

                BoxLayout:
                    orientation: "vertical"
                    size_hint_y: None
                    height: self.minimum_height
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
                    WrapLabel:
                        text: root.opportunities_text
                        color: (0.88, 0.85, 0.96, 1)
                        font_size: "12sp"

                SectionTitle:
                    id: sec_historico
                    text: "CAIXA DE ENTRADAS A/B  •  SIMULAÇÃO"

                BoxLayout:
                    orientation: "vertical"
                    size_hint_y: None
                    height: self.minimum_height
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
                    WrapLabel:
                        text: root.history_text
                        color: (0.90, 0.88, 0.97, 1)
                        font_size: "12sp"

                SectionTitle:
                    id: sec_money
                    text: "MONEY MANAGER  •  FOREX / HARRIS / MASANIELLO"

                BoxLayout:
                    orientation: "vertical"
                    size_hint_y: None
                    height: self.minimum_height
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
                    WrapLabel:
                        text: root.money_text
                        color: (0.90, 0.88, 0.97, 1)
                        font_size: "12sp"


                SectionTitle:
                    id: sec_indicadores
                    text: "INDICADORES FASE 1  •  CONSULTIVOS"

                BoxLayout:
                    orientation: "vertical"
                    size_hint_y: None
                    height: self.minimum_height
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
                    WrapLabel:
                        text: root.indicators_text
                        color: (0.90, 0.88, 0.97, 1)
                        font_size: "12sp"

                SectionTitle:
                    id: sec_tokens
                    text: "TOKENS/MEMECOIN  •  ANÁLISE PAPER LEITURA"

                BoxLayout:
                    orientation: "vertical"
                    size_hint_y: None
                    height: self.minimum_height
                    padding: dp(10)
                    spacing: dp(8)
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
                    WrapLabel:
                        text: root.tokens_text
                        color: (0.90, 0.88, 0.97, 1)
                        font_size: "12sp"
                    Button:
                        text: "ATUALIZAR TOKENS (LEITURA)"
                        size_hint_y: None
                        height: dp(44)
                        background_normal: ""
                        background_color: (0.25, 0.18, 0.45, 1)
                        on_release: root.refresh_tokens()

            BoxLayout:
                id: tab_multiativos
                orientation: "vertical"
                spacing: dp(8)
                size_hint_y: None
                height: self.minimum_height
                ExplainLabel:
                    text: "B3/ETF somente leitura, isolado do cripto. Sem chave, sem dado ou dado vencido: VETO."
                SectionTitle:
                    id: sec_multiativos
                    text: "MULTIATIVOS B3/ETF  •  SOMENTE LEITURA"

                BoxLayout:
                    orientation: "vertical"
                    size_hint_y: None
                    height: self.minimum_height
                    padding: dp(10)
                    spacing: dp(8)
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
                    WrapLabel:
                        text: root.multiativos_text
                        color: (0.90, 0.88, 0.97, 1)
                        font_size: "12sp"
                    Button:
                        text: "ATUALIZAR MULTIATIVOS (LEITURA)"
                        size_hint_y: None
                        height: dp(44)
                        background_normal: ""
                        background_color: (0.25, 0.18, 0.45, 1)
                        on_release: root.refresh_multiativos()

            BoxLayout:
                id: tab_ia
                orientation: "vertical"
                spacing: dp(8)
                size_hint_y: None
                height: self.minimum_height
                ExplainLabel:
                    text: "Parecer consultivo das IAs. AGUARDAR bloqueia por segurança; IA não executa nem contorna veto."
                SectionTitle:
                    id: sec_ia
                    text: "CENTRAL MULTI-IA  •  CONSULTIVA"

                BoxLayout:
                    orientation: "vertical"
                    size_hint_y: None
                    height: self.minimum_height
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
                    WrapLabel:
                        text: root.ai_status
                        color: (0.90, 0.88, 0.97, 1)
                        font_size: "12sp"

            BoxLayout:
                id: tab_risco
                orientation: "vertical"
                spacing: dp(8)
                size_hint_y: None
                height: self.minimum_height
                ExplainLabel:
                    text: "Limites vigentes explicados. Esta aba não altera risco; Sentinel e Risk podem vetar qualquer entrada simulada."
                SectionTitle:
                    id: sec_risco
                    text: "RISCO E VARREDURA  •  SIMULAÇÃO"

                BoxLayout:
                    orientation: "vertical"
                    size_hint_y: None
                    height: self.minimum_height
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
                    WrapLabel:
                        text: root.risk_text
                        color: (0.88, 0.85, 0.96, 1)
                        font_size: "12sp"

            BoxLayout:
                id: tab_relatorios
                orientation: "vertical"
                spacing: dp(8)
                size_hint_y: None
                height: self.minimum_height
                ExplainLabel:
                    text: "Diário da simulação sem chaves e status do aparelho. Automatizado não é validação física."
                SectionTitle:
                    text: "DIÁRIO E STATUS"
                Button:
                    text: "Exportar diário da simulação"
                    size_hint_y: None
                    height: dp(54)
                    bold: True
                    font_size: "15sp"
                    background_normal: ""
                    background_color: (0.45, 0.20, 0.85, 1)
                    on_release: root.export_diary()

                WrapLabel:
                    text: root.status
                    color: (0.78, 0.72, 0.92, 1)
                    font_size: "11sp"

            BoxLayout:
                id: tab_config
                orientation: "vertical"
                spacing: dp(8)
                size_hint_y: None
                height: self.minimum_height
                ExplainLabel:
                    text: "Cole cada chave uma vez. Ela fica registrada só neste aparelho, mascarada; campo vazio preserva a salva."
                SectionTitle:
                    text: "CHAVES DE API REGISTRADAS NESTE APARELHO"

                WrapLabel:
                    text: "Cole uma vez: as chaves ficam registradas no espaço privado do ULTRON LAB2 e são salvas automaticamente ao sair do campo ou fechar o app, para reabrir sem digitar de novo. Campo vazio mantém a chave já salva; por segurança ela não volta a aparecer. Atenção: desinstalar o app ou limpar os dados apaga chaves, histórico e configurações deste aparelho. Sem criptografia nesta versão: sandbox privado 0600 e sem backup Android; apague as chaves quando quiser no botão abaixo."
                    color: (0.78, 0.72, 0.92, 1)
                    font_size: "11sp"

                WrapLabel:
                    text: root.key_status
                    color: (0.45, 0.95, 0.65, 1)
                    font_size: "12sp"

                TextInput:
                    id: gemini_key
                    hint_text: "Chave Gemini (opcional)"
                    password: True
                    multiline: False
                    use_bubble: True
                    use_handles: True
                    write_tab: False
                    size_hint_y: None
                    height: dp(48)
                    padding: dp(12), dp(13)
                    on_focus: root.ensure_visible(self) if self.focus else root.autosave_pending_keys()

                TextInput:
                    id: openrouter_key
                    hint_text: "Chave OpenRouter (opcional)"
                    password: True
                    multiline: False
                    use_bubble: True
                    use_handles: True
                    write_tab: False
                    size_hint_y: None
                    height: dp(48)
                    padding: dp(12), dp(13)
                    on_focus: root.ensure_visible(self) if self.focus else root.autosave_pending_keys()


                TextInput:
                    id: groq_key
                    hint_text: "Chave Groq (opcional)"
                    password: True
                    multiline: False
                    use_bubble: True
                    use_handles: True
                    write_tab: False
                    size_hint_y: None
                    height: dp(48)
                    padding: dp(12), dp(13)
                    on_focus: root.ensure_visible(self) if self.focus else root.autosave_pending_keys()

                TextInput:
                    id: brapi_key
                    hint_text: "Chave brapi Multiativos (opcional)"
                    password: True
                    multiline: False
                    use_bubble: True
                    use_handles: True
                    write_tab: False
                    size_hint_y: None
                    height: dp(48)
                    padding: dp(12), dp(13)
                    on_focus: root.ensure_visible(self) if self.focus else root.autosave_pending_keys()

                TextInput:
                    id: fred_key
                    hint_text: "Chave FRED macro (opcional)"
                    password: True
                    multiline: False
                    use_bubble: True
                    use_handles: True
                    write_tab: False
                    size_hint_y: None
                    height: dp(48)
                    padding: dp(12), dp(13)
                    on_focus: root.ensure_visible(self) if self.focus else root.autosave_pending_keys()

                Button:
                    text: "SALVAR CHAVES NO CELULAR"
                    size_hint_y: None
                    height: dp(46)
                    background_normal: ""
                    background_color: (0.25, 0.18, 0.45, 1)
                    on_release: root.save_provider_keys(gemini_key.text, openrouter_key.text, groq_key.text, brapi_key.text, fred_key.text)

                Button:
                    text: "APAGAR CHAVES DESTE APARELHO"
                    size_hint_y: None
                    height: dp(46)
                    background_normal: ""
                    background_color: (0.45, 0.18, 0.25, 1)
                    on_release: root.delete_provider_keys()

            Widget:
                id: keyboard_spacer
                size_hint_y: None
                height: dp(16)
"""


TAB_CONTENT = {
    "mercados": (
        "Scanner global Binance",
        "Scanner multimoedas real logo abaixo, com dados públicos da "
        "Binance. Toque em Iniciar monitoramento para analisar os mercados. "
        "Entradas simuladas multi-asset nas carteiras A/B, nos pares "
        "Spot USDT elegíveis do ranking, com caixa de entradas logo "
        "abaixo. COMPRA no scanner só vira operação se passar pelo "
        "Sentinel e pelo Risk.",
    ),
    "oportunidades": (
        "Caixa de Oportunidades",
        "Moedas analisadas com plano simulado, estado e justificativa "
        "logo abaixo do scanner. Estados: OBSERVANDO, OPORTUNIDADE, "
        "ENTRADA SIMULADA ABERTA, BLOQUEADA, EXPIRADA, ENCERRADA.",
    ),
    "operacoes": (
        "Operações A/B",
        "Posições abertas e fechadas das carteiras paper A e B na "
        "caixa de entradas abaixo, com risco, PnL e bloqueios.",
    ),
    "historico": (
        "Histórico e logs",
        "Oportunidades, operações, taxas e PnL ficam salvos no "
        "aparelho e voltam ao reabrir. Exporte o diário para conferir.",
    ),
    "money": (
        "Money Manager",
        "Gestão Forex, Harris e Masaniello logo abaixo, com dados "
        "reais do paper trading A/B. Somente acompanhamento: nenhum "
        "módulo libera entrada, muda risco ou envia ordem real. "
        "Masaniello é simulador, sem integração ao Risk Manager.",
    ),
    "radar": (
        "Radar",
        "Radar classico ligado a Caixa de Oportunidades logo abaixo: "
        "moedas analisadas, plano simulado, estado e justificativa. "
        "Nenhum sinal libera entrada sem Sentinel e Risk.",
    ),
    "smart": (
        "Smart Money",
        "Smart Money ainda nao tem modulo neste app. Estado honesto, "
        "sem numero inventado e sem influencia em entradas simuladas.",
    ),
    "dex": (
        "DEX Trending",
        "DEX Trending ainda nao tem modulo neste app. Estado honesto, "
        "sem numero inventado e sem influencia em entradas simuladas.",
    ),
    "multiativos": (
        "Multiativos B3/ETF",
        "Scanner Multiativos Fase 1 somente leitura na secao propria "
        "abaixo, isolado das carteiras cripto A/B e sem ordem real.",
    ),
    "tokens": (
        "Tokens/Memecoin — análise paper",
        "Scanner de tokens/memecoin somente leitura na secao propria "
        "abaixo: checklist pre-entrada, simulacao de saida/custo e "
        "score de liquidez. Sem compra real, sem seed, sem copy "
        "trade; fonte sem comprovacao gera VETO fail-closed.",
    ),
    "indicadores": (
        "Indicadores Fase 1",
        "SuperTrend, RSI, EMA200, ADX e ATR consultivos na secao "
        "propria abaixo. Indicador nao libera entrada simulada.",
    ),
    "ia": (
        "ULTRON IA",
        "Gemini + OpenRouter + Groq consultivos, sem autoridade de execução. "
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
    scanner_text = StringProperty("Toque em Iniciar monitoramento para analisar os mercados.")
    status = StringProperty("Paper Trading ativo. Nenhuma ordem real será enviada.")
    ai_status = StringProperty(
        "Gemini: NÃO CONFIGURADO\nOpenRouter: NÃO CONFIGURADO\n"
        "Groq: NÃO CONFIGURADO\nConsenso: AGUARDAR"
    )
    state_badge = StringProperty("• Pausado — toque em Iniciar monitoramento")
    badge_color = ListProperty([0.78, 0.72, 0.92, 1])
    error_text = StringProperty("")
    error_detail = StringProperty("")
    active_tab = StringProperty("inicio")
    active_subtab = StringProperty("mercados")
    tab_title = StringProperty(tab_content("inicio")[0])
    tab_text = StringProperty(tab_content("inicio")[1])
    risk_text = StringProperty("")
    history_text = StringProperty("Carregando histórico salvo...")
    opportunities_text = StringProperty("Carregando oportunidades salvas...")
    money_text = StringProperty("Carregando Money Manager...")
    indicators_text = StringProperty(
        "Indicadores Fase 1 aguardando primeira coleta.")
    multiativos_text = StringProperty(format_multiativos())
    session_text = StringProperty("Carregando sessão paper A/B...")
    tokens_text = StringProperty(format_token_scanner())
    entries_label = StringProperty("PAUSAR ENTRADAS (MODO HÍBRIDO)")
    monitor_label = StringProperty("Iniciar monitoramento")
    key_status = StringProperty("")
    running = BooleanProperty(False)
    page_padding = NumericProperty(10)
    page_spacing = NumericProperty(8)
    card_height = NumericProperty(74)
    tab_grid_height = NumericProperty(94)
    scanner_height = NumericProperty(180)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        base = App.get_running_app().user_data_dir
        self.base_dir = base
        self._scanner_raw = ""
        try:
            migrate_legacy(base, [
                os.path.dirname(os.path.abspath(base)),
                os.path.expanduser("~/.config/ultron"),
            ])
        except Exception:
            pass
        self.config_dir = os.path.join(base, "private_config")
        os.makedirs(self.config_dir, mode=0o700, exist_ok=True)
        os.environ["ULTRON_CONFIG_DIR"] = self.config_dir
        self.engine = UltronEngine(
            portfolio_path=os.path.join(base, "paper_portfolio.json"),
            ab_path=os.path.join(base, "ab_portfolios.json"),
            opportunities_path=os.path.join(base, "opportunities.json"),
        )
        self.worker = None
        self._generation = 0
        Window.bind(keyboard_height=self._on_keyboard_height)
        Window.bind(size=self._on_window_size)
        self._on_window_size(Window, Window.size)
        self.ai_status = normalize_display_text(self.ai_status)
        self.tab_text = normalize_display_text(self.tab_text)
        self._apply_dashboard(self.engine.dashboard_snapshot())
        self._refresh_key_status()
        self.opportunities_text = normalize_display_text(
            format_opportunities(self.engine.opportunities.snapshot()))
        self._refresh_history()
        self._restore_session()
        self._sync_tab_pages()
        self._last_runtime_cycle = None
        self._restore_runtime()
        Clock.schedule_interval(self._poll_runtime, 2)

    # ---------- persistência da sessão e histórico ----------
    def _restore_session(self):
        data = load_session(self.base_dir)
        if not data:
            return
        if data.get("active_tab"):
            saved = data["active_tab"]
            self.active_tab = normalize_tab(saved)
            if saved in TAB_CONTENT:
                self.active_subtab = saved
            self.tab_title, tab_text = tab_content(self.active_tab)
            self.tab_text = normalize_display_text(tab_text)
        if data.get("ai_status"):
            self.ai_status = normalize_display_text(data["ai_status"])
        if data.get("scanner_text"):
            self._scanner_raw = data["scanner_text"]
            self.scanner_text = self._format_scanner(data["scanner_text"])
        # Card A/B vem do dashboard_snapshot; não restaurar PEPE antigo.
        if data.get("updated_at"):
            self.updated_at = data["updated_at"]
            self.state_badge = (
                "• Pausado — última atualização salva às "
                + data["updated_at"] + "; toque em Iniciar monitoramento")
        if data.get("status"):
            self.status = normalize_display_text(data["status"])

    def _persist_session(self):
        try:
            save_session(self.base_dir, {
                "active_tab": self.active_tab,
                "ai_status": self.ai_status,
                "scanner_text": self._scanner_raw,
                "pepe_price": self.pepe_price,
                "pepe_signal": self.pepe_signal,
                "updated_at": self.updated_at,
                "status": self.status,
            })
        except Exception as exc:
            self.status = (
                "Aviso: não foi possível salvar o estado da tela ("
                + type(exc).__name__ + "). Saldo, posição e histórico "
                "continuam no diário persistente.")

    # ---------- serviço em segundo plano ----------
    def _restore_runtime(self):
        state = load_runtime(self.base_dir)
        self.engine.entries_enabled = bool(state["entries_enabled"])
        self.entries_label = (
            "PAUSAR ENTRADAS (MODO HÍBRIDO)" if self.engine.entries_enabled
            else "RETOMAR ENTRADAS (MODO HÍBRIDO)")
        snap = state.get("snapshot")
        if isinstance(snap, dict) and snap.get("scanner"):
            self._update_ui(snap)
        if state["desired_running"]:
            self.running = True
            self.monitor_label = "Pausar monitoramento"
            self.state_badge = "• Monitorando em segundo plano"
            self.badge_color = [0.25, 0.95, 0.55, 1]
            self.status = (
                "Robô ligado em segundo plano (paper trading). Último "
                "ciclo salvo: " + str(state.get("last_cycle_at") or "aguardando")
                + ". Para não ser interrompido pelo Xiaomi/HyperOS, "
                "permita notificações e retire a otimização de bateria "
                "do ULTRON nas configurações do aparelho.")
            if not self._start_android_service():
                # Android 14+/desktop: retoma na thread local.
                self._generation += 1
                self.worker = threading.Thread(
                    target=self._loop, args=(self._generation,),
                    daemon=True)
                self.worker.start()
        self._last_runtime_cycle = state.get("last_cycle_at")

    def _poll_runtime(self, _dt):
        state = load_runtime(self.base_dir)
        if state.get("last_cycle_at") == self._last_runtime_cycle:
            return
        self._last_runtime_cycle = state.get("last_cycle_at")
        snap = state.get("snapshot")
        if isinstance(snap, dict) and snap.get("scanner"):
            # Recarrega A/B do disco: quem escreveu foi o serviço.
            self.engine = UltronEngine(
                portfolio_path=os.path.join(self.base_dir, "paper_portfolio.json"),
                ab_path=os.path.join(self.base_dir, "ab_portfolios.json"),
                opportunities_path=os.path.join(self.base_dir, "opportunities.json"))
            self.engine.entries_enabled = bool(state["entries_enabled"])
            self._update_ui(snap)
        if state["desired_running"] and not self.running:
            self.running = True
            self.monitor_label = "Pausar monitoramento"
            self.state_badge = "• Monitorando em segundo plano"
            self.badge_color = [0.25, 0.95, 0.55, 1]

    def _start_android_service(self):
        if kivy_platform != "android":
            return False
        try:
            from jnius import autoclass
            # Android 14+ (targetSdk 34): servico foreground sem
            # android:foregroundServiceType no manifesto lanca
            # MissingForegroundServiceTypeException no processo do
            # servico e o app fecha ao tocar Iniciar (relato Wilson
            # LAB2 1.5.1). O template p4a desta versao nao emite o
            # tipo; ate corrigir o manifesto, nao iniciar o servico
            # no SDK>=34: o chamador cai para a thread no processo
            # (monitoramento com o app aberto, sem crash).
            Build = autoclass("android.os.Build")
            if Build.VERSION.SDK_INT >= 34:
                self.error_detail = (
                    "Android 14+: servico em segundo plano suspenso "
                    "nesta versao (manifesto sem foregroundServiceType); "
                    "monitoramento roda com o app aberto.")
                return False
            activity = autoclass("org.kivy.android.PythonActivity").mActivity
            # Notificação persistente exige permissão no Android 13+.
            try:
                Build = autoclass("android.os.Build")
                if Build.VERSION.SDK_INT >= 33:
                    activity.requestPermissions(
                        ["android.permission.POST_NOTIFICATIONS"], 4101)
            except Exception:
                pass
            service = autoclass(
                activity.getPackageName() + ".ServiceUltron")
            intent = service.getDefaultIntent(
                activity, "", "ULTRON LAB2",
                "Monitorando mercados em simulação (paper trading)",
                self.base_dir)
            Build = autoclass("android.os.Build")
            if Build.VERSION.SDK_INT >= 26:
                activity.startForegroundService(intent)
            else:
                activity.startService(intent)
            return True
        except Exception as exc:
            self.error_detail = (
                "Serviço em segundo plano não iniciou: "
                + type(exc).__name__)
            return False

    def _stop_android_service(self):
        if kivy_platform != "android":
            return
        try:
            from jnius import autoclass
            activity = autoclass("org.kivy.android.PythonActivity").mActivity
            service = autoclass(
                activity.getPackageName() + ".ServiceUltron")
            service.stop(activity)
        except Exception:
            pass

    def toggle_entries(self):
        self.engine.entries_enabled = not self.engine.entries_enabled
        self.entries_label = (
            "PAUSAR ENTRADAS (MODO HÍBRIDO)" if self.engine.entries_enabled
            else "RETOMAR ENTRADAS (MODO HÍBRIDO)")
        update_runtime(self.base_dir,
                       entries_enabled=self.engine.entries_enabled)
        self.status = (
            "Modo híbrido: análise e preparação automáticas; entradas "
            "simuladas " + ("ativadas com filtros aprovados."
                            if self.engine.entries_enabled
                            else "pausadas por você; análise continua."))

    def _refresh_history(self, prices=None, universe="", ranking=""):
        try:
            self.session_text = normalize_display_text(
                self.engine.session_text())
        except Exception:
            pass
        self.history_text = normalize_display_text(format_ab(
            self.engine.ab_summary(), prices=prices or {},
            universe=universe, ranking=ranking))
        try:
            self.money_text = normalize_display_text(format_money_manager(
                self.engine.ab.state, prices=prices or {}))
        except Exception as exc:
            self.money_text = (
                "Money Manager indisponível nesta leitura ("
                + type(exc).__name__ + "); ledger A/B preservado.")

    def persist_all(self):
        """Pausa/fechamento: chaves pendentes, sessão e diário.

        Escritor único: com o serviço ligado, quem grava o estado de
        trading é o serviço; a tela só lê (flush velho apagaria
        posição aberta pelo serviço). Pausado, a tela volta a gravar.
        """
        self.autosave_pending_keys()
        self._persist_session()
        if load_runtime(self.base_dir)["desired_running"]:
            return
        try:
            self.engine.flush()
        except Exception:
            pass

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
        self.position_text = dash.get("position_text") or "A 0/10  •  B 0/10"
        ab = dash.get("ab") or {}
        if ab:
            self.pepe_price = (
                f"A {ab['A']['equity']:.2f}  •  B {ab['B']['equity']:.2f} USDT")
            self.pepe_signal = (
                f"Posições A {len(ab['A']['positions'])}/10  •  "
                f"B {len(ab['B']['positions'])}/10")
        if dash.get("indicators_text"):
            self.indicators_text = normalize_display_text(
                dash["indicators_text"])
        if dash.get("updated_at"):
            self.updated_at = dash["updated_at"]
        risk = dash.get("risk") or {}
        if risk:
            self.risk_text = normalize_display_text(
                "Capital inicial 50 USDT por carteira A/B  •  Spot + "
                "Futures apenas informativo  •  sem chaves e sem ordens. "
                "Risco padrao A 0,5% (backtest); B ate 2% no modo "
                "comparativo.\n"
                "A: risco até 0,5%/operação, teto agregado 10%  •  "
                "B: até 2%/operação, teto agregado 20%\n"
                "Até 10 posições por carteira  •  valor máximo de "
                "20% da equity por posição nova\n"
                f"Trava diária temporária de coleta: 100% da referência "
                f"do dia por carteira  •  Varredura: "
                f"{risk['scan_seconds']} segundos\n"
                f"Taxa estimada: {risk['fee'] * 100:.2f}%/lado  •  "
                f"Slippage estimado: {risk['slippage'] * 100:.2f}%/lado  •  "
                "Sentinel e Risk podem vetar qualquer entrada simulada.\n"
                f"Exposição atual A+B: {dash.get('exposure_pct', 0):.1f}% "
                f"do patrimônio; caixa livre {dash.get('cash_pct', 0):.1f}%. "
                "Com stop apertado, o teto de valor de 20% pode igualar "
                "o tamanho de A e B; a diferença de risco aparece quando "
                "o stop é mais largo."
            )

    def _on_window_size(self, _window, size):
        # Window.size vem em pixels; dp() converte a metrica logica.
        metrics = responsive_metrics(
            size[0] / dp(1), size[1] / dp(1)
        )
        self.page_padding = dp(metrics["page_padding"])
        self.page_spacing = dp(metrics["page_spacing"])
        self.card_height = dp(metrics["card_height"])
        self.tab_grid_height = dp(metrics["tab_grid_height"])
        self.scanner_height = dp(metrics["scanner_height"])

    # ---------- teclado / rolagem (preservado) ----------
    def _on_keyboard_height(self, _window, height):
        try:
            self.ids.keyboard_spacer.height = dp(16) + max(0, height or 0)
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
    def on_active_tab(self, *_args):
        self._sync_tab_pages()

    def _sync_tab_pages(self):
        """Só a página ativa fica na árvore de widgets.

        Bug 1.4.7/1.4.8: página inativa com height=0/disabled mantinha
        os filhos em tamanho cheio transbordando sobre a tela; no Kivy,
        widget disabled que colide com o toque consome o evento
        (Widget.on_touch_down retorna True), então nenhum botão
        respondia. Remover as inativas elimina a camada invisível;
        ids e valores (ex.: campos de chave) são preservados nos
        widgets destacados e voltam ao reanexar.
        """
        ids = getattr(self, "ids", None)
        if not ids or "page_content" not in ids:
            return
        content = ids.page_content
        pages = {}
        for name in ("inicio", "sessao", "cripto", "multiativos", "ia", "risco",
                     "config", "relatorios"):
            widget = ids.get("tab_" + name)
            if widget is not None:
                pages[name] = widget
                if widget.parent is not None:
                    widget.parent.remove_widget(widget)
        active = pages.get(self.active_tab) or pages.get("inicio")
        if active is not None:
            # index=1: antes do keyboard_spacer (children[0]) na ordem
            # visual do GridLayout.
            content.add_widget(active, index=1)

    def select_tab(self, name):
        """Abas principais modernas + atalhos clássicos do Cripto.

        Atalho antigo (Mercados/Radar/...) abre a aba Cripto e rola
        até a caixa certa; aba principal troca a página inteira.
        Nenhuma troca de aba altera motor, risco ou entradas.
        """
        if name in TAB_DEFS:
            self.active_tab = name
            self.tab_title, tab_text = tab_content(name)
            self.tab_text = normalize_display_text(tab_text)
            try:
                self.ids.page_scroll.scroll_y = 1
            except Exception:
                pass
            self._persist_session()
            return
        if name not in TAB_CONTENT:
            return
        self.active_subtab = name
        self.active_tab = normalize_tab(name)
        self.tab_title, tab_text = TAB_CONTENT[name]
        self.tab_text = normalize_display_text(tab_text)
        target = {
            "mercados": "sec_mercados",
            "radar": "sec_oportunidades",
            "smart": "tab_panel",
            "dex": "tab_panel",
            "multiativos": "sec_multiativos",
            "indicadores": "sec_indicadores",
            "tokens": "sec_tokens",
            "oportunidades": "sec_oportunidades",
            "operacoes": "sec_historico",
            "historico": "sec_historico",
            "money": "sec_money",
            "ia": "sec_ia",
        }.get(name, "tab_panel")
        widget = self.ids.get(target)
        if widget is not None:
            self.ensure_visible(widget)
        self._persist_session()

    # ---------- chaves (preservado) ----------
    def _refresh_key_status(self):
        state = masked_status(self.config_dir)

        def label(name, info):
            if info.get("state") == "ERRO":
                return name + ": ERRO ao ler a chave salva; salve novamente"
            if not info["configured"]:
                return name + ": AUSENTE"
            when = (info.get("saved_at") or "")[:16].replace("T", " ")
            return (name + ": CONFIGURADA neste aparelho ••••"
                    + (" em " + when if when else ""))

        self.key_status = (
            label("Gemini", state["gemini"]) + "\n"
            + label("OpenRouter", state["openrouter"]) + "\n"
            + label("Groq", state["groq"]) + "\n"
            + label("brapi", state["brapi"]) + "\n"
            + label("FRED", state["fred"]))
        self.status = (
            "Chaves locais: Gemini "
            + ("configurada" if state["gemini"]["configured"] else "ausente")
            + " | OpenRouter "
            + ("configurada" if state["openrouter"]["configured"]
               else "ausente")
            + " | Groq "
            + ("configurada" if state["groq"]["configured"] else "ausente")
            + " | brapi "
            + ("configurada" if state["brapi"]["configured"] else "ausente")
            + " | FRED "
            + ("configurada" if state["fred"]["configured"] else "ausente")
            + ". Campos vazios preservam chaves salvas.")

    def save_provider_keys(self, gemini_key, openrouter_key, groq_key="", brapi_key="", fred_key=""):
        if (not gemini_key.strip() and not openrouter_key.strip()
                and not groq_key.strip() and not brapi_key.strip()
                and not fred_key.strip()):
            self._refresh_key_status()
            self.status = (
                "Nenhuma chave nova digitada; as já salvas foram mantidas.")
            return
        try:
            save_credentials(self.config_dir, gemini_key, openrouter_key,
                             groq_key, brapi_key, fred_key)
        except Exception as exc:
            self.status = (
                "Não foi possível salvar as chaves ("
                + type(exc).__name__
                + "). Os campos foram mantidos; tente novamente.")
            return
        self.ids.gemini_key.text = ""
        self.ids.openrouter_key.text = ""
        self.ids.groq_key.text = ""
        self.ids.brapi_key.text = ""
        self.ids.fred_key.text = ""
        self._refresh_key_status()
        self.status = (
            "Chaves salvas e confirmadas no armazenamento privado do "
            "app. Elas não são exibidas nem registradas em logs.")
        self._persist_session()

    def delete_provider_keys(self):
        try:
            delete_credentials(self.config_dir)
        except Exception as exc:
            self.status = ("Não foi possível apagar as chaves ("
                           + type(exc).__name__ + ").")
            return
        self.ids.gemini_key.text = ""
        self.ids.openrouter_key.text = ""
        self.ids.groq_key.text = ""
        self.ids.brapi_key.text = ""
        self.ids.fred_key.text = ""
        self._refresh_key_status()
        self.status = ("Chaves apagadas deste aparelho. " + PLAINTEXT_WARNING)
        self._persist_session()

    def autosave_pending_keys(self):
        try:
            gemini = self.ids.gemini_key.text
            openrouter = self.ids.openrouter_key.text
            groq = self.ids.groq_key.text
            brapi = self.ids.brapi_key.text
            fred = self.ids.fred_key.text
        except Exception:
            return
        if (gemini.strip() or openrouter.strip() or groq.strip()
                or brapi.strip() or fred.strip()):
            self.save_provider_keys(gemini, openrouter, groq, brapi, fred)

    def refresh_multiativos(self):
        if getattr(self, "_multiativos_refreshing", False):
            self.multiativos_text = "Atualização Multiativos já em andamento; aguarde concluir."
            return
        self._multiativos_refreshing = True
        self.multiativos_text = "Atualizando Multiativos B3/ETF (somente leitura)..."
        def progress(index,total,symbol,state):
            msg = f"Atualizando Multiativos {index}/{total}: {symbol} ({state})..."
            Clock.schedule_once(lambda *_: setattr(self, "multiativos_text", msg))
        def work():
            try:
                client = BrapiClient(read_credential(self.config_dir, "BRAPI_API_KEY"))
                cache = JsonCache(os.path.join(self.base_dir, "multiativos_cache.json"))
                scan = scan_universe(client, cache=cache, progress=progress)
                macro = macro_snapshot(read_credential(self.config_dir, "FRED_API_KEY"))
                text = format_multiativos(scan, macro)
            except Exception as exc:
                text = format_multiativos() + "\nVETO: " + type(exc).__name__
            finally:
                self._multiativos_refreshing = False
            Clock.schedule_once(lambda *_: setattr(self, "multiativos_text", normalize_display_text(text)))
        threading.Thread(target=work, daemon=True).start()

    def refresh_tokens(self):
        """Tokens/memecoin: leitura publica, analise paper, sem ordem."""
        if getattr(self, "_tokens_refreshing", False):
            self.tokens_text = (
                "Atualização de tokens já em andamento; aguarde concluir.")
            return
        self._tokens_refreshing = True
        self.tokens_text = (
            "Atualizando tokens/memecoin (somente leitura paper)...")

        def work():
            try:
                fetched = fetch_token_snapshots()
                result = rank_tokens(fetched.get("tokens") or [])
                text = format_token_scanner(result)
                errors = fetched.get("errors") or []
                if errors:
                    text += "\nVETO leitura: " + ", ".join(errors)
                if not result.get("ranking"):
                    text += "\nVETO: nenhum token lido; sem preco inventado."
            except Exception as exc:
                text = format_token_scanner() + "\nVETO: " + type(exc).__name__
            finally:
                self._tokens_refreshing = False
            Clock.schedule_once(
                lambda *_: setattr(
                    self, "tokens_text", normalize_display_text(text)))

        threading.Thread(target=work, daemon=True).start()

    # ---------- exportar diário ----------
    def export_diary(self):
        try:
            paths = self.engine.export_diary(
                os.path.join(self.base_dir, "exportacoes"))
            self._persist_session()
        except Exception as exc:
            self.status = (
                "Não foi possível exportar o diário: "
                + type(exc).__name__ + ". Nenhum arquivo foi prometido."
            )
            return
        self.status = (
            "Backup sem chaves exportado no armazenamento privado: "
            + os.path.basename(paths["json"]) + " e "
            + os.path.basename(paths["csv"])
            + ". Compartilhar/salvar fora do app ainda não está ligado."
        )

    # ---------- loop de varredura ----------
    def toggle_monitoring(self):
        if self.running:
            self.stop_bot()
        else:
            self.start_bot()

    def start_bot(self):
        if self.running:
            return
        self.running = True
        self.monitor_label = "Pausar monitoramento"
        self._generation += 1
        generation = self._generation
        self.error_text = ""
        self.error_detail = ""
        self.state_badge = "• Conectando aos mercados..."
        self.badge_color = [0.30, 0.85, 0.90, 1]
        self.status = (
            "Robô ligado. No Android ele roda em serviço em primeiro "
            "plano com notificação persistente, mesmo com a tela "
            "fechada. Permita notificações e retire a otimização de "
            "bateria do ULTRON no Xiaomi/HyperOS."
        )
        update_runtime(self.base_dir, desired_running=True,
                       entries_enabled=self.engine.entries_enabled,
                       generation=generation)
        self._persist_session()
        if self._start_android_service():
            return
        # Desktop/teste e Android 14+ (sem tipo foreground no
        # manifesto): thread local, monitoramento com app aberto.
        self.status = (
            "Robô ligado em simulação (paper trading), monitorando "
            "com o app aberto nesta versão. Nenhuma ordem real.")
        self.worker = threading.Thread(
            target=self._loop, args=(generation,), daemon=True)
        self.worker.start()

    def stop_bot(self):
        if not self.running:
            self.state_badge = "• Pausado — toque em Iniciar monitoramento"
            self.badge_color = [0.78, 0.72, 0.92, 1]
            return
        self.running = False
        self.monitor_label = "Iniciar monitoramento"
        self._generation += 1
        update_runtime(self.base_dir, desired_running=False,
                       generation=self._generation)
        self._stop_android_service()
        self.persist_all()
        self.state_badge = "• Pausado"
        self.badge_color = [0.78, 0.72, 0.92, 1]
        self.status = "Robô pausado. Nenhuma ordem real é enviada."

    def retry(self):
        # Reinicia já, sem esperar o ciclo terminar.
        was_running = self.running
        self.running = False
        self._generation += 1
        if was_running:
            self._stop_android_service()
        self.start_bot()

    def _loop(self, generation):
        failures = 0
        while self.running and generation == self._generation:
            wait = 30
            try:
                with cycle_lock(self.base_dir) as acquired:
                    if not acquired:
                        time.sleep(5)
                        continue
                    snapshot = self.engine.scan_once()
                    self.engine.flush()
                failures = 0
                ai_snapshot = {
                    "symbol": "PEPEUSDT",
                    "price": snapshot.get("pepe_price"),
                    "signal": snapshot.get("pepe_signal"),
                    "scanner": snapshot.get("scanner", "")[:5000],
                    "indicators": snapshot.get("market_state"),
                    "paper_only": True,
                }
                ai = coordinate(
                    ai_snapshot, gemini_analyze, openrouter_analyze,
                    timeout=35, groq_provider=groq_analyze)
                try:
                    append_history(os.path.join(
                        self.config_dir, "ai_history.jsonl"), ai)
                except Exception:
                    pass  # histórico falhar não libera nada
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
                    + " ms)\nGroq: "
                    + ai.get("groq", {}).get("status", "ABSTENCAO")
                    + " / "
                    + ai.get("groq", {}).get("decision", "AGUARDAR")
                    + " ("
                    + str(ai.get("groq", {}).get("latency_ms", 0))
                    + " ms)\nConsenso: "
                    + ai["consensus"]
                )
                if generation == self._generation:
                    Clock.schedule_once(lambda dt, s=snapshot: self._update_ui(s))
            except Exception as exc:
                failures += 1
                if isinstance(exc, MarketNetworkError):
                    friendly = exc.user_message()
                    technical = "Detalhe técnico: " + exc.sanitized()
                    wait = backoff_seconds(failures, exc.retry_after)
                else:
                    detail = str(exc).replace("\n", " ").replace("\r", " ").strip()
                    friendly = (
                        "Falha ao coletar dados de mercado. Nenhuma "
                        "operação simulada é aberta sem dado fresco.")
                    technical = (
                        "Detalhe técnico: " + type(exc).__name__ + ": "
                        + (detail[:120] if detail else "sem detalhes"))
                    wait = backoff_seconds(failures)
                friendly += (
                    " Última atualização válida: " + self.updated_at
                    + ". Posições, saldos e histórico preservados; "
                    "entradas bloqueadas até reconectar.")
                if generation == self._generation:
                    Clock.schedule_once(
                        lambda dt, f=friendly, t=technical, w=wait:
                        self._show_network_error(f, t, w)
                    )
            # Backoff controlado: 30/60/120/240 até 300s + jitter,
            # ou Retry-After da Binance quando maior. TENTAR
            # NOVAMENTE continua disponível para o usuário.
            waited = 0.0
            while waited < wait and self.running \
                    and generation == self._generation:
                time.sleep(1)
                waited += 1

    def _show_network_error(self, friendly, technical, wait=30):
        self.error_text = friendly
        self.error_detail = technical
        mins = wait / 60
        when = (f"em até {wait:.0f}s" if wait < 90
                else f"em até {mins:.1f} min")
        self.state_badge = (
            "• Dado desatualizado — reconectando automaticamente " + when)
        self.badge_color = [1, 0.55, 0.45, 1]
        self.status = friendly

    @staticmethod
    def _format_scanner(text):
        out = []
        for line in normalize_display_text(text).splitlines():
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
        self._scanner_raw = snapshot.get("scanner", "")
        ranking = ", ".join(
            line.split()[0] for line in
            snapshot.get("scanner", "").splitlines()[1:6] if line.split())
        if snapshot.get("opportunities"):
            self.opportunities_text = normalize_display_text(
                snapshot["opportunities"])
        self._refresh_history(prices=snapshot.get("prices"),
                              universe=snapshot.get("universe", ""),
                              ranking=ranking)
        self.scanner_text = self._format_scanner(snapshot["scanner"])
        self.status = normalize_display_text(snapshot["status"])
        self.error_text = ""
        self.error_detail = ""
        if self.running:
            self.state_badge = "• Monitorando os mercados"
            self.badge_color = [0.25, 0.95, 0.55, 1]
        self.ai_status = normalize_display_text(snapshot.get(
            "ai_status",
            "Gemini: AGUARDAR\nOpenRouter: AGUARDAR\nGroq: AGUARDAR\nConsenso: AGUARDAR",
        ))
        self._persist_session()


class UltronAndroidApp(App):
    def on_pause(self):
        root = self.root
        if root is not None and hasattr(root, "persist_all"):
            root.persist_all()
            # Minimizar não pausa o robô: garante o serviço ativo.
            if getattr(root, "running", False):
                root._start_android_service()
        return True

    def on_resume(self):
        root = self.root
        if root is not None and hasattr(root, "_poll_runtime"):
            root._last_runtime_cycle = None
            root._poll_runtime(0)

    def on_stop(self):
        root = self.root
        if root is not None and hasattr(root, "persist_all"):
            root.persist_all()

    def build(self):
        # Resize the activity for the Android keyboard and keep the focused field visible.
        Window.softinput_mode = "below_target"
        Builder.load_string(KV)
        return RootUI()


if __name__ == "__main__":
    UltronAndroidApp().run()
