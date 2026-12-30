"""Qualidade e frescor de candles públicos da Binance (paper only).

Sinal só com candle fechado e fresco pelo timestamp do próprio
candle (close_time), nunca pelo relógio local da coleta. Candle
antigo, futuro, com gap, duplicado, fora de ordem ou OHLC inválido
rejeita o símbolo no ciclo: sem entrada e sem saída com dado ruim.
"""
import math

INTERVAL_MS = 5 * 60 * 1000  # 5m, intervalo do motor vivo
# Último candle fechado pode ter até 1 intervalo de idade (o próximo
# ainda está formando) + tolerância de coleta/rede.
MAX_CLOSE_AGE_MS = INTERVAL_MS + 90 * 1000
MAX_FUTURE_SKEW_MS = 5 * 1000


class CandleError(ValueError):
    pass


def _num(value):
    if isinstance(value, bool):
        raise CandleError("valor booleano em candle")
    try:
        out = float(value)
    except (TypeError, ValueError):
        raise CandleError("valor não numérico em candle")
    if not math.isfinite(out):
        raise CandleError("valor não finito em candle")
    return out


def validate_klines(klines, now_ms=None, interval_ms=INTERVAL_MS,
                    require_fresh=True):
    """Valida a série e devolve o último candle FECHADO (row).

    Formato Binance: [open_time, o, h, l, c, volume, close_time, ...].
    A última row pode ser o candle em formação; ela também é validada
    estruturalmente, mas nunca vira sinal nem gatilho de saída.
    """
    if not isinstance(klines, (list, tuple)) or len(klines) < 2:
        raise CandleError("série de candles insuficiente")
    prev_open = None
    for row in klines:
        if not isinstance(row, (list, tuple)) or len(row) < 7:
            raise CandleError("candle malformado")
        open_time = _num(row[0])
        o, h, l, c = _num(row[1]), _num(row[2]), _num(row[3]), _num(row[4])
        volume = _num(row[5])
        close_time = _num(row[6])
        if open_time != int(open_time) or close_time != int(close_time):
            raise CandleError("timestamp de candle não inteiro")
        if min(o, h, l, c) <= 0 or volume < 0:
            raise CandleError("OHLC/volume impossível")
        if l > min(o, c) or h < max(o, c) or l > h:
            raise CandleError("OHLC inconsistente")
        if close_time - open_time != interval_ms - 1:
            raise CandleError("close_time desalinhado do intervalo")
        if open_time % interval_ms != 0:
            raise CandleError("open_time desalinhado do intervalo")
        if prev_open is not None:
            delta = open_time - prev_open
            if delta == 0:
                raise CandleError("candle duplicado")
            if delta < 0:
                raise CandleError("candle fora de ordem")
            if delta != interval_ms:
                raise CandleError("gap na série de candles")
        prev_open = open_time
    if now_ms is not None:
        now_ms = _num(now_ms)
        last_open, last_close = float(klines[-1][0]), float(klines[-1][6])
        if last_open > now_ms + MAX_FUTURE_SKEW_MS:
            raise CandleError("candle futuro")
        # Último fechado: a última row se já fechou, senão a anterior.
        closed = klines[-1] if last_close < now_ms else klines[-2]
        age = now_ms - float(closed[6])
        if age < -MAX_FUTURE_SKEW_MS:
            raise CandleError("candle fechado no futuro")
        if require_fresh and age > MAX_CLOSE_AGE_MS:
            raise CandleError(
                f"candle vencido: close_time há {int(age // 1000)}s")
        return closed
    return klines[-2]
