# DECISIONS: choices for Uma

Each item has a **recommendation** and a **decide-by** time.
- Write your answer in the "Decision" column; Kiro reads this file.
- If a row is still blank at its decide-by time, Kiro follows the recommendation and notes that in `HANDOFF.md`.

| # | Decision | Options | Recommendation | Decide by | Decision |
|---|---|---|---|---|---|
| D1 | Test day: where and when | Kesav brings the Galaxy Book + Vivobook to Uma's home · or the tests run elsewhere | **Fri 12 Dec, 10:00–15:00, at Uma's** (the PC is a desktop) | Wed 10 Dec | |
| D2 | Real-home topology | A: phone WAN + one Ethernet port (₹0) · B: Jio fibre + phone, two WANs (needs a USB-C→A adapter or a UE300) | **A for sure; B if the adapter is in hand by Thu evening** | Thu 11 Dec 12:00 | |
| D3 | Wi-Fi device borrowed? | Beryl AX / Flint 2 / ALFA ACM → **FULL** level · none → **PARTIAL** (locate + advice) | Ask the lender today; decide by Thu evening | Thu 11 Dec 18:00 | |
| D4 | Which internet for real tests | Jio fibre · Jio SIM · Airtel SIM | **Phone SIM as WAN** (matches slide 2 and FWA homes); Jio fibre as WAN-1 if Topology B | Thu 11 Dec | |
| D5 | Include S5 (two connections)? | yes / no | **Only if Topology B works by Thu night**; else "future work" | Thu 11 Dec 22:00 | |
| D6 | cake-autorate comparison arm | try / skip | **Try for 30 min in the VM**; skip and say so if it fails | Thu 11 Dec | |
| D7 | Classifier | rules only · rules + LightGBM | **Rules + LightGBM** (the brief wants AI vs baseline) | Thu 11 Dec | |
| D8 | AI rewording of the Lag Report | templates only · optional local LLM | **Templates only** for Round 2; LLM = future work | Thu 11 Dec | |
| D9 | How the deck is made | Kiro + python-pptx then manual polish · manual PowerPoint/Keynote | **Kiro builds v1 from the template + charts; you polish by hand** | Fri 12 Dec | |
| D10 | Video editor | iMovie (simplest on Mac) · DaVinci Resolve (free, best captions) · CapCut | **iMovie** if you've never edited; **DaVinci Resolve** if comfortable | Fri 12 Dec | |
| D11 | Voice-over | Uma · Kesav · both | **Uma narrates** (builder), Kesav appears briefly in the test clip | Fri 12 Dec | |
| D12 | Repo for judges | public GitHub · private + zip/Drive link | **Public**, after the secrets scan (`docs/09` §7) | Sat 13 Dec 12:00 | |
| D13 | Dashboard during the demo | localhost on the PC · LAN with token (show on a phone too) | **Localhost** for recording; LAN + token only if you want the phone shot | Fri 12 Dec | |
| D14 | PC install | dual boot (shrink C:) · spare SSD/USB-boot Ubuntu | **Dual boot** after a backup | Wed 10 Dec | |
| D15 | Kiro models | Auto everywhere · Auto + manual strongest for `[hard]` | **Auto by default; strongest only for `[hard]` tasks, design/security review, or after Auto fails twice** (`docs/11`) | Wed 10 Dec | |
| D16 | Real IPs/MACs/names | local file only | **`configs/home_pc.local.json` (git-ignored)**; committed results anonymised | Wed 10 Dec | |
| D17 | Mobile-data budget for real tests | GB per day | **≤ 5 GB per SIM per test day**; runs of 2–3 min | Fri 12 Dec | |
