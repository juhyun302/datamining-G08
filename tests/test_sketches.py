"""Checks of the sketch implementations (streaming vs fast versions, and
hand-computed examples).

Run: python tests/test_sketches.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import sketches as sk  # noqa: E402


def zipf_stream(n, n_items, a=1.3, seed=0):
    rng = np.random.default_rng(seed)
    ids = (rng.zipf(a, size=n) - 1) % n_items
    item_hash = sk.make_seeds(n_items, seed=123)  # random 64-bit "hashes" per item
    return ids, item_hash


def test_hash_consistency():
    x = sk.make_seeds(1000, 5)
    for s in sk.make_seeds(3, 9):
        a = sk.hash_np(x, s)
        b = np.array([sk.hash_int(int(v), int(s)) for v in x], dtype=np.uint64)
        assert np.array_equal(a, b)
    v = sk.hash_np(x, 1)
    assert np.array_equal(sk.trailing_zeros_np(v), [sk.trailing_zeros_int(int(t)) for t in v])
    assert sk.trailing_zeros_np(np.array([0], dtype=np.uint64))[0] == 64


def test_bloom_fast_matches_streaming():
    ids, h = zipf_stream(20000, 8000)
    first_idx = {}
    for t, i in enumerate(ids):
        first_idx.setdefault(int(i), t)
    items = np.array(sorted(first_idx, key=first_idx.get))
    fi = np.array([first_idx[int(i)] for i in items])
    for m, k in [(4000, 1), (20000, 3), (60000, 5)]:
        fast = sk.bloom_seen_before_fast(fi, h[items], m, k, seed=7)
        bf = sk.BloomFilter(m, k, seed=7)
        slow_fp = {}
        seen = set()
        for i in ids:
            i = int(i)
            ans = bf.contains(int(h[i]))
            if i not in seen:
                slow_fp[i] = ans  # first appearance: True would be a false positive
                seen.add(i)
            bf.add(int(h[i]))
        slow = np.array([slow_fp[int(i)] for i in items])
        assert np.array_equal(fast, slow), (m, k)


def test_fm_fast_matches_streaming():
    ids, h = zipf_stream(5000, 3000, seed=2)
    fm = sk.FlajoletMartin(num_hashes=32, group_size=4, seed=3)
    for i in ids:
        fm.add(int(h[int(i)]))
    R = sk.fm_max_zeros_fast(h[np.unique(ids)], 32, seed=3)
    assert list(R) == fm.R


def test_fm_combine_is_median_then_mean():
    # groups (4, 8, 16), (8, 8, 512), (4, 16, 1024) -> medians 8, 8, 16 -> mean
    est = [4, 8, 16, 8, 8, 512, 4, 16, 1024]
    assert abs(sk.fm_combine(est, 3) - 32 / 3) < 1e-12


def test_ams_matches_lecture_example():
    # lecture practice: stream A B A C B A has F2 = 14, and the estimates over
    # all six start positions average to exactly 14
    inv = np.array([0, 1, 0, 2, 1, 0])
    total = np.bincount(inv)
    rank = sk.occurrence_rank_all(inv)
    est = len(inv) * (2 * (total[inv] - rank) - 1)
    assert list(est) == [30, 18, 18, 6, 6, 6]
    assert est.mean() == 14


def test_ams_unbiased_on_average():
    ids, _ = zipf_stream(30000, 2000, seed=4)
    true_f2 = float((np.bincount(ids) ** 2).sum())
    _, inv, total = np.unique(ids, return_inverse=True, return_counts=True)
    rank = sk.occurrence_rank_all(inv)
    rng = np.random.default_rng(0)
    # one group holding all variables -> plain mean
    ests = [sk.ams_offline(inv, total, rank, 2000, 2000, rng) for _ in range(30)]
    rel = abs(np.mean(ests) - true_f2) / true_f2
    assert rel < 0.1, rel


def test_decaying_window_exact_score():
    dw = sk.DecayingWindow(c=0.1, threshold=0)
    for x in ["a", "b", "a"]:
        dw.add(x)
    top = dict(dw.top(5))
    assert abs(top["a"] - (1 + 0.9 ** 2)) < 1e-12
    assert abs(top["b"] - 0.9) < 1e-12


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
