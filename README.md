# ULTRON TRADER — HONOR X7c / Android 14

Projeto Android em Python/Kivy com identidade visual ULTRON (preto e verde).
Perfil preparado para Android 14 (API 34) e arquitetura ARM64.

## Recursos do protótipo
- Painel móvel com patrimônio e caixa simulados.
- Scanner de pares Spot/USDT por volume negociado em 24 horas.
- PEPE/USDT sempre incluído na análise.
- Candles de 5 minutos e critérios técnicos (EMA, RSI, MACD, ADX aproximado,
  Bollinger simplificado e volume).
- Paper trading restrito a PEPE/USDT.
- Botões Iniciar e Pausar.
- Consulta somente endpoints públicos da Binance.
- Não contém API key e não envia ordens reais.

## Estado deste pacote
Este arquivo ZIP contém o projeto-fonte e automação de compilação.
**Não é um APK já compilado.** A compilação precisa ocorrer no GitHub Actions
ou em um computador Linux/WSL com Android SDK/NDK.

## Compilar sem computador (pelo celular)
1. Crie/entre em uma conta GitHub.
2. Crie um repositório novo e envie os arquivos deste ZIP para a raiz do repositório.
3. Abra a aba Actions e habilite workflows se o GitHub solicitar.
4. Execute o workflow "Build ULTRON Android APK" com Run workflow.
5. Quando terminar, abra a execução concluída e baixe o artifact
   `ultron-trader-honor-x7c-debug-apk`.
6. Extraia o artifact ZIP para obter o arquivo `.apk`.
7. No HONOR X7c, abra o APK e autorize a instalação desta fonte se o Android solicitar.

## Compilar em Linux/WSL
Requer Java 17, dependências nativas e Android SDK/NDK (Buildozer instala/gerencia
parte do ambiente). Execute:
```bash
chmod +x build_apk_linux.sh
./build_apk_linux.sh
```
O APK debug será gerado em `bin/`.

## Limitações conhecidas do protótipo
- É um protótipo de simulação, não uma plataforma financeira validada.
- O cálculo ADX/ATR é simplificado e precisa de validação antes de qualquer uso
  decisório; sinais não representam recomendação de investimento.
- O estado da carteira/posição fica em memória e reinicia ao fechar o aplicativo.
- O Android pode encerrar o processo em segundo plano; o app não é um serviço
  persistente e não garante execução 24 horas.
- O scanner faz várias consultas públicas; erros de rede ou limites da Binance
  podem interromper uma atualização.
- A estratégia simula entradas/saídas; não há conexão autenticada nem envio de ordens.

## Identidade visual
- Nome: ULTRON TRADER
- Paleta: preto/grafite e verde neon
- Ícone: `assets/ultron_icon.png`
- Apresentação: `assets/ultron_brand_presentation.png`
