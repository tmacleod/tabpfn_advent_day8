"""Real numbers and real traces for the film: build/data.json. Needs data/raw (scripts/download_data.py)."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import wfdb

R = Path(__file__).resolve().parents[1]
S = json.loads((R / "results" / "summary.json").read_text())
A, P, F = S["arms"], S["pairs"], S["fold0"]
clips = json.loads((R / "docs" / "clips.json").read_text())
people = pd.read_csv(R / "results" / "people.csv")
beats = pd.read_parquet(R / "data" / "beats.parquet", columns=["rec", "person", "fold"]).drop_duplicates("person")
minis = []
for _, b in beats.iterrows():  # 2.5 s of each person's recording, one minute in
    db, r = b.rec.split("_")
    path = str(R / "data" / "raw" / db / r)
    fs = wfdb.rdheader(path).fs
    x = np.nan_to_num(wfdb.rdrecord(path, channels=[0], sampfrom=int(60 * fs), sampto=int(62.5 * fs)).p_signal[:, 0])
    x = x[np.linspace(0, len(x) - 1, 160).astype(int)] - np.median(x)
    minis.append(dict(fold=int(b.fold), trace=[round(float(v), 2) for v in x / (np.abs(x).max() or 1)]))
arm = lambda a: dict(caught=round(A[a]["per_person"]), tokens=round(A[a]["tokens"] / 4000), seconds=round((A[a]["fit_s"] + A[a]["predict_s"]) / 4))
runs = [json.loads(x) for x in open(R / "results" / "runs.jsonl")]
tok = {(r["arm"], r["fold"], r["rep"]): r["tokens"] for r in runs}
out = dict(
    plain=arm("raw_normal"), both=arm("raw_think_ids"), tag=arm("raw_normal_ids"),
    tests=[dict(gain=round(P[k]["gain"]), lo=round(P[k]["lo"]), hi=round(P[k]["hi"])) for k in
           ("think_ids - normal_ids", "think - normal", "raw_think_ids - raw_normal_ids")],
    five=dict(off=round(F["normal_ids"]["a"]), on=round(F["think_ids 300 s"]["a"]), bill=tok["think_ids_5min", 0, 0] / tok["normal_ids", 0, 0]),
    clips=clips[:2], minis=minis, people=len(people))
(R / "video" / "build").mkdir(exist_ok=True)
(R / "video" / "build" / "data.json").write_text(json.dumps(out))
print({k: v for k, v in out.items() if k not in ("clips", "minis")}, len(minis), np.bincount([m["fold"] for m in minis]))
