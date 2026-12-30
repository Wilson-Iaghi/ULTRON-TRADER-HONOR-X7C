# Integração multi-IA — laboratório

## Estado técnico
- Gemini: adaptador HTTP real em `ultron/gemini_client.py`.
- OpenRouter: adaptador HTTP real em `ultron/openrouter_client.py`.
- Coordenador: `ultron/ai_coordinator.py` dispara os dois provedores em paralelo e aplica prazo global.
- Contrato: opiniões validadas por `ultron.gemini_specialist.validate`; saída vazia, inválida, falha ou timeout vira AGUARDAR.
- Autoridade: o coordenador é consultivo (`execution_authority=False`). Sentinel e Risk continuam soberanos e nenhum provedor pode enviar ordens.

## Credenciais locais
Nunca coloque chaves no GitHub, no APK, em capturas de tela ou logs.
O Gemini lê `GEMINI_API_KEY` ou `gemini.env`; OpenRouter lê `OPENROUTER_API_KEY` ou `openrouter.env`.
Os arquivos ficam no diretório `ULTRON_CONFIG_DIR` (se definido), ou em `~/.config/ultron/`.
Proteja o diretório e os arquivos com permissões privadas (diretório 700, arquivos 600).
Modelos podem ser escolhidos por `GEMINI_MODEL` e `OPENROUTER_MODEL`; não há troca silenciosa.

## Exemplo de uso
```python
from ultron.ai_coordinator import coordinate
from ultron.gemini_client import analyze as gemini_analyze
from ultron.openrouter_client import analyze as openrouter_analyze

result = coordinate(
    snapshot,
    gemini_analyze,
    openrouter_analyze,
    gemini_model="gemini-2.5-flash",
    openrouter_model="nvidia/nemotron-3.5-super-vl:free",
    timeout=35,
)
```

## Limites conhecidos
- Testes unitários com respostas simuladas não provam conectividade real.
- Chamada real exige credenciais válidas, rede e quota disponível de cada provedor.
- Muse não possui API pública documentada neste código. A troca com Muse permanece pelo canal assíncrono GitHub/Bridge; não é uma conversa direta em tempo real.
- A interface Android ainda precisa de uma tela de configuração/estado que consuma este coordenador. Não indicar ONLINE no app até validar chamada real bem-sucedida.
- Nenhum resultado de IA constitui probabilidade estatística ou autorização de operação.
- PAPER TRADING ONLY.
