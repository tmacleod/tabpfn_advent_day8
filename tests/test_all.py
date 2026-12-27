import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build_beats import features  # noqa: E402
from run_tabpfn import ARMS, scramble, table  # noqa: E402
from scoring import catches, compare, overall, summary, verdict  # noqa: E402

rng = np.random.default_rng(0)
N = 40_000
person = np.sort(rng.integers(0, 40, N))
fold = person % 4
y = (rng.random(N) < 0.05).astype(int)
good, noise = y + rng.normal(0, 0.5, N), rng.random(N)


def test_false_flags_stay_within_the_allowance():
    for k in range(4):
        i = (fold == k) & (y == 0)
        swapped = 1 - y  # count flagged normals by asking who passes the same cut-off
        thr = np.sort(good[i])[::-1][int(0.01 * i.sum())]
        assert (good[i] > thr).mean() <= 0.01
        got = catches(good, y, fold, person)[np.unique(person[fold == k])].sum()
        assert got == ((good > thr) & (y == 1) & (fold == k)).sum()
    assert swapped.sum() == (y == 0).sum()


def test_constant_scores_catch_nothing():
    assert catches(np.ones(N), y, fold, person).sum() == 0


def test_weights_equal_duplicated_people():
    w = np.ones(40); w[3] = 2
    dup = np.r_[np.arange(N), np.where(person == 3)[0]]
    a = catches(good, y, fold, person, w)
    b = catches(good[dup], y[dup], fold[dup], person[dup])
    b[3] /= 2
    assert np.allclose(a, b)


def test_compare_finds_a_real_gain_and_no_gain():
    r = compare(good, noise, y, fold, person, draws=100)
    assert verdict(r) == "ON" and r["lo"] > 0
    r = compare(good, good, y, fold, person, draws=50)
    assert r["gain"] == r["lo"] == r["hi"] == 0 and verdict(r) == "OFF"


def test_verdicts():
    v = lambda g, lo, hi, p=1: verdict(dict(gain=g, lo=lo, hi=hi, gain_pooled=p))
    assert v(30, 5, 60) == "ON" and v(30, 5, 60, -1) == "CAN'T TELL" and v(15, 5, 25) == "CAN'T TELL"
    assert v(5, -5, 15) == "OFF" and v(-20, -40, -1) == "HURTS" and v(30, -5, 60) == "CAN'T TELL"
    assert overall("ON", "ON") == "ON" and overall("ON", "OFF") == "OFF" and overall("ON", "CAN'T TELL") == "CAN'T TELL"
    assert overall("HURTS", "HURTS") == "HURTS" and overall("ON", "HURTS") == "OFF"


def test_features_need_no_labels_and_find_an_early_beat():
    t = np.cumsum(np.full(200, 0.8)); t[100] -= 0.3
    d = features(t, rng.normal(size=int(t[-1] * 128) + 200))
    assert d.rel_loc.idxmin() == 100 and abs(d.rel_loc[50] - 1) < 1e-6


def frame():
    d = pd.DataFrame({"fold": fold, "order": pd.Series(noise).groupby(person).rank().astype(int), "y": y,
                      "person": [f"p{i}" for i in person]})
    from build_beats import RAW, REL
    for c in RAW + REL:
        d[c] = rng.random(N).astype("float32")
    return d


def test_no_person_is_in_both_train_and_test_and_arms_share_rows():
    d, rows = frame(), []
    for arm in ARMS:
        Xa, ya, Xb, idx = table(d, arm, 1)
        ids = d.person.to_numpy()
        assert set(ids[Xa.index]).isdisjoint(ids[idx]) and len(Xb) == (fold == 1).sum()
        assert d.loc[Xa.index].groupby("person").size().max() <= 400
        assert ("person" in Xa) == (ARMS[arm]["ids"] is not None)
        assert not {"y", "fold", "order", "rec", "t"} & set(Xa)
        rows.append(tuple(Xa.index))
    assert len(set(rows)) == 1


def test_scrambled_ids_keep_group_sizes_only():
    ids = pd.Series([f"p{i}" for i in person])
    s = scramble(ids, 0)
    assert s.value_counts().sort_index().equals(ids.value_counts().sort_index()) and (s != ids).mean() > 0.9


def test_clips_follow_the_rule():
    from make_demo import choose
    w = pd.DataFrame({"rec": list("aabbcdefg"), "win": range(9), "early": [3, 9, 5, 4, 6, 3, 3, 3, 3],
                      "score": [2, 0, 0, -3, 0, 2, 1, -1, 0]}).set_index(["rec", "win"])
    c = choose(w)
    assert (c["gained"], c["lost"], c["tied"]) == (("a", 0), ("b", 3), ("c", 4))
    assert len({k[0] for k in c.values()}) == 6


def test_name_tag_test_sees_a_real_gain_and_not_a_fake_one():
    from name_tag_test import gain, word
    g, lo, hi = gain(y, noise, good, person, draws=60)
    assert g > 0 and word(lo, hi) == "helps"
    assert word(*gain(y, good, noise, person, draws=60)[1:]) == "hurts"
    assert gain(y, good, good, person, draws=20) == (0, 0, 0)
