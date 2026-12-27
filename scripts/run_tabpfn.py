"""TabPFN-4 runs: every call is quoted first, and nothing runs past the caps.

    python scripts/run_tabpfn.py --arms normal think_ids --folds 0 1 2 3 [--quote]

One JSON line per run goes to results/runs.jsonl, test scores to results/preds/. Finished runs are skipped.
"""
import argparse
import json
import os
import re
import time
from pathlib import Path

import numpy as np
import pandas as pd

from build_beats import RAW, REL

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "results" / "runs.jsonl"
PER_PERSON = 400
SECONDS = 60
ACCOUNT_RESERVE = 800_000   # left for our other entry on the same account
PROJECT_CAP = 3_000_000
ARMS = {  # features, Thinking, person IDs
    "normal":          dict(cols=RAW + REL, think=False, ids=None),
    "normal_ids":      dict(cols=RAW + REL, think=False, ids="true"),
    "normal_scrambled": dict(cols=RAW + REL, think=False, ids="scrambled"),
    "think_ids":       dict(cols=RAW + REL, think=True, ids="true"),
    "think_ids_5min":  dict(cols=RAW + REL, think=True, ids="true", seconds=300),
    "think":           dict(cols=RAW + REL, think=True, ids=None),
    "think_scrambled": dict(cols=RAW + REL, think=True, ids="scrambled"),
    "raw_normal":      dict(cols=RAW, think=False, ids=None),
    "raw_normal_ids":  dict(cols=RAW, think=False, ids="true"),
    "raw_normal_codes": dict(cols=RAW, think=False, ids="codes"),
    "raw_think_ids":   dict(cols=RAW, think=True, ids="true"),
}


def scramble(ids: pd.Series, seed: int) -> pd.Series:
    """The same IDs dealt to random rows: group sizes stay, meaning goes."""
    return pd.Series(np.random.default_rng(seed).permutation(ids.to_numpy()), index=ids.index)


def code_names(people) -> dict:
    """One random code per person: rows still belong together, but the name says nothing (no database, no order)."""
    people = sorted(set(people))
    codes = np.random.default_rng(8).choice(16 ** 8, len(people), replace=False)
    return {p: f"{c:08x}" for p, c in zip(people, codes)}


def table(d: pd.DataFrame, arm: str, fold: int):
    """(train X, train y, test X, test row numbers). Test people never appear in train."""
    a = ARMS[arm]
    tr, te = d[(d.fold != fold) & (d.order <= PER_PERSON)], d[d.fold == fold]
    Xa, Xb = tr[a["cols"]].copy(), te[a["cols"]].copy()
    if a["ids"]:
        Xa["person"] = scramble(tr.person, fold) if a["ids"] == "scrambled" else tr.person
        Xb["person"] = te.person   # real test IDs in every arm that has IDs
        if a["ids"] == "codes":
            names = code_names(d.person)
            Xa["person"], Xb["person"] = tr.person.map(names), te.person.map(names)
    return Xa, (tr.y == 1).astype(int).to_numpy(), Xb, te.index.to_numpy()


def used_and_limit():
    from tabpfn_client import config
    return tuple(int(v) for v in re.search(r"used (\d+) of the allowed limit of (\d+)", config.get_api_usage()).groups())


def daily_left():
    """Tokens left today on the account; every project shares the daily limit (resets at 00:00 UTC)."""
    from tabpfn_client.client import ServiceClient
    from tabpfn_client.config import get_access_token
    u = ServiceClient.get_api_usage(get_access_token())
    return u["daily_token_limit"] - u["daily_tokens_used"]


def records():
    return [json.loads(x) for x in RUNS.read_text().splitlines()] if RUNS.exists() else []


def quote(Xa, Xb, think, seconds=SECONDS):
    from tabpfn_client.cost import estimate_cost as cost
    if not think:
        return cost(Xa, Xb).estimated_cost
    fit = cost(Xa, operation="thinking_fit", thinking_effort="micro").estimated_cost * seconds / 300
    return int(fit + cost(Xa, Xb, operation="thinking_predict").estimated_cost)


def execute(key, Xa, ya, Xb, idx, think, group, quote_only=False, seconds=SECONDS):
    """Quote, check the caps, fit, score, and save one run. ``key`` names it in runs.jsonl."""
    from importlib.metadata import version

    from tabpfn_client import TabPFNClassifier
    done = records()
    if any(all(r.get(k) == v for k, v in key.items()) for r in done):
        return print("already done", key)
    q, (used, limit) = quote(Xa, Xb, think, seconds), used_and_limit()
    spent = sum(r["tokens"] for r in done)
    print(f"{key} train {Xa.shape} test {Xb.shape} quote {q:,} project {spent:,} account {used:,}/{limit:,}", flush=True)
    if quote_only:
        return
    if used + q > limit - ACCOUNT_RESERVE or spent + q > PROJECT_CAP:
        raise SystemExit("stopped: over a token cap")
    if q > (left := daily_left()):
        raise SystemExit(f"stopped: {left:,} tokens left today, this run needs {q:,}")
    extra = dict(thinking_mode=True, thinking_effort="micro", thinking_timeout_s=seconds,
                 thinking_metric="average_precision") if think else {}
    m = TabPFNClassifier(model_path="v4_default", random_state=0, group_col=group, **extra)
    name = f"{key['arm']}_{key['fold']}_{key['rep']}"
    saved = ROOT / "data" / "fits" / f"{name}.json"
    paid = saved.with_suffix(".paid")
    if paid.exists():  # an earlier run paid for this fit and then stopped: score it, don't fit again
        m, fit = TabPFNClassifier.load_model(saved), json.loads(paid.read_text())
    else:
        t0 = time.perf_counter(); m.fit(Xa, ya)
        t1 = time.perf_counter()
        saved.parent.mkdir(exist_ok=True)
        m.save_model(saved)
        fit = dict(fit_s=round(t1 - t0, 1), tokens_fit=used_and_limit()[0] - used)
        paid.write_text(json.dumps(fit))
    before = used_and_limit()[0]
    t2 = time.perf_counter(); p = m.predict_proba(Xb)[:, list(m.classes_).index(1)]
    t3 = time.perf_counter(); end = used_and_limit()[0]
    np.savez_compressed(ROOT / "results" / "preds" / f"{name}.npz", row=np.asarray(idx, "int32"), p=p.astype("float32"))
    rec = {**key, "n_train": len(Xa), "n_test": len(Xb), "columns": Xa.shape[1], "positives_train": int(ya.sum()),
           **fit, "predict_s": round(t3 - t2, 1), "tokens": fit["tokens_fit"] + end - before,
           "tokens_quoted": q, "client": version("tabpfn-client"),
           "served": (m._last_meta or {}).get("billing_model_version"), "when": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    with RUNS.open("a") as f:
        f.write(json.dumps(rec) + "\n")
    print("  ", rec, flush=True)


def run(d, arm, fold, rep, quote_only):
    a = ARMS[arm]
    execute(dict(arm=arm, fold=fold, rep=rep), *table(d, arm, fold), a["think"], "person" if a["ids"] else None, quote_only,
            a.get("seconds", SECONDS))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--arms", nargs="+", choices=list(ARMS), required=True)
    ap.add_argument("--folds", nargs="+", type=int, default=[0, 1, 2, 3])
    ap.add_argument("--rep", type=int, default=0, help="1, 2... repeat the identical call")
    ap.add_argument("--quote", action="store_true", help="only print quotes, spend nothing")
    o = ap.parse_args()
    if "TABPFN_TOKEN" not in os.environ:
        raise SystemExit("set TABPFN_TOKEN first")
    d = pd.read_parquet(ROOT / "data" / "beats.parquet")
    for f in o.folds:
        for arm in o.arms:
            run(d, arm, f, o.rep, o.quote)
