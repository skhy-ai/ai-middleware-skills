---
name: aimiddleware-vault-and-keys
license: AGPL-3.0
description: >-
  Seal, unlock, lock, rotate, and inspect the Hybrid Post-Quantum Vault and
  local provider credentials using the aimiddleware CLI with strict
  zero-plaintext-leakage semantics.
---

# AI Middleware Post-Quantum Vault & Keys

## Overview

Manages API keys and local credentials in AI Middleware's Hybrid Post-Quantum Vault (`.ai_middleware.pqc.vault` / `.ai_middleware.key`).

## Workflow

1. **Check Vault State**:
   ```bash
   aimiddleware vault status
   ```
2. **Seal / Unlock / Lock Lifecycle**:
   ```bash
   aimiddleware vault seal
   aimiddleware vault unlock
   aimiddleware vault lock
   ```
3. **Credential CRUD**:
   ```bash
   aimiddleware vault inspect            # Masked output
   aimiddleware vault inspect --reveal   # Requires unlocked vault
   ```
4. **Security Invariants**:
   - Omit `--passphrase` in interactive shells so secrets never enter shell history.
   - Always run `aimiddleware vault lock` after inspecting or rotating keys (see `references/vault_lifecycle.md`).
   - Never commit `*.key`, `*.vault`, or `.vidur_master.key` to Git.
