# Results and artifact verification

Verified 13 Dec 2026. This record maps published numbers and artifacts to their retained sources. REAL HOME and EMULATED evidence remain separate.

## REAL HOME measurements

Canonical record: [`REAL_HOME_RESULTS.md`](REAL_HOME_RESULTS.md).

**REAL HOME (gateway in a UTM VM on a MacBook Air M5, USB Ethernet adapters, Airtel 40 Mbps fixed line, N=2, 13 Dec 2026).**

| Metric | none | LagLens |
|---|---:|---:|
| Idle RTT median | 20.8 ms | 20.8 ms |
| Load RTT p50 | 100-250 ms | 21-27 ms |
| Load RTT p95 | 220 ms | 27 ms |
| Load RTT p99 | 300 ms | 35 ms |
| Added latency p95 | 199 ms | 6 ms |
| Loss | 0.0-0.5% | 0.0-0.2% |
| Goodput | 38.2 Mbps | 34.3 Mbps |

Approximate per-run added p95 and goodput: none run 1 about 180 ms and 38.0 Mbps; none run 2 about 220 ms and 38.4 Mbps; LagLens run 1 about 5 ms and 34.1 Mbps; LagLens run 2 about 7 ms and 34.5 Mbps.

The earlier attempt with 0.0 Mbps goodput had a failed load capture. It is superseded and is not a performance result.

## Published EMULATED evidence

| Evidence | Label and N | Retained source |
|---|---|---|
| S1 added p95 493.0 / -1.0 / -1.0 ms and goodput 95.5 / 85.8 / 85.8 Mbps | EMULATED, N=3 per arm | `results_n3/20261212/REPORT.md` |
| S2 settle never / never / 2.0 s; added p95 after drop 498.9 / 499.8 / 0.1 ms | EMULATED, N=3 per arm | `results_s2ts/20261212/REPORT.md` |
| S2 goodput 49.6 / 45.8 / 30.7 Mbps | EMULATED, N=3 per arm | `results_s2ts/20261212/emulated/S2/<arm>/run*/summary.json` |
| S3 game added p95 11.7 / 1.0 / 0.6 ms; 33.5 Mbps per TV; Jain 1.000 | EMULATED, N=3 per arm | `results_s3/20261212/REPORT.md` |
| LINE_DOWN and ISP_PATH detected; HOME_UPLOADER recall 0.00 | EMULATED, N=1, LagLens arm | `results_f/20261212/REPORT.md` |
| S1v6 added p95 493.5 / -1.9 / -1.0 ms; goodput 94.2 / 84.6 / 84.7 Mbps | EMULATED, N=1 per arm | `results_s1v6/20261212/REPORT.md` |
| Rules 0.458, LightGBM 0.871, LightGBM without `remote_port` 0.595 macro-F1 | EMULATED generator traffic, 6 folds | `results/ml/report.md` |

The S2 section in `results_n3` is superseded by the timestamp-based `results_s2ts` report. Derived values shown in the deck are 85.8 / 95.5 = 89.8% and 84.7 / 94.2 = 89.9%, both below the 90% target.

## ML environment record

The environment used for the retained classifier evaluation was recorded as Python 3.12.16 in `.venv-ml`, LightGBM 4.7.0, and scikit-learn 1.10.0. The NumPy, pandas, and matplotlib versions were not recorded and remain **UNVERIFIED**. This environment record accompanies the model results and dataset metadata in `results/ml/report.md`; that report does not itself embed dependency versions.

## Presentation and media checks

- `deck/LagLens_Round2.pptx` contains 10 slides.
- `deck/LagLens_Video.pptx` contains 15 slides.
- Both packages pass ZIP integrity and XML parsing.
- Both retain the repository hyperlink `https://github.com/Umasaisrimasina/Laglens` where applicable and the team names Uma Sai Sri Masina and Movva Chenna Kesav.
- Presentation outputs omit student identifiers while retaining names, roles, degree details, institution, evidence labels, and narration.
- `deck/LagLens_Round2_slides/` contains `slide01.png` through `slide10.png`, each 1920x1080.
- Narration, teleprompter text, captions, slide text, and speaker notes use the same REAL HOME and EMULATED values listed above.
- The PDF is a manual export and is not retained because the available copy predated the final deck rebuild.

## Limitations retained with the evidence

- LagLens equals static CAKE in S1. The S2 latency gain costs goodput. S3 is a light-load fairness check.
- The classifier result uses generated traffic and depends strongly on `remote_port`.
- The locator missed HOME_UPLOADER in the N=1 fault bench. WIFI_STATION is not measured in the namespace lab.
- REAL HOME evidence has N=2 per arm. There are no scale or certification results.
- VM timing noise applies to both EMULATED and REAL HOME measurements.

## Privacy and secrets review

- Committed result addresses are private lab ranges or documented synthetic values. `00:00:5e:00:53:01` and `00:00:5e:00:53:03` are RFC 7042 documentation MAC addresses.
- `1.1.1.1` is the configured public resolver/probe target. `142.250.82.10` is a documented example in the interface specification.
- No tracked `*.local.json`, pcap, PEM/private-key file, Wi-Fi password, dashboard token value, real home MAC address, unmasked home IP address, or interface name embedding a real MAC is retained.
- `clients/esp32_slow_station/secrets.example.h` contains only a clearly fake example password. Application code and tests that implement token handling are expected.
- Product AI/ML descriptions, LightGBM comparisons, and public open-source or licensing references are intentional product content.
