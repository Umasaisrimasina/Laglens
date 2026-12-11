"""Config loader (docs/02 section 3). Stdlib only.

load(path) -> Config. Required keys missing, wrong types and broken JSON raise
ConfigError with the key path (e.g. "missing key: wans[0].iface").
Keys starting with "_" are ignored; other unknown keys log a warning.
"""
import json
import logging
from dataclasses import dataclass, field, fields, MISSING
from typing import Any, List, Optional

from laglens.core.contracts import Level

log = logging.getLogger("laglens.config")


class ConfigError(ValueError):
    pass


@dataclass
class Wan:
    name: str
    iface: str
    down_kbit: int
    up_kbit: int
    probe_target: str
    ifb: str = ""
    shape_frac: float = 0.9
    min_frac: float = 0.1
    gateway: str = ""
    masquerade: bool = False


@dataclass
class Device:
    name: str
    ip: str
    mac: str = ""


@dataclass
class Wifi:
    iface: str = ""
    ssh: str = ""
    hog_weight: int = 64
    default_weight: int = 256
    protect_weight: int = 512


@dataclass
class ClassifierCfg:
    mode: str = "rules"
    model_path: str = "ml/models/flow_lgbm.txt"
    abstain_below: float = 0.6


@dataclass
class EstimatorCfg:
    enabled: bool = True
    delay_thr_ms: float = 15
    load_thr: float = 0.75
    dec: float = 0.9
    inc: float = 1.03
    attr_load: float = 0.25
    inc_ticks: int = 3
    probe_margin: float = 0.2
    probe_confirm: int = 10
    probe_wait: int = 30
    probe_wait_max: int = 600
    policy_settle_s: float = 5.0   # no policy line cut this long after an estimator cut (0 = off)


@dataclass
class LocatorCfg:
    internet_excess_ms: float = 20
    home_excess_ms: float = 15
    util: float = 0.8
    uploader_share: float = 0.6


@dataclass
class VerifyCfg:
    after_s: float = 10
    improve_frac: float = 0.2
    ok_ms: float = 10
    bulk_guard_frac: float = 0.5
    max_rollbacks_5min: int = 3


@dataclass
class SafetyCfg:
    max_boosts: int = 2
    boost_max_min: int = 60
    action_ttl_s: float = 120


@dataclass
class DashboardCfg:
    enabled: bool = True
    host: str = "127.0.0.1"
    port: int = 8080


@dataclass
class Config:
    lan_iface: str
    wans: List[Wan]
    dry_run: bool = False
    level_override: Optional[Level] = None
    interval_s: float = 1.0
    lan_cidr4: str = ""
    lan_cidr6: str = ""
    devices: List[Device] = field(default_factory=list)
    wifi: Wifi = field(default_factory=Wifi)
    classifier: ClassifierCfg = field(default_factory=ClassifierCfg)
    estimator: EstimatorCfg = field(default_factory=EstimatorCfg)
    locator: LocatorCfg = field(default_factory=LocatorCfg)
    verify: VerifyCfg = field(default_factory=VerifyCfg)
    safety: SafetyCfg = field(default_factory=SafetyCfg)
    log_path: str = "results/live/decisions.jsonl"
    dashboard: DashboardCfg = field(default_factory=DashboardCfg)


# nested sections (dataclass) and lists of dataclasses
_SECTIONS = {"wifi": Wifi, "classifier": ClassifierCfg, "estimator": EstimatorCfg,
             "locator": LocatorCfg, "verify": VerifyCfg, "safety": SafetyCfg,
             "dashboard": DashboardCfg}
_LISTS = {"wans": Wan, "devices": Device}
# scalar types by field name; level_override handled separately (None or a Level name; ints 0-3 are an alias)
_NUM = (int, float)


_LEVEL_ORDER = [Level.FULL, Level.PARTIAL, Level.ADDON, Level.DIAGNOSE]  # single int mapping (0 = FULL)


def _level_override(value: Any, path: str) -> Optional[Level]:
    """None, a Level name (case-insensitive), or an int 0-3 alias (0 = FULL .. 3 = DIAGNOSE)."""
    if value is None or isinstance(value, Level):
        return value
    if isinstance(value, str) and value.upper() in Level.__members__:
        return Level[value.upper()]
    if isinstance(value, int) and not isinstance(value, bool) and 0 <= value < len(_LEVEL_ORDER):
        return _LEVEL_ORDER[value]
    raise ConfigError(f"wrong value for {path}: expected null or one of FULL, PARTIAL, ADDON, "
                      f"DIAGNOSE (or an int 0-3), got {value!r}")


def _check_scalar(value: Any, default: Any, path: str) -> Any:
    if isinstance(default, bool):
        ok = isinstance(value, bool)
        want = "true/false"
    elif isinstance(default, int):
        ok = isinstance(value, int) and not isinstance(value, bool)
        want = "an integer"
    elif isinstance(default, float):
        ok = isinstance(value, _NUM) and not isinstance(value, bool)
        want = "a number"
    else:
        ok = isinstance(value, str)
        want = "a string"
    if not ok:
        raise ConfigError(f"wrong type for {path}: expected {want}, got {type(value).__name__}")
    return float(value) if isinstance(default, float) else value


# Required fields have no default, so their expected type comes from this map.
_REQUIRED_TYPES = {"name": "", "iface": "", "down_kbit": 0, "up_kbit": 0,
                   "probe_target": "", "ip": "", "lan_iface": ""}


def _build(cls, data: Any, path: str):
    if not isinstance(data, dict):
        raise ConfigError(f"wrong type for {path}: expected an object, got {type(data).__name__}")
    known = {f.name for f in fields(cls)}
    for key in data:
        if key not in known and not str(key).startswith("_"):
            log.warning("unknown config key: %s", f"{path}.{key}" if path else key)
    kwargs = {}
    for f in fields(cls):
        full = f"{path}.{f.name}" if path else f.name
        required = f.default is MISSING and f.default_factory is MISSING
        if f.name not in data:
            if required:
                raise ConfigError(f"missing key: {full}")
            continue
        value = data[f.name]
        if f.name in _LISTS and cls is Config:
            if not isinstance(value, list):
                raise ConfigError(f"wrong type for {full}: expected a list, got {type(value).__name__}")
            kwargs[f.name] = [_build(_LISTS[f.name], item, f"{full}[{i}]")
                              for i, item in enumerate(value)]
        elif f.name in _SECTIONS and cls is Config:
            kwargs[f.name] = _build(_SECTIONS[f.name], value, full)
        elif f.name == "level_override":
            kwargs[f.name] = _level_override(value, full)
        elif f.name == "log_path" or f.name in ("lan_cidr4", "lan_cidr6"):
            kwargs[f.name] = _check_scalar(value, "", full)
        else:
            default = f.default if f.default is not MISSING else _REQUIRED_TYPES[f.name]
            kwargs[f.name] = _check_scalar(value, default, full)
    return cls(**kwargs)


def from_dict(data: Any) -> Config:
    cfg = _build(Config, data, "")
    for i, w in enumerate(cfg.wans):
        if w.min_frac > w.shape_frac:
            raise ConfigError(f"wans[{i}].min_frac ({w.min_frac}) must not exceed "
                              f"wans[{i}].shape_frac ({w.shape_frac})")
    if cfg.estimator.policy_settle_s < 0:
        raise ConfigError(f"estimator.policy_settle_s ({cfg.estimator.policy_settle_s}) must be >= 0")
    return cfg


def load(path: str) -> Config:
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except FileNotFoundError:
        raise ConfigError(f"config file not found: {path}")
    except json.JSONDecodeError as e:
        raise ConfigError(f"invalid JSON in {path}: line {e.lineno} column {e.colno}: {e.msg}")
    except OSError as e:
        raise ConfigError(f"cannot read {path}: {e}")
    return from_dict(data)
