"""Checks of reservoir sampling: streaming vs numpy version, and uniformity.

Run: python tests/test_sampling.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import sampling as sp  # noqa: E402


def test_fast_matches_streaming():
    n, k = 5000, 50
    slots = sp.draw_slots(n, k, np.random.default_rng(1))
    r = sp.ReservoirSampler(k, None)
    for i in range(n):
        r.add(i, int(slots[i]))
    fast = sp.reservoir_indices_np(n, k, None, slots)
    assert list(fast) == r.items


def test_uniform_inclusion():
    # every position should be kept with probability k/n
    n, k, trials = 200, 20, 20000
    rng = np.random.default_rng(2)
    hit = np.zeros(n)
    for _ in range(trials):
        hit[sp.reservoir_indices_np(n, k, rng)] += 1
    p = hit / trials
    assert abs(p.mean() - k / n) < 1e-9
    assert np.abs(p - k / n).max() < 5 * np.sqrt(k / n * (1 - k / n) / trials)


def test_small_stream():
    assert list(sp.reservoir_indices_np(5, 10, np.random.default_rng(0))) == [0, 1, 2, 3, 4]


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
