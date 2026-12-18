# Changelog

## 1.2.0

- Added redirector/tunnel module (`redirector/`): direct HTTP+Streamable-HTTP-MCP agent, C2-style reverse long-poll relay, stdio MCP bridge, scope enforcement, command allowlist, audit JSONL and server-side output filtering for lower latency/fewer tokens.
- Added `redirector-operations` skill and MCP presets `redirector` + `redirector-relay` (12 MCP presets total, 29 skills total).
- Added `docs/REDIRECTOR.md` and redirector documentation in README/MCP/ARCHITECTURE/BEST_PRACTICES.
- Added redirector tests (direct agent auth/exec/filter/scope/MCP, stdio bridge, reverse tunnel relay).

## 1.1.0

- Added 8 skills: `cve-research-fingerprint`, `end-to-end-pentest`, `exploit-development`, `recon-oneliners`, `web-exploitation`, `post-exploitation`, `c2-operations`, `decoy-honeypot-detection`.
- Added 11 custom tools: `cve_lookup`, `tech_fingerprint`, `subdomain_takeover_check`, `dns_axfr_check`, `jwt_crack`, `ssti_probe`, `xss_reflection_check`, `open_redirect_check`, `secret_scan`, `s3_bucket_check`, `decoy_detect` (total 29).
- Added C2 adapter framework (`c2/`) for SliverC2, AdaptixC2, Cobalt Strike and generic HTTP bridges with CLI, MCP stdio server, audit ledger and config examples.
- Expanded MCP presets to 10: neurosploit, rea, ida-pro-mcp, ghidra-mcp, radare2-mcp, binaryninja-mcp, frida-mcp, burp-mcp, metasploit-mcp and c2-adapters, plus runner profile examples.
- Added ArtexPot/decoy/honeypot detection skill, `decoy_detect` tool, `opsec` env profile, `strip-fingerprints` command and `[arsenal] Decoy/honeypot artifact execution` intercept rule.
- Added platform screenshot (`assets/artex-platform.png`) and expanded documentation (OPSEC-DECOYS, C2, MCP, custom tools, stealth, best practices).

## 1.0.0

- Initial release of ARTEX Arsenal Kit.
- 20 skills covering web/API pentest, internal network, Active Directory, mobile, cloud/infrastructure, reverse engineering, AI red teaming, red team operations, vulnerability playbooks, code audit, container security and stealth/fingerprint control.
- 18 installable custom tools (DNS/WHOIS, nmap, httpx, subfinder, nuclei, ffuf, sqlmap, TLS inspection, HTTP probe, CORS check, GraphQL introspection, JWT decode/alg-none, payload encoding, hash identification, robots/sitemap, wordlist inventory).
- MCP presets (neurosploit, rea) plus runner profile and HTTP MCP examples.
- 5 idempotent intercept/hardening rules with `[arsenal]` prefix.
- Balanced, stealth and lab environment profiles with fingerprint-control audit.
- Cross-platform installer/manager (`scripts/artex_kit.py`, `install.sh`, `install.ps1`) with skill installation, env patching, API sync for custom tools/MCP/rules/visibility, doctor, audit, status, validate and uninstall.
- Unit tests and repository validator.
