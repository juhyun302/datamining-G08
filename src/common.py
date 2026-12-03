"""Shared helpers: load the processed stream, names, and plotting defaults."""
import gzip
import os
from datetime import datetime, timezone

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PROCESSED = os.path.join(ROOT, "data", "processed")
FIG = os.path.join(ROOT, "results", "figures")
TAB = os.path.join(ROOT, "results", "tables")
os.makedirs(FIG, exist_ok=True)
os.makedirs(TAB, exist_ok=True)


class Stream:
    def __init__(self):
        d = np.load(os.path.join(PROCESSED, "stream.npz"))
        self.ts = d["ts"]
        self.type = d["type"]
        self.actor = d["actor"]
        self.repo = d["repo"]
        self.actor_hash = d["actor_hash"]
        self.actor_is_bot = d["actor_is_bot"]
        self.type_names = [str(x) for x in d["type_names"]]
        self.t0 = int(self.ts[0]) - int(self.ts[0]) % 3600  # start of first hour
        self.hour = ((self.ts - self.t0) // 3600).astype(np.int64)
        self._repos = None

    def type_code(self, name):
        return self.type_names.index(name)

    def repo_names(self):
        if self._repos is None:
            with gzip.open(os.path.join(PROCESSED, "repos.txt.gz"), "rt", encoding="utf-8") as f:
                self._repos = f.read().split("\n")
        return self._repos

    def hour_label(self, h):
        return datetime.fromtimestamp(self.t0 + 3600 * int(h), timezone.utc).strftime("%m-%d %H:00")


def first_appearance(ids):
    """Distinct ids in order of first appearance, and the stream index of it."""
    uniq, first = np.unique(ids, return_index=True)
    order = np.argsort(first)
    return uniq[order], first[order]


def setup_plot():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "figure.dpi": 150, "savefig.bbox": "tight", "font.size": 9,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.alpha": 0.3,
    })
    return plt
