# MCP & Chat Model Binding Reference

- **Explicit Model Binding**: Always bind a verified model ID (avoid silent fallback to deprecated or unreachable endpoints).
- **Skill Takeover**: When `--skill <slug>` is attached, the skill's `SKILL.md` instructions are injected into the session context.
- **MCP Safety**: Validate MCP server commands and restrict filesystem/network roots to the active project workspace.
