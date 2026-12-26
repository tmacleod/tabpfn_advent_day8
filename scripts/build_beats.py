"""One row per heartbeat, from the experts' beat positions. No label is used to build a feature.

Classes follow the AAMI grouping: 0 normal, 1 supraventricular ("early beat"), 2 ventricular.
Fusion, paced and unclassifiable beats count for timing but are not rows. The four recordings
with pacemakers are left out, as is standard. Recordings 201 and 202 are the same person.
"""
import warnings
from fractions import Fraction
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd
import wfdb
from scipy.signal import butter, resample_poly, sosfiltfilt
from sklearn.model_selection import StratifiedGroupKFold

warnings.filterwarnings("ignore", category=DeprecationWarning, message="rd")
ROOT = Path(__file__).resolve().parents[1]
FS = 128
CLASS = {**dict.fromkeys("NLRej", 0), **dict.fromkeys("AaJS", 1), **dict.fromkeys("VE", 2)}
OTHER_BEATS = set("FQ/f?nBr")
PACED = {"102", "104", "107", "217"}
RAW = ["rr", "rr_next", "rr_prev"] + [f"w{i}" for i in range(40)]
REL = ["rel_loc", "rel_med", "rel_next", "rel_pair", "rel_corr", "rel_dist"]


def features(t: np.ndarray, x: np.ndarray) -> pd.DataFrame:
    """Features from beat times ``t`` (s) and the filtered 128 Hz trace ``x`` of one recording."""
    rr, nx = np.diff(t, prepend=np.nan), np.append(np.diff(t), np.nan)
    s = pd.Series(rr)
    usual = np.nanmedian(rr)
    d = pd.DataFrame({"rr": rr, "rr_next": nx, "rr_prev": s.shift(1)})
    recent = s.shift(1).rolling(10, min_periods=3).median().to_numpy()
    d["rel_loc"], d["rel_med"] = rr / recent, rr / usual      # against the last 10 beats / the usual beat
    d["rel_next"], d["rel_pair"] = nx / usual, rr / nx
    k = np.round(t * FS).astype(int)
    good = (k > 40) & (k < len(x) - 60)
    w = np.full((len(k), 80), np.nan)
    w[good] = x[k[good][:, None] + np.arange(-32, 48)]
    w /= np.nanstd(x)
    typical = np.nanmedian(w[good], 0)
    z = lambda a: (a - a.mean(-1, keepdims=True)) / (a.std(-1, keepdims=True) + 1e-6)
    d["rel_corr"] = (z(w) * z(typical)).mean(1)               # likeness to this person's typical beat
    d["rel_dist"] = np.sqrt(((w - typical) ** 2).mean(1))
    d[[f"w{i}" for i in range(40)]] = w.reshape(-1, 40, 2).mean(2)
    return d


def recording(job) -> pd.DataFrame:
    db, rec = job
    path = str(ROOT / "data" / "raw" / db / rec)
    ann, sig = wfdb.rdann(path, "atr"), wfdb.rdrecord(path, channels=[0])
    keep = [i for i, c in enumerate(ann.symbol) if c in CLASS or c in OTHER_BEATS]
    f = Fraction(FS / sig.fs).limit_denominator(200)
    x = resample_poly(np.nan_to_num(sig.p_signal[:, 0]), f.numerator, f.denominator)
    x = sosfiltfilt(butter(3, [0.5, 40], "band", fs=FS, output="sos"), x)
    t = ann.sample[keep] / sig.fs
    d = features(t, x)
    d.insert(0, "y", [CLASS.get(ann.symbol[i], -1) for i in keep])
    d.insert(0, "t", t)
    d.insert(0, "rec", f"{db}_{rec}")
    d.insert(0, "person", f"{db}_{'201' if db == 'mitdb' and rec == '202' else rec}")
    return d[d.y >= 0]


def build() -> pd.DataFrame:
    raw = ROOT / "data" / "raw"
    jobs = [(db, r) for db in ("mitdb", "svdb") for r in (raw / db / "RECORDS").read_text().split()
            if not (db == "mitdb" and r in PACED)]
    with Pool(8) as pool:
        d = pd.concat(pool.map(recording, jobs), ignore_index=True)
    many = d.groupby("person").y.transform(lambda v: int((v == 1).sum() >= 10))
    d.insert(0, "fold", 0)
    for k, (_, te) in enumerate(StratifiedGroupKFold(4, shuffle=True, random_state=42).split(d, many, d.person)):
        d.loc[te, "fold"] = k
    # at most 400 training beats per person: a fixed random order, shared by every arm
    d.insert(1, "order", pd.Series(np.random.default_rng(0).random(len(d))).groupby(d.person).rank().astype(int))
    d[RAW + REL] = d[RAW + REL].astype("float32")
    return d


if __name__ == "__main__":
    d = build()
    d.to_parquet(ROOT / "data" / "beats.parquet")
    f = d.groupby("person").agg(fold=("fold", "first"), beats=("y", "size"), early=("y", lambda v: (v == 1).sum()),
                                ventricular=("y", lambda v: (v == 2).sum()))
    f.to_csv(ROOT / "results" / "people.csv")
    print(len(d), "beats", len(f), "people, early", f.early.sum(), "in", (f.early >= 10).sum(), "people with 10+")
    print(f.groupby("fold").agg(people=("beats", "size"), beats=("beats", "sum"), early=("early", "sum")))
