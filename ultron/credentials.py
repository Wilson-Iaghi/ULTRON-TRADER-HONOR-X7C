"""Armazenamento local de credenciais no sandbox privado do app Android.

A chave nunca é devolvida para a interface nem registrada em log.
A UI recebe apenas estado mascarado (configurada/ausente, data em que
foi salva e impressão digital curta), para o usuário confirmar que
salvou sem expor o segredo. Gravação atômica com fsync e conferência
de leitura: se não gravou, levanta erro em vez de fingir sucesso.
"""
import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone

# LIMITAÇÃO DECLARADA (Etapa 3): sem Android Keystore nesta fase, a
# chave fica em texto puro dentro do sandbox privado do app (0600,
# allow_backup=False no build). Não é criptografia. O usuário pode
# apagar as chaves a qualquer momento com delete_credentials().
PLAINTEXT_WARNING = (
    "As chaves ficam no espaço privado do app, sem criptografia "
    "nesta versão (sandbox 0600, sem backup Android). Use APAGAR "
    "CHAVES para removê-las deste aparelho.")
_META = "credentials_meta.json"
_FILES = {"GEMINI_API_KEY": "gemini.env",
          "OPENROUTER_API_KEY": "openrouter.env",
          "GROQ_API_KEY": "groq.env",
          "BRAPI_API_KEY": "brapi.env",
          "FRED_API_KEY": "fred.env"}


def _read(path, name):
    try:
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                key, sep, value = line.strip().partition("=")
                if sep and key == name and value:
                    return value
    except OSError:
        pass
    return ""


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


def _atomic_write(path, name, value, directory):
    fd, temp_path = tempfile.mkstemp(prefix=".ultron-key-", dir=directory,
                                     text=True)
    try:
        try:
            os.fchmod(fd, 0o600)
        except OSError:
            pass
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            if value:
                handle.write(name + "=" + value + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, path)
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass
        _fsync_dir(directory)
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)


def _load_meta(config_dir):
    try:
        with open(os.path.join(config_dir, _META), encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save_meta(config_dir, meta):
    path = os.path.join(config_dir, _META)
    fd, tmp = tempfile.mkstemp(prefix=".ultron-meta-", dir=config_dir,
                               text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(meta, fh, ensure_ascii=False)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
        _fsync_dir(config_dir)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def save_credentials(config_dir, gemini_key="", openrouter_key="", groq_key="", brapi_key="", fred_key=""):
    values = {"GEMINI_API_KEY": gemini_key.strip(),
              "OPENROUTER_API_KEY": openrouter_key.strip(),
              "GROQ_API_KEY": groq_key.strip(),
              "BRAPI_API_KEY": brapi_key.strip(),
              "FRED_API_KEY": fred_key.strip()}
    if any("\n" in v or "\r" in v for v in values.values()):
        raise ValueError("chave inválida")
    os.makedirs(config_dir, mode=0o700, exist_ok=True)
    try:
        os.chmod(config_dir, 0o700)
    except OSError:
        pass
    meta = _load_meta(config_dir)
    for name, value in values.items():
        if not value:
            continue
        path = os.path.join(config_dir, _FILES[name])
        _atomic_write(path, name, value, config_dir)
        if _read(path, name) != value:
            raise OSError("falha ao confirmar gravação da chave")
        meta[name] = {
            "schema": 1,
            "saved_at": datetime.now(timezone.utc).isoformat(),
            "fingerprint": hashlib.sha256(
                value.encode("utf-8")).hexdigest()[:8],
        }
    if any(values.values()):
        _save_meta(config_dir, meta)
    return configured_status(config_dir)


def configured_status(config_dir):
    return {
        "gemini_configured": bool(_read(
            os.path.join(config_dir, _FILES["GEMINI_API_KEY"]),
            "GEMINI_API_KEY")),
        "openrouter_configured": bool(_read(
            os.path.join(config_dir, _FILES["OPENROUTER_API_KEY"]),
            "OPENROUTER_API_KEY")),
        "groq_configured": bool(_read(
            os.path.join(config_dir, _FILES["GROQ_API_KEY"]),
            "GROQ_API_KEY")),
        "brapi_configured": bool(_read(
            os.path.join(config_dir, _FILES["BRAPI_API_KEY"]),
            "BRAPI_API_KEY")),
        "fred_configured": bool(_read(
            os.path.join(config_dir, _FILES["FRED_API_KEY"]),
            "FRED_API_KEY")),
    }


def masked_status(config_dir):
    """Estado para a tela: sem segredo, com data e impressão digital."""
    meta = _load_meta(config_dir)
    out = {}
    for label, name in (("gemini", "GEMINI_API_KEY"),
                        ("openrouter", "OPENROUTER_API_KEY"),
                        ("groq", "GROQ_API_KEY"),
                        ("brapi", "BRAPI_API_KEY"),
                        ("fred", "FRED_API_KEY")):
        path = os.path.join(config_dir, _FILES[name])
        configured = bool(_read(path, name))
        # Arquivo existe mas não lê/formato inválido = ERRO, não AUSENTE.
        estado = ("CONFIGURADA" if configured
                  else "ERRO" if os.path.exists(path) else "AUSENTE")
        info = meta.get(name) or {}
        out[label] = {
            "configured": configured,
            "state": estado,
            "saved_at": info.get("saved_at") if configured else None,
            "fingerprint": info.get("fingerprint") if configured else None,
        }
    return out


def delete_credentials(config_dir, which=None):
    """Apaga chaves de IA deste aparelho (uma ou todas).

    Remove arquivo e metadados, com fsync do diretório. Devolve o
    estado mascarado restante, sem expor segredo algum.
    """
    names = list(_FILES) if which is None else [
        {"gemini": "GEMINI_API_KEY",
         "openrouter": "OPENROUTER_API_KEY",
          "groq": "GROQ_API_KEY",
         "brapi": "BRAPI_API_KEY",
         "fred": "FRED_API_KEY"}.get(which, which)]
    meta = _load_meta(config_dir)
    for name in names:
        if name not in _FILES:
            raise ValueError("provedor desconhecido")
        path = os.path.join(config_dir, _FILES[name])
        try:
            os.unlink(path)
        except FileNotFoundError:
            pass
        meta.pop(name, None)
    if os.path.isdir(config_dir):
        if meta:
            _save_meta(config_dir, meta)
        else:
            try:
                os.unlink(os.path.join(config_dir, _META))
            except FileNotFoundError:
                pass
        _fsync_dir(config_dir)
    return masked_status(config_dir)


def read_credential(config_dir, name):
    """Uso interno do app; nunca devolver para UI/log."""
    if name not in _FILES:
        raise ValueError("provedor desconhecido")
    return _read(os.path.join(config_dir, _FILES[name]), name)
