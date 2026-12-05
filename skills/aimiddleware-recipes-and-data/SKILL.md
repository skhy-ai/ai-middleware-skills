---
name: aimiddleware-recipes-and-data
license: AGPL-3.0
description: >-
  Discover and run reusable DataC/DataS recipes, enforce data hygiene chunking,
  build TrustGraph schema ontologies, inspect NetworkX task pipeline DAGs, and
  manage custom task lifecycle states via aimiddleware.
---

# AI Middleware Recipes, Data Planes & DAGs

## Overview

Orchestrates DataC (cleaning/chunking), DataS (structured ingestion & TrustGraph ontology), and NetworkX task DAGs.

## Workflow

1. **List & Run Recipes**:
   ```bash
   aimiddleware recipes list
   aimiddleware recipes run <recipe-name>
   ```
2. **DataC Hygiene & TrustGraph Ontology**:
   - Validate raw inputs into `data/ingestion_ready/` before building `data/knowledge_graphs/*.jsonld`.
   - Inspect inferred ontology schemas before running downstream RAG queries.
3. **Inspect Task DAGs & Lifecycle**:
   - Verify no cycles exist in NetworkX task graphs and check task states (`pending`, `running`, `completed`, `failed`) via CLI or `/api/tasks` (see `references/datac_datas_and_dags.md`).
