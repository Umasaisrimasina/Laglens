# 13 · Risks and fallbacks

| # | Risk | Likelihood | Impact | Early sign | Fallback |
|---|---|---|---|---|---|
| R1 | PC dual-boot fails / BitLocker / disk issues | M | H | Installer can't see free space | Run Ubuntu from a USB stick ("try"/persistent) or a spare SSD; lab runs in the UTM VM meanwhile |
| R2 | `sch_cake`/`act_ctinfo` missing in a kernel (VM or PC) | L–M | H | `modprobe` errors | `linux-modules-extra-$(uname -r)`; else fall back to ingress without ctinfo; worst case fq_codel + tbf (state it) |
| R3 | nft syntax in `docs/02` §6 rejected | M | M | `nft -f` error | Fallback ruleset (`docs/02` §6); PATH disabled |
| R4 | Wi-Fi device not borrowed | M | M | No reply from the lender by Thu 18:00 (D3) | PARTIAL level: locate + advice; airtime shown as design + limitation |
| R5 | USB tethering interface flaky / IP changes | M | M | WAN disappears mid-run | Re-run; prefer the Jio fibre WAN (Topology B); short runs |
| R6 | Mobile data cap reached | L | M | Counter near the D17 limit | Switch SIM / use Jio fibre; fewer runs |
| R7 | Kiro produces code that diverges from the contracts | M | M | Integration errors between modules | Steering + `docs/02` fixed contracts; fix in a fresh chat with the strongest model |
| R8 | Credits run low | L (9k) | M | < 25% before P5 | Cut ☆ items; Auto only |
| R9 | Behind schedule | M | H | A phase overruns by > 3 h | Cut order in `docs/03` (S5 → autorate → MLLocator → S3 extras → LightGBM) |
| R10 | Results don't show improvement | L–M | H | REPORT shows no gain | Report honestly; investigate settings (shape_frac, thresholds); show the locator/diagnosis value + the "don't favour us" section |
| R11 | Mac memory pressure during parallel waves | M | L | Yellow/red pressure | `docs/11` §3 rules; pause the VM |
| R12 | Test day disrupted (family internet, Kesav unavailable) | M | M | — | Run real tests with Uma's devices only (Mac + phones + ESP32); lab results carry the deck |
| R13 | Video too long or late | M | M | The edit isn't started by Sat 12:00 | Use the backup cut: a 60 s demo + slides with voice-over |
| R14 | Secrets or real MACs pushed | L | H | Pre-push check hits | `docs/09` §7; rotate the key; rewrite the file before the repo goes public |
