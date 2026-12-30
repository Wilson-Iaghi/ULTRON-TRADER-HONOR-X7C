"""Backtest do MOTOR VIVO A/B (Etapa 3), só paper trading.

Usa a mesma lógica do motor atual: indicators() score 6/6 em 5m,
Sentinel, size_position (Risk), risco proporcional ao score,
cap_position_sizing (teto 20%) e ABPortfolios.open/close_position
(última porta de risco, tetos A/B, taxas/slippage). Sem look-ahead:
sinal no candle fechado i, saída só em candle posterior, stop vence
alvo no mesmo candle, gap abaixo do stop executa na abertura (pior).

Dados congelados: download público Binance cacheado com SHA-256, ou
fixture local; sem rede, dados sintéticos rotulados e conclusão
limitada. Walk-forward: treino (60%) e validação (40%) separados,
cada segmento começa com 50+50 USDT e warmup sem operar.
Monte Carlo desativado. Resultado passado não garante futuro.
"""
import hashlib
import json
import math
import os
import random
import statistics
import urllib.parse
import urllib.request
from datetime import datetime, timezone

from ultron.ab_trading import ABPortfolios, cap_position_sizing, scaled_risk_fraction
from ultron.engine import indicators
from ultron.risk_manager import size_position
from ultron.sentinel import check as sentinel_check

PAPER_ONLY = True
FEE = 0.001
SLIPPAGE = 0.0005
INTERVAL_MS = 5 * 60 * 1000
DEFAULT_SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "PEPEUSDT"]


def _hash_rows(data):
    bruto = json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(bruto).hexdigest()


def download_klines(symbol, limit=1000):
    """Klines públicos 5m da Binance (sem chave, sem ordem)."""
    query = urllib.parse.urlencode(
        {"symbol": symbol, "interval": "5m", "limit": limit})
    req = urllib.request.Request(
        "https://data-api.binance.vision/api/v3/klines?" + query,
        headers={"User-Agent": "UltronPaperBacktest/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        rows = json.loads(resp.read().decode("utf-8"))
    now_ms = datetime.now(timezone.utc).timestamp() * 1000
    # Só candles fechados entram no congelamento.
    return [r for r in rows if float(r[6]) < now_ms]


def load_frozen_data(symbols, cache_dir, limit=1000, allow_download=True):
    """Cache congelado com hash; rede falhou -> sintético rotulado."""
    os.makedirs(cache_dir, exist_ok=True)
    cache_path = os.path.join(cache_dir, "klines_5m_frozen.json")
    if os.path.exists(cache_path):
        with open(cache_path, encoding="utf-8") as fh:
            doc = json.load(fh)
        if doc.get("sha256") == _hash_rows(doc.get("data")) and \
                all(s in doc["data"] for s in symbols):
            return doc["data"], {"fonte": "cache_congelado",
                                  "sha256": doc["sha256"],
                                  "congelado_em": doc.get("congelado_em")}
    if allow_download:
        try:
            data = {s: download_klines(s, limit) for s in symbols}
            if all(len(v) >= 200 for v in data.values()):
                doc = {"data": data, "sha256": _hash_rows(data),
                       "congelado_em": datetime.now(timezone.utc).isoformat(),
                       "fonte": "binance_publica_5m"}
                with open(cache_path, "w", encoding="utf-8") as fh:
                    json.dump(doc, fh)
                return data, {"fonte": "binance_publica_5m",
                              "sha256": doc["sha256"],
                              "congelado_em": doc["congelado_em"]}
        except Exception as exc:  # sem rede: sintético, conclusão limitada
            erro = type(exc).__name__
        else:
            erro = "dados_insuficientes"
    else:
        erro = "download_desligado"
    data = {s: synthetic_klines(seed=hash(s) % 10000, n=limit)
            for s in symbols}
    return data, {"fonte": "SINTETICO", "sha256": _hash_rows(data),
                  "erro_download": erro,
                  "aviso": "dados sintéticos: conclusão limitada, "
                           "não valida a estratégia"}


def synthetic_klines(seed=42, n=1000, start_ms=1704067200000):
    rng = random.Random(seed)
    price = 100.0
    rows = []
    for i in range(n):
        drift = 0.0004 * math.sin(i / 90.0)
        open_ = price
        close = max(0.01, open_ * (1 + drift + rng.gauss(0, 0.004)))
        high = max(open_, close) * (1 + abs(rng.gauss(0, 0.0015)))
        low = min(open_, close) * (1 - abs(rng.gauss(0, 0.0015)))
        volume = 1000 * (1 + abs(rng.gauss(0, 0.6)))
        open_time = start_ms + i * INTERVAL_MS
        rows.append([open_time, str(open_), str(high), str(low),
                     str(close), str(volume), open_time + INTERVAL_MS - 1])
        price = close
    return rows


def _metrics(trades, equity_curve, initial=50.0):
    pnls = [t["pnl_liquido"] for t in trades]
    wins = [p for p in pnls if p > 0]
    losses = [p for p in pnls if p < 0]
    peak, max_dd = initial, 0.0
    for eq in equity_curve:
        peak = max(peak, eq)
        if peak > 0:
            max_dd = max(max_dd, (peak - eq) / peak * 100)
    returns = []
    for a, b in zip(equity_curve, equity_curve[1:]):
        if a > 0:
            returns.append(b / a - 1)
    sharpe = sortino = None
    if len(returns) > 2 and statistics.pstdev(returns) > 0:
        fator = math.sqrt(288 * 365)  # candles 5m por ano, aproximação
        sharpe = statistics.mean(returns) / statistics.pstdev(returns) * fator
        downside = [r for r in returns if r < 0]
        if downside and statistics.pstdev(downside + [0.0]) > 0:
            sortino = (statistics.mean(returns)
                       / statistics.pstdev(downside + [0.0]) * fator)
    final = equity_curve[-1] if equity_curve else initial
    return {
        "equity_final": final,
        "retorno_pct": (final / initial - 1) * 100,
        "drawdown_max_pct": max_dd,
        "trades": len(trades),
        "win_rate_pct": (len(wins) / len(trades) * 100) if trades else None,
        "profit_factor": (sum(wins) / abs(sum(losses)))
        if losses else (None if not wins else float("inf")),
        "avg_r": (statistics.mean(
            [t["pnl_liquido"] / t["risk_budget"] for t in trades
             if t.get("risk_budget")]) if trades else None),
        "pnl_total": sum(pnls),
        "taxas_saida_total": sum(t.get("exit_fee", 0.0) for t in trades),
        "sharpe_aprox": sharpe,
        "sortino_aprox": sortino,
    }


def run_segment(data, start_idx, end_idx):
    """Roda A/B de start_idx a end_idx (índices por símbolo).

    Warmup: indicadores usam candles anteriores a start_idx, mas
    nenhuma operação abre antes dele (validação fora da amostra).
    """
    ab = ABPortfolios(path=None)
    symbols = sorted(data)
    prices = {}
    curves = {"A": [50.0], "B": [50.0]}
    timeline = sorted({int(r[0]) for rows in data.values() for r in rows})
    by_time = {s: {int(r[0]): (i, r) for i, r in enumerate(data[s])}
               for s in symbols}
    for open_time in timeline:
        day = datetime.fromtimestamp(
            open_time / 1000, tz=timezone.utc).date().isoformat()
        ab.roll_day(day, prices)
        for symbol in symbols:
            got = by_time[symbol].get(open_time)
            if not got:
                continue
            idx, row = got
            if idx < start_idx or idx >= end_idx:
                continue
            o, h, l, c = (float(row[1]), float(row[2]),
                          float(row[3]), float(row[4]))
            prices[symbol] = c
            # Saídas primeiro, só candle posterior à entrada.
            for name in ("A", "B"):
                pos = ab.state["wallets"][name]["positions"].get(symbol)
                if not pos:
                    continue
                entrada = pos.get("entry_candle_id", pos.get("candle_id"))
                if entrada is not None and open_time <= entrada:
                    continue
                if l <= pos["stop"]:
                    ab.close_position(name, symbol, min(pos["stop"], o),
                                      "STOP", fee=FEE, slippage=SLIPPAGE,
                                      candle_id=open_time)
                elif h >= pos["target"]:
                    ab.close_position(name, symbol, pos["target"],
                                      "TARGET", fee=FEE, slippage=SLIPPAGE,
                                      candle_id=open_time)
            # Entrada: sinal só com candles fechados até idx (sem futuro).
            if idx < 60:
                continue
            try:
                sig = indicators(data[symbol][:idx + 1], drop_last=False)
            except (ValueError, IndexError, KeyError, TypeError):
                continue
            if sig.get("buy") is not True:
                continue
            for name in ("A", "B"):
                wallet = ab.state["wallets"][name]
                if symbol in wallet["positions"]:
                    continue
                if wallet["last_candles"].get(symbol) == open_time:
                    continue
                equity = ab.equity(name, prices)
                if not sentinel_check(
                        sig, equity,
                        day_start_equity=wallet["day_start"])["liberado"]:
                    continue
                try:
                    sizing = cap_position_sizing(size_position(
                        equity, sig["price"], sig["atr"],
                        risk_fraction=scaled_risk_fraction(
                            name, sig.get("score")),
                        fee=FEE, slippage=SLIPPAGE), equity)
                except ValueError:
                    continue
                ab.open_position(name, symbol, sizing,
                                 score=sig.get("score"),
                                 candle_id=open_time,
                                 reason=f"backtest sinal {sig.get('score')}/6",
                                 prices=prices)
        for name in ("A", "B"):
            curves[name].append(ab.equity(name, prices))
    # Fecha o que sobrou no último preço, marcado como fim de segmento.
    for name in ("A", "B"):
        for symbol in list(ab.state["wallets"][name]["positions"]):
            if symbol in prices:
                ab.close_position(name, symbol, prices[symbol],
                                  "FIM_SEGMENTO", fee=FEE,
                                  slippage=SLIPPAGE)
        curves[name].append(ab.equity(name, prices))
    return {name: _metrics(ab.state["wallets"][name]["trades"], curves[name])
            for name in ("A", "B")}, ab


def run_walk_forward(data, train_fraction=0.6):
    n = min(len(v) for v in data.values())
    split = int(n * train_fraction)
    treino, _ = run_segment(data, 0, split)
    validacao, _ = run_segment(data, split, n)
    return {"candles_por_simbolo": n, "split_idx": split,
            "treino": treino, "validacao": validacao}


def conclusion(result, fonte):
    if fonte == "SINTETICO":
        return ("CONCLUSÃO LIMITADA: dados sintéticos, não valida a "
                "estratégia viva. Rodar com dados públicos congelados.")
    partes = []
    for name in ("A", "B"):
        v = result["validacao"][name]
        if v["trades"] == 0:
            partes.append(f"{name}: sem trades na validação, sem evidência")
        elif v["retorno_pct"] > 0 and (v["profit_factor"] or 0) > 1:
            partes.append(
                f"{name}: validação positiva após custos "
                f"({v['retorno_pct']:+.2f}%, {v['trades']} trades) — "
                "amostra curta, não prova vantagem")
        else:
            partes.append(
                f"{name}: validação NÃO positiva após custos "
                f"({v['retorno_pct']:+.2f}%, {v['trades']} trades) — "
                "estratégia não validada, dinheiro real fora de questão")
    return " | ".join(partes)


def format_report(result, meta, symbols):
    lines = [
        "# Backtest do motor vivo A/B — ULTRON (paper trading)",
        "",
        f"Símbolos: {', '.join(symbols)} | 5m | fonte: {meta['fonte']} | "
        f"sha256: {meta['sha256'][:16]}… | candles/símbolo: "
        f"{result['candles_por_simbolo']} | split treino/validação: "
        f"{result['split_idx']}",
        "Mesma lógica do motor vivo (score 6/6, Sentinel, Risk, teto "
        "20%, tetos A/B), taxas 0,1%/lado, slippage 0,05%/lado, gap "
        "pior no stop, sem look-ahead, saída só em candle posterior.",
        "",
    ]
    if meta.get("erro_download"):
        lines.append("Download público falhou: " + str(meta["erro_download"]))
    if meta.get("aviso"):
        lines.append("AVISO: " + meta["aviso"])
        lines.append("")
    for seg in ("treino", "validacao"):
        lines.append(f"## {seg}")
        for name in ("A", "B"):
            m = result[seg][name]
            pf = m["profit_factor"]
            lines.append(
                f"- {name}: retorno {m['retorno_pct']:+.2f}% equity "
                f"{m['equity_final']:.2f} DDmax {m['drawdown_max_pct']:.2f}% "
                f"trades {m['trades']} win "
                f"{m['win_rate_pct'] if m['win_rate_pct'] is None else round(m['win_rate_pct'], 1)}% "
                f"PF {pf if pf is None else round(pf, 3)} avgR "
                f"{m['avg_r'] if m['avg_r'] is None else round(m['avg_r'], 3)} "
                f"PnL {m['pnl_total']:+.4f} taxas saída "
                f"{m['taxas_saida_total']:.4f} Sharpe~"
                f"{m['sharpe_aprox'] if m['sharpe_aprox'] is None else round(m['sharpe_aprox'], 2)} "
                f"Sortino~{m['sortino_aprox'] if m['sortino_aprox'] is None else round(m['sortino_aprox'], 2)}")
        lines.append("")
    lines.append("## Conclusão honesta")
    lines.append(conclusion(result, meta["fonte"]))
    lines.append("")
    lines.append("Paper trading apenas. Monte Carlo desativado. "
                 "Resultado passado não garante futuro.")
    return "\n".join(lines)
