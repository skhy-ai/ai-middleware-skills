---
name: ai-provider-gateway-routing
license: AGPL-3.0
description: >-
  Design and audit multi-provider LLM gateways and model routers: normalize
  OpenAI/Anthropic/Gemini/vLLM/Ollama adapters, enforce model healthchecks and
  deprecation fallbacks, and validate timeout/cost/circuit-breaker budgets.
---

# AI Provider Gateway & Routing

## Overview

Ensures multi-provider AI gateways handle provider outages, deprecated model IDs, and cost/latency budgets cleanly without silent failures.

## Workflow

1. **Audit Provider Routing Config (Stdlib CLI)**:
   ```powershell
   python "<skill_dir>/scripts/provider_routing_client.py" audit --config providers.json
   ```
   Checks that every provider/model entry defines valid timeouts (`<= 120s`), non-circular fallback targets, and replacement IDs for any deprecated models.
2. **Enforce Adapter & Deprecation Invariants**:
   - Normalize streaming/non-streaming responses and error codes (`429`, `503`, `404 model_not_found`) behind a unified adapter contract.
   - Surface model deprecation warnings early with explicit `replacement_model` metadata rather than failing silently (see `references/adapter_and_fallback_patterns.md`).
3. **Verify**: Run `provider_routing_client.py audit` and integration smoke probes (`llm-eval-probe-architect`) before deploying router changes.
