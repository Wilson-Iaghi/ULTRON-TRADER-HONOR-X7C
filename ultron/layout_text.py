"""Helpers puros de layout/texto do dashboard.

Mantem a interface legivel em telas estreitas (ex.: Xiaomi Redmi
Note 14) sem tocar motor, risco ou estrategia. Nenhum dado e criado
aqui: apenas normalizacao de texto e metricas responsivas em dp.
"""

import re

# Fonte padrao do Kivy (Roboto) nao tem glifos de emoji: no Android
# eles viram caixas (tofu). Remover pictogramas do texto dinamico.
_PICTOGRAPH = re.compile(
    "[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]")


def normalize_display_text(value):
    """Converte quebras literais em quebras reais para exibicao."""
    text = "" if value is None else str(value)
    text = _PICTOGRAPH.sub("", text)
    text = (
        text.replace("\\r\\n", "\n")
        .replace("\\n", "\n")
        .replace("\\r", "\n")
        .replace("\r\n", "\n")
        .replace("\r", "\n")
    )
    text = "\n".join(line.strip() for line in text.split("\n"))
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip("\n")


def responsive_metrics(width_dp, height_dp):
    """Metricas compactas proporcionais a largura/altura em dp."""
    width = float(width_dp or 0)
    height = float(height_dp or 0)
    compact = width <= 420
    return {
        "page_padding": 10 if compact else 14,
        "page_spacing": 8 if compact else 12,
        "card_height": 74 if compact else 82,
        "tab_grid_height": 94 if compact else 100,
        # Scanner proporcional, com rolagem propria: nunca ocupa a
        # tela inteira nem vira uma faixa vazia em aparelho alto.
        "scanner_height": int(max(150, min(230, height * 0.24)))
        if height
        else 180,
    }
