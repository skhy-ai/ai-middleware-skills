# `arch-graph-suite` Chained Workflow & User-Intervention Gates

When `arch-graph-suite` is active in a repository, chain skills in this exact order and pause for user intervention at every gate. Never read raw `docs/architecture/graph.json` or whole large files; always use `summary`, `ARCHITECTURE.md`, `FLOWS.md`, `query`, `traverse`, `sequence`, and bounded `read-segment` slices (`<= 150` lines).

## Stage 1 — Initialize (`arch-graph-init`)
- **Trigger**: `docs/architecture/graph.json` does not exist yet (or user asks to rebuild).
- **Actions**: Run `arch_graph.py build`, run `summary`, configure `.arch-graph-ignore.json` (`ignore_dirs`, `roots`), seed missing docstrings via `read-segment`.
- **User Gate 1 (Pause)**: Present `ARCHITECTURE.md`, `FLOWS.md`, and offer `serve` for `explorer.html`. Wait for user sign-off on roots and baseline architecture before Stage 2.

## Stage 2 — Plan (`arch-graph-planner` -> `planning-and-task-breakdown` + `documentation-and-adrs`)
- **Trigger**: User requests a feature, refactor, or multi-file change.
- **Actions**: Run incremental `arch_graph.py sync` (never `build`), `summary`, `query`/`traverse`/`sequence`/`read-segment`, then delegate via `invoke_subagent` to the bundled `planning-and-task-breakdown` and `documentation-and-adrs` skills using ONLY exact `file:start-end` slices. Save `.build/graph-before.json`.
- **User Gate 2 (Pause)**: Present `tasks/plan.md`, `tasks/todo.md`, and the `impact` / `sequence` slice. Wait for explicit user approval before editing code.

## Stage 3 — Implement (Targeted Slice Edits)
- **Trigger**: User approves Stage 2 plan.
- **Actions**: Edit ONLY the approved `file:start-end` slices and update docstrings/*why*-comments. (Planned: dedicated `arch-graph-implementation` skill — not yet shipped, see `../README.md` §Modularity & Guardrails.)

## Stage 4 — Sync, Triage & Review (`arch-graph-review` -> `arch-graph-code-review-and-quality` -> `code-review-and-quality`)
- **Trigger**: Automatically after Stage 3 edits complete.
- **Actions**: Run incremental `arch_graph.py sync`, run `triage_review.py generate` (`review-triage.md` & `review-triage.json`) and `triage_review.py package-context` (`.build/review-context.json`), then delegate via `invoke_subagent` to the bundled `code-review-and-quality` and `documentation-and-adrs` skills.
- **User Gate 3 (Pause)**: Present `review-triage.md` (What to Fix vs. What NOT to Fix), prioritized 5-axis findings, and `orphan_candidates`. Wait for explicit user confirmation before applying optional fixes or deleting any orphan code.

## Modularity Guardrails
Follow the single-owner contract in `../README.md` §Modularity & Guardrails: one owner per artifact/script/gate, skills orchestrate while scripts compute, reference sibling skill sections instead of copying instructions, and extend an existing skill with a named mode (with its negative trigger) before creating any new skill.
