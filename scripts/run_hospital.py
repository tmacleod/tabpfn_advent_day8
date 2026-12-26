"""The second kind of table (1.4 rows per person), where we bet Thinking isn't worth it. One patient-grouped split.

Data: UCI "Diabetes 130-US hospitals" (CC BY 4.0), diabetic_data.csv in data/.
"""
import argparse

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

from run_tabpfn import ROOT, execute

ARMS = {"hospital_normal": (False, None), "hospital_normal_ids": (False, "person"), "hospital_think_ids": (True, "person")}
CALLED = 0.10


def load():
    d = pd.read_csv(ROOT / "data" / "diabetic_data.csv", na_values="?", low_memory=False)
    d = d[~d.discharge_disposition_id.isin([11, 13, 14, 19, 20, 21])].reset_index(drop=True)  # died or hospice
    y, person = (d.readmitted == "<30").astype(int).to_numpy(), "p" + d.patient_nbr.astype(str)
    X = d.drop(columns=["encounter_id", "patient_nbr", "readmitted"])
    for c in X:
        if X[c].dtype == object or c.endswith("_id"):
            X[c] = X[c].astype(str)
    tr, te = next(iter(StratifiedGroupKFold(5, shuffle=True, random_state=42).split(X, y, person)))
    return X, y, person, tr, te


def score(draws=2000):
    """Readmissions found per 1,000 calls; interval from resampling patients."""
    X, y, person, tr, te = load()
    who = person.iloc[te].astype("category").cat.codes.to_numpy()
    called = {}
    for arm in ARMS:
        z = np.load(ROOT / "results" / "preds" / f"{arm}_0_0.npz")
        assert (z["row"] == te).all()
        c = np.zeros(len(te), int)
        c[np.argsort(-z["p"], kind="stable")[:int(CALLED * len(te))]] = 1
        called[arm] = c
    out = {a: 1000 * y[te][c == 1].mean() for a, c in called.items()}
    rng = np.random.default_rng(0)
    for b in ("hospital_normal", "hospital_normal_ids"):
        s = np.bincount(who, (called["hospital_think_ids"] - called[b]) * y[te])
        boot = [1000 * s[rng.integers(0, len(s), len(s))].sum() / called[b].sum() for _ in range(draws)]
        out[f"hospital_think_ids - {b}"] = dict(gain=1000 * s.sum() / called[b].sum(), lo=np.percentile(boot, 2.5), hi=np.percentile(boot, 97.5))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--quote", action="store_true")
    o = ap.parse_args()
    X, y, person, tr, te = load()
    for arm, (think, group) in ARMS.items():
        Z = X.assign(person=person) if group else X
        execute(dict(arm=arm, fold=0, rep=0), Z.iloc[tr], y[tr], Z.iloc[te], te, think, group, o.quote)
    if not o.quote:
        print(score())
