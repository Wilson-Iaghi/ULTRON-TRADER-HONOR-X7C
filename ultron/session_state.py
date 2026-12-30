"""Estado de sessão da interface, persistido no diretório privado.

Guarda o que o usuário vê (aba ativa, último scanner, status das IAs,
última atualização) para reabrir o app sem perder as informações.
Nunca guarda chave de API: credenciais vivem em credentials.py.
Gravação atômica com fsync de arquivo e diretório.
"""
import json
import os
import shutil
import tempfile
from datetime import datetime, timezone

SESSION_FILE = "session_state.json"
_ALLOWED = ("active_tab", "ai_status", "scanner_text", "pepe_price",
            "pepe_signal", "updated_at", "status")


def _fsync_dir(directory):
    try:
        fd = os.open(directory, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


def save_session(base_dir, data):
    os.makedirs(base_dir, exist_ok=True)
    payload = {k: data.get(k) for k in _ALLOWED
               if isinstance(data.get(k), str)}
    payload["schema"] = 1
    payload["saved_at"] = datetime.now(timezone.utc).isoformat()
    path = os.path.join(base_dir, SESSION_FILE)
    fd, tmp = tempfile.mkstemp(prefix=".session-", dir=base_dir, text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
        _fsync_dir(base_dir)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return path


def load_session(base_dir):
    path = os.path.join(base_dir, SESSION_FILE)
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    return {k: v for k, v in data.items()
            if k in _ALLOWED and isinstance(v, str)}


def migrate_legacy(base_dir, legacy_dirs):
    """Copia estado de diretórios antigos se o atual estiver vazio.

    Preserva os arquivos de origem e nunca sobrescreve dado atual.
    Devolve lista de itens migrados (nomes, sem conteúdo).
    """
    migrated = []
    os.makedirs(base_dir, exist_ok=True)
    targets = {
        "paper_portfolio.json": os.path.join(base_dir, "paper_portfolio.json"),
        "paper_portfolio.json.bak": os.path.join(
            base_dir, "paper_portfolio.json.bak"),
    }
    for name, dest in targets.items():
        if os.path.exists(dest):
            continue
        for legacy in legacy_dirs:
            src = os.path.join(legacy, name)
            if os.path.isfile(src):
                shutil.copy2(src, dest)
                migrated.append(name)
                break
    config_dest = os.path.join(base_dir, "private_config")
    if not os.path.isdir(config_dest) or not os.listdir(config_dest):
        for legacy in legacy_dirs:
            for candidate in (os.path.join(legacy, "private_config"), legacy):
                if any(os.path.isfile(os.path.join(candidate, f))
                       for f in ("gemini.env", "openrouter.env")):
                    os.makedirs(config_dest, mode=0o700, exist_ok=True)
                    for name in ("gemini.env", "openrouter.env",
                                 "credentials_meta.json"):
                        src = os.path.join(candidate, name)
                        dest = os.path.join(config_dest, name)
                        if os.path.isfile(src) and not os.path.exists(dest):
                            shutil.copy2(src, dest)
                            migrated.append("private_config/" + name)
                    break
            if migrated and any(m.startswith("private_config")
                                for m in migrated):
                break
    if migrated:
        _fsync_dir(base_dir)
    return migrated


def format_history(trades, position, audit, limit=8):
    """Histórico de entradas legível para a tela, sem inventar dado."""
    lines = []
    if position:
        lines.append(
            "ABERTA {symbol} entrada {entry:.8g} stop {stop:.8g} "
            "alvo {target:.8g} em {opened}".format(
                symbol=position.get("symbol") or "?",
                entry=float(position.get("entry") or 0),
                stop=float(position.get("stop") or 0),
                target=float(position.get("target") or 0),
                opened=(position.get("opened_at") or "")[:16].replace("T", " ")))
    for trade in reversed(trades[-limit:]):
        lines.append(
            "{closed} {symbol} entrada {entry:.8g} saída {exit:.8g} "
            "{reason} PnL {pnl:+.4f} USDT".format(
                closed=(trade.get("closed_at") or "")[:16].replace("T", " "),
                symbol=trade.get("symbol") or "?",
                entry=float(trade.get("entry") or 0),
                exit=float(trade.get("exit_price") or 0),
                reason=trade.get("reason") or "",
                pnl=float(trade.get("pnl_liquido") or 0)))
    blocks = [e for e in audit if e.get("tipo") == "bloqueio"]
    if blocks:
        last = blocks[-1]
        lines.append(
            "Último bloqueio ({who}): {detail} • total {total}".format(
                who=last.get("responsavel") or "veto",
                detail=last.get("detalhe") or "sem detalhe",
                total=len(blocks)))
    if not lines:
        return ("Nenhuma entrada simulada registrada ainda. O motor "
                "registra entradas multi-asset nas carteiras A/B nos "
                "pares elegíveis; COMPRA no scanner só vira operação "
                "após Sentinel e Risk. Quando "
                "houver abertura/fechamento simulado, fica salvo aqui "
                "e no diário exportável.")
    return "\n".join(lines)
