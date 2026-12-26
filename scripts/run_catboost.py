"""Free baseline on the same rows and folds: untuned CatBoost, settings fixed before the TabPFN runs."""
import time

import numpy as np
import pandas as pd
from catboost import CatBoostClassifier

from run_tabpfn import ROOT, table

if __name__ == "__main__":
    d = pd.read_parquet(ROOT / "data" / "beats.parquet")
    for arm, name in (("normal", "catboost"), ("raw_normal", "raw_catboost")):
        for k in range(4):
            Xa, ya, Xb, idx = table(d, arm, k)
            t = time.perf_counter()
            m = CatBoostClassifier(iterations=300, learning_rate=0.06, depth=6, verbose=0, thread_count=16,
                                   random_seed=0, allow_writing_files=False).fit(Xa, ya)
            p = m.predict_proba(Xb)[:, 1]
            np.savez_compressed(ROOT / "results" / "preds" / f"{name}_{k}_0.npz", row=idx.astype("int32"), p=p.astype("float32"))
            print(name, k, round(time.perf_counter() - t, 1), "s")
