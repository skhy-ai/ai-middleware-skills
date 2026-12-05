---
name: electron-desktop-ship
license: AGPL-3.0
description: >-
  End-to-end Electron + React/Vite desktop app shipping workflow: verifies
  backend-to-UI API parity, hardens BrowserWindow contextIsolation and CSP,
  runs Playwright E2E smoke checks, and packages multi-OS desktop installers.
---

# Electron Desktop Parity & Shipping

## Overview

Bridges backend APIs and Electron desktop UIs so every backend endpoint, CRUD action, and lifecycle state has UI parity, strict Electron security defaults, and automated E2E verification before packaging.

## Workflow

1. **Backend-to-UI API Parity Audit**:
   - List backend routes (FastAPI/Express/etc.) and map each to its corresponding UI client call and error/loading state.
   - Flag any backend-only endpoints or UI stubs (`throw new Error("Not implemented")`).
2. **Electron Security & CSP Hardening**:
   - Enforce `contextIsolation: true`, `nodeIntegration: false`, `sandbox: true`, and a strict `preload.ts` `contextBridge` API (see `references/electron_security_and_parity.md` and `templates/electron-csp-checklist.md`).
   - Avoid `unsafe-eval` and external remote script origins in `Content-Security-Policy`.
3. **Typecheck, E2E & Packaging**:
   - Run `tsc --noEmit` and Vite production build (`npm run build`).
   - Run Playwright smoke tests against the built renderer.
   - Package with `electron-builder` (or delegate OS installers to `cross-platform-installer`).
