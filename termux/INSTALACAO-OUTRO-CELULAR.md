# Instalar o ULTRON TRADER no outro celular

> Simulação apenas: dados públicos da Binance, sem chave, sem ordens reais.

## 1. Baixar o Termux (pelo F-Droid)
1. No navegador do celular novo, entre em **f-droid.org** e instale o app **F-Droid**.
2. Abra o F-Droid, busque **Termux** e instale.
   (Não use a versão da Play Store: é antiga e dá erro nos pacotes.)
3. Abra o Termux.

## 2. Instalar Python e Git
Copie e cole no Termux, um bloco por vez:

```bash
pkg update -y && pkg install -y python git
```

```bash
python --version
```

Deve aparecer `Python 3.12.x` (ou parecido).

## 3. Criar a pasta do robô

```bash
mkdir -p ~/ultron && cd ~/ultron
```

```bash
termux-setup-storage
```

Aceite a permissão de armazenamento quando o Android pedir.

## 4. Levar os arquivos para o celular novo
Escolha um caminho:

**Caminho A — pelo arquivo zip (mais fácil)**
1. Envie `ultron-trader-pacote-completo.zip` para o celular novo
   (WhatsApp para você mesmo, e-mail, cabo USB ou Drive).
2. Baixe o zip na pasta **Downloads** e descompacte (app de arquivos do celular).
3. No Termux:

```bash
cp ~/storage/downloads/pacote-completo/termux/*.py ~/ultron/
ls ~/ultron
```

Se descompactar em outra pasta, ajuste o caminho. O `ls` deve mostrar:
`ultron_server.py  strategy_engine.py  backtest.py  test_strategy_engine.py`

**Caminho B — baixar os 2 arquivos principais soltos**
Baixe `ultron_server.py` e `strategy_engine.py` para Downloads e rode:

```bash
cp ~/storage/downloads/ultron_server.py ~/storage/downloads/strategy_engine.py ~/ultron/
ls ~/ultron
```

## 5. Testar antes de rodar

```bash
cd ~/ultron && python -m unittest -v
```

Deve terminar com `OK` (9 testes).

## 6. Rodar o robô

```bash
cd ~/ultron && termux-wake-lock && python ultron_server.py
```

Deve aparecer: `ULTRON (simulação) em http://127.0.0.1:8765`

## 7. Abrir o painel
No navegador do **próprio celular novo**, abra:

```
http://127.0.0.1:8765
```

Mostra saldo simulado, PnL do dia, posição simulada e os 5 pares
(BTC, ETH, SOL, BNB, PEPE) analisados a cada 1 minuto.
O painel só funciona nesse celular — ninguém de fora acessa.

## 8. Manter rodando e parar
- Deixe o Termux aberto em segundo plano e coloque ele como
  **sem restrição de bateria** nas configurações do Android.
- Para parar: volte ao Termux e aperte **Ctrl + C**.
- Para rodar de novo: repita o passo 6.
- Para liberar o wake-lock depois:

```bash
termux-wake-unlock
```

## 9. Backtest (opcional)

```bash
cd ~/ultron && python backtest.py BTCUSDT 15m 9000
```

```bash
cd ~/ultron && python backtest.py --todos
```

O backtest já desconta taxa de 0,1% por lado e slippage de 0,05%.
Resultado passado **não garante** resultado futuro.

## Problemas comuns
- **Painel não abre**: confirme que o servidor está rodando no Termux
  e use exatamente `http://127.0.0.1:8765`.
- **`ModuleNotFoundError`**: faltou copiar arquivo; confira com `ls ~/ultron`.
- **Erro de rede**: sem internet o robô registra e tenta de novo no minuto
  seguinte; não precisa reiniciar.
- **Comando colado com crases ( ` )**: cole só o texto dentro do bloco,
  sem as crases.
