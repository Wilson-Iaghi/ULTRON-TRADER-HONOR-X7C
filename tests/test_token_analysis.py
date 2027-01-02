import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from ultron.token_analysis import (
    analyze_token, fetch_token_snapshots, format_token_scanner,
    liquidity_score, parse_dexscreener_pairs, pre_entry_checklist,
    rank_tokens, simulate_exit, token_session_pnl)

PLAN = {"stop_pct": 10, "target_pct": 25, "max_hours": 24}


def good_token(**over):
    token = {
        "symbol": "PEPE", "chain": "ethereum", "dex": "uniswap",
        "contract_validated": True, "paper_wallet": True,
        "price_usd": 0.00001, "liquidity_usd": 2000000.0,
        "volume_24h_usd": 500000.0, "spread_pct": 0.4,
        "sell_tax_pct": 0.0, "sell_simulation_ok": True,
        "data_age_sec": 60,
    }
    token.update(over)
    return token


class TokenAnalysisTests(unittest.TestCase):
    def test_liquidity_score_fail_closed(self):
        self.assertEqual(liquidity_score(None), 0)
        self.assertEqual(liquidity_score(0), 0)
        self.assertGreater(liquidity_score(1000000, 600000, 0.2),
                           liquidity_score(10000, 100, 2.0))

    def test_exit_simulation_blocks_shallow_and_tax(self):
        self.assertTrue(simulate_exit(10, 2000000, 0.4)["allowed"])
        shallow = simulate_exit(100, 500, 0.4)
        self.assertFalse(shallow["allowed"])
        self.assertIn("liquidez_insuficiente_para_tamanho",
                      shallow["veto_reasons"])
        taxed = simulate_exit(10, 2000000, 0.4, sell_tax_pct=20)
        self.assertFalse(taxed["allowed"])
        self.assertFalse(simulate_exit(10, None, None)["allowed"])

    def test_checklist_any_fail_veto(self):
        ok = pre_entry_checklist(good_token(), 100, 10, PLAN)
        self.assertTrue(ok["allowed"])
        self.assertEqual(len(ok["checks"]), 7)
        for over in ({"contract_validated": False},
                     {"paper_wallet": False}, {"chain": None}):
            result = pre_entry_checklist(good_token(**over), 100, 10, PLAN)
            self.assertFalse(result["allowed"])
        self.assertFalse(
            pre_entry_checklist(good_token(), 100, 50, PLAN)["allowed"])
        self.assertFalse(
            pre_entry_checklist(good_token(), 100, 10, None)["allowed"])

    def test_analyze_good_is_paper_only(self):
        row = analyze_token(good_token(), 100, 10, PLAN)
        self.assertFalse(row["veto"])
        self.assertEqual(row["decision"], "ANALISAR_PAPER")
        self.assertTrue(row["paper_only"])
        self.assertFalse(row["execution_authority"])

    def test_analyze_honeypot_and_stale_veto(self):
        row = analyze_token(
            good_token(sell_simulation_ok=False, data_age_sec=99999),
            100, 10, PLAN)
        self.assertTrue(row["veto"])
        self.assertEqual(row["score"], 0)
        self.assertIn("simulacao_venda_nao_comprovada", row["veto_reasons"])

    def test_rank_veto_last(self):
        result = rank_tokens(
            [good_token(symbol="RUG", liquidity_usd=100), good_token()],
            100, 10, PLAN)
        self.assertEqual(result["ranking"][0]["symbol"], "PEPE")
        self.assertTrue(result["ranking"][-1]["veto"])

    def test_parse_dexscreener_deepest_pool_fail_closed(self):
        payload = {"pairs": [
            {"chainId": "solana", "dexId": "raydium",
             "baseToken": {"symbol": "BONK", "address": "abc"},
             "priceUsd": "0.00002", "liquidity": {"usd": 1000},
             "volume": {"h24": 500}},
            {"chainId": "solana", "dexId": "orca",
             "baseToken": {"symbol": "BONK", "address": "abc"},
             "priceUsd": "0.00002", "liquidity": {"usd": 900000},
             "volume": {"h24": 200000}},
        ]}
        snaps = parse_dexscreener_pairs(payload, now_ts=1000)
        self.assertEqual(len(snaps), 1)
        self.assertEqual(snaps[0]["liquidity_usd"], 900000)
        # Fonte nao comprova contrato/spread/venda: analise veta.
        self.assertTrue(analyze_token(snaps[0], 100, 10, PLAN)["veto"])

    def test_fetch_with_injected_opener_and_error(self):
        payload = json.dumps({"pairs": [{
            "chainId": "bsc", "dexId": "pancakeswap",
            "baseToken": {"symbol": "FLOKI", "address": "x"},
            "priceUsd": "0.0001", "liquidity": {"usd": 500000},
            "volume": {"h24": 100000}}]}).encode()
        result = fetch_token_snapshots(
            ["FLOKI"], opener=lambda req, timeout: payload, now_ts=10)
        self.assertEqual(result["tokens"][0]["symbol"], "FLOKI")

        def boom(req, timeout):
            raise OSError("rede")
        failed = fetch_token_snapshots(["PEPE"], opener=boom)
        self.assertEqual(failed["tokens"], [])
        self.assertTrue(failed["errors"])

    def test_session_pnl_with_costs_and_no_price(self):
        session = token_session_pnl([
            {"symbol": "PEPE", "entry_usd": 1.0, "current_usd": 1.2,
             "size_usd": 10, "cost_pct": 1.0, "exit_reason": "alvo",
             "duration_hours": 3},
            {"symbol": "RUG", "entry_usd": 1.0, "current_usd": None,
             "size_usd": 10},
        ])
        self.assertAlmostEqual(session["pnl_usd"], 1.9)
        self.assertIsNone(session["positions"][1]["pnl_usd"])
        self.assertFalse(session["execution_authority"])

    def test_format_scanner(self):
        text = format_token_scanner(rank_tokens([good_token()], 100, 10, PLAN))
        self.assertIn("somente leitura", text)
        self.assertIn("PEPE", text)
        self.assertIn("sem seed", text)


if __name__ == "__main__":
    unittest.main()
