# Vault Lock & Credential Parity Reference

- **Sealed**: Master key wrapped with post-quantum passphrase; no unauthenticated reads allowed.
- **Unlocked**: Active session key in memory; `--reveal` and provider calls permitted.
- **Locked**: Session key cleared from memory; protected endpoints return `423 Locked` until unlocked.
- **Desktop UI Parity**: CLI credential CRUD and Desktop UI Vault panel share the same backend `/api/credentials` and `/api/vault/*` routes.
