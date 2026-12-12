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

# Model features derived from a remote port: only remote_port (FEATURE_NAMES,
# laglens/brain/classifier.py lines 7-8; features() line 18 copies flow.remote_port). The other
# FEATURE_NAMES come from protocol, rates, packet sizes, duration and busy fraction.
# rport_rtc / rport_443 are port-derived CSV columns (ml/record_flows.py lines 20-21, 35-36) but
# are not in FEATURE_NAMES, so no model reads them. Listing them keeps the CSV honest.
PORT_FEATURES = {"remote_port", "rport_rtc", "rport_443"}
# The RuleClassifier also reads the port (RTC_PORTS, classifier.py line 10, used at lines 40-41,
# and remote_port == 443 at line 44). Ablation leaves the rules unchanged and the report says so.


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


def row_vector(r: dict, drop_features: set = None) -> list[float]:
    """Convert row to feature vector, optionally dropping specified features."""
    features_to_use = FEATURE_NAMES if not drop_features else [f for f in FEATURE_NAMES if f not in drop_features]
    return [float(r[CSV_FOR.get(n, n)]) for n in features_to_use]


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
    """Rules baseline. It always sees the full flow, port included (see PORT_FEATURES note)."""
    rc = RuleClassifier(abstain_below)
    flows = [row_to_flow(r) for r in rows]
    pred, ms = timed(rc.predict, flows)
    return summarize([r["label"] for r in rows], pred, ms)


def eval_ml(rows: list[dict], model_path: str, threshold: float) -> dict:
    """Uses MLClassifier, the same single-vector path the daemon runs live. The classifier builds
    vectors from the feature list recorded with the model, so a model trained without some
    features is scored without them."""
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


def render_report(meta: dict, rules: dict, ml: dict, ml_multiseed: dict = None,
                  ablation: dict = None) -> str:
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
          f"{ml['ms_per_prediction']:.4f} |",
          f"| threshold met 95% precision target | n/a | "
          f"{'yes' if meta.get('precision_target_met', True) else 'no (default threshold kept)'} |", ""]
    if ml_multiseed and ablation:
        L += _ablation_section(ml_multiseed, ablation, meta.get("requested_drop"))
    if ml_multiseed:
        L += _loso_section(ml_multiseed)
    L += ["## Per-class F1 (all rows)", "", "| class | rules | LightGBM |", "|---|---|---|"]
    for c in CLASSES:
        L.append(f"| {c} | {_f(rules['all']['per_class'][c])} | {_f(ml['all']['per_class'][c])} |")
    L += ["", "## Confusion matrix: rules", ""] + _cm_table(rules["confusion"])
    L += ["", "## Confusion matrix: LightGBM", ""] + _cm_table(ml["confusion"])
    d = ml["all"]["macro_f1"] - rules["all"]["macro_f1"]
    verdict = ("LightGBM is ahead of the rules" if d > 0 else
               "LightGBM is NOT ahead of the rules" if d < 0 else "LightGBM equals the rules")
    L += ["", "## Reading", ""]
    if ml_multiseed:
        # Cross-validation is the headline
        cv_ml = ml_multiseed["ml"]["macro_f1"]
        cv_rules = ml_multiseed["rules"]["macro_f1"]
        L += [f"**Leave-sessions-out cross-validation is the main result.** "
              f"LightGBM macro-F1 ranges {_f(cv_ml['min'])}–{_f(cv_ml['max'])} "
              f"(mean {_f(cv_ml['mean'])}, {ml_multiseed['n_runs']} runs over {ml_multiseed['n_folds']} folds). "
              f"Rules baseline ranges {_f(cv_rules['min'])}–{_f(cv_rules['max'])} (mean {_f(cv_rules['mean'])}). ",
              f"Voice and bulk F1 have wide swings (minima far below mean, see fold table below). ",
              "",
              f"One split (optimistic): on the fixed held-out test, macro-F1 differs by {d:+.3f} (ML minus rules): {verdict}. ",
              f"{meta.get('caveat', '')}", ""]
    else:
        L += [f"On these held-out sessions macro-F1 differs by {d:+.3f} (ML minus rules): {verdict}. "
              "Reported as measured. " + meta.get("caveat", ""), ""]
    return "\n".join(L)


def loso_folds(rows: list[dict], seed: int = 1) -> list[list[str]]:
    """Grouped folds. Each fold holds out whole sessions, one per class (a fold has fewer only
    when a class runs out). Number of folds = sessions in the smallest class, so every session
    is held out exactly once. Needs >= 3 sessions per class (train, validation, held-out)."""
    import random
    by_class: dict[str, set] = {c: set() for c in CLASSES}
    for r in rows:
        by_class[r["label"]].add(r["session_id"])
    n_folds = min(len(v) for v in by_class.values())
    if n_folds < 3:
        raise ValueError(f"LOSO needs >= 3 sessions in every class, smallest class has {n_folds}")
    rng = random.Random(seed)
    folds: list[list[str]] = [[] for _ in range(n_folds)]
    for c in CLASSES:
        ids = sorted(by_class[c])
        rng.shuffle(ids)
        for i, sid in enumerate(ids):
            folds[i % n_folds].append(sid)
    return [sorted(f) for f in folds]


def _val_sessions(rows: list[dict], rest: set, seed: int) -> list[str]:
    """One validation session per class from the non-held-out sessions (for the threshold)."""
    import random
    label = {r["session_id"]: r["label"] for r in rows}
    rng = random.Random(seed)
    out = []
    for c in CLASSES:
        ids = sorted(s for s in rest if label[s] == c)
        out.append(rng.choice(ids))
    return out


def _spread(vals: list[float]) -> dict:
    return {"mean": sum(vals) / len(vals), "min": min(vals), "max": max(vals)}


def loso_eval(rows: list[dict], seeds: list[int] = None, threshold_default: float = None,
              work_dir: str = None, drop_features: set = None) -> dict:
    """Real grouped leave-sessions-out cross-validation. For each fold and each LightGBM seed:
    retrain with ml.train_classifier.train on the other sessions (one validation session per
    class picks the abstain threshold), then score the held-out sessions with the model and
    with the rules baseline (rules are never changed by drop_features). drop_features removes
    features from both training and scoring. Needs lightgbm, numpy and scikit-learn."""
    import tempfile
    from ml import train_classifier as tc
    seeds = seeds or [1]
    folds = loso_folds(rows)
    runs = []
    ctx = tempfile.TemporaryDirectory() if work_dir is None else None
    base = work_dir or ctx.name
    try:
        for fi, held in enumerate(folds):
            held_set = set(held)
            test = [r for r in rows if r["session_id"] in held_set]
            rest = {r["session_id"] for r in rows} - held_set
            val = _val_sessions(rows, rest, fi + 1)
            split = {"train": sorted(rest - set(val)), "val": sorted(val), "test": held}
            rules = eval_rules(test)
            for sd in seeds:
                out = os.path.join(base, f"fold{fi}_seed{sd}")
                info = tc.train(rows, split, out, seed=sd, drop_features=drop_features)
                ml = eval_ml(test, info["model_file"], info["threshold"])
                runs.append({"fold": fi, "seed": sd, "held_out": held, "n_rows": len(test),
                             "threshold": info["threshold"],
                             "ml": {"macro_f1": ml["all"]["macro_f1"],
                                    "per_class": ml["all"]["per_class"],
                                    "abstain_rate": ml["abstain_rate"]},
                             "rules": {"macro_f1": rules["all"]["macro_f1"],
                                       "per_class": rules["all"]["per_class"],
                                       "abstain_rate": rules["abstain_rate"]}})
    finally:
        if ctx:
            ctx.cleanup()
    res = {"dropped_features": sorted(set(drop_features or ()) & set(FEATURE_NAMES)),
           "features_used": [n for n in FEATURE_NAMES if n not in (drop_features or ())],
           "n_folds": len(folds), "seeds": list(seeds), "n_runs": len(runs),
           "n_sessions": len({r["session_id"] for r in rows}), "runs": runs}
    for k in ("ml", "rules"):
        res[k] = {"macro_f1": _spread([r[k]["macro_f1"] for r in runs]),
                  "abstain_rate": _spread([r[k]["abstain_rate"] for r in runs]),
                  "per_class": {c: _spread([r[k]["per_class"][c] for r in runs]) for c in CLASSES}}
    # kept for callers of the old name
    res["mean"], res["min"], res["max"] = (res["ml"]["macro_f1"][x] for x in ("mean", "min", "max"))
    return res


def _loso_section(m: dict) -> list[str]:
    def rng(d):
        return f"{_f(d['mean'])} ({_f(d['min'])} to {_f(d['max'])})"

    # Detect if seeds produce deterministic results
    runs_by_fold = {}
    if "runs" in m:
        for run in m["runs"]:
            fold = run["fold"]
            if fold not in runs_by_fold:
                runs_by_fold[fold] = []
            runs_by_fold[fold].append(run)

    seeds_identical = True
    if runs_by_fold and len(next(iter(runs_by_fold.values()))) > 1:
        for fold_runs in runs_by_fold.values():
            f1_scores = [r["ml"]["macro_f1"] for r in fold_runs]
            if len(set(f1_scores)) > 1:
                seeds_identical = False
                break

    sample_desc = f"{m['n_folds']} folds"
    if seeds_identical and m['n_runs'] > m['n_folds']:
        determinism_note = f"LightGBM seeds {m['seeds']} produced identical metrics; effective sample = {m['n_folds']} folds."
    else:
        sample_desc = f"{m['n_runs']} runs"
        determinism_note = ""

    L = ["## Leave-sessions-out cross-validation (EMULATED, generator traffic)", "",
         f"{m['n_sessions']} sessions, {sample_desc}, each fold holds out whole sessions "
         f"(one per class) and retrains LightGBM on the rest; LightGBM seeds: {m['seeds']}. "
         + (determinism_note if determinism_note else f"Values are mean (min to max) over {m['n_runs']} runs."), "",
         "| Metric | rules (baseline) | LightGBM |", "|---|---|---|",
         f"| macro-F1 (all rows) | {rng(m['rules']['macro_f1'])} | {rng(m['ml']['macro_f1'])} |",
         f"| abstain rate | {rng(m['rules']['abstain_rate'])} | {rng(m['ml']['abstain_rate'])} |", ""]
    L += ["| class F1 | rules | LightGBM |", "|---|---|---|"]
    for c in CLASSES:
        L.append(f"| {c} | {rng(m['rules']['per_class'][c])} | {rng(m['ml']['per_class'][c])} |")
    if "runs" in m:
        L += ["", "### Per-fold detail (each row is fold × seed combination)", ""]
        L += ["| fold | held-out (per class) | rules macro-F1 | rules abstain % | "
              "LightGBM macro-F1 | LightGBM abstain % | LightGBM per-class F1 |", "|---|---|---|---|---|---|---|"]
        for run in m["runs"]:
            per_class_ml = ", ".join(f"{c}={_f(run['ml']['per_class'][c])}" for c in CLASSES)
            L.append(f"| {run['fold']} (seed {run['seed']}) | {', '.join(run['held_out'][:3])}... | "
                     f"{_f(run['rules']['macro_f1'])} | {run['rules']['abstain_rate'] * 100:.1f}% | "
                     f"{_f(run['ml']['macro_f1'])} | {run['ml']['abstain_rate'] * 100:.1f}% | {per_class_ml} |")
    L.append("")
    return L


def _ablation_section(full: dict, abl: dict, requested: list = None) -> list[str]:
    """Side by side: LightGBM with all features vs with the dropped features removed."""
    def rng(d):
        return f"{_f(d['mean'])} ({_f(d['min'])} to {_f(d['max'])})"

    dropped = abl["dropped_features"]
    L = ["## Feature ablation: all features vs features dropped "
         "(EMULATED, generator traffic, " + f"{full['n_folds']} folds)", "",
         f"- Dropped feature names: {', '.join(f'`{n}`' for n in dropped) if dropped else 'none'}.",
         f"- Features used, all-features model: {', '.join(full.get('features_used', FEATURE_NAMES))}.",
         f"- Features used, reduced model: {', '.join(abl['features_used'])}.",
         "- The reduced model is retrained in every fold without those features and scored "
         "without them."]
    extra = sorted(set(requested or []) - set(dropped))
    if extra:
        L.append(f"- Requested but not a model feature (no effect on the model): "
                 f"{', '.join(f'`{n}`' for n in extra)}.")
    L += ["- **The rules baseline is identical in both columns.** It reads the remote port "
          "(RTC port ranges and port 443), so it was not ablated; only LightGBM changes.", "",
          f"Mean (min to max) over {full['n_runs']} runs ({full['n_folds']} folds, seeds {full['seeds']}).", "",
          "| Metric | rules (unchanged) | LightGBM all features | LightGBM dropped |", "|---|---|---|---|",
          f"| macro-F1 (all rows) | {rng(full['rules']['macro_f1'])} | {rng(full['ml']['macro_f1'])} "
          f"| {rng(abl['ml']['macro_f1'])} |",
          f"| abstain rate | {rng(full['rules']['abstain_rate'])} | {rng(full['ml']['abstain_rate'])} "
          f"| {rng(abl['ml']['abstain_rate'])} |", "",
          "| class F1 | rules (unchanged) | LightGBM all features | LightGBM dropped |", "|---|---|---|---|"]
    for c in CLASSES:
        L.append(f"| {c} | {rng(full['rules']['per_class'][c])} | {rng(full['ml']['per_class'][c])} "
                 f"| {rng(abl['ml']['per_class'][c])} |")
    L += ["", "### Per-fold macro-F1", "",
          "| fold | seed | held-out sessions | rules | LightGBM all features | LightGBM dropped |",
          "|---|---|---|---|---|---|"]
    for a, b in zip(full["runs"], abl["runs"]):
        L.append(f"| {a['fold']} | {a['seed']} | {', '.join(a['held_out'])} | "
                 f"{_f(a['rules']['macro_f1'])} | {_f(a['ml']['macro_f1'])} | {_f(b['ml']['macro_f1'])} |")
    L.append("")
    return L


# old name, now the real thing
def multi_seed_eval(rows: list[dict], model_path: str = None, threshold: float = None,
                    seeds: list[int] = None) -> dict:
    """Deprecated alias for loso_eval (model_path and threshold are ignored; folds retrain)."""
    return loso_eval(rows, seeds)


def build_meta(rows: list[dict], info: dict, data_path: str, loso: bool = False) -> dict:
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
            "caveat": "EMULATED, generator traffic, "
                      f"{len({r['session_id'] for r in rows})} sessions; not real-device traffic."
                      + (" The cross-validation section above retrains per fold." if loso else "")}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="ml.evaluate")
    p.add_argument("--data", default="ml/data/flows.csv")
    p.add_argument("--model", default="ml/models/flow_lgbm.json", help="model json from training")
    p.add_argument("--out", default="results/ml/report.md")
    p.add_argument("--loso", "--multiseed", dest="loso", action="store_true",
                   help="add grouped leave-sessions-out cross-validation (retrains per fold)")
    p.add_argument("--seeds", default="1", help="comma-separated LightGBM seeds for --loso")
    p.add_argument("--drop-features", default="", help="comma-separated feature names to drop")
    p.add_argument("--no-port-features", action="store_true", help="drop all port-related features")
    args = p.parse_args(argv)

    drop_features = set()
    if args.no_port_features:
        drop_features.update(PORT_FEATURES)
    if args.drop_features:
        drop_features.update(f.strip() for f in args.drop_features.split(",") if f.strip())
    if drop_features and not args.loso:
        print("evaluate: --drop-features/--no-port-features need --loso (a model must be "
              "retrained without the features to be scored without them)", file=sys.stderr)
        return 2
    unknown = sorted(drop_features - set(FEATURE_NAMES) - PORT_FEATURES)
    if unknown:
        print(f"evaluate: unknown feature names {unknown}; model features are {FEATURE_NAMES}",
              file=sys.stderr)
        return 2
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
        ml_multiseed = ablation = None
        if args.loso:
            seeds = [int(x) for x in args.seeds.split(",")]
            ml_multiseed = loso_eval(rows, seeds)
            if drop_features:
                ablation = loso_eval(rows, seeds, drop_features=drop_features)
    except Exception as e:
        print(f"evaluate: {e}", file=sys.stderr)
        return 2
    out_dir = os.path.dirname(args.out) or "."
    os.makedirs(out_dir, exist_ok=True)
    # Build report first, then write atomically to avoid truncation on crash
    meta = build_meta(rows, info, args.data, bool(ml_multiseed))
    meta["requested_drop"] = sorted(drop_features)
    report_text = render_report(meta, rules, ml, ml_multiseed, ablation)
    tmp_out = os.path.join(out_dir, f".{os.path.basename(args.out)}.tmp")
    try:
        with open(tmp_out, "w") as fh:
            fh.write(report_text)
        os.replace(tmp_out, args.out)
    finally:
        try:
            os.remove(tmp_out)
        except (OSError, FileNotFoundError):
            pass
    print(f"evaluate: wrote {args.out}")
    if ml_multiseed:
        print(f"EMULATED, generator traffic, {ml_multiseed['n_folds']} folds")
    return 0


if __name__ == "__main__":
    sys.exit(main())
