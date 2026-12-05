# Network Discovery & OS Firewall Policy

## Discovery (`scan-network`)
`installer_cli.py scan-network` scans source code, `Dockerfile`s, `docker-compose*.yml`, and manifests for:
- **Inbound service ports**: `PORT=`, `EXPOSE`, `.listen(...)`, `ListenAndServe(...)`, `TcpListener::bind(...)`.
- **Outbound remote hosts**: HTTPS/WSS URLs categorized into `update-or-download` (GitHub, PyPI, npm, Hugging Face, crates.io, S3) vs. `remote-api`.

Review and edit `.build/network-policy.json` (or delegate to the `research` subagent) before passing `--network-policy` to `scaffold`.

## Firewall Modes Per OS

| Mode | Windows (`netsh advfirewall`) | macOS (`pfctl` + `socketfilterfw`) | Linux (`ufw`) |
|---|---|---|---|
| `restricted-allowlist` (default) | Blocks external inbound on discovered ports; allows binary outbound | Adds binary to `socketfilterfw`; `pf` blocks non-loopback inbound on discovered ports | `ufw deny in` on discovered ports + `ufw allow in from 127.0.0.1` |
| `air-gapped` | Blocks all outbound for installed `.exe` | `pf` blocks outbound TCP/UDP | Outbound lockdown |
| `open` | Allows binary inbound/outbound | Standard `socketfilterfw` allow | No port deny rules |
