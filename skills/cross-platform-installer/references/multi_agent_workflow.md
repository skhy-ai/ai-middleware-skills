# Multi-Agent Coordinator Architecture

`cross-platform-installer` coordinates specialist subagents and sibling skills at key decision gates:

1. **Discovery Gate (`research` subagent)**
   - Triggered when `inspect.json` shows `is_polyglot: true` or `scan-network` reports `services_detected`.
   - Prompt the `research` subagent to verify dynamic ports, update URLs, and background daemons, and update `network-policy.json`.

2. **Security Audit Gate (`security-auditor` subagent + `security-and-hardening`)**
   - Reviews `network-policy.json` for overly broad ports/hosts, checks that no `.env`/private keys are packaged, and verifies `SHA256SUMS.txt` + CycloneDX SBOM generation.

3. **CI/CD & Observability (`ci-cd-and-automation` + `observability-and-instrumentation`)**
   - Configures GitHub Actions release secrets (`WINDOWS_CERT_PFX`, `APPLE_CODESIGN_ID`, `GPG_KEY_ID`) and verifies structured install/service logs.
