"""Validação comum dos indicadores Fase 1.

Contrato anti-repaint: as funções recebem somente candles já fechados.
Quem chama é responsável por descartar o candle em formação (o engine
faz ``klines[:-1]``). Nenhum módulo aqui lê relógio, rede ou estado
global; o mesmo prefixo de candles produz sempre o mesmo resultado.
"""
import math


def finite_number(value):
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value))


def validate_period(period, minimum=1):
    if isinstance(period, bool) or not isinstance(period, int) or period < minimum:
        raise ValueError("periodo_invalido")
    return period


def validate_values(values, positive=False):
    if not isinstance(values, (list, tuple)):
        raise ValueError("serie_invalida")
    out = []
    for value in values:
        if not finite_number(value):
            raise ValueError("valor_invalido")
        value = float(value)
        if positive and value <= 0:
            raise ValueError("valor_nao_positivo")
        out.append(value)
    return out


def parse_closed_candles(candles):
    """Normaliza candles fechados Binance ou dicts OHLCV.

    Binance: [open_time, open, high, low, close, volume, ...].
    Dict: chaves open/high/low/close e volume opcional.
    Qualquer inconsistência levanta ValueError (fail-closed no chamador).
    """
    if not isinstance(candles, (list, tuple)):
        raise ValueError("candles_invalidos")
    rows = []
    for candle in candles:
        if isinstance(candle, dict):
            raw = [candle.get("open"), candle.get("high"),
                   candle.get("low"), candle.get("close"),
                   candle.get("volume", 0.0)]
        elif isinstance(candle, (list, tuple)) and len(candle) >= 5:
            # Binance tem open_time no índice 0; sequência OHLCV pura
            # de 5 itens também é aceita para testes/uso interno.
            raw = list(candle[1:6]) if len(candle) >= 6 else list(candle[:5])
            if len(raw) == 4:
                raw.append(0.0)
        else:
            raise ValueError("candle_invalido")
        values = validate_values(raw)
        open_, high, low, close, volume = values
        if min(open_, high, low, close) <= 0 or volume < 0:
            raise ValueError("candle_nao_positivo")
        if high < max(open_, close, low) or low > min(open_, close, high):
            raise ValueError("candle_inconsistente")
        rows.append({"open": open_, "high": high, "low": low,
                     "close": close, "volume": volume})
    return rows


def unavailable(name, enabled, reason):
    return {
        "name": name,
        "enabled": bool(enabled),
        "available": False,
        "value": None,
        "state": "INDISPONIVEL",
        "veto": bool(enabled),
        "reason": reason if enabled else "desligado",
    }
