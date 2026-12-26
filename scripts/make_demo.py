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
    """``w``: one row per window, sorted by recording and time, with ``early`` and ``score``."""
    tied = w[w.score == 0]
    pick = {"gained": w.score.idxmax(), "lost": w.score.idxmin(), "tied": tied.early.idxmax()}
    rest = w.drop(index=list(pick.values()))
    pick |= {f"random {i + 1}": k for i, k in enumerate(rest.sample(3, random_state=0).index)}
    return pick


if __name__ == "__main__":
    d = pd.read_parquet(ROOT / "data" / "beats.parquet")
    y, fold = (d.y == 1).astype(int).to_numpy(), d.fold.to_numpy()
    d["off"], d["on"] = (flags(load(a, len(d)), y, fold) for a in ("normal_ids", "think_ids"))
    d["win"], d["early"], d["normal"] = (d.t // SECONDS).astype(int), y, d.y == 0
    for a in ("off", "on"):
        d[a + "_net"] = np.where(y == 1, d[a], -d[a].astype(int))
    w = d.groupby(["rec", "win"]).agg(early=("early", "sum"), normal=("normal", "sum"), on=("on_net", "sum"), off=("off_net", "sum"))
    w = w[(w.early >= 3) & (w.normal >= 5)].sort_index()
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
                          beats=[dict(t=round(float(t) - win * SECONDS, 3), kind=int(k), off=bool(o), on=bool(n))
                                 for t, k, o, n in zip(b.t, b.y, b.off, b.on)]))
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "clips.json").write_text(json.dumps(clips))
    print(len(w), "windows;", {c["name"]: (c["recording"], c["start"], c["score"]) for c in clips})
