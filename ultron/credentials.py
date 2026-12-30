"""Armazenamento local de credenciais no sandbox privado do app Android."""
import os
import tempfile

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

def _atomic_write(path, name, value, directory):
    fd, temp_path = tempfile.mkstemp(prefix=".ultron-key-", dir=directory, text=True)
    try:
        try:
            os.fchmod(fd, 0o600)
        except OSError:
            pass
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            if value:
                handle.write(name + "=" + value + "\n")
        os.replace(temp_path, path)
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)

def save_credentials(config_dir, gemini_key="", openrouter_key=""):
    values = {"GEMINI_API_KEY": gemini_key.strip(),
              "OPENROUTER_API_KEY": openrouter_key.strip()}
    if any("\n" in v or "\r" in v for v in values.values()):
        raise ValueError("chave inválida")
    os.makedirs(config_dir, mode=0o700, exist_ok=True)
    try:
        os.chmod(config_dir, 0o700)
    except OSError:
        pass
    paths = {"GEMINI_API_KEY": os.path.join(config_dir, "gemini.env"),
             "OPENROUTER_API_KEY": os.path.join(config_dir, "openrouter.env")}
    for name, value in values.items():
        if value:
            _atomic_write(paths[name], name, value, config_dir)
    state = configured_status(config_dir)
    return state

def configured_status(config_dir):
    return {
        "gemini_configured": bool(_read(os.path.join(config_dir, "gemini.env"), "GEMINI_API_KEY")),
        "openrouter_configured": bool(_read(os.path.join(config_dir, "openrouter.env"), "OPENROUTER_API_KEY")),
    }
