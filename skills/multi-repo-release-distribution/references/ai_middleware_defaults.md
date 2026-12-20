# AI Middleware Workspace Defaults

Concrete repository, branch, worktree, and script mapping for `skhy-ai`:

| Component | Local Path | GitHub Repo | Default Branch | Producer Skill & Output Dir |
| :--- | :--- | :--- | :--- | :--- |
| `cli` / Core | `ai-middleware-core` | `skhy-ai/ai-middleware` | `feat/cli-vault-modular-consolidation` | `cross-platform-installer` -> `dist/installers` |
| `electron` / GUI | `ai-middleware-desktop-ui` | `skhy-ai/ai-middleware-desktop-ui` | `master` | `electron-desktop-ship` -> `dist-electron` |
| Landing & LFS Hub | `ai-middleware-landing-page` | `skhy-ai/ai-middleware-landing-page` | `main` | `.gitattributes`, `scripts/ensure-publish.js`, `src/data/download-artifacts.ts` |
| Staging Worktree (0.2.x) | `ai-middleware-landing-installers` | (worktree of landing-page) | `installers/rebuild-2026-12-13` | Legacy CLI/demo staging |
| Staging Worktree (0.3.0) | `landing-transfer-0.3.0` | (worktree of landing-page) | `installers/rebuild-0.3.0` | `v0.3.0` installers & `InstallersSection` |
| Skills Catalog | `ai-middleware-skills` | `skhy-ai/ai-middleware-skills` | `main` | `skills.json` -> synced via `ai-middleware-landing-page/scripts/gen-tools-data.cjs` |

- **Required `gh` account**: `skhy-ai` (`gh auth switch --user skhy-ai`).
- **LFS Media URL base**: `https://media.githubusercontent.com/media/skhy-ai/ai-middleware-landing-page/main/public/downloads`
