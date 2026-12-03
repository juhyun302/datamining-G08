"""Experiment 4 - Exponentially decaying window: "which repos are trending now?"

Stream: WatchEvent + ForkEvent (stars and forks), item = repository.
Each event adds 1 to its repo and every score decays by (1-c) per event.

Methods compared
  DW exact     : decaying window that keeps every repo (ground truth for DW)
  DW pruned    : lecture version, drops repos whose score < threshold (bounded memory)
  cumulative   : baseline, total count since the start (no forgetting)
  sliding N    : baseline, exact count over the last N = 1/c events (must store N events)

Case study: the leaked-source mirror instructkr/claude-code (renamed
instructkr/claw-code during the day). When does each method put it at #1?

Outputs
  results/tables/trend_detection.csv, results/tables/trend_pruning.csv,
  results/tables/trend_top10_snapshots.csv, results/tables/trend_rank_stability.csv,
  results/tables/trend_cumulative_start.csv, results/tables/trend_hourly_stream.csv,
  results/tables/trend_memory_bytes.csv, results/tables/trend_time_decay.csv
  results/figures/trend_scores.png, results/figures/trend_pruning.png
"""
import csv
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import sketches as sk  # noqa: E402
from common import FIG, TAB, Stream, setup_plot  # noqa: E402

CS = [1e-2, 3e-3, 1e-3, 3e-4, 1e-4]
THRESHOLDS = [0.05, 0.1, 0.25, 0.5, 1.0, 2.0]
CHECK_EVERY = 100
CASE = "instructkr/claw-code"


def exact_decayed_scores(items, n_items, c, check_every):
    """Exact DW scores at every checkpoint (vectorised); yields (t, scores)."""
    scores = np.zeros(n_items)
    keep = 1.0 - c
    n = len(items)
    for start in range(0, n, check_every):
        blk = items[start:start + check_every]
        L = len(blk)
        scores *= keep ** L
        np.add.at(scores, blk, keep ** (L - 1 - np.arange(L)))
        yield start + L, scores


def write_csv(name, rows):
    with open(os.path.join(TAB, name), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(name, r, flush=True)


def main():
    s = Stream()
    names = s.repo_names()
    W, F = s.type_code("WatchEvent"), s.type_code("ForkEvent")
    mask = (s.type == W) | (s.type == F)
    raw_items = s.repo[mask]
    ev_hour_float = (s.ts[mask] - s.t0) / 3600.0
    # compact ids for this sub-stream
    uniq, items = np.unique(raw_items, return_inverse=True)
    n_items = len(uniq)
    case = int(np.searchsorted(uniq, names.index(CASE)))
    n = len(items)
    case_first = int(np.flatnonzero(items == case)[0])
    print(f"{n:,} star/fork events on {n_items:,} repos; {CASE} first at hour {ev_hour_float[case_first]:.2f}")

    def hour_at(t):
        return float(ev_hour_float[min(t, n) - 1])

    det_rows = []
    curves = {}
    # ---- baselines and exact DW: which repo is #1 at each checkpoint ----------
    checkpoints = np.arange(CHECK_EVERY, n + CHECK_EVERY, CHECK_EVERY).clip(max=n)
    cp_hours = np.array([hour_at(t) for t in checkpoints])
    cum = np.zeros(n_items)
    top_cum = []
    prev = 0
    case_cum = []
    for t in checkpoints:
        np.add.at(cum, items[prev:t], 1.0)
        prev = t
        top_cum.append(int(np.argmax(cum)))
        case_cum.append(cum[case])
    curves["cumulative"] = np.array(case_cum)

    def summarize(method, c, top1, extra):
        top1 = np.array(top1)
        is_case = top1 == case
        first = int(np.argmax(is_case)) if is_case.any() else None
        row = dict(method=method, c=c, half_life_events=(math.log(2) / c if c else float("nan")),
                   case_first_rank1_hour=(hour_at(checkpoints[first]) if first is not None else float("nan")),
                   detection_lag_hours=(hour_at(checkpoints[first]) - ev_hour_float[case_first]
                                        if first is not None else float("nan")),
                   hours_case_at_rank1=float(np.sum(np.diff(np.r_[0.0, cp_hours])[is_case])),
                   share_of_checkpoints_at_rank1=float(is_case.mean()))
        row.update(extra)
        det_rows.append(row)
        print(row, flush=True)

    summarize("cumulative count (baseline)", 0, top_cum, dict(memory_items=n_items, memory_note="one counter per repo"))
    top1_seq = {"cumulative count": top_cum}

    pruned_peak = {}
    for c in CS:
        top_ex, case_ex = [], []
        for t, sc in exact_decayed_scores(items, n_items, c, CHECK_EVERY):
            top_ex.append(int(np.argmax(sc)))
            case_ex.append(sc[case])
        curves[f"dw_{c}"] = np.array(case_ex)
        top1_seq[f"decaying window, c={c:g}"] = top_ex
        summarize("decaying window, exact", c, top_ex, dict(memory_items=n_items, memory_note="all repos kept"))

        N = int(round(1 / c))
        top_sw = []
        cnt = np.zeros(n_items)
        prev = 0
        for t in checkpoints:
            np.add.at(cnt, items[prev:t], 1.0)
            lo_old, lo_new = max(0, prev - N), max(0, t - N)
            if lo_new > lo_old:
                np.add.at(cnt, items[lo_old:lo_new], -1.0)
            prev = t
            top_sw.append(int(np.argmax(cnt)))
        summarize(f"sliding window, last {N} events (baseline)", c, top_sw,
                  dict(memory_items=N, memory_note=f"stores last {N} events"))

        # pruned DW (streaming class, lecture threshold 1/2)
        dw = sk.DecayingWindow(c=c, threshold=0.5, prune_every=1000)
        top_pr, sizes = [], []
        t0 = time.perf_counter()
        for t_i, x in enumerate(items, 1):
            dw.add(int(x))
            if t_i % CHECK_EVERY == 0 or t_i == n:
                tp = dw.top(1)
                top_pr.append(tp[0][0] if tp else -1)
                sizes.append(dw.memory_items())
        rate = n / (time.perf_counter() - t0)
        summarize("decaying window, pruned (threshold 0.5)", c, top_pr,
                  dict(memory_items=int(np.max(sizes)), memory_note=f"peak tracked repos; {rate:,.0f} events/s"))
        pruned_peak[c] = int(np.max(sizes))

    with open(os.path.join(TAB, "trend_detection.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(det_rows[0]))
        w.writeheader()
        w.writerows(det_rows)

    # ---- pruning threshold vs accuracy (c = 1e-3) -------------------------------
    c = 1e-3
    exact_top10 = []
    for t, sc in exact_decayed_scores(items, n_items, c, CHECK_EVERY):
        exact_top10.append(set(np.argsort(-sc)[:10].tolist()))
    pr_rows = []
    for th in THRESHOLDS:
        dw = sk.DecayingWindow(c=c, threshold=th, prune_every=200)
        overlaps, sizes = [], []
        ci = 0
        for t_i, x in enumerate(items, 1):
            dw.add(int(x))
            if t_i % CHECK_EVERY == 0 or t_i == n:
                top = set(k for k, _ in dw.top(10))
                overlaps.append(len(top & exact_top10[ci]) / 10)
                sizes.append(dw.memory_items())
                ci += 1
        pr_rows.append(dict(c=c, threshold=th, mean_top10_overlap=float(np.mean(overlaps)),
                            min_top10_overlap=float(np.min(overlaps)),
                            mean_tracked_repos=float(np.mean(sizes)), peak_tracked_repos=int(np.max(sizes)),
                            exact_tracked_repos=n_items))
        print(pr_rows[-1], flush=True)
    with open(os.path.join(TAB, "trend_pruning.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(pr_rows[0]))
        w.writeheader()
        w.writerows(pr_rows)

    # ---- hourly top-5 snapshots (exact DW, c = 1e-3) ----------------------------
    snap_rows = []
    cp_hour = cp_hours.astype(int)
    last_cp_of_hour = {h: i for i, h in enumerate(cp_hour)}  # last checkpoint inside each hour
    for i, (t, sc) in enumerate(exact_decayed_scores(items, n_items, c, CHECK_EVERY)):
        h = int(cp_hour[i])
        if last_cp_of_hour.get(h) == i:
            top = np.argsort(-sc)[:5]
            snap_rows.append(dict(hour_utc=s.hour_label(h),
                                  **{f"rank{j + 1}": f"{names[uniq[r]]} ({sc[r]:.1f})" for j, r in enumerate(top)}))
    with open(os.path.join(TAB, "trend_top10_snapshots.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(snap_rows[0]))
        w.writeheader()
        w.writerows(snap_rows)


    # ---- robustness checks ------------------------------------------------------
    ev_ts = s.ts[mask]
    case_first_cp = int(np.searchsorted(checkpoints, case_first + 1))  # first checkpoint that includes the case

    # (a) rank-1 stability before the case repo appears
    rows = []
    for method, seq in top1_seq.items():
        before = np.array(seq[:case_first_cp])
        rows.append(dict(method=method, rank1_changes_before_case=int(np.sum(before[1:] != before[:-1])),
                         distinct_rank1_repos_before_case=int(len(set(before.tolist())))))
    write_csv("trend_rank_stability.csv", rows)

    # (b) cumulative count: detection lag vs. the hour counting starts
    rows = []
    for h0 in [0, 3, 6, 8, 9]:
        start = int(np.searchsorted(ev_hour_float, h0))
        cnt = np.zeros(n_items)
        prev, lag = start, float("nan")
        for t in checkpoints[checkpoints > start]:
            np.add.at(cnt, items[prev:t], 1.0)
            prev = t
            if t > case_first and int(np.argmax(cnt)) == case:
                lag = hour_at(t) - ev_hour_float[case_first]
                break
        rows.append(dict(count_start_hour_utc=s.hour_label(h0), detection_lag_hours=lag))
    write_csv("trend_cumulative_start.csv", rows)

    # (c) hourly stream volume, case share, DW score (c = 0.001, last checkpoint of the hour)
    dw_case = curves["dw_0.001"]
    ev_hour = ev_hour_float.astype(int)
    is_star = s.type[mask] == W
    rows = []
    for h in range(int(ev_hour.max()) + 1):
        idx = np.flatnonzero(ev_hour == h)
        if len(idx) == 0:
            continue
        e = idx[-1]
        cps = np.flatnonzero(cp_hours.astype(int) == h)
        n_case = int(np.sum(items[idx] == case))
        rows.append(dict(hour_utc=s.hour_label(h), star_fork_events=len(idx), stars=int(is_star[idx].sum()),
                         forks=int((~is_star[idx]).sum()), case_events=n_case, case_share=n_case / len(idx),
                         dw_case_score_c0001=float(dw_case[cps[-1]]) if len(cps) else float("nan"),
                         minutes_covered_by_last_1000=(ev_ts[e] - ev_ts[max(e - 999, 0)]) / 60.0))
    write_csv("trend_hourly_stream.csv", rows)

    # (d) memory in bytes: sliding window vs. pruned / exact decaying window
    rows = []
    for c in CS:
        N = int(round(1 / c))
        lst = items.tolist()
        counts, max_distinct = {}, 0
        for k, r in enumerate(lst):
            counts[r] = counts.get(r, 0) + 1
            if k >= N:
                o = lst[k - N]
                counts[o] -= 1
                if counts[o] == 0:
                    del counts[o]
            max_distinct = max(max_distinct, len(counts))
        rows.append(dict(c=c, window_events=N, sliding_max_distinct_repos=max_distinct,
                         sliding_bytes=N * 4 + max_distinct * 8,
                         dw_pruned_peak_repos=pruned_peak[c], dw_pruned_bytes=pruned_peak[c] * 12,
                         dw_exact_bytes=n_items * 12, cumulative_bytes=n_items * 8,
                         note="4B repo id per stored event; 8B id+count per window repo; 12B id+score per DW repo"))
    write_csv("trend_memory_bytes.csv", rows)

    # (e) time-based decay (half-life in hours) instead of per-event decay
    rows = []
    for half_life in [0.5, 1.0, 2.0]:
        lam = math.log(2) / (half_life * 3600.0)
        sc = np.zeros(n_items)
        last_t = ev_ts[0]
        first_hour, peak, peak_hour = float("nan"), 0.0, float("nan")
        prev = 0
        for t in checkpoints:
            tt = ev_ts[prev:t]
            sc *= np.exp(-lam * (tt[-1] - last_t))
            last_t = tt[-1]
            np.add.at(sc, items[prev:t], np.exp(-lam * (tt[-1] - tt)))
            prev = t
            if t > case_first and math.isnan(first_hour) and int(np.argmax(sc)) == case:
                first_hour = hour_at(t)
            if sc[case] > peak:
                peak, peak_hour = float(sc[case]), hour_at(t)
        rows.append(dict(half_life_hours=half_life, detection_lag_hours=first_hour - ev_hour_float[case_first],
                         case_peak_score=peak, case_peak_hour_utc=s.hour_label(int(peak_hour))))
    write_csv("trend_time_decay.csv", rows)

    # ---- figures ----------------------------------------------------------------
    plt = setup_plot()
    xh = np.array([hour_at(t) for t in checkpoints])
    fig, ax = plt.subplots(figsize=(6, 3.4))
    others = ["anthropics/claude-code", "chenglou/pretext", "sanbuphy/learn-coding-agent",
              "nirholas/claude-code"]
    for nm in [CASE] + others:
        r = int(np.searchsorted(uniq, names.index(nm)))
        ys = [sc[r] for _, sc in exact_decayed_scores(items, n_items, 1e-3, CHECK_EVERY)]
        ax.plot(xh, ys, lw=1.6 if nm == CASE else 0.9, label=nm + (" (leak mirror)" if nm == CASE else ""))
    ax.axvline(ev_hour_float[case_first], color="grey", ls="--", lw=0.8)
    ax.annotate("first star/fork of the\nleak mirror (09:06 UTC)", xy=(ev_hour_float[case_first], 380),
                xytext=(ev_hour_float[case_first] - 8.5, 330), fontsize=7,
                arrowprops=dict(arrowstyle="->", lw=0.6))
    nir = int(np.searchsorted(uniq, names.index("nirholas/claude-code")))
    nir_last = ev_hour_float[np.flatnonzero(items == nir)[-1]]
    ax.annotate("nirholas/claude-code:\nno events after this\n(takedown period)", xy=(nir_last, 55),
                xytext=(nir_last + 2.5, 320), fontsize=7, arrowprops=dict(arrowstyle="->", lw=0.6))
    ticks = np.arange(0, 37, 4)
    ax.set_xticks(ticks)
    ax.set_xticklabels([s.hour_label(h) for h in ticks], rotation=45, ha="right", fontsize=7)
    ax.set_ylabel("decayed score (c = 0.001)")
    ax.set_title("Decaying-window scores of star/fork activity")
    ax.legend(fontsize=6.5, loc="center left", bbox_to_anchor=(0.0, 0.42))
    fig.savefig(os.path.join(FIG, "trend_scores.png"))

    fig, ax1 = plt.subplots(figsize=(5.2, 3.4))
    ths = [r["threshold"] for r in pr_rows]
    ax1.plot(ths, [r["mean_top10_overlap"] for r in pr_rows], "o-", ms=3, label="top-10 overlap with exact")
    ax1.set_xscale("log")
    ax1.set_xlabel("pruning threshold (c = 0.001)")
    ax1.set_ylabel("mean top-10 overlap")
    ax2 = ax1.twinx()
    ax2.plot(ths, [r["peak_tracked_repos"] for r in pr_rows], "s--", ms=3, color="tab:orange", label="peak tracked repos")
    ax2.set_ylabel("peak tracked repos", color="tab:orange")
    ax2.grid(False)
    ax1.set_title(f"Pruning: accuracy vs memory (exact keeps {n_items:,} repos)")
    fig.savefig(os.path.join(FIG, "trend_pruning.png"))
    print("saved")


if __name__ == "__main__":
    main()
