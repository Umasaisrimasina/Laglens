"""Train the LightGBM flow classifier (docs/02 section 8, spec 07 task 4).

  python3 -m ml.train_classifier --data ml/data/flows.csv --out ml/models

Needs lightgbm, scikit-learn and numpy (imported lazily, only in train()). The session
split, threshold choice and metrics are stdlib so they are testable anywhere.
Writes <out>/flow_lgbm.txt (Booster, loaded by MLClassifier) and <out>/flow_lgbm.json
(features, labels, threshold, split, validation metrics). Run ml.evaluate for the report.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys

from laglens.brain.classifier import CLASSES, FEATURE_NAMES
from ml.evaluate import f1_scores, load_rows, row_vector

MIN_SESSIONS_PER_CLASS = 3
TARGET_PRECISION = 0.95
DEFAULT_THRESHOLD = 0.6


def split_sessions(rows: list[dict], seed: int = 1, val_frac: float = 0.2,
                   test_frac: float = 0.2) -> dict[str, list[str]]:
    """Split whole sessions into train/val/test, stratified by class (no row-level leakage)."""
    by_class: dict[str, set] = {c: set() for c in CLASSES}
    owner: dict[str, str] = {}
    for r in rows:
        sid = r["session_id"]
        if owner.setdefault(sid, r["label"]) != r["label"]:
            raise ValueError(f"session {sid} has more than one label")
        by_class[r["label"]].add(sid)
    rng = random.Random(seed)
    out: dict[str, list[str]] = {"train": [], "val": [], "test": []}
    for c in CLASSES:
        ids = sorted(by_class[c])
        if len(ids) < MIN_SESSIONS_PER_CLASS:
            raise ValueError(f"class {c}: {len(ids)} sessions, need >= {MIN_SESSIONS_PER_CLASS} "
                             "(train, validation and test each need one)")
        rng.shuffle(ids)
        n_test = max(1, round(len(ids) * test_frac))
        n_val = max(1, round(len(ids) * val_frac))
        out["test"] += ids[:n_test]
        out["val"] += ids[n_test:n_test + n_val]
        out["train"] += ids[n_test + n_val:]
    return {k: sorted(v) for k, v in out.items()}


def choose_threshold(confs: list[float], correct: list[bool],
                     target: float = TARGET_PRECISION) -> tuple[float, bool]:
    """Lowest confidence t such that predictions with conf >= t have precision >= target.
    Returns (t, met). If no t reaches the target, returns (DEFAULT_THRESHOLD, False)."""
    pairs = sorted(zip(confs, correct), reverse=True)
    best = None
    hits = 0
    for i, (c, ok) in enumerate(pairs, 1):
        hits += ok
        # evaluate at the end of each run of equal confidences
        if (i == len(pairs) or pairs[i][0] != c) and hits / i >= target:
            best = c
    return (best, True) if best is not None else (DEFAULT_THRESHOLD, False)


def train(rows: list[dict], split: dict[str, list[str]], out_dir: str, seed: int = 1,
          drop_features: set = None) -> dict:
    """Train on FEATURE_NAMES minus drop_features. The json records the features actually used
    ("features", in vector order) and the ones removed ("dropped_features")."""
    import numpy as np
    from lightgbm import LGBMClassifier

    drop = set(drop_features or ())
    used_features = [n for n in FEATURE_NAMES if n not in drop]
    if not used_features:
        raise ValueError("drop_features removes every feature")

    def part(name):
        ids = set(split[name])
        sel = [r for r in rows if r["session_id"] in ids]
        return (np.array([row_vector(r, drop) for r in sel], dtype=float),
                np.array([CLASSES.index(r["label"]) for r in sel]))

    xtr, ytr = part("train")
    xva, yva = part("val")
    if set(ytr) != set(range(len(CLASSES))):
        missing = [CLASSES[i] for i in range(len(CLASSES)) if i not in set(ytr)]
        raise ValueError(f"training split lacks classes: {missing}")
    clf = LGBMClassifier(n_estimators=200, num_leaves=31, random_state=seed, verbose=-1)
    clf.fit(xtr, ytr)
    proba = clf.predict_proba(xva)  # columns follow clf.classes_ == 0..4 == CLASSES order
    best = proba.argmax(axis=1)
    conf = proba.max(axis=1)
    thr, met = choose_threshold([float(c) for c in conf], [bool(b == y) for b, y in zip(best, yva)])
    os.makedirs(out_dir, exist_ok=True)
    txt = os.path.join(out_dir, "flow_lgbm.txt")
    clf.booster_.save_model(txt)
    val_f1 = f1_scores([CLASSES[i] for i in yva], [CLASSES[i] for i in best])
    info = {"features": used_features,
            "dropped_features": [n for n in FEATURE_NAMES if n in drop], "labels": CLASSES, "model_file": txt,
            "threshold": thr, "precision_target": TARGET_PRECISION, "precision_target_met": met,
            "train_sessions": split["train"], "val_sessions": split["val"],
            "test_sessions": split["test"],
            "metrics": {"val_macro_f1": val_f1["macro_f1"], "val_rows": int(len(yva)),
                        "train_rows": int(len(ytr))}}
    with open(os.path.join(out_dir, "flow_lgbm.json"), "w") as fh:
        json.dump(info, fh, indent=2)
    return info


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="ml.train_classifier")
    p.add_argument("--data", default="ml/data/flows.csv")
    p.add_argument("--out", default="ml/models")
    p.add_argument("--seed", type=int, default=1)
    args = p.parse_args(argv)
    try:
        rows = load_rows(args.data)
        split = split_sessions(rows, args.seed)
        info = train(rows, split, args.out)
    except (OSError, ValueError) as e:
        print(f"train_classifier: {e}", file=sys.stderr)
        return 2
    except ImportError as e:
        print(f"train_classifier: missing package ({e}); install lightgbm scikit-learn numpy "
              "in the ML environment", file=sys.stderr)
        return 2
    print(f"train_classifier: wrote {args.out}/flow_lgbm.{{txt,json}} "
          f"threshold={info['threshold']:.3f} val macro-F1={info['metrics']['val_macro_f1']:.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
