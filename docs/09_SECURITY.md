# 09 · Security plan

LagLens runs as a privileged process on the device that carries the whole household's internet, so a bug or abuse can cut the home off or leak who does what online. This plan covers the prototype, and states what production would need.

## 1. Assets
1. **Availability** of the home's internet (the most important asset).
2. **Gateway integrity:** root on the PC; tc/nft/ip state.
3. **Privacy:** which device talks to which server, when, how much (IPs, MACs, flow metadata).
4. **Credentials:** the SSH key to the AP, the dashboard token, Wi-Fi passwords.
5. **Evidence integrity:** results, logs and the honesty of reported numbers.

## 2. Trust boundaries
- **LAN clients → dashboard/API:** untrusted.
- **Daemon (root) → shell commands:** the most dangerous boundary.
- **Config files → daemon:** semi-trusted (written by us, still validated).
- **Gateway → remote AP over SSH.**
- **Internet → gateway:** packets only; LagLens never parses payloads.
- **Future LLM rephraser (D8, not built for Round 2):** untrusted output, no capabilities.

## 3. Threats and mitigations (STRIDE)

| # | Threat | Mitigation (prototype) | Test |
|---|---|---|---|
| T1 | Anyone on the LAN boosts, cancels or corrects classes (spoofing / elevation) | **Localhost is the primary access method (D13)**: bind **127.0.0.1** by default. **Authenticated LAN access** is allowed for phone/laptop demos: bind to the **LAN IP only** (never `0.0.0.0`, never a WAN address), a random **bearer token** (32 bytes, stored 0600, printed once, never logged, never in a URL) is required on every request except the static page, POST rate limit 10/min, no cookies, CORS off, every POST must be `Content-Type: application/json` (415 otherwise, which forces a browser preflight that is never answered) and a present `Origin` must equal the `Host` header (403), per-client POST limit, 10 s socket timeout, plain HTTP on the LAN (trusted LAN only: the token is visible to anyone who can sniff it, use SSH forwarding or a TLS proxy otherwise), `Host` header must match the bound address (DNS rebinding), nft input rule accepts the port from the LAN interface only. **No unauthenticated or public exposure**; no port forwarding from the WAN | API tests: LAN bind without token → 401; non-loopback bind without a token configured → daemon refuses to start; port closed from the WAN side (VM check) |
| T2 | **Command injection** through config/API/parsed values into tc/nft/iw | Argv lists only, never `shell=True`; every value through `core/validate.py` (IP via `ipaddress`, MAC regex, iface `^[A-Za-z0-9_.:-]{1,15}$`, class enum, minutes 1–60); nft elements built from validated parts | Validation tests with `"eth0; reboot"`, `"$(id)"`, `"10.0.0.1 } ; flush ruleset"` |
| T3 | Automation **cuts or degrades the internet** (DoS by ourselves) | Rate floor `min_frac`; verify-or-rollback; bulk guard; ≤ 2 boosts with TTL; anti-flap back-off; **safe mode** on errors/signals; `--reset`; systemd `ExecStopPost` safe mode | Tests: rollback, guard, safe mode on exception |
| T4 | LagLens breaks other firewall/NAT rules (tampering) | Touch **only our objects**: `table inet laglens`, IFBs we created, ip rule priority 100 / table 200, qdiscs on configured ifaces. Never `flush ruleset` | Reset test: other tables untouched (VM check) |
| T5 | Resource exhaustion (thousands of flows, big logs) | ≤ 5000 tracked flows (oldest evicted); nft sets `size 4096`; log rotation at 50 MB; UI buffer 500 events; probe concurrency ≤ 8 | Collector cap test |
| T6 | **Privacy leak** through logs/results/commits (information disclosure) | No payloads ever; flow metadata only. Committed results anonymised (role names or salted hashes, `analysis/anonymise.py`); pcaps never committed; real configs in `*.local.json` (git-ignored); logs stay on the PC; delete raw logs after the project | Pre-commit check (§7) |
| T7 | Secrets in git (keys, tokens, Wi-Fi passwords) | `.gitignore`; example values clearly fake (RFC 5737/3849 IPs, RFC 7042 MACs); `git grep` scan before every push | §7 command |
| T8 | AP takeover through the SSH key | Dedicated key, passphrase or `command="iw dev wlan0 station set *"`-style forced command in `authorized_keys` on the AP; key only on the PC | Manual check |
| T9 | Over-privileged daemon (elevation) | Lab: root inside a netns only. PC: systemd unit with `CapabilityBoundingSet=CAP_NET_ADMIN CAP_NET_RAW`, `AmbientCapabilities=` same, `NoNewPrivileges=yes`, `ProtectSystem=strict`, `ProtectHome=yes`, `ReadWritePaths=<repo>/results`, `PrivateTmp=yes` | `systemd-analyze security laglens` score noted |
| T10 | Supply chain (malicious or broken packages) | Stdlib-only core; ML extras pinned in `requirements-ml.txt`; tools from Ubuntu repos; licences in `LICENSES.md` | — |
| T11 | Optional LLM changes settings or leaks data | LLM gets **report text only**, no tools, no network config; output only displayed (D8: off for Round 2) | — |
| T12 | Fake or inflated results (repudiation / integrity) | Results only from scripted runs with a manifest (kernel, versions, impairments, seed, label, N); the "don't favour us" section; the honesty rule in steering | REPORT generated from files only |
| T13 | Lab commands hit the host network by mistake | Lab runs only inside `ll-*` namespaces; scripts refuse to run tc/nft outside a netns when `--lab` is set | Script guard |
| T14 | Real-home disruption (family internet, data caps) | Test windows agreed; short runs (about 2 min); **hard limit 2 GB per SIM per test day, cumulative per SIM** (D17), usage log and stop-before-limit rule (`docs/04` §9); heavy runs on Jio fibre; `deploy/reset.sh` restores normal routing | `data_usage.csv` reviewed |
| T15 | VM gateway misleads the tests or exposes the host (D14): host NAT hides client traffic; bridged NIC leaks to the host network | Verification gate G1–G7 (`docs/01` §1) before REAL HOME claims; Windows must not share/bridge the passed-through interfaces; nothing is installed or repartitioned on the desktop without Uma's approval | Gate results in `HANDOFF.md` |
| T16 | Real identifiers leak through public material (D16) | Real IPs/MACs/names only in `configs/home_pc.local.json` (git-ignored); committed results and screenshots anonymised; synthetic identifiers in public demos | §7 scan + visual check of screenshots |

## 4. Secure defaults (summary)
- Dashboard on localhost first; authenticated LAN access (token, LAN IP bind, LAN-only firewall rule) when needed; never public.
- Token required off localhost.
- Dry-run available.
- Safe mode on any doubt.
- Own-objects-only reset.
- Anonymised results.
- No secrets in the repo.

## 5. Systemd unit (`deploy/laglens.service`, outline)
```
[Service]
ExecStart=/usr/bin/python3 -m laglens --config /opt/laglens/configs/home_pc.local.json
ExecStopPost=/usr/bin/python3 -m laglens --config /opt/laglens/configs/home_pc.local.json --safe-mode
Restart=on-failure
CapabilityBoundingSet=CAP_NET_ADMIN CAP_NET_RAW
AmbientCapabilities=CAP_NET_ADMIN CAP_NET_RAW
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
ReadWritePaths=/opt/laglens/results
PrivateTmp=yes
```
`tc`, `nft` and `ip` need `CAP_NET_ADMIN`; `ping` needs `CAP_NET_RAW`. Check on the PC that all tools work under these capabilities; if one doesn't, document it.

A real gateway must set `net.netfilter.nf_conntrack_acct=1` (persisted via `/etc/sysctl.d/90-laglens.conf` by `deploy/pc_gateway_setup.sh`, applied live with `sysctl -qw`) because the collector's per-flow byte counters, and therefore bulk classification, depend on it.

## 6. Production gaps (for the limitations slide)
- Operator authentication and authorisation: TR-369/USP end-to-end security with TLS/mTLS and controller trust.
- Signed updates and the LCM container sandbox.
- A formal threat model per operator.
- Penetration test, certification, and privacy review (DPDP Act 2023 for India).
- Rate-limited remote control.
- Telemetry minimisation and retention policies.

## 7. Pre-push checks (run before every push; mandatory before submission)
Repo visibility (D12): keep GitHub **private** during development. Make it public before submission only after this scan, a secrets scan, a privacy scan (real IPs/MACs/names, screenshots, `results/`) and a check that the hackathon rules permit public repositories. If any is unclear, stay private and share per the rules.

Review every hit: code that *handles* the dashboard token (`ui/server.py`) is expected. A hit with a real value is not.
```bash
git grep -nIE "(password|passwd|secret|token|BEGIN [A-Z ]*PRIVATE KEY)" -- . ':!docs/*' ':!.kiro/*' || echo "no secrets found"
git ls-files | grep -E "\.local\.json$|\.pcap|\.pem$|\.key$" && echo "REMOVE THESE" || echo "ok"
```
