# Language & Bundler Adapters

`installer_cli.py` includes built-in adapters for major ecosystems and a `custom` fallback adapter for any other language or polyglot monorepo.

| Language | Manifests Detected | Default Bundler | Extras / Features Source |
|---|---|---|---|
| `python` | `pyproject.toml`, `setup.py`, `requirements.txt` | PyInstaller (`--onefile`, isolated `.build/venv`) | `[project.optional-dependencies]` |
| `node` | `package.json` | `@yao-pkg/pkg` (or `bun build --compile` via config override) | `optionalDependencies` |
| `rust` | `Cargo.toml` | `cargo build --release` | `[features]` (excluding `default`) |
| `go` | `go.mod` | `go build` | Custom `-tags` via `installer-matrix.json` |
| `cpp` | `CMakeLists.txt`, `Makefile` | `cmake --build` | Custom CMake flags via `installer-matrix.json` |
| `dotnet` | `*.csproj`, `*.sln` | `dotnet publish --self-contained -p:PublishSingleFile=true` | Runtime identifiers via `installer-matrix.json` |
| `custom` | Any repo without standard manifests | User-defined `build_commands` | `installer-matrix.json` |

## Polyglot Monorepos

When `inspect` finds manifests in both root and `packages/*`, `apps/*`, or `services/*`, it sets `"is_polyglot": true` and lists every component. Provide a custom `installer-matrix.json` with composite `build_commands` when multiple runtimes must be bundled into a single installer (e.g., Python backend + Electron/Node UI).
