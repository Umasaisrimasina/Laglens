# 13 · Risks and fallbacks

| # | Risk | Likelihood | Impact | Early sign | Fallback |
|---|---|---|---|---|---|
| R1 | **PC VM cannot do real traffic control** (D14): no bridged NIC or USB passthrough, host NAT hides client traffic, offloads or Windows drivers interfere | M | H | VM gate G1–G7 fails (`docs/01` §1) | Lab and EMULATED results continue in the VM. Report the blocker to Uma and reassess **before** changing the install method. No repartitioning or native install on the desktop without Uma's approval |
| R2 | `sch_cake`/`act_ctinfo` missing in a kernel (VM or PC) | L–M | H | `modprobe` errors | `linux-modules-extra-$(uname -r)`; else fall back to ingress without ctinfo; worst case fq_codel + tbf (state it) |
| R3 | nft syntax in `docs/02` §6 rejected | M | M | `nft -f` error | Fallback ruleset (`docs/02` §6); PATH disabled |
| R4 | Wi-Fi device not available or not compatible | M | M | No confirmed device or failed `iw phy` check by Fri 11 Dec 18:00 (D3) | PARTIAL level: locate + advice; airtime shown as design + limitation |
| R5 | USB tethering interface flaky / IP changes | M | M | WAN disappears mid-run | Re-run; prefer the Jio fibre WAN (Topology B); short runs |
| R6 | Mobile data limit reached (**2 GB per SIM per test day**, D17) | M | M | Cumulative `data_usage.csv` total above 1.8 GB for a SIM | Stop that SIM's runs; use Jio fibre for the rest; skip or shorten mobile runs. Never assume a new allowance per run |
| R7 | Kiro produces code that diverges from the contracts | M | M | Integration errors between modules | Steering + `docs/02` fixed contracts; fix in a fresh chat with the strongest model |
| R8 | Credits run low | L (9k) | M | < 25% before P5 | Cut ☆ items; Auto only |
| R9 | Behind schedule | M | H | A phase overruns by > 3 h | Cut order in `docs/03` (S5 → autorate → MLLocator → S3 extras → LightGBM) |
| R10 | Results don't show improvement | L–M | H | REPORT shows no gain | Report honestly; investigate settings (shape_frac, thresholds); show the locator/diagnosis value + the "don't favour us" section |
| R11 | Mac memory pressure during parallel waves | M | L | Yellow/red pressure | `docs/11` §3 rules; pause the VM |
| R12 | Test day (Sat 12 Dec, tentative slot) disrupted: family internet, Kesav unavailable, slot moves | M | M | No confirmation from Kesav by Fri evening | Run real tests with Uma's devices only (Mac + phones + ESP32); lab results carry the deck |
| R13 | Video too long or late | M | M | The edit isn't started by Sun 13 Dec 12:00 | Use the backup cut: a 60 s demo + slides with voice-over |
| R14 | Secrets or real MACs pushed | L | H | Pre-push check hits | `docs/09` §7; rotate the key; rewrite the file before the repo goes public (D12: private until the scans pass) |
| R15 | Official submission deadline unverified | M | H | Only a self-recorded "23:59 IST" and a team target of 18:00 exist | Uma confirms on the portal/brief. Plan to the earlier internal target (Sun 13 Dec 18:00) until confirmed |
| R16 | Compressed calendar: P5 matrix must finish before the Sat 10:00 test slot; code freeze Sat 18:00 leaves one evening for P7 | H | M | P4 not done by Fri 22:00 | Cut order in `docs/03`; run the matrix with N = 3 if needed and say so |
| R17 | Mobile-data limit (2 GB per SIM) too small for the full real-home matrix | M | M | Planned real runs exceed the budget | Real runs short and few; heavy runs on Jio fibre; full matrix stays EMULATED |
| R18 | LAN dashboard access (D13) exposes the control API | L | H | Port reachable from the WAN side or without a token | Bind to the LAN IP only, token required, firewall allows the port from the LAN interface only (`docs/09` T1) |
