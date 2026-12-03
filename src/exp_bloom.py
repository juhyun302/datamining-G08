"""Experiment 1 - Bloom filter: "has this developer appeared before?"

Task: for every event, decide whether its actor is appearing for the first
time in the stream. The exact baseline (hash set) answers perfectly but stores
every actor. A Bloom filter uses m bits; its only error is a false positive:
saying "seen before" for a brand-new actor.

Outputs
  results/tables/bloom_sweep.csv      FPR for bits-per-actor x k (+ theory)
  results/tables/bloom_memory.csv     memory and speed vs the exact set
  results/tables/bloom_hourly.csv     FPR over time for selected settings
  results/figures/bloom_fpr_vs_k.png
  results/figures/bloom_fpr_over_time.png
"""
import csv
import os
import sys
import time
import tracemalloc

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import sketches as sk  # noqa: E402
from common import FIG, TAB, Stream, first_appearance, setup_plot  # noqa: E402

BITS_PER_ITEM = [1, 2, 4, 6, 8, 10, 12, 16]
KS = list(range(1, 11))
SEEDS = [0, 1, 2]


def main():
    s = Stream()
    items, first_idx = first_appearance(s.actor)
    h = s.actor_hash[items]
    n = len(items)
    print(f"{n:,} distinct actors in {len(s.actor):,} events")

    # ---- sweep: bits per item x k --------------------------------------------
    rows = []
    inserted_before = np.arange(n)  # distinct actors already added at each first appearance
    for b in BITS_PER_ITEM:
        m = b * n
        for k in KS:
            fprs = []
            for seed in SEEDS:
                fp = sk.bloom_seen_before_fast(first_idx, h, m, k, seed=seed)
                fprs.append(fp.mean())
            theory = sk.bloom_theoretical_fpr(inserted_before, m, k).mean()
            rows.append(dict(bits_per_item=b, m_bits=m, k=k, fpr_mean=np.mean(fprs),
                             fpr_std=np.std(fprs), fpr_theory=theory,
                             memory_MB=m / 8 / 1e6))
            print(f"b={b:2d} k={k:2d} fpr={np.mean(fprs):.5f} theory={theory:.5f}", flush=True)
    with open(os.path.join(TAB, "bloom_sweep.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    # ---- memory and speed vs exact set (streaming implementations) ------------
    tracemalloc.start()
    exact = set(int(x) for x in h)
    exact_bytes = tracemalloc.get_traced_memory()[0]
    tracemalloc.stop()
    del exact
    n_speed = 300_000
    sample = [int(x) for x in s.actor_hash[s.actor[:n_speed]]]
    t = time.perf_counter()
    es = sk.ExactSet()
    for x in sample:
        es.contains(x)
        es.add(x)
    exact_rate = n_speed / (time.perf_counter() - t)
    mem_rows = [dict(method="exact hash set (Python)", memory_MB=exact_bytes / 1e6,
                     errors="none", events_per_sec=exact_rate)]
    for b, k in [(8, 1), (8, 6), (4, 3), (16, 11)]:
        bf = sk.BloomFilter(b * n, k)
        t = time.perf_counter()
        for x in sample:
            bf.contains(x)
            bf.add(x)
        rate = n_speed / (time.perf_counter() - t)
        fp = sk.bloom_seen_before_fast(first_idx, h, b * n, k, seed=0).mean()
        name = "single-hash bit array" if k == 1 else "Bloom filter"
        mem_rows.append(dict(method=f"{name} ({b} bits/actor, k={k})",
                             memory_MB=bf.memory_bytes() / 1e6,
                             errors=f"FPR {fp:.4%}", events_per_sec=rate))
    mem_rows.insert(1, dict(method="exact, ideal packed 64-bit keys (lower bound)",
                            memory_MB=8 * n / 1e6, errors="none", events_per_sec=float("nan")))
    with open(os.path.join(TAB, "bloom_memory.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(mem_rows[0]))
        w.writeheader()
        w.writerows(mem_rows)
    for r in mem_rows:
        print(r)

    # ---- FPR over time ---------------------------------------------------------
    hour_of_first = s.hour[first_idx]
    settings = [(8, 1), (4, 3), (8, 6)]
    hourly = {"hour": np.arange(s.hour.max() + 1)}
    hourly["new_actors"] = np.bincount(hour_of_first, minlength=len(hourly["hour"]))
    for b, k in settings:
        fp = sk.bloom_seen_before_fast(first_idx, h, b * n, k, seed=0)
        hourly[f"fpr_b{b}_k{k}"] = (np.bincount(hour_of_first, weights=fp, minlength=len(hourly["hour"]))
                                    / np.maximum(hourly["new_actors"], 1))
        th = sk.bloom_theoretical_fpr(inserted_before, b * n, k)
        hourly[f"theory_b{b}_k{k}"] = (np.bincount(hour_of_first, weights=th, minlength=len(hourly["hour"]))
                                       / np.maximum(hourly["new_actors"], 1))
    with open(os.path.join(TAB, "bloom_hourly.csv"), "w", newline="") as f:
        w = csv.writer(f)
        keys = list(hourly)
        w.writerow(["hour_utc"] + keys[1:])
        for i in hourly["hour"]:
            w.writerow([s.hour_label(i)] + [hourly[k][i] for k in keys[1:]])

    # ---- figures ---------------------------------------------------------------
    plt = setup_plot()
    fig, ax = plt.subplots(figsize=(5.2, 3.4))
    for b in [2, 4, 8, 16]:
        r = [x for x in rows if x["bits_per_item"] == b]
        ax.plot(KS, [x["fpr_mean"] for x in r], "o-", ms=3, label=f"{b} bits/actor (measured)")
        ax.plot(KS, [x["fpr_theory"] for x in r], "k:", lw=0.8)
        kopt = b * np.log(2)
        ax.axvline(kopt, color=ax.lines[-2].get_color(), lw=0.6, alpha=0.4)
    ax.set_yscale("log")
    ax.set_xlabel("number of hash functions k")
    ax.set_ylabel("false-positive rate on new actors")
    ax.set_title("Bloom filter: measured (lines) vs theory (dotted)")
    ax.legend(fontsize=7)
    fig.savefig(os.path.join(FIG, "bloom_fpr_vs_k.png"))

    fig, ax = plt.subplots(figsize=(6, 3.2))
    x = hourly["hour"]
    for b, k in settings:
        y = np.where(hourly[f"fpr_b{b}_k{k}"] > 0, hourly[f"fpr_b{b}_k{k}"], np.nan)  # log axis: hide zero hours
        line, = ax.plot(x, y, "-", marker=".", ms=3, label=f"{b} bits/actor, k={k}")
        ax.plot(x, hourly[f"theory_b{b}_k{k}"], ":", color=line.get_color(), lw=1)
    ax.set_yscale("log")
    ax.set_xticks(x[::4])
    ax.set_xticklabels([s.hour_label(i) for i in x[::4]], rotation=45, ha="right", fontsize=7)
    ax.set_ylabel("false-positive rate (per hour)")
    ax.set_title("FPR grows as the filter fills (dotted = theory)")
    ax.legend(fontsize=7)
    fig.savefig(os.path.join(FIG, "bloom_fpr_over_time.png"))
    print("saved")


if __name__ == "__main__":
    main()
