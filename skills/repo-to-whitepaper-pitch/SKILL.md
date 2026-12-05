---
name: repo-to-whitepaper-pitch
license: AGPL-3.0
description: >-
  Distill any codebase, README, and ADRs into an executive 2-pager, investor
  pitch deck, or printer-friendly HTML/PDF technical whitepaper with @media
  print pagination, Mermaid architecture diagrams, and code-verified claims.
---

# Repo to Whitepaper & Executive Pitch

## Overview

Extracts real architecture, capabilities, and verified metrics from a repository into stakeholder-ready 2-pagers, pitch narratives, and clean printer-friendly whitepapers.

## Workflow

1. **Ground Every Claim in Source**:
   - Read `README.md`, `docs/decisions/` (ADRs), package manifests, and entrypoints.
   - Never invent benchmarks, customer counts, or unsupported features; mark projections clearly as targets/roadmap.
2. **Structure the Document**:
   - **Executive 2-Pager**: Problem, Architecture Stack (Mermaid `flowchart`), Key Differentiators, Deployment/Pricing Tiers, Call to Action.
   - **Technical Whitepaper**: Abstract, System Architecture, Security/Compliance Model, Verification & Benchmarks, References.
3. **Apply Printer-Friendly CSS (`@media print`)**:
   - Use `templates/whitepaper_print.css.tmpl` so pages break cleanly (`break-inside: avoid` on cards/diagrams/tables), hide navbars/interactive buttons (`.no-print`), and force high-contrast light backgrounds (`-webkit-print-color-adjust: exact`).
   - See `references/print_css_and_structure.md`.
