---
name: i18n-theme-parity
license: AGPL-3.0
description: >-
  Audit frontend apps for multi-language (i18n) translation key parity across
  locales, dark/light theme contrast & token consistency, and broken local
  image/asset references.
---

# i18n, Theme & Asset Integrity Parity

## Overview

Eliminates missing translation keys, broken marketplace/product images, and unreadable dark/light mode surfaces before shipping frontend releases.

## Workflow

1. **Audit Locale JSON Key Parity & Local Image Links**:
   ```powershell
   python "<skill_dir>/scripts/i18n_parity_client.py" audit --repo . --locales-dir src/locales --output .build/i18n-audit.json
   ```
2. **Dark / Light Theme Parity Review**:
   - Check CSS custom properties / Tailwind `dark:` classes (see `references/theme_and_rtl_checklist.md`).
   - Verify no hardcoded light-only colors (`bg-white`, `text-slate-900`) are used without a `dark:` pair or semantic token (`bg-surface`, `text-foreground`).
3. **Browser Verification**:
   - Use Playwright or Chrome DevTools to toggle locale + theme and assert zero broken `<img>` elements (`naturalWidth > 0`) and zero horizontal overflow.
