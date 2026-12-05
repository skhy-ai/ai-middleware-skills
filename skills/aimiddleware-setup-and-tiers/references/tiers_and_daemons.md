# Hardware Tiers & Persistent Daemons Reference

| Tier | Target Hardware | Typical Runtime |
|---|---|---|
| `tier0-cpu` | CPU-only laptops/servers | OpenVINO / llama.cpp CPU |
| `tier1-edge-gpu` | Consumer / edge GPUs | CUDA / Vulkan |
| `tier2-3-freetoken` | Cloud-assisted / FreeToken | Hybrid proxy + local cache |
| `tier4-apple-mlx` | Apple Silicon (M-series) | MLX |
| `tier5-6-datacenter` | Multi-GPU / H100 / A100 | vLLM / TensorRT-LLM |

## Troubleshooting
- **Port conflict on startup**: Check `.aimiddleware_daemons.json` for shifted ports and restart with `aimiddleware restart`.
- **Model deprecation / 404**: Run `aimiddleware model-health` to flag deprecated model IDs and switch to recommended replacements.
