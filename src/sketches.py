"""Stream-mining algorithms from SCE331 (Mining Data Streams), written from scratch.

Bloom filter, Flajolet-Martin and the decaying window have a streaming class that
processes one item at a time. Bloom filter and Flajolet-Martin also have a
vectorised numpy function that produces exactly the same answers much faster;
the experiments use those for large parameter sweeps, and tests/test_sketches.py
checks that both give identical results. AMS is implemented in its offline form
(stream length known), see ams_offline.

Items are 64-bit integer hashes of the original strings (see preprocess.py).

Contents
  hash family ........ splitmix64-based family h_j(x)
  ExactSet ........... baseline: exact membership with a hash table
  BloomFilter ........ approximate membership (k=1 is the single-hash bit array baseline)
  FlajoletMartin ..... distinct-count estimation
  ams_offline ........ AMS second frequency moment (surprise number) estimation
  DecayingWindow ..... exponentially decaying window for recently popular items
"""
import math

import numpy as np

MASK64 = (1 << 64) - 1

# ----------------------------------------------------------------------------
# Hash family
# ----------------------------------------------------------------------------
# h_j(x) = splitmix64(x XOR seed_j). splitmix64 is a well-mixed 64-bit bijection,
# so different seeds give (practically) independent hash functions.


def _splitmix64_int(z):
    z = (z + 0x9E3779B97F4A7C15) & MASK64
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK64
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK64
    return z ^ (z >> 31)


def _splitmix64_np(z):
    z = z.astype(np.uint64, copy=True)
    with np.errstate(over="ignore"):
        z += np.uint64(0x9E3779B97F4A7C15)
        z ^= z >> np.uint64(30)
        z *= np.uint64(0xBF58476D1CE4E5B9)
        z ^= z >> np.uint64(27)
        z *= np.uint64(0x94D049BB133111EB)
        z ^= z >> np.uint64(31)
    return z


def make_seeds(n, seed=0):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 2**63, size=n, dtype=np.int64).astype(np.uint64)


def hash_int(x, s):
    """One hash value for one integer item (pure Python)."""
    return _splitmix64_int((int(x) ^ int(s)) & MASK64)


def hash_np(x, s):
    """Hash values for an array of items with one seed (numpy, vectorised)."""
    return _splitmix64_np(np.asarray(x, dtype=np.uint64) ^ np.uint64(s))


def trailing_zeros_int(v, width=64):
    if v == 0:
        return width
    return (v & -v).bit_length() - 1


def trailing_zeros_np(v):
    v = np.asarray(v, dtype=np.uint64)
    out = np.zeros(v.shape, dtype=np.int64)
    zero = v == 0
    low = v & (~v + np.uint64(1))  # lowest set bit
    # log2 of a power of two via float64 is exact for 2^0 .. 2^63
    out[~zero] = np.log2(low[~zero].astype(np.float64)).astype(np.int64)
    out[zero] = 64
    return out


# ----------------------------------------------------------------------------
# Membership: exact baseline and Bloom filter
# ----------------------------------------------------------------------------
class ExactSet:
    """Baseline: remember every item exactly (Python hash table)."""

    def __init__(self):
        self.s = set()

    def contains(self, x):
        return x in self.s

    def add(self, x):
        self.s.add(x)


class BloomFilter:
    """Bloom filter with m bits and k hash functions.

    contains(x) == False  -> x was definitely never added.
    contains(x) == True   -> x was probably added (false positives possible).
    k = 1 is the lecture's single-hash bit-array filter, used as a baseline.
    """

    def __init__(self, m_bits, k, seed=0):
        self.m = int(m_bits)
        self.k = int(k)
        self.seeds = [int(s) for s in make_seeds(k, seed)]
        self.bits = bytearray((self.m + 7) // 8)

    def _positions(self, x):
        return [hash_int(x, s) % self.m for s in self.seeds]

    def add(self, x):
        for p in self._positions(x):
            self.bits[p >> 3] |= 1 << (p & 7)

    def contains(self, x):
        for p in self._positions(x):
            if not (self.bits[p >> 3] >> (p & 7)) & 1:
                return False
        return True

    def memory_bytes(self):
        return len(self.bits)


def bloom_theoretical_fpr(n_inserted, m_bits, k):
    """(1 - e^{-kn/m})^k, the standard Bloom filter false-positive rate."""
    return (1.0 - np.exp(-k * np.asarray(n_inserted, dtype=np.float64) / m_bits)) ** k


def bloom_seen_before_fast(first_idx_of_item, item_hash, m_bits, k, seed=0):
    """Vectorised 'have I seen this item before?' experiment.

    first_idx_of_item[i] : stream position where distinct item i first appears
    item_hash[i]         : its 64-bit hash
    Returns a boolean array: True where the Bloom filter wrongly says the item
    was seen before at its first appearance (a false positive).

    Equivalent to running BloomFilter over the stream with
    'answer = contains(x); add(x)' at every event: a bit becomes 1 at the first
    appearance of the first item that hashes to it, and repeated items never
    change any bit, so item i is a false positive exactly when all its k bits
    were already set by items that appeared earlier.
    """
    seeds = make_seeds(k, seed)
    n = len(item_hash)
    first_set = np.full(m_bits, np.iinfo(np.int64).max, dtype=np.int64)
    pos = np.empty((k, n), dtype=np.int64)
    for j, s in enumerate(seeds):
        pos[j] = (hash_np(item_hash, s) % np.uint64(m_bits)).astype(np.int64)
        np.minimum.at(first_set, pos[j], first_idx_of_item)
    fp = np.ones(n, dtype=bool)
    for j in range(k):
        fp &= first_set[pos[j]] < first_idx_of_item
    return fp


# ----------------------------------------------------------------------------
# Distinct counting: Flajolet-Martin
# ----------------------------------------------------------------------------
# For R = longest run of trailing zeros, E[R] ~ log2(n) + log2(1/(2*alpha)), with
# alpha = 0.39701 from the LogLog analysis (Durand & Flajolet, 2003). So averaging
# R (i.e. the geometric mean of the 2^R estimates) and multiplying by 2*alpha
# gives an approximately unbiased estimate.
GEO_CONST = 2 * 0.39701


def geometric_estimate(R):
    return GEO_CONST * 2.0 ** float(np.mean(R))


def fm_combine(est, group_size):
    """Lecture rule for Flajolet-Martin: split the estimates into small groups,
    take the median of each group, then the average of those medians.
    Estimates left over after the last full group are not used."""
    est = np.asarray(est, dtype=np.float64)
    g = max(1, int(group_size))
    n_groups = len(est) // g
    if n_groups == 0:
        return float(np.median(est))
    medians = np.median(est[: n_groups * g].reshape(n_groups, g), axis=1)
    return float(medians.mean())


class FlajoletMartin:
    """Keep, for each hash function, the longest run of trailing zeros R seen.
    The estimate for one hash function is 2^R; several are combined with
    fm_combine (group medians -> average)."""

    def __init__(self, num_hashes=64, group_size=8, seed=0):
        self.seeds = [int(s) for s in make_seeds(num_hashes, seed)]
        self.R = [0] * num_hashes
        self.group_size = group_size

    def add(self, x):
        for j, s in enumerate(self.seeds):
            r = trailing_zeros_int(hash_int(x, s))
            if r > self.R[j]:
                self.R[j] = r

    def estimate(self, method="lecture"):
        """lecture: median inside each group, then average of the medians.
        geometric: 0.794 * 2^(mean R), an extension that is not in the lecture."""
        if method == "geometric":
            return geometric_estimate(self.R)
        return fm_combine([2.0 ** r for r in self.R], self.group_size)


def fm_max_zeros_fast(item_hash, num_hashes, seed=0):
    """R_j for every hash function over a set of distinct items (numpy).
    Because R is a running maximum, the result does not depend on the order or
    on repeats, so this equals FlajoletMartin after any stream of these items."""
    seeds = make_seeds(num_hashes, seed)
    item_hash = np.asarray(item_hash, dtype=np.uint64)
    if len(item_hash) == 0:
        return np.zeros(num_hashes, dtype=np.int64)
    return np.array([trailing_zeros_np(hash_np(item_hash, s)).max() for s in seeds])


# ----------------------------------------------------------------------------
# Second moment: AMS
# ----------------------------------------------------------------------------
def ams_combine(est, group_size):
    """Lecture rule for AMS: average inside groups, then take the median of the
    group averages."""
    est = np.asarray(est, dtype=np.float64)
    g = max(1, int(group_size))
    n_groups = len(est) // g
    if n_groups == 0:
        return float(np.mean(est))
    means = est[: n_groups * g].reshape(n_groups, g).mean(axis=1)
    return float(np.median(means))


def ams_offline(inv, total, rank, num_vars, group_size, rng):
    """AMS estimate of F2 = sum_i m_i^2 when the stream length n is known.

    Each of num_vars variables starts at a position t drawn uniformly from the
    stream; c is the number of occurrences of that item from t to the end, and
    one variable estimates n * (2c - 1).

    inv[t]   : index of the item at position t
    total[i] : occurrences of item i in the whole stream
    rank[t]  : occurrences of the item at t before position t
    c is derived as total - rank. This is a shortcut for running experiments;
    it holds the whole stream in memory, unlike the 16 * num_vars bytes that the
    algorithm itself would keep.
    """
    n = len(inv)
    pos = rng.integers(0, n, size=num_vars)
    count_from = total[inv[pos]] - rank[pos]
    return ams_combine(n * (2.0 * count_from - 1), group_size)


def occurrence_rank_all(inv):
    """For every position t: how many earlier positions hold the same item."""
    order = np.argsort(inv, kind="stable")
    sorted_inv = inv[order]
    starts = np.r_[0, np.flatnonzero(np.diff(sorted_inv)) + 1]
    group_start = np.repeat(starts, np.diff(np.r_[starts, len(inv)]))
    rank_sorted = np.arange(len(inv)) - group_start
    rank = np.empty(len(inv), dtype=np.int64)
    rank[order] = rank_sorted
    return rank


# ----------------------------------------------------------------------------
# Exponentially decaying window
# ----------------------------------------------------------------------------
class DecayingWindow:
    """score_x = sum over past occurrences of x of (1-c)^(age in events).

    On each new item every score is multiplied by (1-c) and the new item's score
    gets +1. Scores are stored lazily (value + time of last update) so an update
    costs O(1). Every `prune_every` items, items whose score fell below
    `threshold` are dropped, which bounds memory (lecture: drop below 1/2).
    threshold = 0 keeps everything (exact decayed scores, used as ground truth).
    """

    def __init__(self, c=1e-3, threshold=0.5, prune_every=1000):
        self.c = c
        self.log_keep = math.log1p(-c)
        self.threshold = threshold
        self.prune_every = prune_every
        self.t = 0
        self.score = {}  # item -> (score at last update, t of last update)
        self.peak_size = 0

    def _decayed(self, s, t_last):
        return s * math.exp(self.log_keep * (self.t - t_last))

    def add(self, x):
        self.t += 1
        s, tl = self.score.get(x, (0.0, self.t))
        self.score[x] = (self._decayed(s, tl) + 1.0, self.t)
        if self.threshold > 0 and self.t % self.prune_every == 0:
            self.prune()
        if len(self.score) > self.peak_size:
            self.peak_size = len(self.score)

    def prune(self):
        dead = [x for x, (s, tl) in self.score.items() if self._decayed(s, tl) < self.threshold]
        for x in dead:
            del self.score[x]

    def top(self, n=10):
        cur = [(self._decayed(s, tl), x) for x, (s, tl) in self.score.items()]
        cur.sort(reverse=True)
        return [(x, s) for s, x in cur[:n]]

    def memory_items(self):
        return len(self.score)
