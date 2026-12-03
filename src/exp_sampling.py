"""Experiment 0 - Reservoir sampling: "what does the stream look like?"

Before the main experiments we want a quick overview of the stream (event-type
mix, share of bot events) without keeping every event. A reservoir of k events
(Algorithm R) gives an unbiased estimate of any share. When k is small relative
to the stream length, its standard error scales approximately as 1/sqrt(k).

Exact values come from the full 5.7M-event stream (the answer key).
Baseline: "first k events" (what you get if you simply stop reading after k).
Its error does not shrink in a reliable way because the mix changes over time
(e.g. WatchEvent = star is much more frequent at the start of the window).

Measured per k (50 independent reservoirs, same random numbers reused across k)
  mean_abs_err_types : mean |share error| over all event types (percentage points)
  watch_abs_err      : |error| of the WatchEvent share (pp)
  bot_abs_err        : |error| of the bot-event share (pp)
  theory_watch       : normal approximation to expected |error|,
                       sqrt(2/pi)*sqrt(p(1-p)/k), omitting finite-population correction

Outputs
  results/tables/sampling_sweep.csv, results/tables/sampling_types.csv
  results/figures/sampling_error_vs_k.png
"""
import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import sampling as sp  # noqa: E402
from common import FIG, TAB, Stream, setup_plot  # noqa: E402

KS = [100, 1000, 10000, 100000]
TRIALS = 50
TYPES_AT = 10000  # k used for the per-type table


def shares(types, is_bot, idx, n_types):
    t = types[idx]
    cnt = np.bincount(t, minlength=n_types)
    return 100.0 * cnt / len(idx), 100.0 * is_bot[idx].mean()


def main():
    s = Stream()
    n = len(s.type)
    n_types = len(s.type_names)
    ev_bot = s.actor_is_bot[s.actor]          # is the actor of each event a bot?
    W = s.type_code("WatchEvent")
    exact_t, exact_b = shares(s.type, ev_bot, np.arange(n), n_types)
    print(f"events {n:,}; exact WatchEvent {exact_t[W]:.3f}%, bot events {exact_b:.3f}%", flush=True)

    # baseline: first k events
    base = {}
    for k in KS:
        t, b = shares(s.type, ev_bot, np.arange(k), n_types)
        base[k] = dict(types=t, watch=t[W], bot=b)

    # reservoir: TRIALS independent runs; slot draws reused across k (each k is still an exact reservoir)
    res = {k: dict(types=[], watch=[], bot=[]) for k in KS}
    for trial in range(TRIALS):
        rng = np.random.default_rng(1000 + trial)
        slots = sp.draw_slots(n, max(KS), rng)
        for k in KS:
            idx = sp.reservoir_indices_np(n, k, rng, slots)
            t, b = shares(s.type, ev_bot, idx, n_types)
            res[k]["types"].append(t)
            res[k]["watch"].append(t[W])
            res[k]["bot"].append(b)
        print(f"trial {trial + 1}/{TRIALS}", flush=True)

    p = exact_t[W] / 100
    rows = []
    for k in KS:
        et = np.abs(np.array(res[k]["types"]) - exact_t)      # trials x types
        ew = np.abs(np.array(res[k]["watch"]) - exact_t[W])
        eb = np.abs(np.array(res[k]["bot"]) - exact_b)
        rows.append(dict(
            k=k,
            reservoir_mean_abs_err_types=et.mean(), reservoir_watch_abs_err=ew.mean(),
            reservoir_watch_abs_err_std=ew.std(), reservoir_bot_abs_err=eb.mean(),
            prefix_mean_abs_err_types=np.abs(base[k]["types"] - exact_t).mean(),
            prefix_watch_abs_err=abs(base[k]["watch"] - exact_t[W]),
            prefix_bot_abs_err=abs(base[k]["bot"] - exact_b),
            theory_watch=100 * np.sqrt(2 / np.pi) * np.sqrt(p * (1 - p) / k),
        ))
        print({a: round(float(b), 4) for a, b in rows[-1].items()}, flush=True)
    with open(os.path.join(TAB, "sampling_sweep.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    arr = np.array(res[TYPES_AT]["types"])
    with open(os.path.join(TAB, "sampling_types.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["type", "exact_pct", f"reservoir_k{TYPES_AT}_mean_pct", f"reservoir_k{TYPES_AT}_std_pct",
                    f"first_{TYPES_AT}_pct"])
        for i, name in enumerate(s.type_names):
            w.writerow([name, exact_t[i], arr[:, i].mean(), arr[:, i].std(), base[TYPES_AT]["types"][i]])

    plt = setup_plot()
    fig, ax = plt.subplots(figsize=(5.2, 3.4))
    ks = np.array(KS, dtype=float)
    ax.plot(ks, [r["reservoir_watch_abs_err"] for r in rows], "o-", ms=3, label="reservoir (mean of 50)")
    ax.plot(ks, [r["theory_watch"] for r in rows], "k:", lw=0.8, label=r"normal approx. $\propto 1/\sqrt{k}$")
    ax.plot(ks, [r["prefix_watch_abs_err"] for r in rows], "s--", ms=4, label="first k events (baseline)")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("sample size k (events kept)")
    ax.set_ylabel("|error| of WatchEvent share (pp)")
    ax.set_title("Estimating the star share from k events")
    ax.legend(fontsize=7)
    fig.savefig(os.path.join(FIG, "sampling_error_vs_k.png"))
    print("saved")


if __name__ == "__main__":
    main()
