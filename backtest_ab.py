#!/usr/bin/env python3
"""Backtest do motor vivo A/B (paper trading, dados públicos).

Uso: python3 backtest_ab.py [--simbolos BTCUSDT,ETHUSDT] [--limit 1000]
     [--cache backtest_cache] [--sem-rede] [--saida relatorio.md]
Dados congelados em cache com SHA-256; sem rede, sintético rotulado.
O backtest antigo em termux/backtest.py é LEGADO (outra estratégia)
e não valida o motor vivo.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ultron.backtest_live import (DEFAULT_SYMBOLS, format_report,
                                  load_frozen_data, run_walk_forward)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--simbolos", default=",".join(DEFAULT_SYMBOLS))
    parser.add_argument("--limit", type=int, default=1000)
    parser.add_argument("--cache", default="backtest_cache")
    parser.add_argument("--sem-rede", action="store_true")
    parser.add_argument("--saida", default="")
    args = parser.parse_args()
    symbols = [s.strip() for s in args.simbolos.split(",") if s.strip()]
    data, meta = load_frozen_data(symbols, args.cache, limit=args.limit,
                                  allow_download=not args.sem_rede)
    result = run_walk_forward(data)
    report = format_report(result, meta, symbols)
    print(report)
    if args.saida:
        with open(args.saida, "w", encoding="utf-8") as fh:
            fh.write(report + "\n")
        print(f"\nRelatório gravado em {args.saida}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
