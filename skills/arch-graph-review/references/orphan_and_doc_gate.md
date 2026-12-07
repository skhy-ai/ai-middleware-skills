# Orphan Detection & Documentation Gate Reference

## Root Classification Rules
Modules matching any of these conditions are treated as **roots** (never flagged as orphan modules):
- Entrypoints: `main.py`, `app.py`, `cli.py`, `__main__.py`, `__init__.py`, `index.ts`, `index.tsx`, `index.js`, `main.ts`, `main.tsx`
- Modules containing `if __name__ == "__main__":` or route/CLI decorators (`@app.get`, `@router.post`, `@click.command`, `@mcp.tool`, etc.)
- Test files: `tests/`, `test_*.py`, `*.test.*`, `*.spec.*`
- Custom project roots declared in `.arch-graph-ignore.json`:
  ```json
  {
    "roots": ["scripts/one_off.py", "packages/worker/handler.ts"]
  }
  ```

## Orphan Deletion Confirmation Prompt
When `arch_graph.py orphans` reports candidates:
1. Run `arch_graph.py impact --target <candidate>` to confirm zero callers.
2. Present each candidate with its path, line range, and summary.
3. Ask the user to confirm: **Delete**, **Keep & mark as root in `.arch-graph-ignore.json`**, or **Ignore**.
