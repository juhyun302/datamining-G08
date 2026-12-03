"""Experiment 2 - Flajolet-Martin: "how many different developers were active?"

Tasks
  (a) distinct actors in each of the 36 one-hour windows
  (b) distinct actors who starred or forked the leaked-source mirror
      instructkr/claw-code (formerly instructkr/claude-code)
Exact baseline: a hash set per window. FM keeps one small integer per hash.

Combination rules compared (H hash functions):
  lecture   : median of 2^R inside small groups, then average of the medians
  mean      : average of all 2^R
  median    : median of all 2^R
  geometric : 0.794 * 2^(mean R), an extension that is not in the lecture
              (log-space average, constant from the LogLog analysis)
The lecture rule with GROUP hashes per group is the main result. The lecture does
not fix the group size, so other sizes are reported in fm_group.csv.

Outputs
  results/tables/fm_sweep.csv, fm_group.csv, fm_hourly.csv, fm_case.csv
  results/figures/fm_error_vs_hashes.png, fm_group_size.png, fm_hourly.png
"""
import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import sketches as sk  # noqa: E402
from common import FIG, TAB, Stream, setup_plot  # noqa: E402

HASH_COUNTS = [8, 16, 32, 64, 128, 256, 512]
GROUP = 8          # hashes per group in the lecture rule
GROUP_SIZES = [4, 8, 16, 32, 64]
SEEDS = range(10)  # independent repetitions


def estimates(R, group):
    e = 2.0 ** np.asarray(R, dtype=np.float64)
    return {
        "lecture": sk.fm_combine(e, group),
        "mean": float(e.mean()),
        "median": float(np.median(e)),
        "geometric": sk.geometric_estimate(R),
    }


def main():
    s = Stream()
    H_MAX = max(HASH_COUNTS)
    n_hours = int(s.hour.max()) + 1

    # R values for every hour and every hash/seed (computed once at H_MAX hashes;
    # the first H of them are exactly an H-hash sketch with the same seed).
    exact = np.zeros(n_hours, dtype=np.int64)
    R = np.zeros((len(SEEDS), n_hours, H_MAX), dtype=np.int64)
    for hr in range(n_hours):
        a = np.unique(s.actor[s.hour == hr])
        exact[hr] = len(a)
        for si, seed in enumerate(SEEDS):
            R[si, hr] = sk.fm_max_zeros_fast(s.actor_hash[a], H_MAX, seed=seed)
        print(f"hour {hr}: {exact[hr]:,} distinct actors", flush=True)

    rows = []
    for H in HASH_COUNTS:
        g = min(GROUP, H)
        errs = {k: [] for k in ("lecture", "mean", "median", "geometric")}
        for si in range(len(SEEDS)):
            for hr in range(n_hours):
                est = estimates(R[si, hr, :H], g)
                for k in errs:
                    errs[k].append((est[k] - exact[hr]) / exact[hr])
        for k, v in errs.items():
            v = np.array(v)
            rows.append(dict(num_hashes=H, combine=k, mean_rel_error=v.mean(),
                             mean_abs_rel_error=np.abs(v).mean(), p90_abs_rel_error=np.quantile(np.abs(v), 0.9),
                             memory_bytes=H))
    with open(os.path.join(TAB, "fm_sweep.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        if r["combine"] in ("lecture", "median", "geometric"):
            print(r)

    # group size of the lecture rule, H = 256
    H = 256
    group_rows = []
    for g in GROUP_SIZES:
        v = np.array([(sk.fm_combine(2.0 ** R[si, hr, :H], g) - exact[hr]) / exact[hr]
                      for si in range(len(SEEDS)) for hr in range(n_hours)])
        group_rows.append(dict(num_hashes=H, group_size=g, num_groups=H // g, mean_rel_error=v.mean(),
                               mean_abs_rel_error=np.abs(v).mean(), p90_abs_rel_error=np.quantile(np.abs(v), 0.9)))
        print(group_rows[-1])
    with open(os.path.join(TAB, "fm_group.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(group_rows[0]))
        w.writeheader()
        w.writerows(group_rows)

    # hourly table for one setting (H=256): lecture rule, plus the geometric extension
    hourly = {k: np.array([[estimates(R[si, hr, :H], GROUP)[k] for hr in range(n_hours)]
                           for si in range(len(SEEDS))]) for k in ("lecture", "geometric")}
    lec = hourly["lecture"]
    with open(os.path.join(TAB, "fm_hourly.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["hour_utc", "exact_distinct_actors", "fm_lecture_seed0", "fm_lecture_mean_over_seeds",
                    "fm_lecture_min", "fm_lecture_max", "fm_geometric_seed0",
                    "exact_set_memory_bytes_lower_bound", "fm_memory_bytes"])
        for hr in range(n_hours):
            w.writerow([s.hour_label(hr), exact[hr], lec[0, hr], lec[:, hr].mean(), lec[:, hr].min(),
                        lec[:, hr].max(), hourly["geometric"][0, hr], 8 * exact[hr], H])

    # case study: distinct stargazers/forkers of the case repositories, H=256
    names = s.repo_names()
    W, F = s.type_code("WatchEvent"), s.type_code("ForkEvent")
    case_rows = []
    for repo in ["instructkr/claw-code", "anthropics/claude-code", "nirholas/claude-code"]:
        rid = names.index(repo)
        for label, mask in [("forkers", s.type == F), ("stargazers", s.type == W)]:
            a = np.unique(s.actor[(s.repo == rid) & mask])
            ests = [estimates(sk.fm_max_zeros_fast(s.actor_hash[a], H, seed=sd), GROUP) for sd in SEEDS]
            v = [e["lecture"] for e in ests]
            case_rows.append(dict(repo=repo, who=label, exact=len(a), fm_lecture_seed0=v[0],
                                  fm_lecture_mean=np.mean(v), fm_lecture_min=np.min(v),
                                  fm_lecture_max=np.max(v), fm_geometric_seed0=ests[0]["geometric"]))
            print(case_rows[-1])
    with open(os.path.join(TAB, "fm_case.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(case_rows[0]))
        w.writeheader()
        w.writerows(case_rows)

    # figures
    plt = setup_plot()
    fig, ax = plt.subplots(figsize=(5.2, 3.4))
    labels = {"lecture": f"group medians, then mean ({GROUP} per group)",
              "mean": "mean of 2^R", "median": "median of 2^R"}
    for k, lab in labels.items():
        r = [x for x in rows if x["combine"] == k]
        ax.plot([x["num_hashes"] for x in r], [x["mean_abs_rel_error"] for x in r], "o-", ms=3, label=lab)
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_xlabel("number of hash functions (bytes of memory)")
    ax.set_ylabel("mean |relative error|")
    ax.set_title("Flajolet-Martin: error vs number of hashes")
    ax.legend(fontsize=7)
    fig.savefig(os.path.join(FIG, "fm_error_vs_hashes.png"))

    fig, ax = plt.subplots(figsize=(5.2, 3.2))
    ax.plot([r["group_size"] for r in group_rows], [r["mean_abs_rel_error"] for r in group_rows], "o-", ms=3)
    ax.set_xscale("log", base=2)
    ax.set_xticks(GROUP_SIZES)
    ax.set_xticklabels(GROUP_SIZES)
    ax.set_ylim(bottom=0)
    ax.set_xlabel("hash functions per group (256 in total)")
    ax.set_ylabel("mean |relative error|")
    ax.set_title("Flajolet-Martin: effect of group size (group medians, then mean)")
    fig.savefig(os.path.join(FIG, "fm_group_size.png"))

    fig, ax = plt.subplots(figsize=(6, 3.4))
    x = np.arange(n_hours)
    ax.plot(x, exact, "k-", lw=1.5, label="exact (hash set)")
    line, = ax.plot(x, lec[0], "-", label=f"FM estimate, one sketch (seed 0, {GROUP} per group)")
    ax.fill_between(x, lec.min(axis=0), lec.max(axis=0), color=line.get_color(), alpha=0.2,
                    label="FM estimate, min-max over 10 seeds")
    ax.set_xticks(x[::4])
    ax.set_xticklabels([s.hour_label(i) for i in x[::4]], rotation=45, ha="right", fontsize=7)
    ax.set_ylabel("distinct actors per hour")
    ax.set_ylim(top=ax.get_ylim()[1] * 1.22)
    ax.set_title("Distinct active developers per hour (256 hash functions)")
    ax.legend(fontsize=6.5, loc="upper left")
    fig.savefig(os.path.join(FIG, "fm_hourly.png"))
    print("saved")


if __name__ == "__main__":
    main()
