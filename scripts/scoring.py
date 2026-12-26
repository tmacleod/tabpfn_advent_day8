"""Scoring fixed before any TabPFN run (see PROTOCOL.md)."""
import numpy as np

FALSE_FLAGS = 0.01   # 10 false flags per 1,000 other beats, set separately in each fold
MIN_BEATS = 10       # people with fewer early beats don't enter the per-person average
WORTH = 20           # smallest gain worth paying for, per 1,000 early beats


def prepare(p, y, fold, person):
    """Sort each fold once, so that every bootstrap draw only has to re-weight people."""
    folds = []
    for k in np.unique(fold):
        neg, pos = (fold == k) & (y == 0), (fold == k) & (y == 1)
        o, q = np.argsort(-p[neg], kind="stable"), np.argsort(-p[pos], kind="stable")
        folds.append((p[neg][o], person[neg][o], p[pos][q], person[pos][q]))
    return folds, person.max() + 1


def catches(p, y=None, fold=None, person=None, w=None):
    """Per-person count of early beats caught. ``w`` weights people (bootstrap); default 1 each.
    ``p`` is an array of scores, or the result of ``prepare``."""
    folds, size = p if isinstance(p, tuple) else prepare(p, y, fold, person)
    w = np.ones(size) if w is None else w
    got = np.zeros(size)
    for s, who, sp, whop in folds:
        c = np.cumsum(w[who])
        # lowest cut-off whose flagged weight stays within the allowance; ties are never flagged
        thr = s[min(np.searchsorted(c, FALSE_FLAGS * c[-1], side="right"), len(s) - 1)]
        got += np.bincount(whop[:np.searchsorted(-sp, -thr, side="left")], minlength=size)
    return got


def summary(got, n, w=None):
    """(average per person, pooled), both per 1,000 early beats."""
    w = np.ones(len(n)) if w is None else w
    ok = n >= MIN_BEATS
    return 1000 * np.average(got[ok] / n[ok], weights=w[ok]), 1000 * (w * got).sum() / (w * n).sum()


def compare(pa, pb, y, fold, person, draws=1000, seed=0):
    """Arm a minus arm b: people are resampled within folds, cut-offs are recomputed every draw."""
    n = np.bincount(person, y, minlength=person.max() + 1)
    pf = np.zeros(len(n), int)
    pf[person] = fold
    pa, pb = prepare(pa, y, fold, person), prepare(pb, y, fold, person)
    ga, gb = catches(pa), catches(pb)
    a, b = np.array(summary(ga, n)), np.array(summary(gb, n))
    rng, out = np.random.default_rng(seed), []
    for _ in range(draws):
        w = np.zeros(len(n))
        for k in np.unique(pf):
            i = np.where(pf == k)[0]
            w[i] = np.bincount(rng.integers(0, len(i), len(i)), minlength=len(i))
        out.append(np.subtract(summary(catches(pa, w=w), n, w),
                               summary(catches(pb, w=w), n, w)))
    lo, hi = np.percentile(out, [2.5, 97.5], axis=0)
    ok = n >= MIN_BEATS
    return dict(a=a[0], b=b[0], gain=a[0] - b[0], lo=lo[0], hi=hi[0], a_pooled=a[1], b_pooled=b[1],
                gain_pooled=a[1] - b[1], lo_pooled=lo[1], hi_pooled=hi[1],
                helped=int((ga > gb)[ok].sum()), hurt=int((ga < gb)[ok].sum()), people=int(ok.sum()))


def verdict(r):
    if r["gain"] >= WORTH and r["lo"] > 0 and r["gain_pooled"] > 0:
        return "ON"
    if r["hi"] < 0:
        return "HURTS"
    return "OFF" if r["hi"] < WORTH else "CAN'T TELL"


def overall(vs_plain, vs_same_ids):
    """Thinking must beat both cheap options; failing against either one is enough to leave it off."""
    v = {vs_plain, vs_same_ids}
    if v == {"ON"}:
        return "ON"
    if v == {"HURTS"}:
        return "HURTS"
    return "OFF" if v & {"OFF", "HURTS"} else "CAN'T TELL"
