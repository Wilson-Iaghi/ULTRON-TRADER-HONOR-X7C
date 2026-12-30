"""ULTRON Money Manager — análise somente leitura do paper trading.

Três módulos independentes, sem autoridade sobre entradas ou risco:
1. Gestão Forex: patrimônio, evolução diária/semanal/mensal,
   desempenho por ativo, histórico e curva de capital.
2. Gestão Harris: metas/limites diários, operações, PnL líquido e
   taxas — apenas acompanhamento, nunca libera entrada nem muda risco.
3. Gestão Masaniello: simulador de ciclos com fórmulas documentadas
   (ver masaniello_*), SEM integração ao Risk Manager. Pendente de
   auditoria contra as planilhas originais, não localizadas no
   repositório/workspace em 2026-12-30.

Fonte de dados: estado persistido das carteiras A/B (ab_trading).
Nenhuma ordem real, nenhuma chave, Monte Carlo não utilizado.
"""
import math
from datetime import datetime, timedelta, timezone

PAPER_ONLY = True
LOCAL_TZ = timezone(timedelta(hours=-3))  # America/Fortaleza


def _parse_ts(value):
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(LOCAL_TZ)


def _wallet_equity(wallet, prices=None):
    total = float(wallet.get("cash", 0.0))
    for sym, pos in (wallet.get("positions") or {}).items():
        price = (prices or {}).get(sym)
        total += pos["qty"] * price if price else pos["entry_cost"]
    return total


def _trade_fees(trade):
    return float(trade.get("fee", 0.0)) + float(trade.get("exit_fee", 0.0))


def reconcile_wallet(wallet, prices=None):
    """Reconcilia caixa/equity/taxas/PnL de uma carteira (somente leitura).

    Identidade conferida: initial + PnL realizado líquido das fechadas
    - custo das posições abertas == caixa (tolerância de arredondamento).
    """
    trades = wallet.get("trades") or []
    positions = wallet.get("positions") or {}
    initial = float(wallet.get("initial", 50.0))
    cash = float(wallet.get("cash", 0.0))
    realized = sum(float(t.get("pnl_liquido", 0.0)) for t in trades)
    fees = sum(_trade_fees(t) for t in trades)
    open_cost = sum(float(p.get("entry_cost", 0.0))
                    for p in positions.values())
    equity = _wallet_equity(wallet, prices)
    unrealized = equity - cash - open_cost
    expected_cash = initial + realized - open_cost
    return {
        "initial": initial, "cash": cash, "equity": equity,
        "realized_pnl": realized, "unrealized_pnl": unrealized,
        "total_pnl": equity - initial, "fees_paid": fees,
        "open_cost": open_cost, "open_positions": len(positions),
        "closed_trades": len(trades),
        "reconciled": abs(cash - expected_cash) < 1e-6,
        "cash_diff": cash - expected_cash,
    }


def _period_key(dt, period):
    if period == "dia":
        return dt.date().isoformat()
    if period == "semana":
        iso = dt.isocalendar()
        return f"{iso[0]}-S{iso[1]:02d}"
    if period == "mes":
        return dt.strftime("%Y-%m")
    raise ValueError(f"período inválido: {period}")


def forex_report(state, prices=None):
    """Gestão Forex a partir do ledger paper real das carteiras A/B."""
    report = {}
    for name, wallet in (state.get("wallets") or {}).items():
        trades = sorted(wallet.get("trades") or [],
                        key=lambda t: t.get("closed_at") or "")
        initial = float(wallet.get("initial", 50.0))
        curve = [{"ts": None, "equity": initial}]
        running = initial
        periods = {"dia": {}, "semana": {}, "mes": {}}
        by_asset = {}
        wins = 0
        for trade in trades:
            pnl = float(trade.get("pnl_liquido", 0.0))
            running += pnl
            curve.append({"ts": trade.get("closed_at"), "equity": running,
                          "symbol": trade.get("symbol"), "pnl": pnl})
            if pnl > 0:
                wins += 1
            dt = _parse_ts(trade.get("closed_at"))
            if dt is not None:
                for period in periods:
                    key = _period_key(dt, period)
                    bucket = periods[period].setdefault(
                        key, {"pnl": 0.0, "ops": 0, "fees": 0.0})
                    bucket["pnl"] += pnl
                    bucket["ops"] += 1
                    bucket["fees"] += _trade_fees(trade)
            asset = by_asset.setdefault(
                trade.get("symbol"),
                {"pnl": 0.0, "ops": 0, "wins": 0, "fees": 0.0})
            asset["pnl"] += pnl
            asset["ops"] += 1
            asset["fees"] += _trade_fees(trade)
            if pnl > 0:
                asset["wins"] += 1
        rec = reconcile_wallet(wallet, prices)
        report[name] = {
            "reconciliation": rec,
            "equity_curve": curve,
            "periods": periods,
            "by_asset": by_asset,
            "win_rate": wins / len(trades) if trades else None,
            "history": trades,
        }
    return report


def harris_report(state, prices=None, daily_goal=None, today=None):
    """Gestão Harris: acompanhamento diário, sem autoridade de risco.

    daily_goal é meta de acompanhamento definida pelo usuário (USDT);
    sem meta definida, mostra apenas resultado e limite vigente de
    perda diária (100% da referência do dia, coleta temporária, apenas
    exibida — este módulo não bloqueia nem libera entradas).
    """
    today = today or datetime.now(LOCAL_TZ).date()
    out = {}
    for name, wallet in (state.get("wallets") or {}).items():
        trades_today = [
            t for t in (wallet.get("trades") or [])
            if (_parse_ts(t.get("closed_at")) or datetime.min.replace(
                tzinfo=LOCAL_TZ)).date() == today]
        pnl_today = sum(float(t.get("pnl_liquido", 0.0))
                        for t in trades_today)
        fees_today = sum(_trade_fees(t) for t in trades_today)
        day_start = float(wallet.get("day_start", wallet.get("initial", 50.0)))
        equity = _wallet_equity(wallet, prices)
        out[name] = {
            "date": today.isoformat(),
            "ops_today": len(trades_today),
            "open_positions": len(wallet.get("positions") or {}),
            "pnl_today_closed": pnl_today,
            "fees_today": fees_today,
            "equity": equity,
            "day_start": day_start,
            "pnl_day_total": equity - day_start,
            "daily_goal": daily_goal,
            "goal_progress_pct": (pnl_today / daily_goal * 100
                                  if daily_goal else None),
            "daily_loss_limit_fraction": 1.0,
            "daily_loss_mode": "coleta_temporaria_100pct",
            "daily_loss_limit_value": day_start * 1.0,
            "distance_to_loss_limit": equity - day_start * 0.0,
        }
    return out


# ---------- Masaniello (simulador independente, sem autoridade) ----------
# Fórmulas documentadas (pendentes de auditoria contra as planilhas):
# Ciclo com n operações, meta de w vitórias, odd decimal q > 1.
# h(r, m) = P(Binomial(r, 1/q) >= m): valor justo, em fração do alvo,
# de receber o alvo T ao atingir m vitórias em r operações restantes.
# Aposta da operação: s = T * (h(r, m) - h(r-1, m)), onde r = operações
# restantes (incluindo a atual) e m = vitórias ainda necessárias.
# Invariante: banca - T*h(r, m) permanece constante após vitória ou
# derrota; ao atingir a meta (m=0, h=1), banca final = banca inicial
# + T*(1 - h(n, w)). Para lucro-alvo P: T = P / (1 - h(n, w)).
# Se a aposta calculada exceder a banca, o cenário é inviável com esse
# lucro-alvo e o simulador sinaliza em vez de apostar além da banca.

def _binom_tail(r, m, p):
    if m <= 0:
        return 1.0
    if m > r:
        return 0.0
    return sum(math.comb(r, i) * p ** i * (1 - p) ** (r - i)
               for i in range(m, r + 1))


def masaniello_stake(bankroll, remaining, wins_needed, odd, target):
    """Aposta do passo atual; None se meta atingida ou impossível."""
    if odd <= 1:
        raise ValueError("odd decimal deve ser maior que 1")
    if wins_needed <= 0 or remaining <= 0 or wins_needed > remaining:
        return None
    p = 1.0 / odd
    stake = target * (_binom_tail(remaining, wins_needed, p)
                      - _binom_tail(remaining - 1, wins_needed, p))
    return stake


def masaniello_cycle(bankroll, events, wins_target, odd, profit_target,
                     results=None):
    """Simula um ciclo Masaniello.

    results: sequência opcional de True (vitória)/False (derrota) para
    reproduzir um caminho; sem results, devolve apenas o plano inicial
    (aposta da 1ª operação e cenários extremos).
    """
    if bankroll <= 0:
        raise ValueError("banca deve ser positiva")
    if events <= 0 or wins_target <= 0 or wins_target > events:
        raise ValueError("meta de vitórias deve estar entre 1 e o nº "
                         "de operações do ciclo")
    if odd <= 1:
        raise ValueError("odd decimal deve ser maior que 1")
    if profit_target <= 0:
        raise ValueError("lucro-alvo deve ser positivo")
    h0 = _binom_tail(events, wins_target, 1.0 / odd)
    target = profit_target / (1.0 - h0)
    steps = []
    bank = float(bankroll)
    wins = losses = 0
    feasible = True
    for result in (results or []):
        remaining = events - wins - losses
        needed = wins_target - wins
        if needed <= 0 or remaining <= 0:
            break
        stake = masaniello_stake(bank, remaining, needed, odd, target)
        if stake is None or stake > bank + 1e-9:
            feasible = False
            steps.append({"step": wins + losses + 1, "stake": stake,
                          "bank_before": bank, "result": None,
                          "infeasible": True})
            break
        before = bank
        if result:
            bank += stake * (odd - 1)
            wins += 1
        else:
            bank -= stake
            losses += 1
        steps.append({"step": wins + losses, "stake": stake,
                      "bank_before": before, "result": bool(result),
                      "bank_after": bank, "wins": wins, "losses": losses})
    return {
        "bankroll_initial": float(bankroll), "events": events,
        "wins_target": wins_target, "odd": odd,
        "profit_target": float(profit_target), "target_value": target,
        "h_initial": h0, "first_stake": masaniello_stake(
            bankroll, events, wins_target, odd, target),
        "steps": steps, "bankroll_final": bank, "wins": wins,
        "losses": losses, "feasible": feasible,
        "goal_reached": wins >= wins_target,
        "authority": "nenhuma — simulador, sem integração ao Risk Manager",
    }


def format_money_manager(state, prices=None, daily_goal=None):
    """Texto dos painéis Forex/Harris/Masaniello para o dashboard."""
    forex = forex_report(state, prices)
    harris = harris_report(state, prices, daily_goal=daily_goal)
    lines = ["MONEY MANAGER • PAPER TRADING • somente acompanhamento",
             "Gestão Forex (ledger real A/B):"]
    for name in ("A", "B"):
        if name not in forex:
            continue
        rec = forex[name]["reconciliation"]
        lines.append(
            "  {n}: patrimônio {eq:.2f} caixa {cash:.2f} PnL total "
            "{pnl:+.2f} (realizado {real:+.2f}, aberto {unreal:+.2f}) "
            "taxas {fees:.4f} fechadas {ops} abertas {open} "
            "reconciliado: {ok}".format(
                n=name, eq=rec["equity"], cash=rec["cash"],
                pnl=rec["total_pnl"], real=rec["realized_pnl"],
                unreal=rec["unrealized_pnl"], fees=rec["fees_paid"],
                ops=rec["closed_trades"], open=rec["open_positions"],
                ok="sim" if rec["reconciled"] else "NÃO — conferir ledger"))
        days = forex[name]["periods"]["dia"]
        if days:
            last = sorted(days)[-3:]
            lines.append("    dias recentes: " + " • ".join(
                f"{d} {days[d]['pnl']:+.2f} ({days[d]['ops']} ops)"
                for d in last))
        assets = forex[name]["by_asset"]
        if assets:
            top = sorted(assets.items(), key=lambda kv: kv[1]["pnl"],
                         reverse=True)[:3]
            lines.append("    por ativo: " + " • ".join(
                f"{sym} {a['pnl']:+.2f} ({a['wins']}/{a['ops']})"
                for sym, a in top))
        curve = forex[name]["equity_curve"]
        if len(curve) > 1:
            lines.append("    curva de capital: " + " → ".join(
                f"{point['equity']:.2f}" for point in curve[-6:]))
    lines.append("Gestão Harris (hoje, acompanhamento):")
    for name in ("A", "B"):
        if name not in harris:
            continue
        h = harris[name]
        goal = (f"meta {h['daily_goal']:.2f} progresso "
                f"{h['goal_progress_pct']:.0f}%"
                if h["daily_goal"] else "meta diária não definida")
        lines.append(
            "  {n}: operações hoje {ops} abertas {open} PnL fechado "
            "hoje {pnl:+.2f} taxas hoje {fees:.4f} PnL do dia "
            "{day:+.2f} • {goal} • distância do limite de perda "
            "diária {dist:.2f} USDT".format(
                n=name, ops=h["ops_today"], open=h["open_positions"],
                pnl=h["pnl_today_closed"], fees=h["fees_today"],
                day=h["pnl_day_total"], goal=goal,
                dist=h["distance_to_loss_limit"]))
    example = masaniello_cycle(50.0, 10, 6, 2.0, 5.0)
    lines.append(
        "Gestão Masaniello (simulador, sem autoridade sobre risco): "
        "exemplo banca 50, ciclo 10 operações, meta 6 vitórias, odd "
        f"2.0, lucro-alvo 5.00 → 1ª aposta simulada "
        f"{example['first_stake']:.2f} USDT. Fórmulas documentadas, "
        "pendentes de auditoria contra as planilhas originais; não "
        "integrado ao Risk Manager.")
    return "\n".join(lines)
