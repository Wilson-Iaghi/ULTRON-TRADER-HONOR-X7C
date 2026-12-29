"""Coordenação consultiva Gemini + OpenRouter; nunca libera operação."""
from ultron.gemini_specialist import opinion as specialist_opinion


def coordinate(snapshot, gemini_provider, openrouter_provider,
               gemini_model="gemini", openrouter_model="openrouter"):
    """Compara opiniões. Divergência/falha = AGUARDAR; não controla o motor."""
    gemini = specialist_opinion(gemini_provider, snapshot, gemini_model)
    openrouter = specialist_opinion(openrouter_provider, snapshot, openrouter_model)
    gd, od = gemini["decision"], openrouter["decision"]
    if gd == "CONFIRMAR" and od == "CONFIRMAR":
        consensus = "CONSENSO_CONFIRMAR"
    elif gd == "REJEITAR" and od == "REJEITAR":
        consensus = "CONSENSO_REJEITAR"
    else:
        consensus = "DIVERGENCIA_OU_ABSTENCAO"
    return {
        "consensus": consensus,
        "gemini": gemini,
        "openrouter": openrouter,
        "paper_only": True,
        "execution_authority": False,
        "note": "Parecer consultivo; Sentinel e Risk mantêm veto soberano."
    }
