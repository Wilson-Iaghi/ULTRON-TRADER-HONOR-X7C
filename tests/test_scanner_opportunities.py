import os
import tempfile
import unittest

from ultron.engine import UltronEngine
from ultron.opportunities import OpportunityBook, format_opportunities
from ultron.portfolio import PaperPortfolio


def fake_market(n=45):
    symbols, tickers = [], []
    for i in range(n):
        sym = f"COIN{i}USDT"
        symbols.append({"symbol": sym, "baseAsset": f"COIN{i}",
                        "quoteAsset": "USDT", "status": "TRADING",
                        "isSpotTradingAllowed": True})
        tickers.append({"symbol": sym, "quoteVolume": str(50_000_000 - i),
                        "priceChangePercent": "1.5", "lastPrice": "10",
                        "bidPrice": "9.99", "askPrice": "10.01"})
    symbols.append({"symbol": "USDCUSDT", "baseAsset": "USDC",
                    "quoteAsset": "USDT", "status": "TRADING",
                    "isSpotTradingAllowed": True})
    tickers.append({"symbol": "USDCUSDT", "quoteVolume": "999999999",
                    "priceChangePercent": "0", "lastPrice": "1",
                    "bidPrice": "1", "askPrice": "1"})
    symbols.append({"symbol": "LOWUSDT", "baseAsset": "LOW",
                    "quoteAsset": "USDT", "status": "TRADING",
                    "isSpotTradingAllowed": True})
    tickers.append({"symbol": "LOWUSDT", "quoteVolume": "1000",
                    "priceChangePercent": "0", "lastPrice": "1",
                    "bidPrice": "1", "askPrice": "1"})
    return {"symbols": symbols}, tickers


class ScannerTests(unittest.TestCase):
    def test_global_discovery_over_20_with_discard_reasons(self):
        eng = UltronEngine(portfolio=PaperPortfolio(), batch_size=30)
        info, tickers = fake_market()
        disc = eng.discover_symbols(info=info, tickers=tickers)
        self.assertEqual(disc["discovered"], 47)
        self.assertEqual(len(disc["eligible"]), 45)
        self.assertEqual(disc["discarded"]["stablecoin"], 1)
        self.assertEqual(disc["discarded"]["volume_baixo"], 1)
        batch1 = eng._next_batch(disc["eligible"])
        batch2 = eng._next_batch(disc["eligible"])
        self.assertEqual(len(batch1), 30)
        self.assertNotEqual(batch1[0]["symbol"], batch2[0]["symbol"])

    def test_opportunities_persist_reopen_and_format(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "opp.json")
            book = OpportunityBook(path=path)
            book.upsert("BTCUSDT",
                        {"price": 100.0, "score": 6, "buy": True,
                         "change_24h": 2.0},
                        plan={"entry": 100.0, "stop": 97.0,
                              "target": 106.0, "qty": 0.1, "cost": 10.0,
                              "risk": 0.3, "fees_slippage": 0.015},
                        reason="score 6/6")
            book.set_state("BTCUSDT", "ENTRADA SIMULADA ABERTA")
            reopened = OpportunityBook(path=path)
            items = reopened.snapshot()
            self.assertEqual(items[0]["state"], "ENTRADA SIMULADA ABERTA")
            text = format_opportunities(items)
            self.assertIn("BTCUSDT", text)
            self.assertIn("R/R 2.0", text)

    def test_two_coins_multiple_positions_and_hybrid_pause(self):
        eng = UltronEngine(portfolio=PaperPortfolio())
        from ultron.risk_manager import size_position
        for sym in ("BTCUSDT", "ETHUSDT"):
            for wallet, risk in (("A", 0.005), ("B", 0.02)):
                pos, outcome = eng.ab.open_position(
                    wallet, sym,
                    size_position(50, 100, 2, risk_fraction=risk),
                    score=6, candle_id=1)
                self.assertIsNotNone(pos, outcome)
        self.assertEqual(len(eng.ab.wallet("A")["positions"]), 2)
        eng.entries_enabled = False
        eng._signals = {"SOLUSDT": ([0, 0, 0, 0],
                                     {"buy": True, "score": 6}, 1.0)}
        eng.opportunities.upsert("SOLUSDT", {"price": 10, "score": 6,
                                             "buy": True})
        eng._paper_multi([], None)
        states = {i["symbol"]: i["state"]
                  for i in eng.opportunities.snapshot()}
        self.assertEqual(states["SOLUSDT"], "BLOQUEADA")


if __name__ == "__main__":
    unittest.main()
