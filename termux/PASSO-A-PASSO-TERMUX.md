# ULTRON TRADER no Termux — passo a passo (simulação)

> Paper trading: dados públicos da Binance, **sem chave de API, sem ordens reais,
> sem promessa de lucro**. Serve para testar a estratégia com segurança.

## 1. Instalar o Termux
1. Instale o **Termux** pela F-Droid ou GitHub oficial (a versão da Play Store é antiga).
2. Abra o Termux e permita as permissões que ele pedir.

## 2. Instalar o Python
Cole no Termux, um comando por vez:
```bash
pkg update -y
pkg install -y python
python --version
```
Deve aparecer algo como `Python 3.12.x`.

## 3. Criar a pasta e copiar os arquivos
```bash
mkdir -p ~/ultron
cd ~/ultron
termux-setup-storage
```
Arquivos necessários (peça ao Muse para enviar, ou baixe do repositório):
- `ultron_server.py` — servidor + painel
- `strategy_engine.py` — motor de estratégia
- `backtest.py` — teste histórico com taxas (opcional)
- `test_strategy_engine.py` — testes do motor (opcional)

Se os arquivos estiverem na pasta Downloads do celular:
```bash
cp ~/storage/downloads/ultron_server.py ~/storage/downloads/strategy_engine.py ~/ultron/
ls ~/ultron
```

## 4. Rodar
```bash
cd ~/ultron
termux-wake-lock
python ultron_server.py
```
Deve aparecer: `ULTRON (simulação) em http://127.0.0.1:8765`.

## 5. Abrir o painel
No navegador do **próprio celular**, abra: **http://127.0.0.1:8765**
- Mostra saldo simulado, PnL do dia, posição simulada e os 5 pares
  (PEPE, BTC, ETH, SOL, BNB) analisados a cada 1 minuto.
- Botão **Iniciar/Pausar** pausa a análise sem fechar o servidor.
- O painel só funciona no seu celular (127.0.0.1), ninguém de fora acessa.

## 6. Manter rodando
- `termux-wake-lock` (passo 4) evita o Android matar o processo com a tela apagada.
- Deixe o Termux aberto em segundo plano; não force o fechamento.
- Nas configurações do Android, coloque o Termux como **sem restrição de bateria**.
- Para liberar depois: `termux-wake-unlock`.

## 7. Parar
No Termux, aperte **Ctrl + C**. Para rodar de novo, repita o passo 4.

## 8. Testar a estratégia (backtest e testes)
```bash
cd ~/ultron
python -m unittest -v
python backtest.py BTCUSDT 15m 9000
python backtest.py --todos   # 5 pares, antes x depois (demora alguns minutos)
```
O backtest já desconta taxa de 0,1% por lado e slippage de 0,05%.
Resultado passado **não garante** resultado futuro.

## 9. Diário de simulação
Cada sinal simulado é salvo em `diario_simulacao.json` na pasta `~/ultron`.
Use esse registro para avaliar a estratégia depois de dias/semanas.

## 10. Proteções ativas
- Risco de 0,5% do saldo simulado por sinal; análise em 15m com filtros de
  tendência (EMA) e volatilidade (ATR) validados em backtest.
- A posição simulada fecha sozinha por stop, alvo (RR 1,5) ou tempo (6h).
- **Trava de perda diária**: ao atingir −1,50 USDT no dia, para de sinalizar.
- **Cooldown**: 30 minutos de pausa após 2 stops seguidos.
- **Veto de volatilidade**: sem sinal quando o ATR estiver extremo.
- No máximo **1 posição simulada** por vez.

## 11. Atualizar
Quando houver versão nova dos arquivos, substitua os `.py` na pasta `~/ultron`
(passo 3), pare com Ctrl+C e rode de novo (passo 4). O diário é preservado.

## Problemas comuns
- **Painel não abre**: confirme que o servidor está rodando no Termux e use
  exatamente `http://127.0.0.1:8765`.
- **Erro de rede no painel**: sem internet o robô registra o erro e tenta de
  novo no minuto seguinte; não precisa reiniciar.
- **`ModuleNotFoundError`**: faltou copiar algum arquivo; confira com `ls ~/ultron`.
