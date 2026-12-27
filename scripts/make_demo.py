"""Pick the page's heart clips by the rule in PROTOCOL.md and export them to docs/clips.json."""
import json

import numpy as np
import pandas as pd
import wfdb

from analyze import load
from scoring import FALSE_FLAGS
from run_tabpfn import ROOT

SECONDS = 20


def flags(p, y, fold):
    out = np.zeros(len(p), bool)
    for k in np.unique(fold):
        i = fold == k
        s = np.sort(p[i & (y == 0)])[::-1]
        out[i] = p[i] > s[int(np.floor(FALSE_FLAGS * len(s)))]
    return out


def choose(w: pd.DataFrame) -> dict:
    """``w``: one row per window, indexed by (rec, win) and sorted, with ``early`` and ``score``. One clip per recording."""
    pick, left = {}, w
    for name in ("gained", "lost", "tied", "random 1", "random 2", "random 3"):
        k = {"gained": lambda: left.score.idxmax(), "lost": lambda: left.score.idxmin(),
             "tied": lambda: left[left.score == 0].early.idxmax()}.get(name, lambda: left.sample(1, random_state=0).index[0])()
        pick[name] = k
        left = left[left.index.get_level_values("rec") != k[0]]
    return pick


if __name__ == "__main__":
    d = pd.read_parquet(ROOT / "data" / "beats.parquet")
    y, fold = (d.y == 1).astype(int).to_numpy(), d.fold.to_numpy()
    d["plain"], d["off"], d["on"] = (flags(load(a, len(d)), y, fold) for a in ("normal", "normal_ids", "think_ids"))
    d["win"], d["early"], d["normal"], d["ventricular"] = (d.t // SECONDS).astype(int), y, d.y == 0, d.y == 2
    for a in ("off", "on"):
        d[a + "_net"] = np.where(y == 1, d[a], -d[a].astype(int))
    # an unclassified beat is not a row, so the time since the last row is longer than the beat interval
    d["rr_gap"] = d.groupby("rec").t.diff() - d.rr
    w = d.groupby(["rec", "win"]).agg(early=("early", "sum"), normal=("normal", "sum"), on=("on_net", "sum"), off=("off_net", "sum"),
                                    ventricular=("ventricular", "sum"), gap=("rr_gap", "max"))
    w = w[(w.early >= 3) & (w.normal >= 5) & (w.ventricular == 0) & (w.gap.fillna(0) < 0.01)].sort_index()
    w["score"] = w.on - w.off
    clips = []
    for name, (rec, win) in choose(w).items():
        db, r = rec.split("_")
        path = str(ROOT / "data" / "raw" / db / r)
        fs = wfdb.rdheader(path).fs
        x = wfdb.rdrecord(path, channels=[0], sampfrom=int(win * SECONDS * fs), sampto=int((win + 1) * SECONDS * fs)).p_signal[:, 0]
        b = d[(d.rec == rec) & (d.win == win)]
        step = np.linspace(0, len(x) - 1, SECONDS * 100).astype(int)
        clips.append(dict(name=name, recording=rec, start=int(win * SECONDS), score=int(w.score[(rec, win)]),
                          trace=[round(float(v), 3) for v in np.nan_to_num(x[step] - np.nanmedian(x))],
                          beats=[dict(t=round(float(t) - win * SECONDS, 3), kind=int(k), plain=bool(p), off=bool(o), on=bool(n))
                                 for t, k, p, o, n in zip(b.t, b.y, b.plain, b.off, b.on)]))
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "clips.json").write_text(json.dumps(clips))
    print(len(w), "windows;", {c["name"]: (c["recording"], c["start"], c["score"]) for c in clips})
