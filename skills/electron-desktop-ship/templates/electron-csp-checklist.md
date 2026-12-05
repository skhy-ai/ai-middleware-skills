# Electron CSP & Release Checklist

- [ ] `default-src 'self'`
- [ ] `script-src 'self'` (no `'unsafe-eval'`)
- [ ] `connect-src 'self' http://127.0.0.1:* ws://127.0.0.1:*` (scoped to local daemon ports)
- [ ] `img-src 'self' data: blob:`
- [ ] `tsc --noEmit` passes with 0 errors
- [ ] `electron-builder` excludes `.env`, `*.key`, `*.vault`, and `node_modules/.cache`
