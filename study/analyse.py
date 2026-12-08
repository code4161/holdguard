"""Measure collapse alerts on the frozen sample, exactly as study/DESIGN.md fixes them.

    python3 -I study/analyse.py train        # choose thresholds on train only
    python3 -I study/analyse.py test         # read test once, with the thresholds written in thresholds.json
"""
import hashlib
import json
import random
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
BAR = 900
DAY_BARS = 96
COOLDOWN = 16
SCORE_WINDOW = 96


def split_of(addr):
    return "train" if hashlib.sha256(addr.encode()).hexdigest()[0] in "01234567" else "test"


def grid(rows):
    """Regular 15 minute closes and volumes from sparse candles, first candle on."""
    rows = sorted(rows, key=lambda r: r[0])
    t0 = rows[0][0] - rows[0][0] % BAR
    by = {r[0] - r[0] % BAR: r for r in rows}
    n = min((rows[-1][0] - t0) // BAR + 1, 10 * DAY_BARS)
    close, vol, last = [], [], rows[0][4]
    for i in range(n):
        r = by.get(t0 + i * BAR)
        if r:
            last = r[4]
        close.append(last)
        vol.append(r[5] if r else 0.0)
    return close, vol


def running_peak(close):
    out, p = [], 0.0
    for c in close:
        p = max(p, c)
        out.append(p)
    return out


def collapse_at(close, peak):
    for c in range(len(close)):
        if close[c] <= 0.2 * peak[c] and max(close[c + 1:c + 1 + DAY_BARS] or [0.0]) <= 0.5 * peak[c]:
            return c
    return None


def cond_baseline(close, vol, peak, t, p, pre=None):
    return t >= 4 and close[t] <= 0.8 * close[t - 4]


def cond_s1(close, vol, peak, t, f, pre=None):
    return close[t] <= f * peak[t]


def cond_s2(close, vol, peak, t, g, pre=None):
    # Volume of the last 2 hours below g times the mean bar volume since the peak-volume bar.
    if t < 24:
        return False
    pk, cum = pre["vpk"][t], pre["cum"]
    n = t - pk + 1
    if n < 9:
        return False
    mean_since = (cum[t + 1] - cum[pk]) / n
    return (cum[t + 1] - cum[t - 7]) / 8 < g * mean_since


def cond_s3(close, vol, peak, t, _, pre=None):
    return pre["s3"][t]


def s3_series(close, peak):
    """Failed bounce: 30% below peak, a 10% bounce off the low since the peak, then a close below that low."""
    out, pk, low, bounced = [False] * len(close), 0, None, False
    for t in range(len(close)):
        if close[t] >= close[pk]:
            pk, low, bounced = t, None, False
            continue
        if low is not None and low <= 0.7 * peak[t] and bounced and close[t] < low:
            out[t] = True
        if low is None or close[t] < low:
            low, bounced = close[t], False
        elif close[t] >= 1.1 * low:
            bounced = True
    return out


def precompute(close, vol, peak):
    """Series the fast signals read: volume prefix sums, running peak-volume bar, failed-bounce flags."""
    cum, vpk, best = [0.0], [], 0
    for i, v in enumerate(vol):
        cum.append(cum[-1] + v)
        if v > vol[best]:
            best = i
        vpk.append(best)
    return {"cum": cum, "vpk": vpk, "s3": s3_series(close, peak)}


def always(close, vol, peak, t, _, pre=None):
    # Planted control: true on every third bar, so it fires often and must fail the false alarm test.
    return t % 3 == 0


CONDS = {"baseline": cond_baseline, "S1": cond_s1, "S2": cond_s2, "S3": cond_s3, "planted": always}
GRIDS = {"baseline": [None], "S1": [0.5, 0.6, 0.7, 0.75, 0.8, 0.85], "S2": [0.05, 0.1, 0.2, 0.3], "S3": [None]}


def firings(pool, sig):
    """sig is a list of (name, param); the signal fires when every part holds, then cools down."""
    close, vol, peak = pool["close"], pool["vol"], pool["peak"]
    out, until, prev = [], -1, False
    for t in range(len(close)):
        now = all(CONDS[n](close, vol, peak, t, p, pool["pre"]) for n, p in sig)
        # Amendment 1: an alert is the moment the condition turns true, not every bar it stays true.
        if now and not prev and t > until:
            out.append(t)
            until = t + COOLDOWN
        prev = now
    return out


def score(pools, sig):
    caught, leads, kept, fire_n, false_n, surv_false = 0, [], [], 0, 0, []
    per_pool = []
    for pool in pools:
        c = pool["collapse"]
        # Amendment 1: a firing at or after the collapse is about a dead token and is not scored.
        f = [t for t in firings(pool, sig) if c is None or t < c]
        fire_n += len(f)
        false_here = [t for t in f if c is None or not (t < c <= t + SCORE_WINDOW)]
        false_n += len(false_here)
        hit = 0
        if c is not None:
            scored = [t for t in f if c - SCORE_WINDOW <= t < c]
            if scored and pool["close"][scored[0]] >= 0.4 * pool["peak"][scored[0]]:
                t = scored[0]
                hit = 1
                caught += 1
                leads.append((c - t) * BAR / 60)
                kept.append(pool["close"][t] / pool["close"][c])
        else:
            surv_false.append(len(false_here))
        per_pool.append(hit if c is not None else None)
    n_col = sum(1 for p in pools if p["collapse"] is not None)
    return {
        "collapsed": n_col, "survivors": len(pools) - n_col,
        "catch_rate": caught / n_col if n_col else 0.0,
        "median_lead_min": statistics.median(leads) if leads else None,
        "median_kept_x": statistics.median(kept) if kept else None,
        "false_share": false_n / fire_n if fire_n else 0.0,
        "false_per_survivor": statistics.mean(surv_false) if surv_false else 0.0,
        "firings": fire_n, "per_pool": per_pool,
    }


def load(which):
    sample = json.loads((DATA / "sample.json").read_text())
    pools = []
    for addr in sample["kept"]:
        if split_of(addr) != which:
            continue
        body = json.loads((DATA / "m15" / f"{addr}.json").read_text())
        rows = (body.get("data") or {}).get("attributes", {}).get("ohlcv_list") or []
        if len(rows) < 2:
            continue
        close, vol = grid(rows)
        peak = running_peak(close)
        pools.append({"addr": addr, "close": close, "vol": vol, "peak": peak, "pre": precompute(close, vol, peak),
                      "collapse": collapse_at(close, peak)})
    return sample, pools


def public(r):
    return {k: v for k, v in r.items() if k != "per_pool"}


def train():
    sample, pools = load("train")
    base = score(pools, [("baseline", None)])
    chosen, table = {}, {}
    for name in ("S1", "S2", "S3"):
        best = None
        for p in GRIDS[name]:
            r = score(pools, [(name, p)])
            table[f"{name}={p}"] = public(r)
            if r["false_share"] <= base["false_share"] and (best is None or r["catch_rate"] > best[1]["catch_rate"]):
                best = (p, r)
        # Only a signal that qualified is recorded; S3 qualifies with param None, so presence is the test.
        if best:
            chosen[name] = best[0]
    pairs = {}
    for a, b in (("S1", "S2"), ("S1", "S3"), ("S2", "S3")):
        if a not in chosen or b not in chosen:
            continue
        pa, pb = chosen[a], chosen[b]
        pairs[f"{a}+{b}"] = [[a, pa], [b, pb]]
        table[f"{a}+{b}"] = public(score(pools, [(a, pa), (b, pb)]))
    planted = public(score(pools, [("planted", None)]))
    assert planted["false_share"] > base["false_share"], "planted always-on signal did not fail: scorer is broken"
    out = {"pools": len(pools), "baseline": public(base), "planted_always_on": planted, "grid": table, "chosen": chosen, "pairs": pairs,
           "freeze": sample["freeze"]}
    (HERE / "thresholds.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


def test():
    th = json.loads((HERE / "thresholds.json").read_text())
    if (HERE / "test-result.json").exists():
        sys.exit("test was already read once; see test-result.json")
    sample, pools = load("test")
    sigs = {"baseline": [("baseline", None)]}
    for name, p in th["chosen"].items():
        sigs[name] = [(name, p)]
    for k, v in th["pairs"].items():
        sigs[k] = [tuple(x) for x in v]
    res = {k: score(pools, s) for k, s in sigs.items()}
    rng = random.Random(7)
    col = [i for i, p in enumerate(pools) if p["collapse"] is not None]
    out = {"pools": len(pools), "signals": {}}
    for k, r in res.items():
        diff = []
        for _ in range(2000):
            idx = [rng.choice(col) for _ in col]
            a = sum(r["per_pool"][i] for i in idx) / len(idx)
            b = sum(res["baseline"]["per_pool"][i] for i in idx) / len(idx)
            diff.append(a - b)
        diff.sort()
        lo, hi = diff[49], diff[1949]
        passes = k != "baseline" and lo > 0 and r["false_share"] <= res["baseline"]["false_share"]
        out["signals"][k] = {**public(r), "catch_minus_baseline_ci95": [lo, hi], "passes": passes}
    (HERE / "test-result.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


LABELS = {
    "baseline": ("Fell 20% within an hour", [["baseline", None]]),
    "S1": ("Half its 10-day peak lost", None),
    "S3": ("Failed bounce after a 30% drop", None),
}


def records():
    """The app's alert records: held-out test figures only, never train."""
    th = json.loads((HERE / "thresholds.json").read_text())
    tr = json.loads((HERE / "test-result.json").read_text())
    out = {"source": "study/test-result.json, held-out pools", "pools": tr["pools"], "signals": {}}
    for name, (label, parts) in LABELS.items():
        if name not in tr["signals"]:
            continue
        r = tr["signals"][name]
        out["signals"][name] = {
            "label": label,
            "parts": parts or [[name, th["chosen"][name]]],
            "record": {k: r[k] for k in ("catch_rate", "median_lead_min", "median_kept_x", "false_share",
                                         "false_per_survivor", "collapsed", "survivors", "passes")},
        }
    (HERE / "records.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    {"train": train, "test": test, "records": records}[sys.argv[1]]()
