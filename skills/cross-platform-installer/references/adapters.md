# Language & Bundler Adapters

`installer_cli.py` includes built-in adapters for major ecosystems and a `custom` fallback adapter for any other language or polyglot monorepo.

| Language | Manifests Detected | Default Bundler | Extras / Features Source | Cross-compile to foreign OS? |
|---|---|---|---|---|
| `python` | `pyproject.toml`, `setup.py`, `requirements.txt` | PyInstaller (`--onefile`, isolated `.build/venv`) | `[project.optional-dependencies]` | **No** — PyInstaller is host-native only: Mach-O requires a macOS host/runner, ELF requires Linux, PE requires Windows |
| `node` | `package.json` | `@yao-pkg/pkg` (or `bun build --compile` via config override) | `optionalDependencies` | Yes — `@yao-pkg/pkg --targets` |
| `rust` | `Cargo.toml` | `cargo build --release` | `[features]` (excluding `default`) | Conditional — cross toolchain + target installed |
| `go` | `go.mod` | `go build` | Custom `-tags` via `installer-matrix.json` | Yes — `GOOS`/`GOARCH` |
| `cpp` | `CMakeLists.txt`, `Makefile` | `cmake --build` | Custom CMake flags via `installer-matrix.json` | No — native toolchain required |
| `dotnet` | `*.csproj`, `*.sln` | `dotnet publish --self-contained -p:PublishSingleFile=true` | Runtime identifiers via `installer-matrix.json` | Yes — `-r <RID>` publish |
| `custom` | Any repo without standard manifests | User-defined `build_commands` | `installer-matrix.json` | Per `build_commands` |

> Native-compiled artifacts still need their native packager on the target OS
> (`pkgbuild` only exists on macOS, `dpkg-deb` only on Linux, NSIS `.exe`
> wizards are built on Windows). `check-packagers` reports per-OS
> `local_buildable` so plans never assume a foreign OS can be packaged locally.

## Polyglot Monorepos

When `inspect` finds manifests in both root and `packages/*`, `apps/*`, or `services/*`, it sets `"is_polyglot": true` and lists every component. Provide a custom `installer-matrix.json` with composite `build_commands` when multiple runtimes must be bundled into a single installer (e.g., Python backend + Electron/Node UI).
