# DECISIONS: choices for Uma

Each item has a **recommendation** and a **decide-by** time. All times are IST. Dates use the December 2026 calendar: Thu 10, Fri 11, Sat 12, Sun 13.
- The **Decision** column is authoritative and overrides the recommendation. Kiro reads this file.
- If a row is blank at its decide-by time, Kiro follows the recommendation and records that in `HANDOFF.md`.
- Conditional decisions must be verified at their stated checkpoints. Record the actual outcome, blockers and fallback in `HANDOFF.md`.
- The decide-by times are internal checkpoints, not the hackathon deadline. The official submission deadline is **UNVERIFIED** (see "Open items").

| # | Decision | Options | Recommendation | Decide by | Decision |
|---|---|---|---|---|---|
| D1 | Test day: where and when | Kesav brings the Galaxy Book + Vivobook to Uma's home · or the tests run elsewhere | **Sat 12 Dec, 10:00–15:00, at Uma's** (the PC is a desktop) | Thu 10 Dec | Kesav brings both laptops to Uma's home. Tentative test slot: Sat 12 Dec, 10:00–15:00. |
| D2 | Real-home topology | A: phone WAN + one Ethernet port (₹0) · B: Jio fibre + phone, two WANs (needs a USB-C→A adapter or a UE300) | **A for sure; B if the adapter is in hand by Fri evening** | Fri 11 Dec 12:00 | Implement Topology A first. Implement Topology B only if the required adapter is available and the topology is verified to work. |
| D3 | Wi-Fi device borrowed? | Beryl AX / Flint 2 / ALFA ACM → **FULL** level · none → **PARTIAL** (locate + advice) | Ask the lender today; decide by Fri evening | Fri 11 Dec 18:00 | Availability not yet confirmed. Check by Fri evening. Use FULL only if compatible hardware is available and verified; otherwise proceed with PARTIAL. |
| D4 | Which internet for real tests | Jio fibre · Jio SIM · Airtel SIM | **Phone SIM as WAN** (matches slide 2 and FWA homes); Jio fibre as WAN-1 if Topology B | Fri 11 Dec | All three are available. Use Jio/Airtel mobile internet for essential mobile-WAN tests and Jio fibre for data-intensive experiments and as WAN-1 in Topology B. |
| D5 | Include S5 (two connections)? | yes / no | **Only if Topology B works by Fri night**; else "future work" | Fri 11 Dec 22:00 | Include S5 only if Topology B works by Fri 11 Dec, 22:00. Otherwise document it as future work. |
| D6 | cake-autorate comparison arm | try / skip | **Try for 30 min in the VM**; skip and say so if it fails | Fri 11 Dec | Attempt in the VM for a maximum of 30 minutes. Skip and document the reason if unsuccessful. |
| D7 | Classifier | rules only · rules + LightGBM | **Rules + LightGBM** (the brief wants AI vs baseline) | Fri 11 Dec | Rules + LightGBM. Use rules as the baseline and compare against the ML classifier. |
| D8 | AI rewording of the Lag Report | templates only · optional local LLM | **Templates only** for Round 2; LLM = future work | Fri 11 Dec | Templates only for Round 2. Local LLM integration is future work. |
| D9 | How the deck is made | Kiro + python-pptx then manual polish · manual PowerPoint/Keynote | **Kiro builds v1 from the template + charts; you polish by hand** | Sat 12 Dec | Kiro prepares slide content, experiment results and charts. Uma manually designs the slides using the provided template. |
| D10 | Video editor | iMovie (simplest on Mac) · DaVinci Resolve (free, best captions) · CapCut | **iMovie** if you've never edited; **DaVinci Resolve** if comfortable | Sat 12 Dec | CapCut for video editing and captions. |
| D11 | Voice-over | Uma · Kesav · both | **Uma narrates** (builder), Kesav appears briefly in the test clip | Sat 12 Dec | Both Uma and Kesav narrate, dividing the technical explanation and real-world demonstration. |
| D12 | Repo for judges | public GitHub · private + zip/Drive link | **Public**, after the secrets scan (`docs/09` §7) | Sun 13 Dec 12:00 | Keep GitHub private during development. Make it public before submission only after security, secrets and privacy scans, provided hackathon rules permit public repositories. |
| D13 | Dashboard during the demo | localhost on the PC · LAN with token (show on a phone too) | **Localhost** for recording; LAN + token only if you want the phone shot | Sat 12 Dec | Localhost is the primary access method. Also enable authenticated LAN access for phone and laptop demonstrations. No unauthenticated or public exposure. |
| D14 | PC install | dual boot (shrink C:) · spare SSD/USB-boot Ubuntu | **Dual boot** after a backup (superseded by the Decision) | Thu 10 Dec | Ubuntu in a virtual machine on Windows. Verify network interface access, USB tethering, packet forwarding and traffic shaping before real-world tests. If VM networking prevents actual traffic control, report the blocker and reassess with Uma before changing the installation method. |
| D15 | Kiro models | Auto everywhere · Auto + manual strongest for `[hard]` | **Auto by default; strongest only for `[hard]` tasks, design/security review, or after Auto fails twice** (`docs/11`) | Thu 10 Dec | Auto by default; strongest available model for [hard] tasks, architecture, complex debugging, security reviews or after Auto fails twice on the same task. |
| D16 | Real IPs/MACs/names | local file only | **`configs/home_pc.local.json` (git-ignored)**; committed results anonymised | Thu 10 Dec | Store real identifiers in configs/home_pc.local.json (git-ignored). Anonymise committed results and screenshots. Use synthetic device identifiers in public demonstrations. |
| D17 | Mobile-data budget for real tests | GB per day | ~~≤ 5 GB per SIM per test day~~ (superseded by the Decision); runs of 2–3 min | Sat 12 Dec | Hard limit: 2 GB per SIM per test day. Use Jio fibre for data-intensive experiments; reserve mobile data for essential real-world mobile-WAN tests. Monitor cumulative usage, use short controlled runs and stop before reaching the limit. |

## Execution notes
- D3 is conditional, not confirmation that compatible Wi-Fi hardware has been obtained.
- D14 overrides the original dual-boot recommendation. Do not repartition or install Ubuntu directly on the desktop without Uma's approval.
- Verify that real client traffic actually traverses the Ubuntu VM before claiming real-world traffic shaping or routing results.
- D17 overrides the original 5 GB budget. Enforce the 2 GB limit separately for each SIM on each test day; do not assume a fresh data allowance for each test run.
- Update `HANDOFF.md` with hardware checks, conditional outcomes, skipped experiments and reasons. Label simulated (EMULATED) and real-world (REAL HOME) results separately.
- The D1 time slot is tentative. Verify the actual hackathon submission deadline independently; the decide-by dates are internal checkpoints.

## Estimator and policy coordination (Option C, chosen by Uma)
- The estimator cap is `max_rate = line x shape_frac` (0.9), the same rate as static CAKE.
- A policy line cut is suppressed within `estimator.policy_settle_s` (5.0 s) of an estimator cut on the same wan and direction; the suppression is logged as a `suppressed` event.
- The stability regain target is relative to the cap: 0.8 x min(back_isp, cap) = 72000 kbit for the 100000 line. Earlier runs used 80000 and are not comparable.
- Effect so far is software only (EMULATED, SMOKE ONLY); VM validation is UNVERIFIED.

## Open items for Uma
- **Official submission deadline: UNVERIFIED.** `docs/reference/round2_updates_and_ideas.md` says the portal closes 13 Dec 2026, 23:59 IST with a self-set target of 18:00, from a portal screenshot of unclear source. Confirm on the portal or the brief. Until then the plan treats Sun 13 Dec 18:00 as the internal target and 23:59 as unverified and does not rely on it (plan to 18:00).
- Hackathon rules on public repositories (D12): confirm they permit a public repo.
- Whether the Windows PC's virtualisation software gives the VM direct access to a NIC or USB tether (D14 gate).

## Follow-up: ISP-side upload shaping (deferred)
Optional: shape upload on ll-isp i1 with a tbf child under the netem root. Deferred because it would change none-mode upload behaviour and make earlier smoke results non-comparable. For now isp_line leaves the netem root on i1 alone (EMULATED, SMOKE ONLY).

## Follow-up: shared RTT probe cannot separate a loaded up+down (deferred)
The estimator uses one RTT probe per WAN shared by both directions, so when an upload and a download are both busy it cannot tell which direction caused the delay. In `LOAD_DIR=both` the running download holds the shared RTT high, every upward probe on the upload reads as congestion, and the upload snaps to about 5489 kbit and oscillates up to about 6360 (the probe ceiling `5489 × 1.2 = 6587`) roughly every 35 s, never nearing the 20 Mbit line. This is expected behaviour of the shared-probe design, not a bug; see `docs/02_MODULES_AND_INTERFACES.md` §5.5 "Known limitation (shared RTT probe, loaded up+down)" for the full number trace. The fix (a per-direction delay signal, or separate up and down probes) is deferred and tied to the ISP-side upload shaping follow-up above. EMULATED, SMOKE ONLY; VM observation UNVERIFIED.
