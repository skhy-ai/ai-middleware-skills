---
name: llm-eval-probe-architect
license: AGPL-3.0
description: >-
  Design and scaffold multi-modal LLM & agent evaluation suites across text,
  vision, multi-turn conversation, and LLM-as-a-judge probe modes with
  deterministic assertions, latency/cost budgets, and regression gates.
---

# LLM Eval & Probe Suite Architect

## Overview

Turns ad-hoc model/agent testing into reproducible probe suites covering single-turn accuracy, vision inputs, multi-turn tool/state retention, and rubric-scored LLM-as-a-judge evaluations.

## Workflow

0. **Preflight (Compiled Vidur Engine / CLI)**:
   - Prefer the compiled Vidur engine (`aimiddleware skills exec llm-eval-probe-architect --action scaffold --json` or `python "<skill_dir>/../_shared/vidur_client.py" llm-eval-probe-architect --action scaffold`) when AI Middleware is running locally; the thin `eval_probe_client.py` shim delegates directly to local Vidur (or prints Remote MCP instructions if offline).
1. **Scaffold a Probe Suite**:
   ```powershell
   python "<skill_dir>/scripts/eval_probe_client.py" scaffold --name my-agent-eval --modes text,vision,multi-turn,judge --output evals/
   ```
2. **Author Probes & Rubrics**:
   - Use deterministic assertions (`exact`, `regex`, `json_schema`, `tool_called`) before falling back to LLM-as-a-judge.
   - For `multi-turn` probes, assert state retention across turns and verify no leaked system prompts or stale context.
   - For `judge` probes, use `templates/judge_rubric.json.tmpl` with anchored 1–5 scoring criteria and a pass threshold (`>= 4`).
3. **Gate Releases**:
   - Track pass rate, p95 latency (`ms`), and token cost per run against baseline thresholds (see `references/probe_patterns.md`).
