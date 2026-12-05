---
name: scientific-deep-research
license: AGPL-3.0
description: >-
  Tool-agnostic autonomous scientific literature synthesis, primary-source
  citation verification, contradiction mapping, and structured hypothesis
  generation across OpenAlex, arXiv, PubMed, and EuropePMC.
---

# Scientific Deep Research & Synthesis

## Overview

Enforces primary-source grounding, explicit uncertainty tracking, and structured evidence tables when synthesizing scientific literature.

## Workflow

1. **Multi-Source Retrieval**:
   - Query at least two independent indexes (e.g., OpenAlex/CrossRef + arXiv/PubMed/EuropePMC) to avoid single-corpus bias.
   - Resolve DOIs/PMIDs/arXiv IDs directly; never cite unverified titles or author lists from memory.
2. **Claim-to-Evidence Grounding**:
   - Map every quantitative claim or mechanism to an exact paper, sample size, experimental condition, and limitation (see `references/citation_and_synthesis_protocol.md`).
   - Explicitly surface contradicting studies rather than averaging them away.
3. **Structured Output**:
   - Format syntheses using `templates/research_brief.md.tmpl`.
4. **Optional AI Middleware Integration**:
   ```bash
   aimiddleware chat --skill scientific-deep-research --prompt "Synthesize recent evidence and open gaps for <topic>"
   ```
