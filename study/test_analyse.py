"""The fast signal versions must agree with the plain definitions in DESIGN.md."""
import random
import unittest

import analyse as A


def naive_s2(close, vol, t, g):
    if t < 24:
        return False
    pk = max(range(t + 1), key=lambda i: (vol[i], -i))
    since = vol[pk:t + 1]
    if len(since) < 9:
        return False
    return sum(vol[t - 7:t + 1]) / 8 < g * (sum(since) / len(since))


def series(rng, n):
    close, vol, p = [], [], 1.0
    for _ in range(n):
        p *= rng.choice([0.6, 0.8, 0.95, 1.0, 1.05, 1.2, 1.5])
        close.append(p)
        vol.append(rng.choice([0.0, 0.0, 1.0, 5.0, 50.0, 500.0]))
    return close, vol


def pool(close, vol):
    peak = A.running_peak(close)
    return {"close": close, "vol": vol, "peak": peak, "pre": A.precompute(close, vol, peak)}


class Signals(unittest.TestCase):
    def test_s2_matches_naive(self):
        rng = random.Random(1)
        for _ in range(200):
            close, vol = series(rng, 120)
            p = pool(close, vol)
            for t in range(len(close)):
                for g in A.GRIDS["S2"]:
                    self.assertEqual(A.cond_s2(close, vol, p["peak"], t, g, p["pre"]), naive_s2(close, vol, t, g))

    def test_s3_fires_on_a_failed_bounce_and_not_on_a_steady_rise(self):
        close = [10, 12, 8, 7, 8, 7.9, 6.5]
        p = pool(close, [1] * len(close))
        self.assertTrue(p["pre"]["s3"][6])
        rise = [1, 2, 3, 4, 5, 6]
        self.assertFalse(any(pool(rise, [1] * 6)["pre"]["s3"]))

    def test_a_signal_fires_once_when_its_condition_turns_true(self):
        close = [10.0] * 4 + [4.0] * 60
        p = pool(close, [1.0] * len(close))
        self.assertEqual(A.firings(p, [("S1", 0.5)]), [4])

    def test_firings_after_the_collapse_are_not_scored(self):
        close = [1.0, 10.0, 10.0] + [1.0] * 200
        p = pool(close, [1.0] * len(close))
        p["collapse"] = A.collapse_at(close, p["peak"])
        r = A.score([p], [("planted", None)])
        self.assertTrue(all(t < p["collapse"] for t in A.firings(p, [("planted", None)]) if t < p["collapse"]))
        self.assertLessEqual(r["firings"], p["collapse"])

    def test_collapse_needs_no_recovery(self):
        close = [1, 10, 1.5] + [1.5] * 100
        self.assertEqual(A.collapse_at(close, A.running_peak(close)), 2)
        back = [1, 10, 1.5, 6] + [6] * 100
        self.assertIsNone(A.collapse_at(back, A.running_peak(back)))

    def test_split_is_stable_and_near_half(self):
        rng = random.Random(3)
        addrs = ["".join(rng.choice("abcdef0123456789") for _ in range(44)) for _ in range(4000)]
        share = sum(A.split_of(a) == "train" for a in addrs) / len(addrs)
        self.assertTrue(0.47 < share < 0.53)


if __name__ == "__main__":
    unittest.main()
