"""MarketState Fase 1: consolida indicadores consultivos.

Este módulo NÃO libera entrada e NÃO dimensiona posição. Ele apenas
descreve o estado e lista vetos dos indicadores ligados. Entrada
simulada continua exigindo Sentinel + Risk no veto_gate (fail-closed).
"""
from ultron.indicators.adx import evaluate_adx
from ultron.indicators.atr import evaluate_atr
from ultron.indicators.common import parse_closed_candles
from ultron.indicators.ema import evaluate_ema200
from ultron.indicators.rsi import evaluate_rsi
from ultron.indicators.supertrend import evaluate_supertrend

DEFAULT_CONFIG = {
    "supertrend": True,
    "rsi": True,
    "ema200": True,
    "adx": True,
    "atr": True,
}

_LABELS = {
    "supertrend": "SuperTrend",
    "rsi": "RSI",
    "ema200": "EMA200",
    "adx": "ADX",
    "atr": "ATR",
}


def _enabled(config, name):
    if not isinstance(config, dict):
        return True
    value = config.get(name, True)
    # Configuração inválida não desliga veto por acidente.
    return value if isinstance(value, bool) else True


def evaluate_market_state(closed_candles, config=None):
    """Avalia candles JÁ fechados; candle em formação deve ser removido."""
    config = dict(DEFAULT_CONFIG if config is None else config)
    try:
        rows = parse_closed_candles(closed_candles)
        closes = [row["close"] for row in rows]
        data_error = None
    except Exception:
        rows, closes, data_error = [], [], "dados_invalidos"

    if data_error:
        # Reusa avaliadores com série vazia para formato uniforme,
        # mas preserva o motivo real de dados inválidos.
        indicators = {}
        for name in DEFAULT_CONFIG:
            enabled = _enabled(config, name)
            indicators[name] = {
                "name": name, "enabled": enabled, "available": False,
                "value": None, "state": "INDISPONIVEL",
                "veto": enabled,
                "reason": data_error if enabled else "desligado",
            }
    else:
        indicators = {
            "supertrend": evaluate_supertrend(
                rows, enabled=_enabled(config, "supertrend")),
            "rsi": evaluate_rsi(
                closes, enabled=_enabled(config, "rsi")),
            "ema200": evaluate_ema200(
                closes, enabled=_enabled(config, "ema200")),
            "adx": evaluate_adx(rows, enabled=_enabled(config, "adx")),
            "atr": evaluate_atr(rows, enabled=_enabled(config, "atr")),
        }

    veto_reasons = [
        f"{name}:{item['reason']}"
        for name, item in indicators.items() if item.get("veto")
    ]
    enabled_count = sum(1 for item in indicators.values() if item["enabled"])
    permissive = enabled_count > 0 and not veto_reasons
    if enabled_count == 0:
        # Todos desligados não é permissão: fail-closed consultivo.
        veto_reasons = ["market_state:sem_indicadores_ligados"]
        permissive = False
    return {
        "paper_only": True,
        "consultive_only": True,
        "execution_authority": False,
        "closed_candles": len(rows),
        "price": closes[-1] if closes else None,
        "indicators": indicators,
        "permissive": permissive,
        "veto": not permissive,
        "veto_reasons": veto_reasons,
        "reason": "indicadores_permissivos" if permissive else "; ".join(veto_reasons),
        "note": "Indicadores consultivos; Sentinel e Risk mantêm veto soberano.",
    }


def _fmt_value(item):
    value = item.get("value")
    if value is None:
        return "indisponível"
    if item["name"] in ("rsi", "adx"):
        return f"{value:.1f}"
    if item["name"] == "atr" and item.get("atr_pct") is not None:
        return f"{value:.8g} ({item['atr_pct']:.2f}%)"
    return f"{value:.8g}"


def format_dashboard(state):
    """Texto curto do dashboard: ligado/desligado, valor/estado e veto."""
    if not isinstance(state, dict) or not isinstance(state.get("indicators"), dict):
        return "Indicadores Fase 1 indisponíveis • veto: dados_invalidos"
    lines = []
    for name in ("supertrend", "rsi", "ema200", "adx", "atr"):
        item = state["indicators"].get(name) or {}
        status = "LIGADO" if item.get("enabled") else "DESLIGADO"
        veto = " • VETO" if item.get("veto") else ""
        lines.append(
            f"{_LABELS[name]} [{status}] {_fmt_value(item)} • "
            f"{item.get('state', 'INDISPONIVEL')} • {item.get('reason', '')}{veto}"
        )
    overall = "PERMISSIVO (consultivo)" if state.get("permissive") else "VETADO"
    lines.append(f"MarketState: {overall} • {state.get('reason', '')}")
    lines.append("Sentinel/Risk soberanos; indicador não libera entrada.")
    return "\n".join(lines)
