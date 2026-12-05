# Connectivity Modes & Firewall Policy

| Mode | Loopback IPC | Model Registries | Cloud APIs |
|---|---|---|---|
| `air-gapped` | Allowed | Blocked | Blocked |
| `model-download-only` | Allowed | Allowed | Blocked |
| `online` | Allowed | Allowed | Allowlisted |

- Never expose Vidur or Vault HTTP ports on `0.0.0.0` without mTLS/token auth.
- After downloading weights in `model-download-only`, switch back to `air-gapped` for sovereign offline operation.
