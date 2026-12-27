"""Which switch pays on YOUR table: the ID column, Thinking, or neither? Three fits, one answer.

    python scripts/name_tag_test.py my.csv --target failed --group machine_id --quote   # price only
    python scripts/name_tag_test.py my.csv --target failed --group machine_id

Rows of one group never sit in both train and test. Yes/no targets; needs TABPFN_TOKEN.
"""
import argparse
import os
import time

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score
from sklearn.model_selection import StratifiedGroupKFold

STEPS = {"plain": (False, False), "+ IDs": (True, False), "+ IDs + Thinking": (True, True)}  # IDs, Thinking


def gain(y, a, b, group, draws=500):
    """Average precision of b minus a, with a 95% interval from resampling whole test groups."""
    who = pd.factorize(np.asarray(group))[0]
    rng, out = np.random.default_rng(0), []
    for _ in range(draws):
        w = np.bincount(rng.integers(0, who.max() + 1, who.max() + 1), minlength=who.max() + 1)[who]
        if (w * y).sum() and (w * (1 - y)).sum():
            out.append(average_precision_score(y, b, sample_weight=w) - average_precision_score(y, a, sample_weight=w))
    return (average_precision_score(y, b) - average_precision_score(y, a), *np.percentile(out, [2.5, 97.5]))


def word(lo, hi):
    return "helps" if lo > 0 else "hurts" if hi < 0 else "no clear gain"


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv")
    ap.add_argument("--target", required=True, help="column with two values")
    ap.add_argument("--positive", help="the value to find (default: the rarer one)")
    ap.add_argument("--group", required=True, help="column naming the person, machine, site...")
    ap.add_argument("--quote", action="store_true", help="print the price and stop")
    o = ap.parse_args()
    if "TABPFN_TOKEN" not in os.environ:
        raise SystemExit("set TABPFN_TOKEN first")
    d = pd.read_csv(o.csv).dropna(subset=[o.target, o.group]).reset_index(drop=True)
    t = d[o.target].astype(str)
    if t.nunique() != 2:
        raise SystemExit(f"{o.target} has {t.nunique()} values; this test needs exactly 2")
    positive = o.positive or t.value_counts().idxmin()
    if positive not in set(t):
        raise SystemExit(f"{positive!r} is not a value of {o.target}")
    y, X = (t == positive).astype(int).to_numpy(), d.drop(columns=[o.target])
    X[o.group] = "g" + X[o.group].astype(str)
    if X[o.group].nunique() < 8:
        raise SystemExit("too few groups to hold some out")
    tr, te = next(iter(StratifiedGroupKFold(4, shuffle=True, random_state=0).split(X, y, X[o.group])))
    held = X[o.group].iloc[te]
    print(f"{len(tr):,} rows to learn from, {len(te):,} to test on, {held.nunique()} groups held out, finding {o.target} = {positive}")

    from tabpfn_client import TabPFNClassifier

    from run_tabpfn import SECONDS, quote, used_and_limit
    tables = {s: X if ids else X.drop(columns=[o.group]) for s, (ids, _) in STEPS.items()}
    print(f"price: about {sum(quote(tables[s].iloc[tr], tables[s].iloc[te], think) for s, (_, think) in STEPS.items()):,} tokens")
    if o.quote:
        raise SystemExit
    p = {}
    for s, (ids, think) in STEPS.items():
        extra = dict(thinking_mode=True, thinking_effort="micro", thinking_timeout_s=SECONDS,
                     thinking_metric="average_precision") if think else {}
        before, t0 = used_and_limit()[0], time.perf_counter()
        m = TabPFNClassifier(model_path="v4_default", random_state=0, group_col=o.group if ids else None, **extra)
        m.fit(tables[s].iloc[tr], y[tr])
        p[s] = m.predict_proba(tables[s].iloc[te])[:, list(m.classes_).index(1)]
        print(f"{s:18s} average precision {average_precision_score(y[te], p[s]):.3f}  {time.perf_counter() - t0:4.0f} s  "
              f"{used_and_limit()[0] - before:>8,} tokens", flush=True)
    for name, a, b in (("ID column", "plain", "+ IDs"), ("Thinking", "+ IDs", "+ IDs + Thinking")):
        g, lo, hi = gain(y[te], p[a], p[b], held)
        print(f"{name}: {g:+.3f} ({lo:+.3f} to {hi:+.3f}), {word(lo, hi)}")
