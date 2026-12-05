# Theme, Contrast & RTL Checklist

## Day/Night Theme Parity
- Prefer semantic CSS variables (`--bg-primary`, `--text-primary`, `--border-subtle`) over raw hex colors in components.
- Ensure charts, SVG icons, and code blocks adapt to `[data-theme="dark"]` / `.dark`.
- Check WCAG AA contrast (>= 4.5:1 for body text, >= 3:1 for large text/UI controls) in both modes.

## Locale & RTL Readiness
- Use `Intl.NumberFormat` and `Intl.DateTimeFormat` instead of hardcoded `$` or `MM/DD/YYYY`.
- For RTL locales (`ar`, `he`), prefer logical CSS properties (`ms-`, `me-`, `ps-`, `pe-` / `margin-inline-start`).
