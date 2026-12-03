"""Turn GH Archive hourly files into one compact, time-ordered event stream.

Input : data/raw/YYYY-MM-DD-H.json.gz  (GH Archive, one JSON event per line)
Output: data/processed/stream.npz      (integer-coded stream used by all experiments)
        data/processed/actors.txt.gz   (actor login per actor id)
        data/processed/repos.txt.gz    (repo name per repo id)
        results/tables/data_summary.csv

Only four fields are kept per event: created_at, type, actor.login, repo.id.
Repositories are identified by their numeric id, so a repo that is renamed
during the window (e.g. instructkr/claude-code -> instructkr/claw-code on
2026-03-31) stays one item; its most recent name is used for display.
Each distinct actor string also gets a 64-bit hash (blake2b) that the
stream algorithms use, so results do not depend on the order ids were assigned.

Usage: python src/preprocess.py [--raw data/raw] [--out data/processed]
"""
import argparse
import csv
import gzip
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone

import numpy as np

EVENT_TYPES = [
    "PushEvent", "CreateEvent", "DeleteEvent", "IssuesEvent", "PullRequestEvent",
    "WatchEvent", "IssueCommentEvent", "ForkEvent", "PullRequestReviewEvent",
    "PullRequestReviewCommentEvent", "ReleaseEvent", "MemberEvent",
    "CommitCommentEvent", "GollumEvent", "PublicEvent", "DiscussionEvent",
]
TYPE_CODE = {t: i for i, t in enumerate(EVENT_TYPES)}
OTHER = len(EVENT_TYPES)  # code for any type not in the list

FNAME = re.compile(r"(\d{4})-(\d{2})-(\d{2})-(\d{1,2})\.json\.gz$")


def hash64(s: str) -> int:
    """Stable 64-bit hash of a string (same value on every machine and run)."""
    return int.from_bytes(hashlib.blake2b(s.encode("utf-8"), digest_size=8).digest(), "little")


def hour_files(raw_dir):
    files = []
    for name in os.listdir(raw_dir):
        m = FNAME.search(name)
        if m:
            y, mo, d, h = map(int, m.groups())
            files.append((datetime(y, mo, d, h, tzinfo=timezone.utc), os.path.join(raw_dir, name)))
    files.sort()
    return files


def parse_ts(s):
    # "2026-03-31T12:00:02Z" -> unix seconds
    return int(datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw")
    ap.add_argument("--out", default="data/processed")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    os.makedirs("results/tables", exist_ok=True)

    files = hour_files(args.raw)
    if not files:
        sys.exit(f"no GH Archive files found in {args.raw}")

    actor_id, repo_id = {}, {}
    repo_name, renamed = {}, set()
    cols = {k: [] for k in ("ts", "type", "actor", "repo", "eid")}
    bad = 0
    per_file = []
    for start, path in files:
        rows = []
        with gzip.open(path, "rt", encoding="utf-8") as f:
            for line in f:
                try:
                    e = json.loads(line)
                    ts = parse_ts(e["created_at"])
                    a = e["actor"]["login"]
                    r = int(e["repo"]["id"])  # numeric id survives renames
                    rname = e["repo"]["name"]
                    t = TYPE_CODE.get(e["type"], OTHER)
                    eid = int(e["id"])
                except (ValueError, KeyError, TypeError):
                    bad += 1
                    continue
                ai = actor_id.setdefault(a, len(actor_id))
                ri = repo_id.setdefault(r, len(repo_id))
                prev = repo_name.get(ri)
                if prev is None:
                    repo_name[ri] = (ts, rname)
                elif prev[1] != rname:
                    renamed.add(ri)
                    if ts >= prev[0]:
                        repo_name[ri] = (ts, rname)  # keep the most recent name
                rows.append((ts, eid, t, ai, ri))
        rows.sort()  # order inside the hour by time, then by event id
        per_file.append((os.path.basename(path), len(rows)))
        for ts, eid, t, ai, ri in rows:
            cols["ts"].append(ts); cols["eid"].append(eid); cols["type"].append(t)
            cols["actor"].append(ai); cols["repo"].append(ri)
        print(f"{os.path.basename(path)}: {len(rows):,} events", flush=True)

    ts = np.array(cols["ts"], dtype=np.int64)
    order = np.lexsort((np.array(cols["eid"], dtype=np.int64), ts))  # global (time, id) order
    ts = ts[order]
    typ = np.array(cols["type"], dtype=np.int8)[order]
    act = np.array(cols["actor"], dtype=np.int32)[order]
    rep = np.array(cols["repo"], dtype=np.int32)[order]

    actors = [None] * len(actor_id)
    for k, v in actor_id.items():
        actors[v] = k
    repos = [repo_name[i][1] for i in range(len(repo_id))]
    actor_hash = np.array([hash64("a:" + s) for s in actors], dtype=np.uint64)
    actor_is_bot = np.array([s.endswith("[bot]") for s in actors], dtype=bool)

    np.savez_compressed(
        os.path.join(args.out, "stream.npz"),
        ts=ts, type=typ, actor=act, repo=rep,
        actor_hash=actor_hash, actor_is_bot=actor_is_bot,
        type_names=np.array(EVENT_TYPES + ["Other"]),
    )
    with gzip.open(os.path.join(args.out, "actors.txt.gz"), "wt", encoding="utf-8") as f:
        f.write("\n".join(actors))
    with gzip.open(os.path.join(args.out, "repos.txt.gz"), "wt", encoding="utf-8") as f:
        f.write("\n".join(repos))

    t0 = datetime.fromtimestamp(int(ts[0]), timezone.utc).isoformat()
    t1 = datetime.fromtimestamp(int(ts[-1]), timezone.utc).isoformat()
    with open("results/tables/data_summary.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["item", "value"])
        w.writerow(["hour_files", len(files)])
        w.writerow(["events", len(ts)])
        w.writerow(["unparseable_lines", bad])
        w.writerow(["distinct_actors", len(actors)])
        w.writerow(["distinct_repos", len(repos)])
        w.writerow(["repos_renamed_during_window", len(renamed)])
        w.writerow(["bot_actors", int(actor_is_bot.sum())])
        w.writerow(["bot_events", int(actor_is_bot[act].sum())])
        w.writerow(["first_event_utc", t0])
        w.writerow(["last_event_utc", t1])
        for i, name in enumerate(EVENT_TYPES + ["Other"]):
            w.writerow([f"type:{name}", int((typ == i).sum())])
    print(f"done: {len(ts):,} events, {len(actors):,} actors, {len(repos):,} repos, {bad} bad lines")
    print(f"time range {t0} .. {t1}")


if __name__ == "__main__":
    main()
