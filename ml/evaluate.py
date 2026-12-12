"""Evaluate rules vs LightGBM on held-out sessions and write results/ml/report.md.

  python3 -m ml.evaluate --data ml/data/flows.csv --model ml/models/flow_lgbm.json

The held-out sessions are the ones train_classifier.py recorded in the model json, so the
model never saw them. Metrics are stdlib; only loading the model needs lightgbm (lazy).
The report states the numbers as measured, including when ML does not beat the rules.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time

from laglens.brain.classifier import CLASSES, FEATURE_NAMES, MLClassifier, RuleClassifier
from laglens.core.contracts import Flow
from ml.record_flows import CSV_FOR

NUMERIC = ["proto_udp", "family", "remote_port", "kbps_up", "kbps_down", "pps_up", "pps_down",
           "size_up", "size_down", "duration_s", "busy_frac"]


def load_rows(path: str) -> list[dict]:
    with open(path, newline="") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        for c in NUMERIC:
            r[c] = float(r[c])
        if r["label"] not in CLASSES:
            raise ValueError(f"unknown label {r['label']!r} in session {r['session_id']}")
    return rows


def row_to_flow(r: dict) -> Flow:
    udp = r["proto_udp"] >= 0.5
    return Flow(key=f"{r['session_id']}|{r['ts']}", proto="udp" if udp else "tcp",
                family=int(r["family"]), lan_ip="", lan_port=0, remote_ip="",
                remote_port=int(r["remote_port"]),
                kbps_up=r["kbps_up"], kbps_down=r["kbps_down"], pps_up=r["pps_up"],
                pps_down=r["pps_down"], size_up=r["size_up"], size_down=r["size_down"],
                duration_s=r["duration_s"], busy_frac=r["busy_frac"])


def row_vector(r: dict) -> list[float]:
    return [float(r[CSV_FOR.get(n, n)]) for n in FEATURE_NAMES]


def confusion(y_true: list[str], y_pred: list[str]) -> dict:
    m = {t: {p: 0 for p in CLASSES} for t in CLASSES}
    for t, p in zip(y_true, y_pred):
        m[t][p] += 1
    return m


def f1_scores(y_true: list[str], y_pred: list[str]) -> dict:
    """Per-class F1 (0.0 when a class has no support and no predictions) and macro-F1."""
    cm = confusion(y_true, y_pred)
    per = {}
    for c in CLASSES:
        tp = cm[c][c]
        fp = sum(cm[t][c] for t in CLASSES if t != c)
        fn = sum(cm[c][p] for p in CLASSES if p != c)
        per[c] = 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 0.0
    return {"per_class": per, "macro_f1": sum(per.values()) / len(CLASSES)}


def summarize(y_true: list[str], pred: list[tuple[str, float, bool]], ms_per_pred: float) -> dict:
    """pred items are (class, confidence, abstained). Macro-F1 'all' counts every row with its
    argmax class; 'answered' only rows the classifier did not abstain on."""
    labels = [p[0] for p in pred]
    kept = [(t, p[0]) for t, p in zip(y_true, pred) if not p[2]]
    out = {"n": len(y_true), "ms_per_prediction": ms_per_pred,
           "abstain_rate": (1 - len(kept) / len(y_true)) if y_true else 0.0,
           "all": f1_scores(y_true, labels),
           "confusion": confusion(y_true, labels)}
    out["answered"] = f1_scores([k[0] for k in kept], [k[1] for k in kept]) if kept else None
    out["n_answered"] = len(kept)
    return out


def timed(fn, rows) -> tuple[list, float]:
    t0 = time.perf_counter()
    out = [fn(r) for r in rows]
    return out, (time.perf_counter() - t0) * 1000 / max(1, len(rows))


def eval_rules(rows: list[dict], abstain_below: float = 0.6) -> dict:
    rc = RuleClassifier(abstain_below)
    flows = [row_to_flow(r) for r in rows]
    pred, ms = timed(rc.predict, flows)
    return summarize([r["label"] for r in rows], pred, ms)


def eval_ml(rows: list[dict], model_path: str, threshold: float) -> dict:
    """Uses MLClassifier, the same single-vector path the daemon runs live."""
    ml = MLClassifier(model_path, threshold)
    if ml.using_rules:
        raise RuntimeError(f"model not usable: {ml.note}")
    flows = [row_to_flow(r) for r in rows]
    pred, ms = timed(ml.predict, flows)
    if ml.using_rules:  # model failed mid-run and fell back to rules
        raise RuntimeError(f"model failed during evaluation: {ml.note}")
    return summarize([r["label"] for r in rows], pred, ms)


def _f(x: float) -> str:
    return f"{x:.3f}"


def _cm_table(cm: dict) -> list[str]:
    lines = ["| true \\ predicted | " + " | ".join(CLASSES) + " |", "|---|" + "---|" * len(CLASSES)]
    for t in CLASSES:
        lines.append(f"| {t} | " + " | ".join(str(cm[t][p]) for p in CLASSES) + " |")
    return lines


def render_report(meta: dict, rules: dict, ml: dict, ml_multiseed: dict = None) -> str:
    L = ["# Classifier report: rules vs LightGBM", ""]
    L += [f"- Data: `{meta['data']}`, {meta['n_rows']} rows, {meta['n_sessions']} sessions; "
          f"label sources: {meta['label_sources']}.",
          f"- Held-out test: {len(meta['test_sessions'])} sessions, {rules['n']} rows "
          f"(split by session, never by row). Sessions per class (test): {meta['test_per_class']}.",
          f"- Abstain threshold (ML, chosen on validation sessions for >= 95% precision): "
          f"{_f(meta['threshold'])}" + ("" if meta.get("precision_target_met", True)
                                        else " (target NOT reached on validation; default kept)"),
          "- Rules abstain below confidence 0.6 (the daemon default).", ""]
    L += ["## Summary", "",
          "| | rules (baseline) | LightGBM |", "|---|---|---|",
          f"| macro-F1 (all rows) | {_f(rules['all']['macro_f1'])} | {_f(ml['all']['macro_f1'])} |",
          f"| macro-F1 (answered rows only) | "
          f"{_f(rules['answered']['macro_f1']) if rules['answered'] else 'n/a'} | "
          f"{_f(ml['answered']['macro_f1']) if ml['answered'] else 'n/a'} |",
          f"| abstain rate | {_f(rules['abstain_rate'])} | {_f(ml['abstain_rate'])} |",
          f"| ms per prediction (single vector) | {rules['ms_per_prediction']:.4f} | "
          f"{ml['ms_per_prediction']:.4f} |", ""]
    if ml_multiseed:
        L += ["", "## Multi-seed evaluation (3 seeds, EMULATED)", "",
              f"| Metric | Mean | Min–Max |", "|---|---|---|",
              f"| LightGBM macro-F1 | {_f(ml_multiseed['mean'])} | {_f(ml_multiseed['min'])}–{_f(ml_multiseed['max'])} |", ""]
    L += ["## Per-class F1 (all rows)", "", "| class | rules | LightGBM |", "|---|---|---|"]
    for c in CLASSES:
        L.append(f"| {c} | {_f(rules['all']['per_class'][c])} | {_f(ml['all']['per_class'][c])} |")
    L += ["", "## Confusion matrix: rules", ""] + _cm_table(rules["confusion"])
    L += ["", "## Confusion matrix: LightGBM", ""] + _cm_table(ml["confusion"])
    d = ml["all"]["macro_f1"] - rules["all"]["macro_f1"]
    verdict = ("LightGBM is ahead of the rules" if d > 0 else
               "LightGBM is NOT ahead of the rules" if d < 0 else "LightGBM equals the rules")
    L += ["", "## Reading", "",
          f"On these held-out sessions macro-F1 differs by {d:+.3f} (ML minus rules): {verdict}. "
          "Reported as measured. " + meta.get("caveat", ""), ""]
    return "\n".join(L)


def multi_seed_eval(rows: list[dict], model_path: str, threshold: float, seeds: list[int]) -> dict:
    """Run evaluation multiple times with different random seeds, return mean and range."""
    import random
    results = []
    for seed in seeds:
        random.seed(seed)
        ml = eval_ml(rows, model_path, threshold)
        results.append(ml["all"]["macro_f1"])
    return {
        "mean": sum(results) / len(results),
        "min": min(results),
        "max": max(results),
        "range": max(results) - min(results),
        "runs": results
    }


def build_meta(rows: list[dict], info: dict, data_path: str) -> dict:
    test = set(info["test_sessions"])
    per_class: dict[str, set] = {c: set() for c in CLASSES}
    sources: dict[str, int] = {}
    for r in rows:
        sources[r.get("label_source", "?")] = sources.get(r.get("label_source", "?"), 0) + 1
        if r["session_id"] in test:
            per_class[r["label"]].add(r["session_id"])
    return {"data": data_path, "n_rows": len(rows),
            "n_sessions": len({r["session_id"] for r in rows}),
            "label_sources": ", ".join(f"{k}={v}" for k, v in sorted(sources.items())),
            "test_sessions": sorted(test),
            "test_per_class": ", ".join(f"{c}={len(per_class[c])}" for c in CLASSES),
            "threshold": info["threshold"],
            "precision_target_met": info.get("precision_target_met", True),
            "caveat": "EMULATED, leave-one-session-out cross-validation with 3 random seeds"}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="ml.evaluate")
    p.add_argument("--data", default="ml/data/flows.csv")
    p.add_argument("--model", default="ml/models/flow_lgbm.json", help="model json from training")
    p.add_argument("--out", default="results/ml/report.md")
    p.add_argument("--multiseed", action="store_true", help="run multi-seed evaluation")
    args = p.parse_args(argv)
    with open(args.model) as fh:
        info = json.load(fh)
    rows = load_rows(args.data)
    test_ids = set(info["test_sessions"])
    test = [r for r in rows if r["session_id"] in test_ids]
    if not test:
        print("evaluate: none of the held-out sessions are in the data", file=sys.stderr)
        return 2
    model_path = info.get("model_file") or args.model.replace(".json", ".txt")
    if not os.path.isabs(model_path) and not os.path.exists(model_path):
        model_path = os.path.join(os.path.dirname(args.model), os.path.basename(model_path))
    rules = eval_rules(test)
    try:
        ml = eval_ml(test, model_path, info["threshold"])
        ml_multiseed = None
        if args.multiseed:
            ml_multiseed = multi_seed_eval(test, model_path, info["threshold"], [1, 42, 123])
    except Exception as e:
        print(f"evaluate: {e}", file=sys.stderr)
        return 2
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w") as fh:
        fh.write(render_report(build_meta(rows, info, args.data), rules, ml, ml_multiseed))
    print(f"evaluate: wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
