---
name: aimiddleware-hub-chat-mcp
license: AGPL-3.0
description: >-
  Run Intelligence Hub chat sessions with explicit model binding, attach
  agentic skills, manage MCP tool servers, and install skills directly from
  skhy-ai/ai-middleware-skills.
---

# AI Middleware Intelligence Hub, Chat & MCP

## Overview

Connects CLI/Desktop Chat Playground sessions to local or cloud models, attaches agentic skills, and manages MCP tool servers.

## Workflow

1. **Install & Manage Skills**:
   ```bash
   aimiddleware skills list
   aimiddleware skills install <skill-slug>
   ```
2. **Manage MCP Tool Servers**:
   - Register and inspect MCP servers in `mcp_config.json` (e.g., `aimiddleware_science_eng_mcp`, `odoo_crm_mcp`, `pubmed_biomedical_mcp`).
3. **Run Chat with Explicit Model Binding**:
   ```bash
   aimiddleware chat --skill <skill-slug> --prompt "<your prompt>"
   ```
   - Verify model health before binding (see `references/mcp_and_chat_binding.md`).
