---
name: constraint-gated-decision-brief
license: AGPL-3.0
description: >-
  Structure multi-candidate engineering tradeoff pipelines with static
  component/cost catalogs decoupled from solvers, hard physical and regulatory
  feasibility gates, system-level resource margins, plain-English
  disqualification reasons, and dual-audience reporting (vendor-redacted
  executive brief paired with vendor-attributed technical BOM).
---

# Constraint-Gated Decision Matrix & Dual-Audience Brief

## Overview

Prevents silent optimization errors and leaky stakeholder reports across hardware/engineering tradeoff studies (aerospace, robotics, drones, industrial energy, medical hardware) by strictly separating static COTS component catalogs from physical solvers, gating rankings on hard physical/system feasibility constraints, and validating split executive vs technical reports.

## Dependencies

- **`repo-to-whitepaper-pitch`** *(required for print layout)*: Owns `@media print` CSS pagination, diagram break rules, and whitepaper framing. Reuse its `whitepaper_print.css.tmpl` and layout guidance rather than redefining print stylesheets here.

## Quick Start

```bash
# 1. Audit static hardware catalog + ROM cost tiers (fails on silent tier-key misses)
uv run --no-project scripts/decision_brief_client.py audit-catalog --catalog ./catalog.json --pricing-tiers ./tiers.json --output ./audit_catalog.json

# 2. Validate ranked tradeoff candidates against feasibility gates & physical ceilings
uv run --no-project scripts/decision_brief_client.py validate-ranking --results ./candidates.json --gates ./gates.json --output ./audit_ranking.json

# 3. Audit executive brief vs technical BOM (vendor leakage, hero KPIs, image paths)
uv run --no-project scripts/decision_brief_client.py check-brief --exec-html ./exec_brief.html --vendors ./vendors.json --asset-root ./output --output ./audit_brief.json
```

## Utility Scripts

- `scripts/decision_brief_client.py audit-catalog --catalog <catalog.json> --pricing-tiers <tiers.json> --output <audit.json>`: Verifies every catalog item resolves an **exact** pricing tier key in `pricing-tiers` (preventing silent fallback to wrong cost buckets), checks finite non-negative masses/costs, and flags computed solver outputs masquerading as static inputs (`exit 1` on any mismatch).
- `scripts/decision_brief_client.py validate-ranking --results <candidates.json> --gates <gates.json> --output <validation.json>`: Verifies hard constraints + physical plausibility ceilings (e.g., upper velocity/efficiency/thermal caps), system-level vs component-level margin separation, strict feasible-over-infeasible ordering, non-placeholder disqualification reasons, and explicit zero-winner warnings (`exit 1` on violation).
- `scripts/decision_brief_client.py check-brief --exec-html <path> --vendors <vendors.json> --asset-root <dir> [--required-kpis <keys>] [--output <audit.json>]`: Fails (`exit 1`) if any vendor/supplier name leaks into the executive brief, if required winner KPIs are missing/placeholder, or if any local `<img>` asset path is broken outside/inside `--asset-root`.

## Workflow

1. **Decouple Static Catalogs from Solvers**: Store vendor subsystems, unit prices, masses, and tier keys as pure data modules (`cots_data.py` / `catalog.json`), while solvers (`scoring.py` / physics models) compute dynamic operating efficiency, system power margin, and ROM cost lookups at runtime. Never rely on permissive `.get(tier, default_tier)` lookups for pricing — fail loudly on unmatched keys.
2. **Enforce Physical Ceilings & System-Level Margins**: Separate component feasibility (e.g. subsystem draws <= peak supply) from system feasibility (`systemMargin >= 0`, payload + thermal protection + structure mass included in total budget, and physical conservation upper bounds). Explain each disqualification in one plain-English sentence tied strictly to measured quantities.
3. **Split Dual-Audience Deliverables**:
   - **Executive Brief**: Select 1 ranked winner with realistic component operating life, plain-English risk tradeoffs, total program ROM cost (zero supplier names), and crisp charts/renders — styled for printing via **`repo-to-whitepaper-pitch`**.
   - **Technical Integrated Report**: Retain full vendor/supplier BOM attribution, subsystem sensitivity curves, and raw solver diagnostics.

## Common Mistakes

- Falling back silently (`tiers.get(tier_key, default_tier)`) when catalog labels use `"100-300W"` but tier tables key `"medium"`, mispricing every candidate without raising an error.
- Approving a candidate whose *component* power looks positive while total *system* bus + housekeeping budget is negative.
- Letting supplier/vendor names or zero-filled placeholder mass/cost metrics slip into executive summaries.
