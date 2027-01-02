"""Aba Sessao consolidada A/B (conceito limpo X-Bot, paper only).

Somente leitura dos resumos A/B existentes: saldo, PnL do dia,
posicoes, operacoes fechadas (wins/losses), bloqueios, sinais
registrados, alertas pendentes e filtro de horario/evento.
Nenhum numero inventado; nada aqui libera entrada.
"""


def _wallet_line(name, w):
    trades = w.get("trades") or []
    wins = sum(1 for t in trades if (t.get("pnl_liquido") or 0) > 0)
    losses = sum(1 for t in trades if (t.get("pnl_liquido") or 0) < 0)
    return (
        "Carteira %s: equity %.2f USDT • caixa %.2f • PnL dia %+.2f "
        "(%+.2f%%)\n  Posições %d/10 • risco aberto %.2f%% • "
        "fechadas %d (wins %d / losses %d) • bloqueios %d"
        % (name, w.get("equity", 0.0), w.get("cash", 0.0),
           w.get("pnl_day", 0.0), w.get("drawdown_day_pct", 0.0),
           len(w.get("positions") or {}), w.get("open_risk_pct", 0.0),
           len(trades), wins, losses, len(w.get("blocks") or [])))


def format_session(summary, filter_text="", filter_decision=None,
                   signals=0, alerts_pending=0, alerts_fired=()):
    lines = ["SESSÃO PAPER A/B — somente leitura, nenhuma ordem real"]
    total_equity = total_pnl = 0.0
    for name in ("A", "B"):
        w = (summary or {}).get(name)
        if not w:
            lines.append("Carteira %s: indisponível nesta leitura" % name)
            continue
        total_equity += w.get("equity", 0.0)
        total_pnl += w.get("pnl_day", 0.0)
        lines.append(_wallet_line(name, w))
    lines.append("Total A+B: equity %.2f USDT • PnL dia %+.2f USDT"
                 % (total_equity, total_pnl))
    if filter_decision is not None:
        state = "LIBERADO pelo filtro (Sentinel/Risk ainda decidem)" \
            if filter_decision.get("allowed") else \
            "VETO de sessão: " + str(filter_decision.get("reason"))
        lines.append("Filtro horário/evento: " + state)
    if filter_text:
        lines.append(filter_text)
    lines.append("Sinais registrados (envelope idempotente): %d" % signals)
    lines.append("Alertas pendentes nível/horário: %d "
                 "(alerta só avisa, não executa)" % alerts_pending)
    for alert in alerts_fired or ():
        lines.append("ALERTA disparado: %s %s" % (
            alert.get("symbol"), alert.get("kind")))
    lines.append("Sem binárias, sem martingale/soros, sem copiar sinais "
                 "de terceiros. Sentinel e Risk soberanos.")
    return "\n".join(lines)
