"""Risk Manager isolado: dimensionamento LONG, só paper trading.

Perda estimada no stop (com slippage adverso e taxas dos dois lados)
não ultrapassa o orçamento de risco, e o custo de entrada não
ultrapassa o capital. Stop não garante perda máxima: gaps e liquidez
podem executar pior que o modelado.
"""
import math

MAX_RISK_FRACTION = 0.02


def _num(name, value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} deve ser número")
    if not math.isfinite(value):
        raise ValueError(f"{name} deve ser finito")
    return float(value)


def size_position(equity, price, atr, risk_fraction=0.005, fee=0.001,
                  slippage=0.0005, stop_atr_mult=1.5, target_rr=2.0):
    equity, price, atr = _num("equity", equity), _num("price", price), _num("atr", atr)
    risk_fraction = _num("risk_fraction", risk_fraction)
    fee, slippage = _num("fee", fee), _num("slippage", slippage)
    stop_atr_mult = _num("stop_atr_mult", stop_atr_mult)
    if equity <= 0 or price <= 0 or atr <= 0:
        raise ValueError("equity, price e atr devem ser positivos")
    if not 0 < risk_fraction <= MAX_RISK_FRACTION:
        raise ValueError("risk_fraction fora do limite")
    if not 0 <= fee < 0.1 or not 0 <= slippage < 0.1:
        raise ValueError("fee/slippage fora do intervalo válido")
    if stop_atr_mult <= 0:
        raise ValueError("stop_atr_mult deve ser positivo")

    entry_fill = price * (1 + slippage)
    stop_price = entry_fill - stop_atr_mult * atr
    if stop_price <= 0:
        raise ValueError("stop não positivo: inviável")
    exit_fill = stop_price * (1 - slippage)
    # perda por unidade: queda de preço + taxa entrada + taxa saída
    loss_per_unit = (entry_fill - exit_fill) + fee * entry_fill + fee * exit_fill
    if loss_per_unit <= 0:
        raise ValueError("perda por unidade inviável")
    risk_budget = equity * risk_fraction
    qty_risk = risk_budget / loss_per_unit
    qty_capital = equity / (entry_fill * (1 + fee))
    quantity = min(qty_risk, qty_capital)
    if quantity <= 0:
        raise ValueError("capital insuficiente")
    entry_cost = quantity * entry_fill * (1 + fee)
    estimated_loss = quantity * loss_per_unit
    return {
        "quantity": quantity,
        "entry_fill": entry_fill,
        "stop_price": stop_price,
        "estimated_exit_fill": exit_fill,
        "target_price": entry_fill + target_rr * (entry_fill - stop_price),
        "risk_budget": risk_budget,
        "estimated_loss_at_stop": estimated_loss,
        "entry_cost": entry_cost,
        "fee": fee, "slippage": slippage,
        "risk_fraction": risk_fraction,
        "affordability_ok": entry_cost <= equity + 1e-9,
        "within_risk_limit": estimated_loss <= risk_budget + 1e-9,
        "paper_only": True,
    }
