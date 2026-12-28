"""The missing control in "The Thinking Switch" (Agnaldo Calvi Benvenho, MIT licence): the ID column with Thinking OFF.

    git clone https://github.com/abenvenho/tabpfn-thinking-switch DIR && git -C DIR checkout 8204210
    python DIR/scripts/prepare_data.py --datasets cmapss backblaze      # about 1 GB
    python scripts/run_rival.py DIR [--quote]

Their code draws the splits, so their published scores can be compared with ours split by split. First it repeats two
of their plain runs: if those don't match what they published, it stops. Rules: PROTOCOL.md, Addendum 7.
"""
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

from run_tabpfn import ACCOUNT_RESERVE, daily_left, records, used_and_limit

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "rival_runs.jsonl"
CAP = 3_200_671
SPENT_ELSEWHERE = 86_753   # trying scripts/name_tag_test.py
CELLS = [("backblaze", 21_000), ("cmapss", 20_000), ("backblaze", 70_000), ("backblaze", 2_100), ("cmapss", 2_000)]
SCORE = {"backblaze": "auc_pr", "cmapss": "rmse_log"}
MARGIN = {"backblaze": .02, "cmapss": .01}   # their own "helps" thresholds
THINK, PLAIN = "thinking 2m+ctx", "normal"


def published(folder: Path):
    """Their scores: {(dataset, rows, mode, seed): score} from the main phase."""
    rows = [json.loads(x) for x in (folder / "results" / "runs.jsonl").read_text().splitlines()]
    return {(r["dataset"], r["n_train"], r["mode_label"], r["seed"]): r[SCORE[r["dataset"]]] for r in rows
            if r["dataset"] in SCORE and r["status"] == "ok" and r["phase"] == "p1_main" and r["positive_rate"] != .02}


def ours():
    return [json.loads(x) for x in OUT.read_text().splitlines()] if OUT.exists() else []


def table(folder, dataset, n, seed, ids):
    from thinking_switch import datasets
    from thinking_switch.config import DEFAULT_POSITIVE_RATE, Cell
    frame = datasets.load(dataset)
    cell = Cell("p1_main", dataset, n, seed, positive_rate=DEFAULT_POSITIVE_RATE.get(dataset))
    Xa, ya, Xb, yb, meta = datasets.make_split(cell, frame)
    assert not set(frame.loc[Xa.index, "_group"]) & set(meta["_group"])
    if ids:
        Xa = Xa.assign(entity_id=frame.loc[Xa.index, "_group"].astype(str).to_numpy())
        Xb = Xb.assign(entity_id=meta["_group"].astype(str).to_numpy())
    return Xa, ya, Xb, yb


def run(folder, dataset, n, seed, ids, quote_only):
    from tabpfn_client import TabPFNClassifier, TabPFNRegressor
    from tabpfn_client.cost import estimate_cost
    from thinking_switch import metrics
    key = dict(dataset=dataset, n_train=n, seed=seed, ids=ids)
    for r in ours():
        if all(r[k] == v for k, v in key.items()):
            return r["score"]
    Xa, ya, Xb, yb = table(folder, dataset, n, seed, ids)
    q = estimate_cost(Xa, Xb).estimated_cost
    used, limit = used_and_limit()
    spent = SPENT_ELSEWHERE + sum(r["tokens"] for r in records() + ours())
    print(f"{key} train {Xa.shape} test {Xb.shape} quote {q:,} door {spent:,}", flush=True)
    if quote_only:
        return None
    if spent + q > CAP or used + q > limit - ACCOUNT_RESERVE or q > daily_left():
        raise SystemExit("stopped: over a token cap")
    classify = SCORE[dataset] == "auc_pr"
    m = (TabPFNClassifier if classify else TabPFNRegressor)(model_path="v4_default", group_col="entity_id" if ids else None)
    t0 = time.perf_counter()
    m.fit(Xa, ya)
    if classify:
        p = np.asarray(m.predict_proba(Xb))[:, 1]
        score = metrics.classification(yb.to_numpy(), p)["auc_pr"]
    else:
        lo, p, hi = np.asarray(m.predict(Xb, output_type="quantiles", quantiles=[.1, .5, .9]))
        score = metrics.regression(yb.to_numpy(), lo, p, hi)["rmse_log"]
    seconds = time.perf_counter() - t0
    np.savez_compressed(ROOT / "results" / "preds" / f"rival_{dataset}_{n}_{seed}_{'ids' if ids else 'plain'}.npz",
                        row=np.asarray(Xb.index, "int32"), p=p.astype("float32"), y=yb.to_numpy().astype("float32"))
    rec = {**key, "score": score, "seconds": round(seconds, 1), "tokens": used_and_limit()[0] - used, "tokens_quoted": q,
           "when": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    with OUT.open("a") as f:
        f.write(json.dumps(rec) + "\n")
    print("  ", rec, flush=True)
    return score


def report(folder):
    """Every comparison as a gain (positive is better), per split, with the verdict from Addendum 7."""
    pub, mine, out = published(folder), {(r["dataset"], r["n_train"], r["seed"]): r["score"] for r in ours() if r["ids"]}, {}
    for ds, n in sorted(CELLS):
        if not all((ds, n, s) in mine for s in range(3)):
            continue
        sign, m = (1 if SCORE[ds] == "auc_pr" else -1), MARGIN[ds]
        plain, think, tag = (np.array([f(s) for s in range(3)]) for f in
                             (lambda s: pub[ds, n, PLAIN, s], lambda s: pub[ds, n, THINK, s], lambda s: mine[ds, n, s]))
        both, tag_gain, switch = sign * (think - plain), sign * (tag - plain), sign * (think - tag)
        if switch.mean() >= m and (switch > 0).all():
            v = "THINKING PAYS"
        elif switch.mean() < m and tag_gain.mean() >= m and (tag_gain > 0).all():
            v = "THE ID EXPLAINS IT"
        else:
            v = "CAN'T TELL"
        out[f"{ds} {n}"] = dict(plain=plain.mean(), ids=tag.mean(), ids_thinking=think.mean(), ids_and_thinking_minus_plain=both.tolist(),
                                ids_minus_plain=tag_gain.tolist(), thinking_minus_ids=switch.tolist(), verdict=v)
        show = lambda g: f"{g.mean():+.3f} ({', '.join(f'{x:+.3f}' for x in g)})"
        print(f"{ds} {n:,}: plain {plain.mean():.3f}, ID {tag.mean():.3f}, ID+Thinking {think.mean():.3f} | both-plain {show(both)}"
              f" | ID-plain {show(tag_gain)} | Thinking-ID {show(switch)}: {v}")
    (ROOT / "results" / "rival.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    folder, quote_only = Path(sys.argv[1]).resolve(), "--quote" in sys.argv
    sys.path.insert(0, str(folder))
    if "--report" not in sys.argv:
        if "TABPFN_TOKEN" not in os.environ:
            raise SystemExit("set TABPFN_TOKEN first")
        pub = published(folder)
        for ds, n in CELLS[:2]:
            s = run(folder, ds, n, 0, False, quote_only)
            if s is not None:
                print(f"rebuild check {ds} {n}: ours {s:.4f}, published {pub[ds, n, PLAIN, 0]:.4f}")
                if abs(s - pub[ds, n, PLAIN, 0]) > .002:
                    raise SystemExit("stopped: their plain run doesn't rebuild, so the splits may differ")
        for ds, n in CELLS:
            for seed in range(3):
                run(folder, ds, n, seed, True, quote_only)
    if not quote_only:
        report(folder)
