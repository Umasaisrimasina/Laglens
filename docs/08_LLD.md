# 08 · Low-level design (LLD): basic

Signatures, sequences and state machines. Inputs/outputs/failure/success per module: `docs/02` §5. Types: `docs/02` §2.

## 1. Packages and main signatures

```
laglens/core/contracts.py   (docs/02 §2)
laglens/core/config.py      load(path) -> Config ; ConfigError
laglens/core/shell.py       Shell(dry_run, netns="", ssh="").run(argv, check=False)->str .read(argv)->str .ok(argv)->bool .history
laglens/core/validate.py    ip(s)->str  mac(s)->str  iface(s)->str  cls(s)->str  minutes(n)->int  flow_key(s)->str
laglens/core/decisionlog.py DecisionLog(path, max_mb=50).write(type, **f) .tail(n) .since(ts)
laglens/metrics/stats.py    pct, added_latency, jitter, loss_pct, jain, settle_time, rpm, mape
laglens/net/commands.py     cake_setup(wan, ctinfo)->(cmds,undo)  cake_rate(iface,kbit)  nft_table(lan)->str
                            nft_add(set, elem, timeout)  nft_del(set, elem)  path_setup(wan2, gw2)
                            airtime(wlan, mac, w)  safe_mode(cfg)  reset(cfg)
laglens/parsers/*.py        parse_cake_json, parse_ping, parse_iw_station_dump, parse_conntrack,
                            parse_iperf3_goodput_mbps, parse_irtt_rtts_ms
laglens/sense/collector.py  Collector(cfg, shell, clock).sample() -> Sample
laglens/brain/estimator.py  RateController(...).update(achieved_kbit, rtt_ms)->int ; Cusum
laglens/brain/classifier.py features(flow)->dict ; RuleClassifier ; MLClassifier ; Classifier(cfg).classify(flows) .correct(key|ip, cls)
laglens/brain/locator.py    Baselines ; RuleLocator(cfg).locate(sample, rates)->Verdict
laglens/brain/report.py     lag_report(verdict, action, result, names)->str ; advice(verdict)->str
laglens/act/probe.py        probe(cfg, shell)->Capabilities
laglens/act/enforcer.py     Enforcer(cfg, shell, log).setup() .set_rate() .mark_flows() .apply(a) .undo(a) .safe_mode() .reset()
laglens/act/policy.py       Policy(cfg, caps).intervene(verdict, sample, rates)->[Action] .boost(ip,min) .cancel(id) .expire(now)
laglens/act/verify.py       Verifier(cfg).start(action, before_ms, bulk_before) .tick(sample, metric_fn)->[VerifyResult]
laglens/daemon.py           run(cfg, *, collector=None, shell=None, seconds=None) -> exit code ; State
laglens/ui/server.py        serve(state, log, intents, host, port, token) ; main(--replay FILE)
scenarios/runner.py         run(scenario, env, arm, k, outdir, seed) -> summary dict
```

Extra optional arguments in `laglens/net/commands.py`: `nft_table(lan, fallback=False)`, `cake_rate(iface, kbit, prev_kbit=None)`, `airtime(wlan, mac, weight, default_weight=DEFAULT_WEIGHT)` (`DEFAULT_WEIGHT = 256`); `cake_setup` and `nft_table` also take the LAN interface name.

## 2. Sequence: one loop iteration

```mermaid
sequenceDiagram
  participant D as daemon
  participant C as collector
  participant E as estimator
  participant K as classifier
  participant L as locator
  participant P as policy
  participant X as enforcer
  participant V as verifier
  participant G as log/UI
  D->>C: sample()
  C-->>D: Sample
  D->>E: update(achieved, rtt) per WAN dir
  E-->>D: new rate (if changed >2% → X.set_rate, G rate event)
  D->>K: classify(flows)
  K-->>D: classes → X.mark_flows (nft sets, 60 s timeout)
  D->>L: locate(sample, rates)
  L-->>D: Verdict (G verdict event if changed)
  D->>P: intervene(verdict) [if no pending verify on that WAN]
  P-->>D: actions
  D->>X: apply(action) → G action event
  D->>V: start(action, before_ms)
  D->>V: tick(sample)
  V-->>D: VerifyResult keep|rollback → X.undo on rollback; report → G verify event
  D->>G: state snapshot (UI)
```

## 3. Sequence: user boost
UI POST `/api/intent/boost {ip, minutes}`:
1. Token check and validation.
2. The intent goes on the intents queue. The daemon picks it up in the next loop.
3. `policy.boost()` checks the limits (≤ 2 active, ≤ 60 min).
4. `enforcer.apply(BOOST)`: nft add `boost4/6 {ip timeout Nm}`.
5. Log `intent` + `action`.
6. The UI countdown runs.
7. On expiry: `policy.expire()` → `enforcer.undo` → log.

## 4. State machines

**Daemon:**
```
INIT -> PROBE -> SETUP -> RUN
RUN --(3 errors/30s | SIGINT | SIGTERM)--> SAFE -> EXIT
RUN --(--reset)--> EXIT (after reset)
```

**Action:**
```
PROPOSED -> APPLIED -> VERIFYING -> KEPT -> (TTL) EXPIRED
                          |-> ROLLED_BACK
APPLY_FAILED -> UNDONE
```

**Flow class:**
```
UNKNOWN -(>=3 samples)-> CLASSIFIED | ABSTAINED
any -(user correct)-> CORRECTED (sticky until flow ends)
```

**Estimator, per WAN direction:**
```
HOLD <-> DECREASE (delta > thr) <-> INCREASE (load > thr, delta ok);  CUSUM jump -> SNAP -> HOLD
```

**Boost:** `ACTIVE(ttl) -> EXPIRED | CANCELLED`.

## 5. Error-handling matrix

| Failure | Where | Reaction |
|---|---|---|
| A probe is lost | collector | `rtt_ms=None`, loss window updated |
| A source command fails | collector | field empty + ≤ 1 error event per minute |
| Model file missing | classifier | rules + note in the `start` event |
| `act_ctinfo` missing | enforcer | ingress without DSCP restore; caps note |
| nft syntax rejected | enforcer | fallback ruleset; PATH disabled |
| Apply fails | enforcer | undo that action, raise; policy logs `error` |
| No improvement / bulk starved | verifier | rollback + reason |
| 3 rollbacks in 5 min | policy | 60 s back-off |
| 3 exceptions in 30 s, or a signal | daemon | safe mode (static CAKE, no marks) |
| UI exception | ui thread | logged; daemon continues |
