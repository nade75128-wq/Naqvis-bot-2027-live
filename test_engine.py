import random
import unittest

import core
import engine
import marketdata as md

NOW = 1_700_000_000_000

class Engine(unittest.TestCase):
    def test_plan(self):
        self.assertEqual(engine.plan(5), ("1m", "5m"))
        self.assertEqual(engine.plan(180), ("1m", "5m"))
        self.assertEqual(engine.plan(900), ("5m", "15m"))
    def test_analyze_demo(self):
        e, t = md.demo(0, now_ms=NOW, step=60000), md.demo(0, now_ms=NOW, step=300000)
        r = engine.analyze(e, t, 60, 60000, 300000, now_ms=NOW)
        self.assertIn(r["direction"], ("CALL", "PUT"))
        self.assertTrue(0 <= r["strength"] <= 100)
        self.assertFalse(r["stale"])
        self.assertTrue(r["trend_used"])
        self.assertTrue(r["bt_hit"] is None or 0 <= r["bt_hit"] <= 1)
    def test_no_trend_and_approx(self):
        e = md.demo(1, now_ms=NOW, step=60000)
        r = engine.analyze(e, None, 5, 60000, 300000, now_ms=NOW)
        self.assertFalse(r["trend_used"]); self.assertTrue(r["approx"])
    def test_stale_when_market_closed(self):
        e = md.demo(0, now_ms=NOW, step=60000)
        self.assertTrue(engine.analyze(e, None, 60, 60000, 300000, now_ms=NOW + 6 * 3600_000)["stale"])
    def test_no_lookahead(self):
        r = random.Random(3); p = 100.0; c = []
        for _ in range(300):
            p += r.uniform(-1, 1); c.append(p)
        full = core.calc(c)
        for i in (50, 150, 250):
            self.assertEqual(engine.votes_at(full, c, i), engine.votes_at(core.calc(c[:i + 1]), c[:i + 1], i))
    def test_short_data(self):
        with self.assertRaises(ValueError):
            engine.analyze(md.demo(0)[:30], None, 60, 60000, 300000)

if __name__ == "__main__":
    unittest.main()
