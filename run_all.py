"""Reproduce every table and figure: python run_all.py

Steps: preprocess -> tests -> sampling -> Bloom -> Flajolet-Martin -> AMS -> decaying window.
Needs the GH Archive hour files in data/raw/ (see README, "Data").
"""
import subprocess
import sys
import time

STEPS = [
    ["src/preprocess.py"],
    ["tests/test_sketches.py"],
    ["tests/test_sampling.py"],
    ["tests/test_lecture_examples.py"],
    ["src/exp_sampling.py"],
    ["src/exp_bloom.py"],
    ["src/exp_fm.py"],
    ["src/exp_ams.py"],
    ["src/exp_trending.py"],
]

if __name__ == "__main__":
    for step in STEPS:
        t = time.time()
        print(f"\n=== {' '.join(step)} ===", flush=True)
        subprocess.run([sys.executable] + step, check=True)
        print(f"--- done in {time.time() - t:.0f}s", flush=True)
