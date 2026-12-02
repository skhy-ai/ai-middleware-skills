---
name: aimiddleware-recipes-and-data
description: >-
  Discover and run reusable AI Middleware recipes, inspect NetworkX task
  pipeline DAGs, and orchestrate DataC acquisition and DataS streaming workflows
  via the aimiddleware CLI.
---

# AI Middleware Recipes, Pipelines & Data Planes

Use this skill when running multi-step DataC/DataS recipes, inspecting task pipeline DAGs, or managing custom tasks via `aimiddleware`.

## Core Commands

```bash
# List and inspect discovered recipes
aimiddleware recipes

# Visualize NetworkX DAG & execution mode for a task pipeline
aimiddleware pipeline-graph <task_id>

# List, create, edit, or delete custom tasks
aimiddleware tasks list
aimiddleware tasks create <name> --description "..." --modality txt2txt
aimiddleware tasks edit <name> --model <model_id>
aimiddleware tasks delete <name>
```

## Workflow
1. Run `aimiddleware recipes` to see bundled and user-defined recipes.
2. Use `aimiddleware pipeline-graph <task_id>` to verify node routing and execution order before running production workloads.
