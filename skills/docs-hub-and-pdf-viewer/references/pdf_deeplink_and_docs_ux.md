# PDF Deep-Link & Docs Hub UX Reference

- **Hash Fragment Preservation**: When opening `/docs/guide.pdf#page=12` in a SPA or Electron viewer, forward `location.hash` to the PDF iframe/`pdf.js` viewer instance.
- **ADR Indexing**: Group Architecture Decision Records chronologically (`ADR-001`..`ADR-NNN`) with status badges (`Accepted`, `Superseded`).
- **Searchable Hub**: Pre-index headings and summaries at build time into a static JSON index for instant client-side filtering.
