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
- The dashboard/API binds to **127.0.0.1 by default**. LAN access only with a random **bearer token**, printed once at start and never logged. POST endpoints need the token. Rate-limit intents.
- **Own objects only:** touch only the `inet laglens` nft table, our IFBs, our ip rules (priority 100, table 200), and our qdiscs on configured interfaces. Never flush other rules.
- **Bounded automation:** TTLs, max 2 boosts, rate floor `min_frac`, verify-or-rollback, anti-flap back-off, safe mode on errors/signals.
- **Resource caps:** at most 5000 tracked flows, nft sets with `size 4096`, log rotation at 50 MB, UI event buffer at 500.
- **Privacy:** never store payloads. Committed results replace IPs/MACs with role names (`call-laptop`) or salted hashes. Never commit pcaps or real configs (`configs/*.local.json` is git-ignored).
- **Secrets:** none in git. The AP SSH key stays in `~/.ssh` (prefer a forced command in `authorized_keys`). Example values must be clearly fake (RFC 5737/3849 IPs, RFC 7042 MACs).
- The optional LLM rephraser gets **report text only**, has **no tool access**, and can never change settings.
