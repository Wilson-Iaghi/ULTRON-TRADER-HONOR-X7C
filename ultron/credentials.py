"""Armazenamento local de credenciais no sandbox privado do app Android."""
import os
import tempfile

NAMES = ("GEMINI_API_KEY", "OPENROUTER_API_KEY")

def _path(config_dir):
    return os.path.join(config_dir, "providers.env")

def save_credentials(config_dir, gemini_key="", openrouter_key=""):
    values = {"GEMINI_API_KEY": gemini_key.strip(), "OPENROUTER_API_KEY": openrouter_key.strip()}
    if any("\n" in v or "\r" in v for v in values.values()):
        raise ValueError("chave inválida")
    os.makedirs(config_dir, mode=0o700, exist_ok=True)
    try:
        os.chmod(config_dir, 0o700)
    except OSError:
        pass
    existing = {}
    try:
        with open(_path(config_dir), encoding="utf-8") as handle:
            for line in handle:
                name, sep, value = line.rstrip("\n").partition("=")
                if sep and name in NAMES:
                    existing[name] = value
    except OSError:
        pass
    for name, value in values.items():
        if value:
            existing[name] = value
    fd, temp_path = tempfile.mkstemp(prefix=".providers-", dir=config_dir, text=True)
    try:
        try:
            os.fchmod(fd, 0o600)
        except OSError:
            pass
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            for name in NAMES:
                if existing.get(name):
                    handle.write(name + "=" + existing[name] + "\n")
        os.replace(temp_path, _path(config_dir))
        try:
            os.chmod(_path(config_dir), 0o600)
        except OSError:
            pass
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)
    return {"gemini_configured": bool(existing.get("GEMINI_API_KEY")),
            "openrouter_configured": bool(existing.get("OPENROUTER_API_KEY"))}

def configured_status(config_dir):
    found = set()
    try:
        with open(_path(config_dir), encoding="utf-8") as handle:
            for line in handle:
                name, sep, value = line.strip().partition("=")
                if sep and name in NAMES and value:
                    found.add(name)
    except OSError:
        pass
    return {"gemini_configured": "GEMINI_API_KEY" in found,
            "openrouter_configured": "OPENROUTER_API_KEY" in found}
