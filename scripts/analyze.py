"""Rebuild every number from saved predictions. No API key and no tokens needed."""
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

from scoring import catches, compare, overall, summary, verdict

ROOT = Path(__file__).resolve().parents[1]
PAIRS = [("think_ids", "normal"), ("think_ids", "normal_ids"), ("normal_ids", "normal"), ("normal_ids", "normal_scrambled"), ("think", "normal"),
         ("think_ids", "think"), ("think_ids", "think_scrambled"), ("raw_think_ids", "raw_normal"),
         ("raw_think_ids", "raw_normal_ids"), ("raw_think_ids", "normal"), ("normal", "raw_normal"), ("normal", "catboost"),
         ("catboost", "raw_catboost")]


def load(arm, n, rep=0):
    p = np.full(n, np.nan)
    for k in range(4):
        f = ROOT / "results" / "preds" / f"{arm}_{k}_{rep}.npz"
        if f.exists():
            z = np.load(f)
            p[z["row"]] = z["p"]
    return p


if __name__ == "__main__":
    d = pd.read_parquet(ROOT / "data" / "beats.parquet")
    y, fold = (d.y == 1).astype(int).to_numpy(), d.fold.to_numpy()
    person = d.person.astype("category").cat.codes.to_numpy().astype(int)
    n = np.bincount(person, y)
    runs = [json.loads(x) for x in open(ROOT / "results" / "runs.jsonl")] if (ROOT / "results" / "runs.jsonl").exists() else []
    arms = dict.fromkeys(a for pair in PAIRS for a in pair)
    P = {a: p for a in arms if not np.isnan(p := load(a, len(d))).any()}
    out = {"arms": {}, "pairs": {}}
    for a, p in P.items():
        r = [x for x in runs if x["arm"] == a and x["rep"] == 0]
        avg, pooled = summary(catches(p, y, fold, person), n)
        ap = np.mean([average_precision_score(y[fold == k], p[fold == k]) for k in range(4)])
        out["arms"][a] = dict(per_person=avg, pooled=pooled, average_precision=ap, tokens=sum(x["tokens"] for x in r),
                              fit_s=sum(x["fit_s"] for x in r), predict_s=sum(x["predict_s"] for x in r))
        print(f"{a:16s} caught/1000 {avg:5.0f} per person {pooled:5.0f} pooled  AP {ap:.3f}  {out['arms'][a]['tokens']:>9,} tokens")
    pairs = [(a, b) for a, b in PAIRS if a in P and b in P]
    with ProcessPoolExecutor(6) as pool:
        for (a, b), r in zip(pairs, pool.map(compare, *zip(*[(P[a], P[b], y, fold, person) for a, b in pairs]))):
            r["verdict"] = verdict(r)
            out["pairs"][f"{a} - {b}"] = r
            print(f"{a} - {b}: {r['gain']:+.0f} ({r['lo']:+.0f} to {r['hi']:+.0f}) per person, {r['gain_pooled']:+.0f} "
                  f"({r['lo_pooled']:+.0f} to {r['hi_pooled']:+.0f}) pooled, helped {r['helped']} hurt {r['hurt']} of {r['people']}: {r['verdict']}")
    q = [out["pairs"].get(f"think_ids - {b}") for b in ("normal", "normal_ids")]
    if all(q):
        out["overall"] = overall(*(x["verdict"] for x in q))
        print("OVERALL:", out["overall"])
    (ROOT / "results" / "summary.json").write_text(json.dumps(out, indent=1))
