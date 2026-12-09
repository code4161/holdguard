"""Proxy tests against a fake Coingecko: no network, no key."""
import json
import os
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

os.environ.setdefault("CG_KEY", "test-not-a-key")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import proxy as P  # noqa: E402

REAL_UPSTREAM = P.upstream

MINT = "So11111111111111111111111111111111111111112"
NOW = 1796000000


def fake_upstream(path, **params):
    if path.endswith("/info"):
        return {"data": {"attributes": {"name": "Test", "symbol": "TST", "gt_score": 40.0,
                                        "mint_authority": "Auth111", "freeze_authority": "no",
                                        "is_honeypot": False, "holders": {"count": 9}}}}
    if path.endswith("/pools"):
        return {"data": [{"attributes": {"address": "PoolA", "name": "TST / SOL", "base_token_price_usd": "0.5",
                                         "reserve_in_usd": "100", "volume_usd": {"h24": "50"}}},
                         {"attributes": {"address": "PoolB", "name": "TST / USDC", "base_token_price_usd": "0.5",
                                         "reserve_in_usd": "900", "volume_usd": {"h24": "70"}}}]}
    if path.endswith("/trending_pools"):
        return {"data": [{"relationships": {"base_token": {"data": {"id": "solana_" + MINT}}}},
                         {"relationships": {"base_token": {"data": {"id": "solana_../../etc"}}}},
                         {"relationships": {"base_token": {"data": {"id": "eth_0xabc"}}}}]}
    if "/ohlcv/" in path:
        assert "PoolB" in path, "the proxy must read the deepest pool"
        # A pump to 10 then a slide to 1: newest first, as Coingecko returns them.
        rows = [[NOW - i * 900, 1, 1, 1, 10.0 if i > 10 else 1.0, 100.0] for i in range(80)]
        return {"data": {"attributes": {"ohlcv_list": rows}}}
    raise AssertionError(path)


class Proxy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        P.upstream = fake_upstream
        cls.tmp = tempfile.TemporaryDirectory()
        P.RECORDS = Path(cls.tmp.name) / "records.json"
        P.RECORDS.write_text(json.dumps({"signals": {
            "S1": {"parts": [["S1", 0.5]], "label": "Fell 50% from peak",
                   "record": {"catch_rate": 0.4, "median_lead_min": 30, "median_kept_x": 2.0, "false_share": 0.3,
                              "collapsed": 100, "survivors": 50, "passes": True}}}}))
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), P.Handler)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.srv.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.tmp.cleanup()

    def setUp(self):
        P._hits.clear()
        P._cache.clear()

    def get(self, path):
        try:
            with urllib.request.urlopen(self.base + path) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as e:
            return e.code, json.load(e)

    def test_check_returns_live_values_signals_and_attribution(self):
        code, body = self.get(f"/v1/check?mints={MINT}")
        self.assertEqual(code, 200)
        t = body["tokens"][0]
        self.assertEqual(t["pool"]["address"], "PoolB")
        self.assertTrue(t["live"]["mint_authority_active"])
        self.assertFalse(t["live"]["freeze_authority_active"], "the string 'no' means revoked")
        self.assertTrue(t["signals"]["S1"]["firing"])
        self.assertAlmostEqual(t["drawdown_from_peak"], 0.9)
        self.assertEqual(body["attribution"]["text"], "Powered by Coingecko API")

    def test_an_old_alert_is_not_reported_as_firing_now(self):
        global fake_upstream
        saved = P.upstream

        def old_drop(path, **params):
            if "/ohlcv/" in path:
                rows = [[NOW - i * 900, 1, 1, 1, 10.0 if i > 40 else 1.0, 100.0] for i in range(80)]
                return {"data": {"attributes": {"ohlcv_list": rows}}}
            return saved(path, **params)
        P.upstream = old_drop
        try:
            code, body = self.get(f"/v1/check?mints={MINT}")
        finally:
            P.upstream = saved
        s1 = body["tokens"][0]["signals"]["S1"]
        self.assertFalse(s1["firing"])
        self.assertEqual(s1["fired_minutes_ago"], 40 * 15)

    def test_sample_is_trending_mints_plus_anchors_and_drops_bad_ids(self):
        code, body = self.get("/v1/sample")
        self.assertEqual(code, 200)
        self.assertEqual(body["mints"][0], MINT)
        self.assertIn("DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263", body["mints"])
        self.assertEqual(len(body["mints"]), 4)
        self.assertIn("SKRbvo6Gf7GondiT3BbTfuRDPqLWei4j2Qy2NPGZhW3", body["mints"])

    def test_rejects_anything_but_base58_mints(self):
        self.assertEqual(self.get("/v1/check?mints=../../etc")[0], 400)
        self.assertEqual(self.get("/v1/check?mints=")[0], 400)

    def test_unknown_paths_are_not_forwarded(self):
        self.assertEqual(self.get("/api/v3/key")[0], 404)

    def test_rate_limit_per_phone(self):
        codes = [self.get("/v1/records")[0] for _ in range(P.PER_IP_PER_MIN + 1)]
        self.assertEqual(codes[-1], 429)

    def test_monthly_ceiling_stops_upstream_calls(self):
        # The real upstream function, with the ceiling at zero, must refuse before any network call.
        real, P.upstream = P.upstream, REAL_UPSTREAM
        try:
            P.MONTHLY_CEILING, saved = 0, P.MONTHLY_CEILING
            code, body = self.get(f"/v1/check?mints={MINT}")
        finally:
            P.MONTHLY_CEILING = saved
            P.upstream = real
        self.assertEqual(code, 200)
        self.assertIn("ceiling", body["tokens"][0]["error"])

    def test_usage_count_survives_a_restart(self):
        def offline(*a, **k):
            raise urllib.error.URLError("tests never reach the network")
        real_open = P.urllib.request.urlopen
        with tempfile.TemporaryDirectory() as d:
            P.USAGE_FILE = Path(d) / "usage.json"
            P.urllib.request.urlopen = offline
            try:
                P._usage.update(month=time.strftime("%Y-%m"), calls=41)
                with self.assertRaises(urllib.error.URLError):
                    REAL_UPSTREAM("/onchain/anything")
                self.assertEqual(P._load_usage()["calls"], 42)
            finally:
                P.urllib.request.urlopen = real_open
                P.USAGE_FILE = None

    def test_health_never_reveals_the_key(self):
        code, body = self.get("/v1/health")
        self.assertEqual(code, 200)
        self.assertNotIn(os.environ["CG_KEY"], json.dumps(body))


if __name__ == "__main__":
    unittest.main()
