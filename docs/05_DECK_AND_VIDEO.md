# 05 · Deck (10 slides) and video (3 minutes)

**Template:** `deck/Teliport S4_Submission Template.pptx` (check the portal in case a Round-2 template exists).

**Who does what (D9, D10, D11):**
- **Kiro prepares** slide content (`deck/content.md`: text per slide, every number with its label and N, source path), experiment results and charts (`results/<date>/charts/`). Kiro does **not** build or design the slide file.
- **Uma designs the slides by hand** in the provided template, using `deck/content.md` and the charts.
- **Video:** edited in **CapCut** (editing and captions). **Both Uma and Kesav narrate**: they divide the technical explanation and the real-world demonstration (see §2).

**Style:** Calibri, navy `0B3A66` / brand blue `008ED0` / orange `E87A12` for "new". Every number has its label (EMULATED / REAL HOME) and N. Plain English first, technical line second.

**Cover:**
- Team Freaks · Case Study 3;
- Uma Sai Sri Masina (Team Lead) · 2023000511 · B.Tech CSE (Cyber Security), 4th year;
- Movva Chenna Kesav · 2023000452 · B.Tech CSE (AI & ML), 4th year;
- GITAM (Gandhi Institute of Technology and Management), Visakhapatnam.

## 1. Ten-slide outline

| # | Slide | Content | Evidence source |
|---|---|---|---|
| 1 | Title + claim | "LagLens finds where lag comes from and fixes it at the source." One-line what + team | — |
| 2 | Problem | Mixed home traffic; big queues → delay; static rules; Wi-Fi often the bottleneck (41/47 homes [1]; BLADE NSDI 2026 [2]); ~13.7 M Indian 5G-FWA homes on variable links (TRAI Oct 2026) | `reference/round2_updates_and_ideas.md` |
| 3 | Solution + what's new | The loop Monitor → Understand → Locate → Decide → Adapt → Verify → Explain; 5 differentiators | `00_SOLUTION.md` §7 |
| 4 | **Architecture (brief: device, edge, network, data, analytics, UI)** | Device (clients, ESP32) · Edge (PC gateway: collector, classifier, locator, policy, enforcer, verify) · Network (WAN-1 Jio / WAN-2 SIM, Wi-Fi AP) · Data (decision log, flows CSV, results) · Analytics (estimator, LightGBM, locator, report) · UI (dashboard + intent API) | `02` §1 |
| 5 | Modules + safety | Module table (inputs/outputs/failure/success, condensed); capability levels (works with every router); rollback, TTLs, safe mode, no starvation | `02` §5, `00` §4 |
| 6 | AI vs deterministic baseline | Table: classifier (rules baseline vs LightGBM, D7: macro-F1, abstain); estimator (cake-autorate vs ours: settle time, error; only if the D6 arm ran, else say it was skipped and why); locator (rules: F1) | `results/ml/report.md`, `REPORT.md` |
| 7 | Prototype + testbed | Photo of the real setup + lab diagram; scenarios S1–S5; arms; protocol (N = 5, interleaved, A/A noise) | `04` |
| 8 | **Results** | S1/S2/S3 headline charts; CPU; real-home row; the "didn't win" row | `results/<date>/REPORT.md` |
| 9 | Dashboard + intent + Lag Report | Screenshot (synthetic names, D16): latency/jitter/loss/throughput/queue/fairness; "Boost my call 30 min"; Lag Report feed (template wording, D8) | P5/P6 screenshots |
| 10 | Production path, limitations, roadmap | ISP pushes LagLens to RDK-B/prplOS gateways over TR-369/USP (TR-181 vendor extension, LCM container); complements experience tools (e.g. Tata Elxsi Smart Executor); limitations (downlink-only airtime, driver-dependent, no certification/scale tests, emulation fidelity); repo link | `00` §4 §8 |

References on the slides:
- [1] arXiv:2311.05499;
- [2] Guo et al., NSDI 2026 (arXiv:2603.16119);
- TRAI October 2026 subscription data;
- tool versions in `SETUP.md`.

## 2. Video approach: demo-led, with slide bridges

**Both are required:** the 10-slide PPT is one deliverable and the 3-minute video is another. In the video, **showing the working prototype beats talking over slides**. Judges remember a call that stops freezing. Use slides only as short bridges for the problem, the results and the production path.

Voice-over split (D11): rows marked **K** (real-world demo) are read by Kesav, rows marked **U** (technical) by Uma; adjust on the script.

| Time | Part | Source | Voice-over (plain) |
|---|---|---|---|
| 0:00–0:15 (K) | Hook: a call freezing as a download starts | **Recorded clip** (S1, `none` arm, Mac screen + audio) | "One home, one connection. A download starts, and the call freezes." |
| 0:15–0:30 (U) | Problem in one slide | Slide 2 | "Big queues and static rules, and often the Wi-Fi itself, cause lag." |
| 0:30–0:45 (U) | The idea | Slide 3 loop graphic | "LagLens watches, understands, finds **where** the lag comes from, fixes it there, and checks it helped." |
| 0:45–1:40 (K, with U on the numbers) | **Live demo** | **Recorded clips:** setup wide shot → dashboard S1 without → with LagLens (banner "Located: …", latency drops, Lag Report sentence) → S2 line drop (rate follows) | "Here the download filled the line's queue… delay went from X to Y ms, measured." |
| 1:40–1:55 (K) | Boost + safety | Clip: boost button, countdown, "ROLLED BACK"/safe-mode badge if captured | "Protect your work call for 30 minutes. It expires on its own and nothing is starved." |
| 1:55–2:20 (U) | Results + AI vs baseline | Slides 6 + 8 (charts) | "Five runs per test, emulated and real home. Every AI part is compared with a rule-based baseline…" |
| 2:20–2:45 (U) | Production path + limitations | Slide 10 | "ISPs can push LagLens to RDK-B/prplOS gateways over TR-369. What it can't do yet: …" |
| 2:45–3:00 (both) | Team + repo | Slide 1 / end card | "Team Freaks, GITAM. Thank you." |

Replace X/Y with **measured** numbers only. Burn in **captions**, because judges may watch muted.

## 3. Recording during testing (shot list: capture it while the tests run anyway)

| # | Clip | When | How |
|---|---|---|---|
| C1 | Wide shot of the setup (PC, laptops, phones, ESP32, cables). Blur or crop real device names, IPs and MACs (D16) | P6 start | Phone on a tripod, 10 s, slow pan |
| C2 | Call freezing **without** LagLens | P6 S1 `none` run | Mac screen recording (QuickTime/OBS) with call audio |
| C3 | Dashboard during S1 `none` → `laglens` | P6 S1 (or P5 lab) | PC screen 1080p (OBS); dashboard full screen |
| C4 | The same call smooth **with** LagLens | P6 S1 `laglens` run | Mac screen + audio |
| C5 | S2 line drop: the rate follows | P5 lab (`lab/demo.sh`) | PC screen; dashboard + terminal side by side |
| C6 | Boost button + countdown + Lag Report sentence | P6 13:15 | PC screen, close-up (browser zoom 125%) |
| C7 | S4 Wi-Fi: "Located: Wi-Fi, ESP32" + action/advice | P6 S4 | PC screen + phone shot of the ESP32 |
| C8 | Terminal showing `--reset` leaving no trace (5 s) | P5/P6 | PC screen |
| B1 | **Backup:** dashboard replay of a recorded run | anytime | `python -m laglens.ui.server --replay results/<run>/decisions.jsonl` |

Name clips `C3_S1_laglens_run2.mp4` and keep the best take of each. Raw clips stay **out of git** (Drive).

## 4. Editing (Sun 13 Dec morning)
1. Tool per `DECISIONS.md` D10: **CapCut** (editing and captions).
2. Lay the clips on the timeline in the §2 order, then insert slide images (export slides as PNG at 1920×1080).
3. Record the voice-over last (D11), **both Uma and Kesav**, in a quiet room with the phone mic close; normalise the audio. Split: **Uma** takes the technical explanation (idea, how it works, results, AI vs baseline, production path); **Kesav** takes the real-world demonstration (setup, test-day clips, what the viewer sees). Agree the split on the script before recording.
4. Add captions (CapCut auto-captions, then correct them by hand) and simple fades only (no flashy effects).
5. Check the length is **≤ 3:00**. Export MP4 H.264 1080p30.
6. Have one person watch it muted and one with sound; fix anything unclear.
7. **Backup cut** if time runs out: a 60 s demo (C3 + C6) + slides with voice-over.

## 5. Privacy and dashboard in public material (D13, D16)
- Screenshots and clips shown to judges use **synthetic device names** (`call-laptop`, `game-laptop`) and anonymised IPs/MACs. Run the demo with a config that carries synthetic identifiers, or replay a recorded run (`--replay`) built from anonymised data. Never show `configs/home_pc.local.json`, Wi-Fi passwords or the dashboard token on screen.
- Recording on the PC uses the localhost dashboard. The phone/laptop shots use the authenticated LAN dashboard (token typed off-camera or masked).
- The repo stays private during development (D12); the public/private decision is on Sun 13 Dec 12:00.
- Label every result clip or chart **EMULATED** or **REAL HOME** and N. Slide 7 and 8 show the two kinds separately.
- Slide 7 and 8 mention only what was verified: Topology B / S5 and the FULL Wi-Fi level appear as results only if they passed their checkpoints (D2, D3, D5); otherwise they are listed as future work or PARTIAL.
