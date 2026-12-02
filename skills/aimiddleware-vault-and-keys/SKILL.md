---
name: aimiddleware-vault-and-keys
description: >-
  Seal, unlock, lock, and inspect the Hybrid Post-Quantum Vault and local
  provider credentials using the aimiddleware CLI.
---

# AI Middleware Post-Quantum Vault & Keys

Use this skill when securing API keys and local credentials in AI Middleware's Hybrid Post-Quantum Vault.

## Core Commands

```bash
# Check vault lock/seal status
aimiddleware vault status

# Seal the vault with a post-quantum passphrase
aimiddleware vault seal

# Unlock the vault for active sessions
aimiddleware vault unlock

# Inspect configured keys (masked by default; --reveal requires unlocked vault)
aimiddleware vault inspect
aimiddleware vault inspect --reveal

# Lock the vault session when done
aimiddleware vault lock
```

## Security Guidelines
- Never pass plaintext passphrases or secrets in shell history when avoidable; omit `--passphrase` to use interactive secure prompting.
- Always run `aimiddleware vault lock` after inspecting or rotating sensitive keys.
