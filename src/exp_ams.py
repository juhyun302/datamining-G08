"""Experiment 3 - AMS: "how concentrated is activity on a few repositories?"

The second frequency moment F2 = sum_r m_r^2 (m_r = number of events on repo r)
is large when a few repos receive most events. The exact baseline keeps a
counter per repository; AMS keeps only v (element, count) variables.

The stream length n is known in advance here (see sketches.ams_offline).

Streams analysed
  all      : all 5.7M events, item = repository
  no_bots  : events from actors whose login ends with "[bot]" removed
  interest : WatchEvent + ForkEvent only (stars and forks)

Outputs
  results/tables/ams_sweep.csv, results/tables/ams_streams.csv
  results/figures/ams_error_vs_vars.png
"""
import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import sketches as sk  # noqa: E402
from common import FIG, TAB, Stream, setup_plot  # noqa: E402

NUM_VARS = [10, 30, 100, 300, 1000, 3000, 10000]
N_GROUPS = 5     # median of 5 group means
TRIALS = 50


def main():
    s = Stream()
    W, F = s.type_code("WatchEvent"), s.type_code("ForkEvent")
    streams = {
        "all": s.repo,
        "no_bots": s.repo[~s.actor_is_bot[s.actor]],
        "interest": s.repo[(s.type == W) | (s.type == F)],
    }
    info = []
    rows = []
    for name, items in streams.items():
        counts = np.bincount(items)
        counts = counts[counts > 0]
        n = len(items)
        f2 = float((counts.astype(np.float64) ** 2).sum())
        top1 = counts.max() / n
        info.append(dict(stream=name, events=n, distinct_repos=len(counts), F2=f2,
                         surprise_ratio=f2 / n,  # = n * sum p_r^2 ; 1 if all repos distinct
                         top1_share=top1, exact_counter_MB=len(counts) * 16 / 1e6))
        print(info[-1], flush=True)
        # occurrence ranks are reused by every trial (pure speed-up, same estimator)
        uniq, inv, total = np.unique(items, return_inverse=True, return_counts=True)
        rank = sk.occurrence_rank_all(inv)
        rng = np.random.default_rng(0)
        for v in NUM_VARS:
            g = max(1, v // N_GROUPS)
            rel = []
            for _ in range(TRIALS):
                est = sk.ams_offline(inv, total, rank, v, g, rng)
                rel.append((est - f2) / f2)
            rel = np.array(rel)
            rows.append(dict(stream=name, num_vars=v, memory_bytes=16 * v,
                             median_rel_error=np.median(rel), mean_abs_rel_error=np.abs(rel).mean(),
                             p90_abs_rel_error=np.quantile(np.abs(rel), 0.9)))
            print(rows[-1], flush=True)
    with open(os.path.join(TAB, "ams_streams.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(info[0]))
        w.writeheader()
        w.writerows(info)
    with open(os.path.join(TAB, "ams_sweep.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    plt = setup_plot()
    fig, ax = plt.subplots(figsize=(5.2, 3.4))
    for name in streams:
        r = [x for x in rows if x["stream"] == name]
        ax.plot([x["num_vars"] for x in r], [x["mean_abs_rel_error"] for x in r], "o-", ms=3, label=name)
    v = np.array(NUM_VARS, dtype=float)
    ax.plot(v, 3 / np.sqrt(v), "k:", lw=0.8, label=r"$\propto 1/\sqrt{v}$ (guide)")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("number of AMS variables v")
    ax.set_ylabel("mean |relative error| of F2")
    ax.set_title(f"AMS second-moment estimate ({TRIALS} trials each)")
    ax.legend(fontsize=7)
    fig.savefig(os.path.join(FIG, "ams_error_vs_vars.png"))
    print("saved")


if __name__ == "__main__":
    main()
