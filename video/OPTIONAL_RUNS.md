# Optional VM runs (Uma, 16:00 to 17:00)

All runs are EMULATED (lab netns inside the VM). Nothing here has been run. Use tmux so a dropped SSH session does not kill a run. **If a run fails, drop it. No debugging.** Add only results that finish cleanly. Flags below are from `lab/run_matrix.sh` (`--scenarios`, `--arms`, `--runs`, `--date`, `--results`, `--ipv6`) and `scenarios/*.json`.

Setup, once:

```
cd /home/uma/Laglens && git pull && tmux new -s opt
```

Check the plan first (no root, runs nothing): `cd /home/uma/Laglens && ./lab/run_matrix.sh --dry-run --scenarios S3 --arms none,static,laglens --runs 3`

## 1. S3 (3 TVs + game), N=3

`CLIENTS=1` is set by the script for S3 itself, do not set it.

```
cd /home/uma/Laglens && sudo ./lab/run_matrix.sh --scenarios S3 --arms none,static,laglens --runs 3 --results results_s3 --date 20261212
```

Nine runs of about 30 s plus reset time. Summarise:

```
cd /home/uma/Laglens && python3 analysis/summarize_matrix.py results_s3/20261212
```

Paste back: `results_s3/20261212/REPORT.md` (S3 table: game p95, TV goodput, Jain, starvation) and `results_s3/20261212/matrix_failures.txt` if it exists. If the folders are root-owned: `sudo chown -R uma:uma results_s3`.

## 2. Locator fault bench F, once

`scenarios/F.json` injects LINE_DOWN (rate drop at 12 s), HOME_UPLOADER (host upload at 43 s) and ISP_PATH (+80 ms at 50 s) with ground-truth timestamps. WIFI_STATION is not injectable in netns, so it is not measured. Precision, recall, F1 and median time to verdict per kind appear in the report section "Locator fault bench ... laglens arm only", so only the laglens arm is needed.

```
cd /home/uma/Laglens && sudo ./lab/run_matrix.sh --scenarios F --arms laglens --runs 1 --results results_f --date 20261212
cd /home/uma/Laglens && python3 analysis/summarize_matrix.py results_f/20261212
```

Paste back: `results_f/20261212/REPORT.md` (the locator table) and `results_f/20261212/emulated/F/laglens/run1/summary.json`. One run gives tiny counts per kind: report them as N=1, never as a rate with a claim of accuracy.

## 3. S1 over IPv6, once

`scenarios/S1v6.json` needs `LL_SRV=fd00:3::2` (the matrix script sets it only with `--ipv6`, which would also rerun IPv4 S1). Pass it through sudo with `env`:

```
cd /home/uma/Laglens && sudo env LL_SRV=fd00:3::2 ./lab/run_matrix.sh --scenarios S1v6 --arms none,static,laglens --runs 1 --results results_s1v6 --date 20261212
cd /home/uma/Laglens && python3 analysis/summarize_matrix.py results_s1v6/20261212
```

Whether `summarize_matrix.py` prints a table for the scenario name S1v6 is UNVERIFIED. If `REPORT.md` has no S1v6 table, paste back `results_s1v6/20261212/emulated/S1v6/<arm>/run1/summary.json` for each arm. The alternative `--ipv6` flag (`sudo ./lab/run_matrix.sh --scenarios S1 --arms none,static,laglens --runs 1 --ipv6 --results results_s1v6`) also works but repeats the IPv4 S1 cells.

## Order and time

Run in this order: S3 (about 10 min), F (about 3 min), S1v6 (about 3 min). Stop at 17:00 whatever is left. After each run: `pgrep -af 'iperf3 -s -D'` should print nothing.

## Where results go

Results land on slide 8 (and `STATUS.md`) with the label "EMULATED" and N:

- S3: "EMULATED, N=3" in a new row of the results slide.
- F: "EMULATED, N=1, laglens arm" per verdict kind.
- S1v6: "EMULATED, N=1 per arm" (a check that IPv6 works, not a statistical result).

Until the files are pasted back, the slides say IPv6 enforcement is built and tested only, and S3 and the locator bench are not measured (`FEATURES.md`).
