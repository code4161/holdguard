"""Holdguard proxy: the only place the Coingecko API key lives.

The app asks for checks on the tokens a wallet holds; the proxy reads Coingecko, runs the same
signal code the study measured (study/analyse.py), and returns the live values, which signals are
firing and each signal's measured record. Standard library only.

    CG_KEY=... PORT=8787 python3 server/proxy.py
"""
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "study"))
import analyse as A  # noqa: E402

BASE = "https://pro-api.coingecko.com/api/v3"
KEY = os.environ.get("CG_KEY", "")
MONTHLY_CEILING = int(os.environ.get("CG_MONTHLY_CEILING", "250000"))  # the key allows 500,000
PER_IP_PER_MIN = 30
CACHE_S = 120
MINT = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")
ATTRIBUTION = {"text": "Powered by Coingecko API", "url": "https://www.coingecko.com/en/api",
               "onchain": "On-chain data provided by GeckoTerminal", "onchain_url": "https://www.geckoterminal.com"}

_lock = threading.Lock()
_cache: dict = {}
_hits: dict = {}
# The monthly count survives restarts, or a redeploy would reset the ceiling to zero.
USAGE_FILE = Path(os.environ.get("USAGE_FILE", "")) if os.environ.get("USAGE_FILE") else None


def _load_usage():
    try:
        u = json.loads(USAGE_FILE.read_text()) if USAGE_FILE else {}
    except (OSError, ValueError):
        u = {}
    return u if u.get("month") == time.strftime("%Y-%m") else {"month": time.strftime("%Y-%m"), "calls": 0}


_usage = _load_usage()
RECORDS = ROOT / "study" / "records.json"


def upstream(path, **params):
    with _lock:
        month = time.strftime("%Y-%m")
        if _usage["month"] != month:
            _usage.update(month=month, calls=0)
        if _usage["calls"] >= MONTHLY_CEILING:
            raise RuntimeError("monthly call ceiling reached")
        _usage["calls"] += 1
        if USAGE_FILE:
            USAGE_FILE.write_text(json.dumps(_usage))
    url = BASE + path + ("?" + urllib.parse.urlencode(params) if params else "")
    req = urllib.request.Request(url, headers={"x-cg-pro-api-key": KEY, "accept": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def cached(key, fn):
    now = time.time()
    with _lock:
        hit = _cache.get(key)
        if hit and now - hit[0] < CACHE_S:
            return hit[1]
    val = fn()
    with _lock:
        _cache[key] = (now, val)
    return val


def records():
    try:
        return json.loads(RECORDS.read_text())
    except (OSError, ValueError):
        return {}


def authority_active(v):
    # Coingecko reports a revoked authority as the string "no"; measured 2026-12-09 on BONK and WIF.
    return v not in (None, "", "no", False)


def check_token(mint):
    info = upstream(f"/onchain/networks/solana/tokens/{mint}/info")["data"]["attributes"]
    pools = upstream(f"/onchain/networks/solana/tokens/{mint}/pools", page=1).get("data") or []
    out = {"mint": mint, "name": info.get("name"), "symbol": info.get("symbol"),
           "live": {"gt_score": info.get("gt_score"),
                    "mint_authority_active": authority_active(info.get("mint_authority")),
                    "freeze_authority_active": authority_active(info.get("freeze_authority")),
                    "is_honeypot": info.get("is_honeypot") in (True, "yes"),
                    "holders": (info.get("holders") or {}).get("count"),
                    "top_holders_pct": (info.get("holders") or {}).get("distribution_percentage")},
           "pool": None, "signals": {}}
    if not pools:
        return out
    top = max(pools, key=lambda p: float(p["attributes"].get("reserve_in_usd") or 0))
    a = top["attributes"]
    out["pool"] = {"address": a["address"], "name": a.get("name"), "price_usd": a.get("base_token_price_usd"),
                   "reserve_usd": a.get("reserve_in_usd"), "volume_24h_usd": (a.get("volume_usd") or {}).get("h24")}
    body = upstream(f"/onchain/networks/solana/pools/{a['address']}/ohlcv/minute", aggregate=15, limit=1000,
                    currency="usd")
    rows = ((body.get("data") or {}).get("attributes") or {}).get("ohlcv_list") or []
    if len(rows) < 2:
        return out
    close, vol = A.grid(rows)
    peak = A.running_peak(close)
    pool = {"close": close, "vol": vol, "peak": peak, "pre": A.precompute(close, vol, peak)}
    t = len(close) - 1
    rec = records()
    for name, sig in rec.get("signals", {}).items():
        parts = [tuple(x) for x in sig["parts"]]
        # Same rule the study scored: an alert fired when its condition turned true, within the cooldown.
        fired = A.firings(pool, parts)
        firing = bool(fired) and fired[-1] >= t - A.COOLDOWN
        out["signals"][name] = {"firing": firing, "label": sig.get("label"), "record": sig.get("record"),
                                "fired_minutes_ago": (t - fired[-1]) * 15 if fired else None}
    out["drawdown_from_peak"] = 1 - close[t] / peak[t] if peak[t] else None
    return out


# SKR (Seeker, mint read from Coingecko /coins/seeker platforms 2026-12-09), BONK, WIF.
ANCHORS = ["SKRbvo6Gf7GondiT3BbTfuRDPqLWei4j2Qy2NPGZhW3", "DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263",
           "EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm"]


def sample_mints():
    """Live sample for a wallet with no tokens: Solana's trending pools now, plus SKR and two established tokens."""
    pools = upstream("/onchain/networks/solana/trending_pools", page=1).get("data") or []
    out = []
    for p in pools:
        tid = (((p.get("relationships") or {}).get("base_token") or {}).get("data") or {}).get("id", "")
        mint = tid.split("_", 1)[1] if tid.startswith("solana_") else ""
        if MINT.match(mint) and mint not in out:
            out.append(mint)
        if len(out) == 8:
            break
    return out + [m for m in ANCHORS if m not in out]


class Handler(BaseHTTPRequestHandler):
    server_version = "holdguard"

    def send(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def limited(self):
        ip = self.headers.get("x-forwarded-for", self.client_address[0]).split(",")[0].strip()
        now = time.time()
        with _lock:
            hits = [h for h in _hits.get(ip, []) if now - h < 60]
            hits.append(now)
            _hits[ip] = hits
        return len(hits) > PER_IP_PER_MIN

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        if u.path == "/v1/health":
            return self.send(200, {"ok": True, "calls_this_month": _usage["calls"], "ceiling": MONTHLY_CEILING})
        if self.limited():
            return self.send(429, {"error": "slow down"})
        if u.path == "/v1/sample":
            try:
                mints = cached(("sample",), sample_mints)
            except (urllib.error.URLError, TimeoutError, RuntimeError, KeyError) as e:
                return self.send(502, {"error": str(e)[:120]})
            return self.send(200, {"mints": mints, "source": "Coingecko trending pools on Solana, plus SKR, BONK and WIF",
                                   "attribution": ATTRIBUTION})
        if u.path == "/v1/records":
            return self.send(200, {"records": records(), "attribution": ATTRIBUTION})
        if u.path == "/v1/check":
            mints = [m for m in (q.get("mints", [""])[0]).split(",") if m][:20]
            if not mints or not all(MINT.match(m) for m in mints):
                return self.send(400, {"error": "mints must be base58 addresses, at most 20"})
            results = []
            for m in mints:
                try:
                    results.append(cached(("check", m), lambda m=m: check_token(m)))
                except urllib.error.HTTPError as e:
                    results.append({"mint": m, "error": f"coingecko {e.code}"})
                except (urllib.error.URLError, TimeoutError, RuntimeError, KeyError) as e:
                    results.append({"mint": m, "error": str(e)[:120]})
            return self.send(200, {"tokens": results, "attribution": ATTRIBUTION, "at": int(time.time())})
        return self.send(404, {"error": "not found"})

    def log_message(self, fmt, *args):
        sys.stderr.write("%s %s\n" % (time.strftime("%H:%M:%S"), fmt % args))


def main():
    if not KEY:
        sys.exit("CG_KEY is not set")
    port = int(os.environ.get("PORT", "8787"))
    ThreadingHTTPServer((os.environ.get("BIND", "127.0.0.1"), port), Handler).serve_forever()


if __name__ == "__main__":
    main()
