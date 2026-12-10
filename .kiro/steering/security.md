---
inclusion: always
---
# Security rules (full plan: `docs/09_SECURITY.md`)

- **Validate every input** that reaches a command, using `laglens/core/validate.py`:
  - IP addresses via the `ipaddress` module;
  - MAC by regex;
  - interface names `^[A-Za-z0-9_.:-]{1,15}$`;
  - class names from the enum;
  - minutes as an int in 1–60.
  Reject anything else.
- Commands are **argv lists**, never `shell=True`, never string concatenation into a shell.
- Dashboard/API (D13): **localhost (127.0.0.1) is the primary access method**; **authenticated LAN access** is also supported for demos. A LAN bind uses the **LAN IP only** (never `0.0.0.0` or a WAN address), requires a random **bearer token** (printed once at start, never logged, never in a URL) on every request except the static page, rejects a mismatched `Host` header, keeps CORS off, and is firewalled to the LAN interface. The daemon refuses a non-loopback bind without a token. Rate-limit intents. **No unauthenticated or public exposure.**
- **Own objects only:** touch only the `inet laglens` nft table, our IFBs, our ip rules (priority 100, table 200), and our qdiscs on configured interfaces. Never flush other rules.
- **Bounded automation:** TTLs, max 2 boosts, rate floor `min_frac`, verify-or-rollback, anti-flap back-off, safe mode on errors/signals.
- **Resource caps:** at most 5000 tracked flows, nft sets with `size 4096`, log rotation at 50 MB, UI event buffer at 500.
- **Privacy (D16):** never store payloads. Real IPs/MACs/names live only in `configs/home_pc.local.json` (git-ignored). Committed results and screenshots replace them with role names (`call-laptop`) or salted hashes; public demos use synthetic identifiers. Never commit pcaps or real configs.
- **Repo (D12):** GitHub stays private during development; public only after security, secrets and privacy scans and only if hackathon rules permit.
- **Mobile data (D17):** hard limit 2 GB per SIM per test day, cumulative, per SIM; log usage, stop before the limit (`docs/04` §9).
- **Secrets:** none in git. The AP SSH key stays in `~/.ssh` (prefer a forced command in `authorized_keys`). Example values must be clearly fake (RFC 5737/3849 IPs, RFC 7042 MACs).
- (D8: no LLM in Round 2; future work.) A future LLM rephraser would get **report text only**, has **no tool access**, and can never change settings.
