"""Collect a frozen sample of Solana pools old enough that their outcome is known.

Stage 1 lists pools created 30 to 44 days before the freeze date through megafilter.
Stage 2 reads each pool's hourly candles and keeps pools that traded materially.
Stage 3 reads 15 minute candles for the kept pools over their first ten days.
Every response is cached under study/data, so a rerun resumes and never re-spends a call.

    CG_KEY=... python3 -I study/collect.py [--days 30-44] [--pages 10]
"""
import argparse
import calendar
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE = "https://pro-api.coingecko.com/api/v3"
HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
MIN_INTERVAL = 0.2  # five calls a second, 300 a minute, under the key's 500
PEAK_HOUR_USD = 20_000  # a pool counts as traded when one hour reached this volume
_last = [0.0]
calls = {"made": 0, "cached": 0, "failed": 0}


def get(path, cache: Path, **params):
    if cache.exists():
        calls["cached"] += 1
        return json.loads(cache.read_text())
    url = BASE + path + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"x-cg-pro-api-key": os.environ["CG_KEY"], "accept": "application/json"})
    for attempt in range(4):
        wait = MIN_INTERVAL - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                body = json.load(r)
            calls["made"] += 1
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_text(json.dumps(body))
            return body
        except urllib.error.HTTPError as e:
            if e.code == 429 or e.code >= 500:
                time.sleep(5 * (attempt + 1))
                continue
            calls["failed"] += 1
            cache.parent.mkdir(parents=True, exist_ok=True)
            # A 4xx is a stable answer about this pool; cache it so a rerun does not ask again.
            cache.write_text(json.dumps({"error": e.code}))
            return {"error": e.code}
        except (urllib.error.URLError, TimeoutError):
            time.sleep(5 * (attempt + 1))
    calls["failed"] += 1
    return {"error": "unreachable"}


def candles(body):
    try:
        return body["data"]["attributes"]["ohlcv_list"]
    except (KeyError, TypeError):
        return []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", default="30-44")
    ap.add_argument("--pages", type=int, default=10)
    a = ap.parse_args()
    lo, hi = (int(x) for x in a.days.split("-"))
    freeze = DATA / "freeze.json"
    if not freeze.exists():
        DATA.mkdir(parents=True, exist_ok=True)
        freeze.write_text(json.dumps({"frozen_at": int(time.time()), "days": a.days, "pages": a.pages}))
    meta = json.loads(freeze.read_text())

    pools = {}
    for day in range(lo, hi + 1):
        for page in range(1, a.pages + 1):
            body = get("/onchain/pools/megafilter", DATA / "list" / f"d{day}-p{page}.json",
                       networks="solana", sort="pool_created_at_desc",
                       pool_created_hour_min=24 * day, pool_created_hour_max=24 * (day + 1), page=page)
            rows = body.get("data") or []
            for p in rows:
                pools[p["attributes"]["address"]] = p
            if len(rows) < 20:
                break
    print(f"listed {len(pools)} pools", file=sys.stderr)

    kept = []
    for i, (addr, p) in enumerate(pools.items()):
        body = get(f"/onchain/networks/solana/pools/{addr}/ohlcv/hour", DATA / "hour" / f"{addr}.json",
                   limit=1000, currency="usd", before_timestamp=meta["frozen_at"])
        rows = candles(body)
        if rows and max(r[5] for r in rows) >= PEAK_HOUR_USD:
            kept.append(addr)
        if i % 200 == 0:
            print(f"hourly {i}/{len(pools)} kept {len(kept)} calls {calls}", file=sys.stderr)
    print(f"traded pools {len(kept)}", file=sys.stderr)

    for i, addr in enumerate(kept):
        created = calendar.timegm(time.strptime(pools[addr]["attributes"]["pool_created_at"], "%Y-%m-%dT%H:%M:%SZ"))
        end = min(created + 10 * 86400, meta["frozen_at"])
        get(f"/onchain/networks/solana/pools/{addr}/ohlcv/minute", DATA / "m15" / f"{addr}.json",
            aggregate=15, limit=1000, currency="usd", before_timestamp=end)
        if i % 100 == 0:
            print(f"15m {i}/{len(kept)} calls {calls}", file=sys.stderr)

    (DATA / "sample.json").write_text(json.dumps({"freeze": meta, "listed": len(pools), "kept": kept,
                                                  "pools": {a: pools[a] for a in kept}}))
    print(json.dumps({"listed": len(pools), "kept": len(kept), "calls": calls}))


if __name__ == "__main__":
    main()
