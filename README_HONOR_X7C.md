# ULTRON TRADER — HONOR X7c / Android 14

Perfil de compilação destinado ao HONOR X7c com Android 14:
- Android target SDK: API 34
- Android minimum SDK: API 23
- ABI: arm64-v8a
- Orientação: retrato
- Permissões: INTERNET, ACCESS_NETWORK_STATE e WAKE_LOCK
- Interface Kivy e motor de análise Python local
- Binance pública, scanner USDT e paper trading PEPE/USDT

## Importante
Este pacote é o projeto-fonte configurado para o perfil do HONOR X7c.
Ele ainda não é um arquivo APK compilado. A geração do APK requer Buildozer,
Android SDK/NDK e ambiente Linux/WSL ou pipeline de compilação compatível.

## Compilar
Em Ubuntu ou WSL, instale as dependências oficiais do Buildozer e execute:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip setuptools wheel buildozer cython
buildozer android debug
```

O APK será gerado na pasta `bin/`.

## Instalar no HONOR X7c
Transfira o APK para o telefone, abra-o e autorize a instalação dessa fonte
quando o Android solicitar. Não habilite permissões além das necessárias.

## Observações de funcionamento
- O app consulta endpoints públicos da Binance; não exige API key.
- Não envia ordens reais.
- A simulação é local e reinicia ao fechar o app nesta versão.
- O sistema Android pode encerrar o processo em segundo plano; não há garantia
  de operação contínua com a tela apagada.
- A estratégia e a simulação são protótipo educacional; validar indicadores,
  dimensionamento e comportamento antes de qualquer uso financeiro.
