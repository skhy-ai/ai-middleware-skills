# Print CSS & Document Structure Reference

## Common Print-Mode Bugs to Avoid
- Dark-mode backgrounds printing as unreadable black pages -> force `background: #ffffff; color: #111827;` inside `@media print`.
- Cards or Mermaid SVGs split across page boundaries -> add `break-inside: avoid; page-break-inside: avoid;`.
- Sticky headers/sidebars overlapping content on page 2+ -> set `position: static !important;` and hide `.no-print` elements.
- Overflowing code blocks or wide tables -> `overflow-wrap: anywhere; font-size: 9pt;`.
