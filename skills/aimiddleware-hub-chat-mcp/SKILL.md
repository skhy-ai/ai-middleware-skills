---
name: aimiddleware-hub-chat-mcp
description: >-
  Run Intelligence Hub chat sessions, attach agentic skills, manage MCP servers,
  and install or uninstall skills from skhy-ai/ai-middleware-skills using the
  aimiddleware CLI.
---

# AI Middleware Intelligence Hub, Chat, MCP & Skills

Use this skill when chatting through Vidur's Intelligence Hub, managing MCP tool servers, or installing/attaching agentic skills via `aimiddleware`.

## Core Commands

```bash
# List available & installed agentic skills or tactical domain clusters
aimiddleware skills list
aimiddleware skills list --category "Scientific & Domain"
aimiddleware skills domains

# Install or uninstall a skill (defaults to skhy-ai/ai-middleware-skills)
aimiddleware skills install demo-video-creator
aimiddleware skills install aimiddleware-setup-and-tiers --repo skhy-ai/ai-middleware-skills
aimiddleware skills uninstall <slug>

# Start interactive or single-turn Intelligence Hub chat with attached skills
aimiddleware chat --skill aimiddleware-setup-and-tiers --prompt "Check host readiness"
aimiddleware chat --session <session_id> --model <model_id>

# Manage MCP servers
aimiddleware mcp
```
