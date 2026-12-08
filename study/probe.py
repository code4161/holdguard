"""Feasibility probe: can Coingecko return history for Solana pools that later died?"""
import json, os, sys, time, urllib.request, urllib.parse

BASE = "https://pro-api.coingecko.com/api/v3"
KEY = os.environ["CG_KEY"]


def get(path, **params):
    url = BASE + path + ("?" + urllib.parse.urlencode(params) if params else "")
    req = urllib.request.Request(url, headers={"x-cg-pro-api-key": KEY, "accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:300]


def show(label, status, body, n=600):
    print(f"\n== {label}: HTTP {status}")
    print(json.dumps(body)[:n] if not isinstance(body, str) else body)


# 1. Megafilter: oldest-first sort options and whether dead pools appear.
s, b = get("/onchain/pools/megafilter", networks="solana", sort="pool_created_at_desc", page=1)
show("megafilter newest", s, b, 400)
pools = b.get("data", []) if isinstance(b, dict) else []
print("pools returned", len(pools))

# 2. Pools created about 40 days ago with low liquidity: dead-pool candidates.
s, b = get("/onchain/pools/megafilter", networks="solana", sort="pool_created_at_desc",
           pool_created_hour_min=24 * 35, pool_created_hour_max=24 * 45, reserve_in_usd_max=500, page=1)
show("megafilter 35-45d old, reserve < $500", s, b, 400)
dead = b.get("data", []) if isinstance(b, dict) else []
print("dead candidates", len(dead))
if dead:
    p = dead[0]
    addr = p["attributes"]["address"]
    print("sample", addr, {k: p["attributes"].get(k) for k in ("name", "pool_created_at", "reserve_in_usd")})
    time.sleep(0.3)
    s, b = get(f"/onchain/networks/solana/pools/{addr}/ohlcv/hour", limit=1000)
    ohlcv = b.get("data", {}).get("attributes", {}).get("ohlcv_list", []) if isinstance(b, dict) else []
    show("dead pool hourly OHLCV", s, {"rows": len(ohlcv), "first": ohlcv[-1:] , "last": ohlcv[:1]}, 400)
    s, b = get(f"/onchain/networks/solana/pools/{addr}/ohlcv/minute", aggregate=5, limit=1000)
    m = b.get("data", {}).get("attributes", {}).get("ohlcv_list", []) if isinstance(b, dict) else []
    show("dead pool 5-minute OHLCV", s, {"rows": len(m)}, 200)
    s, b = get(f"/onchain/networks/solana/pools/{addr}")
    tok = None
    if isinstance(b, dict):
        tok = b["data"]["relationships"]["base_token"]["data"]["id"].split("_", 1)[1]
    print("base token", tok)
    if tok:
        s, b = get(f"/onchain/networks/solana/tokens/{tok}/info")
        show("token info", s, b.get("data", {}).get("attributes", {}) if isinstance(b, dict) else b, 700)
        s, b = get(f"/onchain/networks/solana/tokens/{tok}/holders_chart", days=30)
        show("holders chart 30d", s, b, 400)
        s, b = get(f"/onchain/networks/solana/tokens/{tok}/top_holders")
        show("top holders", s, b, 400)
