"""ULTRON Multiativos Fase 1: scanner leitura B3/ETF, paper only."""
from ultron.multiativos.scanner import scan_universe, evaluate_symbol
from ultron.multiativos.dashboard import format_multiativos
from ultron.multiativos.universe import UNIVERSE
__all__=["scan_universe","evaluate_symbol","format_multiativos","UNIVERSE"]
