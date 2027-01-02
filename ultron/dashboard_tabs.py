"""Mapa puro das abas do dashboard moderno do ULTRON LAB.

Sem Kivy e sem regra de trading: apenas organização visual, explicação
curta de cada área e tradução das abas antigas salvas em sessão.
Paper trading somente; nenhuma aba libera entrada ou ordem real.
"""

TAB_ORDER = (
    "inicio",
    "sessao",
    "cripto",
    "multiativos",
    "ia",
    "risco",
    "config",
    "relatorios",
)

TAB_DEFS = {
    "inicio": {
        "label": "Início",
        "emoji": "",
        "title": "Início — visão geral",
        "explanation": (
            "Resumo do paper trading: saldo simulado A+B, PNL do dia, "
            "posições e última atualização. Use Iniciar/Pausar para "
            "controlar o monitoramento. Nenhuma ordem real é enviada."
        ),
        "status_hint": "Status: confira o selo Monitorando/Pausado no topo.",
    },
    "sessao": {
        "label": "Sessão",
        "emoji": "",
        "title": "Sessão — A/B consolidado paper",
        "explanation": (
            "Saldo, PnL, posições, wins/losses e bloqueios das "
            "carteiras A/B, sinais registrados, alertas pendentes e "
            "filtro de horário/evento. Alerta só avisa; filtro só "
            "veta; nada aqui executa ordem."
        ),
        "status_hint": "Status: VETO de sessão bloqueia entrada simulada.",
    },
    "cripto": {
        "label": "Cripto",
        "emoji": "",
        "title": "Cripto — scanner e carteiras A/B",
        "explanation": (
            "Scanner Binance, tokens/memecoin analise paper leitura, "
            "oportunidades, carteiras paper A/B, Money Manager e indicadores. COMPRA no scanner não é ordem: só "
            "vira entrada simulada se Sentinel e Risk aprovarem."
        ),
        "status_hint": "Status: VETO significa entrada simulada bloqueada.",
    },
    "multiativos": {
        "label": "Multiativos",
        "emoji": "",
        "title": "Multiativos — B3/ETF somente leitura",
        "explanation": (
            "Scanner B3/ETF isolado das carteiras cripto, com macro "
            "BCB/FRED. Fase 1 é somente leitura: sem corretora, sem "
            "ordem e sem autoridade de execução."
        ),
        "status_hint": "Status: sem chave ou dado vencido gera VETO.",
    },
    "ia": {
        "label": "IA",
        "emoji": "",
        "title": "IA — Central Multi-IA consultiva",
        "explanation": (
            "Gemini, OpenRouter e Groq opinam e registram histórico. "
            "A IA não executa, não muda risco e não contorna veto: "
            "Sentinel e Risk continuam soberanos."
        ),
        "status_hint": "Status: AGUARDAR é fail-closed, não é compra.",
    },
    "risco": {
        "label": "Risco",
        "emoji": "",
        "title": "Risco — limites e varredura",
        "explanation": (
            "Tetos das carteiras A/B, posições, valor por posição, "
            "taxa, slippage, varredura e trava diária vigente. Esta "
            "aba explica; não altera parâmetros de risco."
        ),
        "status_hint": "Status: qualquer veto do Risk bloqueia a entrada.",
    },
    "config": {
        "label": "Config",
        "emoji": "",
        "title": "Config — chaves registradas neste aparelho",
        "explanation": (
            "Cole cada chave uma vez: ela fica salva no espaço privado "
            "do ULTRON LAB, mascarada na tela e fora do APK, do "
            "GitHub e dos logs. Campo vazio preserva a chave salva."
        ),
        "status_hint": "Status: CONFIGURADA confirma registro local.",
    },
    "relatorios": {
        "label": "Relatórios",
        "emoji": "",
        "title": "Relatórios — diário e histórico",
        "explanation": (
            "Exporte o diário da simulação sem chaves e acompanhe o "
            "status salvo no aparelho. Relatório automatizado não é "
            "validação física nem promessa de resultado."
        ),
        "status_hint": "Status: confira a última mensagem de exportação.",
    },
}

# Abas/atalhos das versões anteriores continuam abrindo a área certa.
LEGACY_TAB_MAP = {
    "mercados": "cripto",
    "radar": "cripto",
    "smart": "cripto",
    "dex": "cripto",
    "oportunidades": "cripto",
    "operacoes": "cripto",
    "historico": "relatorios",
    "money": "cripto",
    "indicadores": "cripto",
    "tokens": "cripto",
    "multiativos": "multiativos",
    "ia": "ia",
}


def normalize_tab(name):
    """Devolve uma aba válida; desconhecida/legada cai com segurança."""
    if name in TAB_DEFS:
        return name
    return LEGACY_TAB_MAP.get(name, "inicio")


def tab_content(name):
    """(título, explicação + status) da aba normalizada."""
    info = TAB_DEFS[normalize_tab(name)]
    return info["title"], info["explanation"] + "\n" + info["status_hint"]
