"""UNDERSTAND: flow classification from headers, sizes and timing only (docs/02 5.6)."""
from __future__ import annotations

from laglens.core.contracts import Flow

# Fixed order: shared with ml/ (same function builds training and live vectors).
FEATURE_NAMES = ["is_udp", "remote_port", "kbps_up", "kbps_down", "pps_up", "pps_down",
                 "size_up", "size_down", "duration_s", "busy_frac"]

RTC_PORTS = ((3478, 3481), (8801, 8810), (19302, 19309), (50000, 50059))


def features(flow: Flow) -> dict:
    return {
        "is_udp": 1.0 if flow.proto == "udp" else 0.0,
        "remote_port": float(flow.remote_port),
        "kbps_up": flow.kbps_up, "kbps_down": flow.kbps_down,
        "pps_up": flow.pps_up, "pps_down": flow.pps_down,
        "size_up": flow.size_up, "size_down": flow.size_down,
        "duration_s": flow.duration_s, "busy_frac": flow.busy_frac,
    }


class RuleClassifier:
    """Baseline rules. predict() returns (cls, confidence, abstained)."""

    def __init__(self, abstain_below: float = 0.6):
        self.abstain_below = abstain_below

    def predict(self, flow: Flow) -> tuple[str, float, bool]:
        cls, conf = self._rules(flow)
        return cls, conf, conf < self.abstain_below

    @staticmethod
    def _rules(f: Flow) -> tuple[str, float]:
        udp = f.proto == "udp"
        total_kbps = f.kbps_up + f.kbps_down
        if udp and any(lo <= f.remote_port <= hi for lo, hi in RTC_PORTS):
            return "voice", 0.9
        if (udp and 15 <= max(f.pps_up, f.pps_down) <= 200
                and max(f.size_up, f.size_down) < 400 and total_kbps < 1500):
            return "game", 0.6
        if (f.remote_port == 443 and 500 <= f.kbps_down <= 25000 and f.busy_frac < 0.7):
            return "video", 0.6
        if max(f.kbps_up, f.kbps_down) > 5000 and f.busy_frac >= 0.9 and f.duration_s > 15:
            return "bulk", 0.7
        return "best_effort", 0.5


CLASSES = ["voice", "game", "video", "bulk", "best_effort"]
MIN_SAMPLES = 3


class MLClassifier:
    """Wraps a trained model. Falls back to RuleClassifier when no model is available.

    The model needs `predict_proba([vector]) -> [[p, ...]]` (or `predict` returning the same
    shape, as a LightGBM Booster does) and optionally `classes` (default CLASSES order).
    Vectors follow the model's own feature list: `feature_names=` if given, else the "features"
    field of the sibling json next to model_path (written by ml.train_classifier), else
    FEATURE_NAMES (old models without the field). Pass `model=` to inject one (tests);
    otherwise the file at model_path is loaded with lightgbm if both exist. `note` says why
    rules are used.
    """

    def __init__(self, model_path: str = "", abstain_below: float = 0.6, model=None,
                 feature_names: list | None = None):
        self.abstain_below = abstain_below
        self.rules = RuleClassifier(abstain_below)
        self.model = model
        self.note = ""
        self.feature_names = list(feature_names) if feature_names else list(FEATURE_NAMES)
        if self.model is None:
            self.model, self.note = self._load(model_path)
            if self.model is not None and not feature_names:
                names, bad = self._recorded_features(model_path)
                if bad:
                    self.model, self.note = None, bad
                elif names:
                    self.feature_names = names
        bad = [n for n in self.feature_names if n not in FEATURE_NAMES]
        if bad:
            self.model, self.note = None, f"unknown model features {bad}: using rules"

    @staticmethod
    def _recorded_features(model_path: str):
        """(features, error) from the json next to the model file. (None, '') for old models."""
        import json
        import os
        meta = os.path.splitext(model_path)[0] + ".json"
        if not os.path.exists(meta):
            return None, ""
        try:
            with open(meta) as fh:
                names = json.load(fh).get("features")
        except (OSError, ValueError) as e:
            return None, f"cannot read model metadata ({e.__class__.__name__}): using rules"
        if names is None:
            return None, ""
        if not isinstance(names, list) or not names:
            return None, "bad feature list in model metadata: using rules"
        return [str(n) for n in names], ""

    @staticmethod
    def _load(path: str):
        import os
        if not path or not os.path.exists(path):
            return None, f"model not found ({path or 'no path'}): using rules"
        try:
            import lightgbm  # only in ml/ environments
            return lightgbm.Booster(model_file=path), ""
        except Exception as e:  # missing package or unreadable file
            return None, f"cannot load model ({e.__class__.__name__}): using rules"

    @property
    def using_rules(self) -> bool:
        return self.model is None

    def predict(self, flow: Flow) -> tuple[str, float, bool]:
        if self.model is None:
            return self.rules.predict(flow)
        feats = features(flow)
        vec = [feats[n] for n in self.feature_names]
        try:
            fn = getattr(self.model, "predict_proba", None) or self.model.predict
            probs = list(fn([vec])[0])
            classes = list(getattr(self.model, "classes", None) or CLASSES)
            best = max(range(len(probs)), key=probs.__getitem__)
        except Exception as e:
            self.note = f"model failed ({e.__class__.__name__}): using rules"
            return self.rules.predict(flow)
        conf = float(probs[best])
        return classes[best], conf, conf < self.abstain_below


class Classifier:
    """Facade: UNKNOWN until 3 samples, sticky user corrections, ML or rules."""

    def __init__(self, cfg, model=None):
        c = cfg.classifier
        if c.mode == "ml":
            self.impl = MLClassifier(c.model_path, c.abstain_below, model)
        else:
            self.impl = RuleClassifier(c.abstain_below)
        self._seen: dict[str, int] = {}
        self._flow_fix: dict[str, str] = {}
        self._host_fix: dict[str, str] = {}

    @property
    def note(self) -> str:
        return getattr(self.impl, "note", "")

    def correct(self, flow_or_ip, cls: str) -> None:
        """Pin a class on a flow (Flow or key) until it ends, or on a host IP until cleared."""
        if cls not in CLASSES:
            raise ValueError(f"invalid class: {cls!r}")
        if isinstance(flow_or_ip, Flow):
            self._flow_fix[flow_or_ip.key] = cls
        elif "|" in str(flow_or_ip):
            self._flow_fix[str(flow_or_ip)] = cls
        else:
            self._host_fix[str(flow_or_ip)] = cls

    def clear_host(self, ip: str) -> None:
        self._host_fix.pop(ip, None)

    def classify(self, flows: list[Flow]) -> list[Flow]:
        keys = {f.key for f in flows}
        if keys:  # an empty list may be a failed read: keep state instead of wiping corrections
            self._seen = {k: n for k, n in self._seen.items() if k in keys}
            self._flow_fix = {k: c for k, c in self._flow_fix.items() if k in keys}
        for f in flows:
            n = self._seen[f.key] = self._seen.get(f.key, 0) + 1
            fix = self._flow_fix.get(f.key) or self._host_fix.get(f.lan_ip)
            if fix:
                f.cls, f.confidence, f.abstained, f.corrected = fix, 1.0, False, True
            elif n < MIN_SAMPLES:
                f.cls, f.confidence, f.abstained, f.corrected = "UNKNOWN", 0.0, True, False
            else:
                f.cls, f.confidence, f.abstained = self.impl.predict(f)
                f.corrected = False
        return flows
