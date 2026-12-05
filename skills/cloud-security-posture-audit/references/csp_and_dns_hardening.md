# CSP, CORS & DNS Hardening Reference

## Content Security Policy (CSP)
- Avoid `'unsafe-eval'` in production (except tightly scoped WASM/dev bundles).
- Prefer nonce- or hash-based `script-src` over `'unsafe-inline'`.
- Always set `object-src 'none'` and `base-uri 'self'`.

## DNS & Domain Verification
- **SPF**: `v=spf1 include:<provider> -all` (or `~all` during rollout).
- **DMARC**: `v=DMARC1; p=quarantine; rua=mailto:dmarc@<domain>`.
- **Domain Verification**: Keep provider `TXT` tokens (`google-site-verification=`, `anthropic-domain-verification=`, etc.) documented per domain.
