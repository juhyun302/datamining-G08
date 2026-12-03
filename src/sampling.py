"""Reservoir sampling (Algorithm R) - keep k uniformly chosen events of a stream.

Lecture (DM_14 Stream Mining, sampling part): the first k items fill the
reservoir; the n-th item (n > k) is kept with probability k/n and replaces one
of the k stored items chosen uniformly. After n >= k items every occurrence has
probability k/n of being in the reservoir; when n < k, all items are retained.

Two versions that give the same sample when they use the same random numbers:
  ReservoirSampler     : item by item (what a real stream processor would do)
  reservoir_indices_np : numpy version used in the experiment (fast)
"""
import numpy as np


class ReservoirSampler:
    def __init__(self, k, rng):
        self.k = k
        self.rng = rng
        self.n = 0
        self.items = []

    def add(self, x, j=None):
        """j: optional pre-drawn slot in [0, n) so tests can share random numbers."""
        self.n += 1
        if self.n <= self.k:
            self.items.append(x)
            return
        if j is None:
            j = int(self.rng.integers(0, self.n))
        if j < self.k:  # happens with probability k/n; slot j is uniform in [0, k)
            self.items[j] = x


def draw_slots(n, k, rng):
    """Slot draw for every stream position (0-based); entries for i < k are unused."""
    return rng.integers(0, np.arange(1, n + 1, dtype=np.int64))


def reservoir_indices_np(n, k, rng, slots=None):
    """Stream positions held in the reservoir after n items (same law as Algorithm R)."""
    if k >= n:
        return np.arange(n)
    if slots is None:
        slots = draw_slots(n, k, rng)
    res = np.arange(k)                              # the first k items fill the slots
    pos = np.nonzero(slots[k:] < k)[0] + k          # items that replace a slot
    res[slots[pos]] = pos                           # repeated slot: the latest item wins
    return res
