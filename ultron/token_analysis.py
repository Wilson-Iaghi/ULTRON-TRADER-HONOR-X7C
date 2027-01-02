"""Memecoin/tokens: analise paper somente leitura (conceitos Crypto Sniper).

Reimplementacao limpa, sem copiar codigo de terceiros:
- checklist pre-entrada fail-closed (qualquer FAIL = VETO);
- simulacao de saida/custo antes de qualquer entrada simulada
  (anti-honeypot conceitual: se nao sai barato, bloqueia);
- score de liquidez do pool mais profundo;
- scanner de tokens somente leitura (DexScreener publico, sem chave);
- P&L de sessao paper de tokens com custos e motivo de saida.

NUNCA: compra real, seed/carteira, assinatura, ordem, copy trade real.
execution_authority e sempre False; Sentinel/Risk soberanos.
"""
import gzip
import json
import math
import ssl
import urllib.parse
import urllib.request

PAPER_ONLY = True
EXECUTION_AUTHORITY = False

# Limiares conservadores de analise (nao sao parametros de risco A/B).
MIN_LIQUIDITY_USD = 50000.0
MIN_VOLUME_24H_USD = 10000.0
MAX_SPREAD_PCT = 3.0
MAX_SELL_TAX_PCT = 5.0
MAX_EXIT_COST_PCT = 3.0
MAX_DATA_AGE_SEC = 900
MAX_POSITION_EQUITY_PCT = 20.0
MIN_LIQUIDITY_MULTIPLE = 10.0  # liquidez >= 10x tamanho simulado

DEFAULT_TOKEN_QUERIES = ("PEPE", "DOGE", "SHIB", "WIF", "BONK", "FLOKI")
DEXSCREENER_SEARCH = "https://api.dexscreener.com/latest/dex/search?q="


def _num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    value = float(value)
    return value if math.isfinite(value) else None


def liquidity_score(liquidity_usd, volume_24h_usd=None, spread_pct=None):
    """Score 0-100 de liquidez; dado ausente/invalido = 0 (fail-closed)."""
    liq = _num(liquidity_usd)
    if liq is None or liq <= 0:
        return 0
    # Escala log: US$10k~25, 100k~50, 1M~75, 10M~100.
    score = 25.0 * (math.log10(liq) - 3.0)
    vol = _num(volume_24h_usd)
    if vol is not None and vol > 0:
        ratio = vol / liq
        score += 10.0 if ratio >= 0.5 else (5.0 if ratio >= 0.1 else 0.0)
    spread = _num(spread_pct)
    if spread is not None:
        score -= min(20.0, max(0.0, spread) * 4.0)
    return int(round(max(0.0, min(100.0, score))))


def simulate_exit(position_usd, liquidity_usd, spread_pct=None,
                  fee_pct=0.1, sell_tax_pct=0.0,
                  max_cost_pct=MAX_EXIT_COST_PCT):
    """Simula custo de saida paper. Sem liquidez valida = bloqueado.

    Slippage estimado cresce com posicao/liquidez (pool raso sai caro).
    Retorna dict com allowed=False em qualquer dado invalido.
    """
    pos, liq = _num(position_usd), _num(liquidity_usd)
    spread = _num(spread_pct)
    fee, tax = _num(fee_pct), _num(sell_tax_pct)
    reasons = []
    if pos is None or pos <= 0:
        reasons.append("tamanho_invalido")
    if liq is None or liq <= 0:
        reasons.append("liquidez_ausente")
    if spread is None or spread < 0:
        reasons.append("spread_ausente")
    if fee is None or fee < 0 or tax is None or tax < 0:
        reasons.append("custo_invalido")
    if reasons:
        return {"allowed": False, "veto_reasons": reasons,
                "cost_pct": None, "net_proceeds_usd": None,
                "paper_only": True, "execution_authority": False}
    impact = pos / liq
    slippage_pct = min(50.0, impact * 100.0)  # 1% do pool ~1% slippage
    cost_pct = spread / 2.0 + fee + tax + slippage_pct
    if liq < pos * MIN_LIQUIDITY_MULTIPLE:
        reasons.append("liquidez_insuficiente_para_tamanho")
    if tax > MAX_SELL_TAX_PCT:
        reasons.append("taxa_venda_alta_honeypot")
    if cost_pct > max_cost_pct:
        reasons.append("custo_saida_acima_limiar")
    return {
        "allowed": not reasons,
        "veto_reasons": reasons,
        "cost_pct": round(cost_pct, 4),
        "slippage_pct": round(slippage_pct, 4),
        "net_proceeds_usd": round(pos * (1.0 - cost_pct / 100.0), 4),
        "paper_only": True, "execution_authority": False,
    }


def pre_entry_checklist(token, equity_usd, position_usd, exit_plan=None):
    """Checklist 7 pontos adaptado paper. Qualquer FAIL = VETO.

    exit_plan: {"stop_pct":..., "target_pct":..., "max_hours":...}
    Sem seed/carteira: item carteira exige modo paper declarado.
    """
    token = token if isinstance(token, dict) else {}
    equity, pos = _num(equity_usd), _num(position_usd)
    plan = exit_plan if isinstance(exit_plan, dict) else {}
    exit_sim = simulate_exit(
        pos, token.get("liquidity_usd"), token.get("spread_pct"),
        sell_tax_pct=token.get("sell_tax_pct") or 0.0)
    checks = {
        "rede_dex_conhecidos": bool(token.get("chain") and token.get("dex")),
        "contrato_validado": token.get("contract_validated") is True,
        "carteira_paper_sem_seed": token.get("paper_wallet") is True,
        "saldo_para_taxas": bool(
            equity and pos and equity > pos * 1.05),
        "tamanho_perdivel": bool(
            equity and pos and pos > 0
            and pos <= equity * MAX_POSITION_EQUITY_PCT / 100.0),
        "saida_definida_antes": bool(
            _num(plan.get("stop_pct")) and _num(plan.get("target_pct"))
            and _num(plan.get("max_hours"))),
        "simulacao_saida_aprovada": bool(exit_sim["allowed"]),
    }
    failed = [k for k, ok in checks.items() if not ok]
    return {"allowed": not failed, "checks": checks,
            "failed": failed, "exit_simulation": exit_sim,
            "paper_only": True, "execution_authority": False}


def analyze_token(token, equity_usd=100.0, position_usd=10.0,
                  exit_plan=None):
    """Analise de um token: ranking/veto somente, nunca ordem."""
    token = token if isinstance(token, dict) else {}
    reasons = []
    symbol = str(token.get("symbol") or "?").upper()[:20]
    price = _num(token.get("price_usd"))
    liq = _num(token.get("liquidity_usd"))
    vol = _num(token.get("volume_24h_usd"))
    spread = _num(token.get("spread_pct"))
    age = _num(token.get("data_age_sec"))
    if price is None or price <= 0:
        reasons.append("preco_ausente")
    if liq is None or liq < MIN_LIQUIDITY_USD:
        reasons.append("liquidez_baixa")
    if vol is None or vol < MIN_VOLUME_24H_USD:
        reasons.append("volume_baixo")
    if spread is None or spread > MAX_SPREAD_PCT:
        reasons.append("spread_alto_ou_ausente")
    if age is None or age > MAX_DATA_AGE_SEC:
        reasons.append("dado_vencido_ou_ausente")
    if token.get("sell_simulation_ok") is not True:
        reasons.append("simulacao_venda_nao_comprovada")
    checklist = pre_entry_checklist(token, equity_usd, position_usd,
                                    exit_plan)
    if not checklist["allowed"]:
        reasons.extend("checklist:" + f for f in checklist["failed"])
    score = liquidity_score(liq, vol, spread)
    veto = bool(reasons)
    return {
        "symbol": symbol, "chain": token.get("chain"),
        "dex": token.get("dex"), "price_usd": price,
        "liquidity_usd": liq, "volume_24h_usd": vol,
        "liquidity_score": score, "score": 0 if veto else score,
        "veto": veto, "veto_reasons": sorted(set(reasons)),
        "checklist": checklist,
        "decision": "VETO" if veto else "ANALISAR_PAPER",
        "paper_only": True, "read_only": True,
        "execution_authority": False,
    }


def rank_tokens(tokens, equity_usd=100.0, position_usd=10.0,
                exit_plan=None):
    rows = [analyze_token(t, equity_usd, position_usd, exit_plan)
            for t in (tokens or [])]
    rows.sort(key=lambda r: (r["veto"], -r["score"], r["symbol"]))
    return {"paper_only": True, "read_only": True,
            "execution_authority": False, "ranking": rows}


def parse_dexscreener_pairs(payload, now_ts=None):
    """Converte pares DexScreener no snapshot interno (pool mais profundo
    por simbolo). Sem spread/simulacao de venda na fonte: ficam ausentes
    de proposito, gerando VETO ate comprovacao — fail-closed."""
    pairs = []
    if isinstance(payload, dict):
        pairs = payload.get("pairs") or []
    best = {}
    for pair in pairs:
        if not isinstance(pair, dict):
            continue
        base = pair.get("baseToken") or {}
        symbol = str(base.get("symbol") or "").upper()
        liq = _num((pair.get("liquidity") or {}).get("usd"))
        if not symbol or liq is None:
            continue
        current = best.get(symbol)
        if current is None or liq > current["liquidity_usd"]:
            created = _num(pair.get("pairCreatedAt"))
            age = None
            if now_ts is not None and created:
                age = max(0.0, float(now_ts) - created / 1000.0)
            best[symbol] = {
                "symbol": symbol,
                "chain": pair.get("chainId"),
                "dex": pair.get("dexId"),
                "contract": base.get("address"),
                "contract_validated": False,  # fonte nao valida contrato
                "paper_wallet": True,
                "price_usd": _num(_safe_float(pair.get("priceUsd"))),
                "liquidity_usd": liq,
                "volume_24h_usd": _num((pair.get("volume") or {}).get("h24")),
                "spread_pct": None,
                "sell_tax_pct": None,
                "sell_simulation_ok": False,
                "data_age_sec": 0 if now_ts is not None else None,
                "pair_age_sec": age,
                "source": "dexscreener_publico_leitura",
            }
    return list(best.values())


def _safe_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _read_response(resp):
    chunks = []
    try:
        while True:
            chunk = resp.read(8192)
            if not chunk:
                break
            chunks.append(chunk)
    except Exception as exc:  # IncompleteRead: usa parcial se houver
        partial = getattr(exc, "partial", None)
        if partial:
            chunks.append(partial)
        if not chunks:
            raise
    raw = b"".join(chunks)
    if resp.headers.get("Content-Encoding") == "gzip":
        raw = gzip.decompress(raw)
    return raw


def fetch_token_snapshots(queries=DEFAULT_TOKEN_QUERIES, timeout=10,
                          opener=None, now_ts=None, attempts=3):
    """Leitura publica sem chave/seed. Falha de rede = erro registrado
    (fail-closed, nenhum preco inventado). Retries so de leitura."""
    snapshots, errors = [], []
    context = None
    if opener is None:
        try:
            import certifi
            context = ssl.create_default_context(cafile=certifi.where())
        except Exception:
            context = ssl.create_default_context()
    for query in queries or ():
        url = DEXSCREENER_SEARCH + urllib.parse.quote(str(query))
        last_exc = None
        for _attempt in range(max(1, int(attempts))):
            request = urllib.request.Request(
                url, headers={"User-Agent": "ULTRON-LAB-paper-readonly",
                              "Accept": "application/json",
                              "Accept-Encoding": "gzip",
                              "Connection": "close"})
            try:
                if opener is not None:
                    raw = opener(request, timeout=timeout)
                else:
                    with urllib.request.urlopen(
                            request, timeout=timeout,
                            context=context) as resp:
                        raw = _read_response(resp)
                payload = json.loads(raw.decode("utf-8"))
                snapshots.extend(parse_dexscreener_pairs(payload, now_ts))
                last_exc = None
                break
            except Exception as exc:
                last_exc = exc
        if last_exc is not None:
            errors.append("%s:%s" % (query, type(last_exc).__name__))
    best = {}
    for snap in snapshots:
        cur = best.get(snap["symbol"])
        if cur is None or snap["liquidity_usd"] > cur["liquidity_usd"]:
            best[snap["symbol"]] = snap
    return {"paper_only": True, "read_only": True,
            "execution_authority": False,
            "tokens": list(best.values()), "errors": errors}


def token_session_pnl(positions):
    """P&L sessao paper de tokens (hipotetico, com custos).

    positions: dicts symbol/entry_usd/current_usd/size_usd/cost_pct/
    exit_reason/duration_hours. Sem preco atual = PnL nao inventado.
    """
    rows, total, invested = [], 0.0, 0.0
    for pos in positions or []:
        if not isinstance(pos, dict):
            continue
        entry, current = _num(pos.get("entry_usd")), _num(pos.get("current_usd"))
        size, cost = _num(pos.get("size_usd")), _num(pos.get("cost_pct")) or 0.0
        if entry is None or entry <= 0 or size is None or size <= 0:
            continue
        invested += size
        if current is None or current <= 0:
            rows.append({"symbol": pos.get("symbol"), "pnl_usd": None,
                         "pnl_pct": None, "state": "sem_preco_veto"})
            continue
        pnl_pct = (current / entry - 1.0) * 100.0 - cost
        pnl = size * pnl_pct / 100.0
        total += pnl
        rows.append({
            "symbol": pos.get("symbol"), "pnl_usd": round(pnl, 4),
            "pnl_pct": round(pnl_pct, 4),
            "exit_reason": pos.get("exit_reason"),
            "duration_hours": pos.get("duration_hours"),
            "state": "paper"})
    return {"paper_only": True, "execution_authority": False,
            "invested_usd": round(invested, 4),
            "pnl_usd": round(total, 4), "positions": rows}


def format_token_scanner(result=None, session=None):
    lines = ["TOKENS/MEMECOIN — analise paper somente leitura",
             "Sem compra real, sem seed, sem copy trade. "
             "VETO = nao analisar entrada simulada."]
    ranking = (result or {}).get("ranking") or []
    if not ranking:
        lines.append("Scanner ainda nao atualizado nesta sessao.")
    for row in ranking[:15]:
        liq = row.get("liquidity_usd")
        lines.append(
            "%s %s score %d liquidez %s%s" % (
                row.get("decision"), row.get("symbol"), row.get("score", 0),
                ("US$ %.0f" % liq) if liq else "indisponivel",
                (" • " + ",".join(row.get("veto_reasons") or []))
                if row.get("veto") else ""))
    if session:
        lines.append("Sessao tokens paper: investido US$ %.2f • "
                     "PnL %+.2f USDT (hipotetico, com custos)"
                     % (session.get("invested_usd", 0.0),
                        session.get("pnl_usd", 0.0)))
    lines.append("Sentinel e Risk soberanos; analise nao libera ordem.")
    return "\n".join(lines)
