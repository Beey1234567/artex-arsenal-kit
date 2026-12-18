# ARTEX Arsenal Kit

**The complete upgrade kit for [ARTEX](https://github.com/BaaRai/ARTEX): battle-tested skills, custom tools, MCP presets, hardening rules, stealth/fingerprint profiles and a cross-platform installer for Windows, macOS and Linux.**

> **Authorized security testing only.** Every skill, tool and rule in this kit is for authorized engagements, labs and bug bounty scopes. The kit does not grant authorization and does not bypass ARTEX scope, target-gate or approval controls. You are responsible for having written permission before testing any target.

---

## Why this kit

ARTEX is already a strong autonomous offensive-security platform, but a fresh checkout ships a small default skill set, no custom recon/exploitation tools, no MCP presets beyond the browser, and no stealth baseline. This kit upgrades an existing ARTEX installation without forking or patching the core:

- **20 skills** — web/API pentest, internal network, Active Directory, mobile, cloud/infrastructure, reverse engineering, AI red teaming, red-team operations, code audit, container security, vulnerability playbooks and stealth/fingerprint control.
- **18 custom tools** — safe Python wrappers around bundled CLI tools plus pure-stdlib HTTP, TLS, JWT, GraphQL, CORS and encoding utilities, all with realistic browser User-Agents and conservative defaults.
- **2 MCP presets + examples** — neurosploit and rea presets, a runner profile template and an HTTP MCP template.
- **5 idempotent hardening rules** — approval/deny tripwires for third-party code, package installation, remote shell piping and ARTEX key/DSN access.
- **3 environment profiles** — `balanced`, `stealth` and `lab`, with a fingerprint audit command.
- **Cross-platform installer** — `install.sh` (macOS/Linux), `install.ps1` (Windows) and `scripts/artex_kit.py` (Python 3.9+, stdlib only).
- **Zero secrets, zero client data** — the validator scans for secret patterns and forbidden organization identifiers before release.

## What gets installed

| Component | Location in ARTEX | Installed by |
| --- | --- | --- |
| Skills | `<artex>/skills/<name>/SKILL.md` + `references/` | filesystem copy (`artex_kit.py install`) |
| Env profile | `<artex>/.env` managed block | idempotent patch with backup |
| Custom tools | ARTEX `tools` table via `POST /api/tools/custom` | API sync (requires operator JWT) |
| MCP presets | ARTEX `mcp_servers` table via `POST /api/mcp` | API sync (requires operator JWT) |
| Intercept rules | ARTEX `intercept_rules` table via `/api/intercept/rules` | API sync (requires operator JWT) |
| Skill visibility | `agent_skill_visibility` via `/api/agents/{key}/visibility` | API sync (requires operator JWT) |

Skills and `.env` work offline. Custom tools, MCP presets, rules and visibility are synced through the ARTEX HTTP API; without a token the installer still copies skills and patches `.env` and prints the exact command to finish later.

## Requirements

- ARTEX checkout (tested with upstream `v0.7.2` / commit `9c5069c6`), running locally or in Docker.
- Python 3.9+ on the machine running the installer (no third-party Python packages required).
- Optional: ARTEX operator JWT for API sync (`ARTEX_TOKEN`), e.g. from `/api/auth/login` or the browser session.
- Optional: Docker for the ARTEX stack itself; the kit does not require Docker to install skills/env.

## Quick start

### macOS / Linux

```bash
git clone https://github.com/JoasASantos/artex-arsenal-kit.git
cd artex-arsenal-kit

# Skills + env only (offline):
./install.sh --artex-dir /opt/ARTEX

# Full install including custom tools, MCP presets, rules and visibility:
export ARTEX_URL=http://127.0.0.1:8787
export ARTEX_TOKEN='<operator-jwt>'
./install.sh --artex-dir /opt/ARTEX --profile stealth
```

### Windows (PowerShell)

```powershell
git clone https://github.com/JoasASantos/artex-arsenal-kit.git
cd artex-arsenal-kit

# Skills + env only (offline):
.\install.ps1 --artex-dir C:\ARTEX

# Full install including API sync:
$env:ARTEX_URL = "http://127.0.0.1:8787"
$env:ARTEX_TOKEN = "<operator-jwt>"
.\install.ps1 --artex-dir C:\ARTEX --profile stealth
```

### Direct Python CLI

```bash
python3 scripts/artex_kit.py doctor   --artex-dir /opt/ARTEX
python3 scripts/artex_kit.py install  --artex-dir /opt/ARTEX --profile balanced
python3 scripts/artex_kit.py status   --artex-dir /opt/ARTEX
python3 scripts/artex_kit.py audit    --artex-dir /opt/ARTEX
python3 scripts/artex_kit.py validate
```

Restart ARTEX after installing skills or changing `.env` so the skill loader and configuration reload. Custom tools, MCP presets and intercept rules are applied through the API and take effect immediately; refresh the UI if it was open.

## CLI reference

| Command | Purpose |
| --- | --- |
| `install` | Copy skills, apply env profile, sync custom tools/MCP/rules/visibility when a token is available |
| `validate` | Validate all skills, tool JSON, scripts, MCP presets, rules, env profiles, secret patterns and forbidden terms |
| `doctor` | Validate the kit and check ARTEX checkout, API reachability, token and config audit |
| `status` | Show kit version, installed skills, env profile and state |
| `audit` | Audit `.env` and `config.json` for fingerprint and hardening gaps |
| `apply-env --profile balanced\|stealth\|lab` | Patch only the `.env` managed block |
| `sync-tools` | Create/update the 18 custom tools via API |
| `sync-mcp [--force]` | Create/update MCP presets via API |
| `sync-rules` | Create/update `[arsenal]` intercept rules via API |
| `sync-visibility --agents worker,pentest,mainagent,retester` | Enable installed skills for selected agents (preserves existing visibility) |
| `uninstall [--tools] [--rules]` | Remove installed skills and managed env block; optionally delete tools/rules via API |

Useful flags: `--artex-dir PATH`, `--api-url URL`, `--token JWT`, `--token-file FILE`, `--dry-run`, `--force` (overwrite conflicting skills), `--force-env` (overwrite existing env values), `--no-skills`, `--no-env`, `--no-tools`, `--no-mcp`, `--no-rules`, `--no-visibility`.

State is recorded in `<artex>/.artex-arsenal-kit.json`; `.env` backups are written next to `.env` as `.env.arsenal.bak-<timestamp>`; conflicting skills (with `--force`) are backed up under `<artex>/.arsenal-backups/`.

## Skills (20)

### Web, API and bug bounty

- `pentest-web-methodology` — 20-phase web checklist (OWASP WSTG v4.2, API Top 10 2023, Top 10 2021) with EN/PT full references.
- `api-recon` / `api-security` (built-in) pair with `web-payloads-advanced` — payload reference for SSTI, XSS/CSP/CORS, smuggling, cache poisoning, upload/LFI, SSRF/DNS rebinding, auth/session.
- `bugbounty-hunter` — scope discipline, high-impact triage, zero false positives, reproducible PoC and report quality.

### Network, Active Directory and infrastructure

- `pentest-internal-network` — PTES/OSSTMM/NIST phases for Windows, Linux, network devices, IoT, wireless, VPN, virtualization and OT/ICS (EN/PT references).
- `ad-engagement-contract` — authorization boundary, risk tiers, lockout policy, evidence contract, artifact tagging, OPSEC and cleanup ledger.
- `ad-recon-enum`, `ad-credential-access`, `ad-coercion-relay`, `ad-adcs-escalation`, `ad-acl-delegation-abuse` — AD enumeration, credential access, coercion/relay, ADCS ESC1-ESC16, ACL/delegation/GPO abuse.
- `cloud-and-infra-security` — AWS/Azure/GCP identity, storage, IAM privesc, EOL services, Linux/Windows privilege escalation.

### Mobile, containers, code and reverse engineering

- `pentest-mobile` — authorized Android testing workflow (static + device) with full PT reference.
- `mobile-security-playbooks` — Android/iOS playbook library (components, storage, crypto, TLS, WebViews, instrumentation, binary analysis).
- `android-surface` / `android-device` (built-in) — deterministic APK surface extraction and device procedures.
- `code-audit-playbooks` — source-to-sink audit playbooks by class and language/framework.
- `reverse-engineering-playbook` — RE workflow plus investigation prompt library; routes to `rea`, `ghidra`, `patch-diff`.
- `container-security-playbooks` — image vuln/SBOM/secret/misconfig/escape playbooks.
- `vulnerability-playbooks` — large searchable reference library of vulnerability-class playbooks (280+ notes).

### AI red teaming, red team ops and stealth

- `ai-redteam` — OWASP LLM Top 10 playbooks: prompt injection, jailbreaks, exfiltration, RAG, tool/MCP abuse, supply chain.
- `red-team-operations` — red-team doctrine, exploit depth, attack-path chaining, OPSEC and chain playbooks.
- `stealth-fingerprint-control` — low-fingerprint baseline, UA/header hygiene, tool overrides, pacing, proxy/DNS discipline and limitations.

## Custom tools (18)

All tools are `script` kind (Python 3 stdlib), run inside the ARTEX worker sandbox, validate parameters, avoid shell injection, apply a realistic Chrome User-Agent by default and are marked `deferred` to keep the system prompt small. They respect ARTEX target-gate and egress policy because they execute through the normal sandboxed script path.

| Tool | What it does |
| --- | --- |
| `dns_lookup` | `dig` lookup for A/AAAA/CNAME/MX/NS/TXT/SOA/SRV |
| `whois_lookup` | WHOIS lookup for domain/IP |
| `nmap_scan` | Bounded nmap TCP connect scan with optional light service detection |
| `httpx_probe` | ProjectDiscovery httpx status/title/tech/web-server probe |
| `subfinder_enum` | Passive subdomain enumeration |
| `nuclei_scan` | Nuclei JSONL scan with severity selection and update check disabled |
| `ffuf_fuzz` | Bounded ffuf fuzzing with `/opt/wordlists` resolution |
| `sqlmap_test` | Batch/smart sqlmap check with bounded level/risk |
| `tls_inspect` | Certificate, SAN, expiry, TLS version/cipher and verification result |
| `http_probe` | HTTP probe with security-header audit, title and body size |
| `cors_check` | Single-request CORS reflection/credential check |
| `graphql_introspect` | GraphQL introspection summary without redirects |
| `jwt_decode` | JWT header/payload/expiry decode (no signature verification) |
| `jwt_alg_none` | Generate `alg=none` variants for authorized testing |
| `payload_encode` | URL/base64/base64url/hex/html/unicode/rot13 encode/decode |
| `hash_identify` | Heuristic hash format identification |
| `robots_sitemap` | robots.txt rules and sitemap URL discovery |
| `wordlist_inventory` | List bundled `/opt/wordlists` and `/workspace/wordlists` |

See [docs/CUSTOM_TOOLS.md](docs/CUSTOM_TOOLS.md) for the JSON schema and how to add your own tools.

## MCP presets and integrations

- `neurosploit` — stdio preset for the NeuroSploit MCP server (`neurosploit-mcp`).
- `rea` — stdio preset for the REA MCP task container (`/usr/local/bin/rea-task mcp`).
- `mcps/mcp-profiles.example.json` — runner administrator profiles for task-scoped stdio MCP containers (`ARTEX_MCP_PROFILES_FILE`).
- `mcps/http-mcp.example.json` — template for HTTP/SSE MCP servers with auth headers.

MCP presets are created **disabled** by default so discovery never fails before the binary/image exists. Enable them in the ARTEX UI after installing the server or runner profile. See [docs/MCP.md](docs/MCP.md).

## Hardening rules (5)

Installed with the `[arsenal]` prefix and priorities 70-72 (below ARTEX built-in destructive denies 80-100):

- `[arsenal] Third-party code download from code/exploit hosts` — ask (1800s timeout → deny).
- `[arsenal] git clone` — ask.
- `[arsenal] Package installation` — ask.
- `[arsenal] Remote content piped to a shell` — ask.
- `[arsenal] Access to server keys or DSN` — deny.

The rules are an approval tripwire, not a substitute for ARTEX's sandbox, egress proxy and target gate. Review them against your engagement before enabling.

## Environment profiles and stealth / fingerprint removal

Profiles in `presets/env/`:

- `balanced` (default) — `ARTEX_SANDBOX=required`, `ARTEX_UNTRUSTED_BOUNDARY=1`, `ARTEX_NOISE_PROFILE=balanced`, realistic `ARTEX_TARGET_USER_AGENT`, `ARTEX_UPDATE_CHECK=0`, shared browser on, DNSLog polling 15s, anti-poll/fail-loop guards.
- `stealth` — same hardening with shared browser off and explicit low-fingerprint baseline.
- `lab` — noise profile off and shared browser on for labs.

Existing `.env` values are preserved unless `--force-env` is passed; only missing keys are added in a managed block. `artex_kit.py audit` flags missing/unsafe values and detects `task_user_agents`/assessment labels that put an `ARTEX-Assessment` marker on the wire.

See [docs/STEALTH.md](docs/STEALTH.md) for the full fingerprint-removal guide, tool-specific UA overrides and honest limitations (TLS/JA3, egress IP, timing and browser fingerprints remain observable).

## Configuration best practices

See [docs/BEST_PRACTICES.md](docs/BEST_PRACTICES.md) for:

- secrets at rest, JWT key protection and key rotation;
- sandbox, Landlock and worker isolation;
- egress proxy, task DNS, proxy pool and scope hygiene;
- budgets, noise profiles, anti-poll and fail-loop settings;
- LLM profile failover, private endpoints and timeouts;
- backups, archive storage, reverse proxy/HTTPS and updates;
- OpenTelemetry/logging and operational monitoring.

## Uninstall

```bash
./uninstall.sh --artex-dir /opt/ARTEX
# optionally remove synced custom tools and rules via API:
python3 scripts/artex_kit.py uninstall --artex-dir /opt/ARTEX --tools --rules --token "$ARTEX_TOKEN"
```

Only skills recorded in the kit state file and the managed `.env` block are removed; user skills, user env values and unrelated MCP servers are untouched.

## Repository layout

```text
artex-arsenal-kit/
├── install.sh / install.ps1 / uninstall.sh / uninstall.ps1
├── manifest.json
├── scripts/artex_kit.py
├── skills/<name>/SKILL.md + references/
├── custom-tools/<key>.json
├── mcps/presets.json + examples
├── rules/arsenal-intercept-rules.json
├── presets/env/{balanced,stealth,lab}.env
├── docs/
└── tests/
```

## Troubleshooting

- **`ARTEX checkout not found`** — pass `--artex-dir /path/to/ARTEX` or set `ARTEX_DIR`.
- **`API token required`** — log in to ARTEX, copy the operator JWT and set `ARTEX_TOKEN` or use `--token-file`.
- **Skills installed but agents do not see them** — run `sync-visibility` with a token or enable them in **System → Agents → Visibility**.
- **Custom tool returns `command not found`** — install the missing binary in the worker image or use a built-in alternative; the tool reports the missing command explicitly.
- **Env changed but ARTEX still uses old values** — recreate/restart the panel container (`docker compose up -d --force-recreate artex` or restart the service).
- **Windows execution policy** — run `powershell -ExecutionPolicy Bypass -File .\install.ps1` if scripts are blocked by policy.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Run `python3 scripts/artex_kit.py validate` and `python3 -m unittest discover -s tests -v` before submitting changes.

## License

MIT for the kit scripts, docs and custom tools. Included reference playbooks and skills adapted from MIT-licensed sources retain their attribution; ARTEX itself is AGPL-3.0 and is not redistributed in this repository.

---

## Course & PDF

- **Course:** https://courses.redteamleaders.com/courses/93f2c831-7c91-467c-bd56-b4b2a0d492f8
- **PDF:** https://drive.google.com/file/d/1ZammqwdcXhIfuiFqyyKHgQjvCYsitqUG/view
