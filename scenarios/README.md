# Scenarios and the runner

One runner (`runner.py`) executes a scenario JSON for the EMULATED lab and for REAL HOME.
Spec: `.kiro/specs/06-experiments/`; scenario parameters: `docs/04_TEST_PLAN.md` section 3.

## Scenario JSON

```json
{
  "name": "S1",
  "description": "ISO download during a call",
  "envs": ["lab", "home"],
  "wan": "fibre",
  "planned_mb": 1200,
  "steps": [ { "op": "reset" }, { "op": "set_arm" }, ... ]
}
```

| Field | Meaning |
|---|---|
| `name` | `[A-Za-z0-9_.-]{1,40}`, used in folder names |
| `envs` | optional, subset of `lab`, `home` (default both) |
| `wan` | optional: `fibre` = heavy, never run on a SIM (route to fibre or the EMULATED lab); `sim`; `any` (default) |
| `planned_mb` | optional override of the estimated data use of one run (home SIM runs) |
| `steps` | ordered list, run in order |

### Steps (`op`)

| op | Fields | Does |
|---|---|---|
| `reset` | | back to a clean state (lab: `testbed.sh down` + `up`; home: `laglens --reset`) |
| `set_arm` | | apply the arm given on the command line (none, static, autorate, laglens, none-AA) |
| `idle_probe` | `seconds`, `out` (idle_rtt.txt) | call-like probe with no load |
| `start_load` | `seconds`, `kind` (iperf3_download, iperf3_upload, lab only: tv_dash with `clients`, `chunk_mb`, `every_s`; game_udp with `client`, `pps`, `bytes`), `streams`, `out` (download.json), `bitrate_mbps` | start a load in the background |
| `inject` | `action` (step_rate, netem_delay, bulk_upload with `seconds`/`ns`/`streams` for HOME_UPLOADER; move_bulk_wan2 is not supported in the lab, S5 is a star scenario), `rate`/`delay`, `at_s`, `truth`, `detail` | change the condition. With `at_s` it fires that many seconds after the first `start_load`, while the next `probe` runs. Its start and end time and `truth` (expected verdict) are written to `events.jsonl` as ground truth. Without `at_s` it runs in sequence |
| `probe` | `seconds`, `out` (load_rtt.txt) | probe under load; blocks for `seconds` |
| `stop` | | stop loads, wait for them |
| `collect` | | `tc -s qdisc`, other evidence |
| `summarize` | | run `lab/summarize.py`; the runner then sets `label` in `summary.json` |

`at_s` injections must be followed by a `probe` step that lasts past the last `at_s`,
otherwise the run fails ("never fired"). Unknown ops, missing `seconds` and bad names are
rejected before anything runs.

## Output

```
results/<date>/emulated/<scenario>/<arm>/run<k>/   (lab, label EMULATED)
results/<date>/real_home/<scenario>/<arm>/run<k>/  (home, label REAL HOME)
    manifest.txt  events.jsonl  summary.json  idle_rtt.txt  load_rtt.txt  download.json ...
results/<date>/data_usage.csv                      (SIM runs: time,sim,run_id,run_mb,cumulative_mb)
```

`manifest.txt` is `key=value` lines: scenario, label, env, arm, run, seed, date, started,
status (`ok`, `failed`, `aborted`), error, kernel, `version_*`, `impairment_*`, and for SIM
runs `data_sim`, `data_run_mb`, `data_cumulative_mb`. It is written even when a run fails.

## Rules enforced by the runner

- **REAL HOME needs the VM gate:** `results/<date>/vm_gate.txt` must contain a line
  `gate: PASS` (or just `PASS`) and no `FAIL`. Otherwise the run is refused (D14).
- **Mobile data (D17):** with `--sim`, `scenarios/data_budget.py` refuses a run when
  `cumulative_mb + planned_mb > 1600` for that SIM, aborts a run whose byte counter reaches
  the planned MB, and appends `data_usage.csv`. A `start_load` on a SIM needs `bitrate_mbps`
  or `planned_mb`. Scenarios tagged `wan: fibre` are refused on a SIM.

## Running

```
# lab (Linux, root, testbed up)
sudo python3 -m scenarios.runner scenarios/S1.json --env lab --arm none --run 1 --seed 1
# home (after the VM gate passed and vm_gate.txt is written)
python3 -m scenarios.runner scenarios/S1.json --env home --arm laglens --run 1 --seed 1 \
    --server 192.0.2.10 [--sim jio --wan-iface usb0]
```
