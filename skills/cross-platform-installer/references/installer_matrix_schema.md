# `installer-matrix.json` Schema

Pass `--config installer-matrix.json` to `plan-matrix` to declare custom dependency bundles, OS constraints, system prerequisites, and custom build commands for any language.

```json
{
  "app_name": "My App",
  "bin_name": "myapp",
  "version": "1.0.0",
  "language": "custom",
  "entrypoint": "cmd/myapp",
  "smoke_args": "--version",
  "bundles": [
    {
      "name": "core",
      "oses": ["windows", "macos", "linux"],
      "system_deps": {
        "windows": [],
        "macos": [],
        "linux": ["libssl3"]
      }
    },
    {
      "name": "apple-mlx",
      "oses": ["macos"],
      "build_commands": {
        "macos": "uv run pyinstaller --onedir main.py"
      }
    },
    {
      "name": "cuda",
      "oses": ["windows", "linux"],
      "system_deps": {
        "linux": ["nvidia-cuda-toolkit"]
      }
    }
  ]
}
```
