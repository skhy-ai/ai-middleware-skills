# Gating, Margin & Dual-Audience Reporting Rules

## 1. Static Catalog vs Solver Decoupling
- Keep COTS component specifications (vendor name, model ID, mass, envelope, power rating, pricing tier key) cleanly separated from runtime physics/scoring calculations.
- Cost and tier lookups must use exact key matching: missing tier keys must raise an explicit validation error instead of silently returning a fallback cost bucket.

## 2. Hard Feasibility Gates vs Soft Ranking Weights
- Weighted scores must never allow an unfeasible candidate to outrank a feasible candidate. Sort strictly by `(is_feasible DESC, hard_margin_score DESC, weighted_score DESC)`.
- Separate **component-level margin** (e.g. rated subsystem output vs subsystem load) from **system-level margin** (total harvested/generated capacity minus propulsion + payload + avionics/controls + conversion losses). Require both to pass hard gates.
- Enforce **physical plausibility ceilings** alongside operational requirements (e.g., reject unphysical efficiency `> 1.0`, negative masses, or velocity/specific-impulse figures exceeding fundamental physics bounds).
- If zero candidates pass all gates, surface an explicit banner highlighting the best available *infeasible* fallback and exact bottleneck gap rather than crowning a phantom winner.

## 3. Zero-Hallucination Plain-English Disqualification
- Every disqualified candidate must attach a concise, human-readable `disqualificationReason` citing the exact failing metric and threshold (e.g., `"Total system power deficit (-14.2 W) exceeds battery/bus budget."`).
- Never emit generic `"Failed constraints"` placeholders or invent qualitative causes not present in solver outputs.

## 4. Dual-Audience Document Split
- **Executive Brief**:
  - Audience: Non-specialist leadership / decision-makers.
  - Content: Single `#1` winner recommendation, operational life & critical bottleneck component lifetime, total ROM cost, key visual chart/geometry render, zero jargon.
  - Rule: **Vendor-agnostic** — redact or omit specific vendor/supplier company names (`check-brief` audits against the catalog vendor list).
- **Technical Integrated Report / BOM**:
  - Audience: Systems & procurement engineers.
  - Content: Full candidate comparison matrix, parametric curves, supplier/vendor SKU table, and exact unit-to-system cost breakdown.
- Delegate `@media print` pagination, page-break avoidance, and print color-adjust CSS directly to `repo-to-whitepaper-pitch`.
