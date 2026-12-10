---
inclusion: always
---
# Product: LagLens (Team Freaks, TELIPORT S4, Case Study 3)

LagLens is home-gateway software. It **finds where lag comes from** (the internet line in either direction, a device uploading at home, the Wi-Fi, or outside the home) and **fixes it at that layer**: CAKE priority lanes and shaping on the line, per-device Wi-Fi airtime, or moving bulk traffic to a second connection. It then **verifies** the fix helped, keeps it or rolls it back, and **explains** each decision in one plain-English sentence (the Lag Report).

- Full solution: `docs/00_SOLUTION.md`.
- Module contracts: `docs/02_MODULES_AND_INTERFACES.md`.
- Where everything is: `INDEX.md`.

## Brief constraints (must hold in every line of code)
- **No decryption or payload inspection.** Use only headers, sizes, timing, ports and conntrack counters. DPI tools only offline, for labelling.
- Enforcement through **Linux tc (CAKE), nftables, iw, ip rule** only.
- **IPv4 and IPv6** everywhere: the nftables `inet` family, with a v6 twin for every v4 set and rule.
- **No starvation:** CAKE tin minimum shares; boosts capped (max 2, TTL ≤ 60 min); bulk-throughput guard.
- Every automated change is **bounded, logged, verified and reversible**. Crash, exit or a failed check → **safe mode** (static CAKE).
- Classifier exposes **confidence**, **abstains** when unsure, and accepts **user corrections**.
- Every AI part is compared with a **deterministic baseline**.
- Third-party licences in `LICENSES.md`; no secrets in git.

## Honesty
- Never invent results. Numbers come only from `results/`, labelled **EMULATED** or **REAL HOME**, with N. Keep simulated and real-world results separate.
- Targets stay labelled "target" until measured.
- If something can't be tested here (macOS, no root, no hardware), write that in `HANDOFF.md`.

## People
- **Uma Sai Sri Masina** builds everything (Kiro on a MacBook M5) and designs the slides.
- **Movva Chenna Kesav** helps on test day (brings both laptops to Uma's home, runs client devices) and co-narrates the video.
- Deadline: recorded as **Sun 13 Dec 2026, 23:59 IST** but **UNVERIFIED**; internal target Sun 13 Dec 18:00; code freeze Sat 12 Dec 18:00.
- **Deck (D9):** Kiro prepares slide content, results and charts only; Uma designs the slides by hand in the template. **Video (D10/D11):** CapCut; both Uma and Kesav narrate.
- **Decisions** are in `DECISIONS.md` (the Decision column is authoritative). Do not proceed with anything that contradicts it.
