"""Independent answer checks from DM_14-Stream Mining, PDF pp. 23-24, 37-38.

Run: python tests/test_lecture_examples.py
The Bloom example supplies the lecture's hash positions instead of our hashes.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import sampling as sp  # noqa: E402
import sketches as sk  # noqa: E402


def test_reservoir_lecture_example():
    # The lecture draws 2,5,1,3,6 in 1-based indexing for arrivals D,...,H.
    # ReservoirSampler uses 0-based indexing.
    draws = np.array([0, 0, 0, 1, 4, 0, 2, 5])
    reservoir = sp.ReservoirSampler(3, None)
    states = []
    for i, item in enumerate("ABCDEFGH"):
        reservoir.add(item, int(draws[i]))
        states.append("".join(reservoir.items))
    assert states == ["A", "AB", "ABC", "ADC", "ADC", "FDC", "FDG", "FDG"]
    indices = sp.reservoir_indices_np(8, 3, None, draws)
    assert "".join("ABCDEFGH"[i] for i in indices) == "FDG"


def test_bloom_lecture_example():
    positions = {"A": [1, 4], "B": [4, 7], "C": [2, 7],
                 "D": [1, 7], "E": [2, 8], "F": [0, 4]}

    class LectureBloom(sk.BloomFilter):
        def _positions(self, item):
            return positions[item]

    bloom = LectureBloom(10, 2)
    for item in "ABC":
        bloom.add(item)
    bits = [(bloom.bits[i >> 3] >> (i & 7)) & 1 for i in range(10)]
    assert bits == [0, 1, 1, 0, 1, 0, 0, 1, 0, 0]
    answers = {item: bloom.contains(item) for item in "CDEAF"}
    assert answers == {"C": True, "D": True, "E": False, "A": True, "F": False}
    assert [item for item in "CDEAF" if answers[item] and item not in "ABC"] == ["D"]
    assert all(bloom.contains(item) for item in "ABC")


if __name__ == "__main__":
    for test in [test_reservoir_lecture_example, test_bloom_lecture_example]:
        test()
        print("ok", test.__name__)
