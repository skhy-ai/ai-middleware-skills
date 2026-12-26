---
name: cloud-security-posture-audit
license: AGPL-3.0
description: >-
  Audit web, Electron, and cloud repositories for Content Security Policy (CSP)
  weaknesses, wildcard CORS, permissive IAM/RLS policies, hardcoded credentials,
  and DNS email/domain ownership records (SPF, DMARC, TXT verification).
---

# Cloud & Web Security Posture Audit

## Overview

Provides a repeatable security posture audit across application headers (CSP/CORS), repository config/IaC, and domain DNS hygiene.

## Workflow

1. **Run the Automated Posture Scan**:
   ```powershell
   python "<skill_dir>/scripts/security_posture_client.py" scan --repo . --output .build/posture.json
   ```
2. **Review & Remediate Findings**:
   - **CSP Hardening**: Eliminate `unsafe-eval`, `unsafe-inline` in `script-src`, and wildcard `*` sources in HTML meta tags, `_headers`, `vercel.json`, `netlify.toml`, or Electron `session.defaultSession.webRequest`.
   - **CORS & IAM**: Replace `Access-Control-Allow-Origin: *` on credentialed endpoints and wildcard `"Action": "*"` / `"Resource": "*"` IAM statements with least-privilege scopes.
   - **DNS & Domain Ownership**: Verify `TXT` domain verification records, `SPF` (`v=spf1`), and `DMARC` (`v=DMARC1; p=quarantine|reject`) before production cutover (see `references/csp_and_dns_hardening.md`).
3. **Deep Review**: Invoke `security-auditor` subagent for auth/session flows and vault/key lifecycle checks.
