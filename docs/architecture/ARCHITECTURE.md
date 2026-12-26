# Architecture & Code Graph

Generated: `2026-12-26T10:17:03+00:00` | Modules: **50** | Edges: **0** | Symbols: **162** | Missing Docs: **19** | Orphan Modules: **5**

## Dependency Graph

```mermaid
flowchart LR
```

## Modules Index

| Module | Lang | Role / Summary | Lines | Symbols | In | Out |
|---|---|---|---:|---:|---:|---:|
| `plugins/arch-graph-suite/install.ps1` | powershell | - | 38 | 0 | 0 | 0 |
| `plugins/arch-graph-suite/install.sh` | shell | !/usr/bin/env bash | 34 | 0 | 0 | 0 |
| `plugins/arch-graph-suite/skills/arch-graph-code-review-and-quality/scripts/triage_client.py` | python | Thin open-source client shim for compiled Vidur engine 'arch-graph-code-review-and-quality'. | 88 | 2 | 0 | 0 |
| `plugins/arch-graph-suite/skills/arch-graph-code-review-and-quality/tests/test_triage_review.py` | python | Root/Entrypoint | 85 | 4 | 0 | 0 |
| `plugins/arch-graph-suite/skills/arch-graph-planner/scripts/arch_graph_client.py` | python | Thin open-source client shim for compiled Vidur engine 'arch-graph-planner'. | 88 | 2 | 0 | 0 |
| `plugins/arch-graph-suite/skills/arch-graph-planner/tests/test_arch_graph.py` | python | Root/Entrypoint | 242 | 5 | 0 | 0 |
| `plugins/arch-graph-suite/skills/demo-video-creator/install.ps1` | powershell | Installs demo-video-creator (lean runtime files only) into Antigravity, Claude Code, Windsurf, and Cursor skill directories | 26 | 0 | 0 | 0 |
| `plugins/arch-graph-suite/skills/demo-video-creator/install.sh` | shell | !/usr/bin/env bash | 22 | 0 | 0 | 0 |
| `plugins/arch-graph-suite/skills/demo-video-creator/scripts/analyze_dom.mjs` | javascript | !/usr/bin/env node | 256 | 7 | 0 | 0 |
| `plugins/arch-graph-suite/skills/demo-video-creator/scripts/demo_creator_client.py` | python | Thin open-source client shim for compiled Vidur engine 'demo-video-creator'. | 88 | 2 | 0 | 0 |
| `plugins/arch-graph-suite/skills/demo-video-creator/scripts/record_demo.mjs` | javascript | !/usr/bin/env node | 689 | 24 | 0 | 0 |
| `plugins/arch-graph-suite/skills/demo-video-creator/templates/capture_gui.ps1` | powershell | - | 111 | 1 | 0 | 0 |
| `plugins/arch-graph-suite/skills/demo-video-creator/tests/test_demo_video_creator.py` | python | Root/Entrypoint | 405 | 8 | 0 | 0 |
| `plugins/arch-graph-suite/skills/e2e-test-scaffold-and-autofix/scripts/e2e_triage_client.py` | python | Thin open-source client shim for compiled Vidur engine 'e2e-test-scaffold-and-autofix'. | 88 | 2 | 0 | 0 |
| `skills/_shared/vidur_client.py` | python | Thin open-source client shim for calling compiled Vidur skill engines locally. | 111 | 5 | 0 | 0 |
| `skills/ai-provider-gateway-routing/scripts/provider_routing_client.py` | python | Thin open-source client shim for compiled Vidur engine 'ai-provider-gateway-routing'. | 88 | 2 | 0 | 0 |
| `skills/ai-provider-gateway-routing/tests/test_provider_routing_audit.py` | python | Root/Entrypoint | 25 | 2 | 0 | 0 |
| `skills/ai-search-seo-geo/scripts/seo_geo_client.py` | python | Thin open-source client shim for compiled Vidur engine 'ai-search-seo-geo'. | 88 | 2 | 0 | 0 |
| `skills/ai-search-seo-geo/tests/test_seo_geo_audit.py` | python | Root/Entrypoint | 42 | 2 | 0 | 0 |
| `skills/cloud-security-posture-audit/scripts/security_posture_client.py` | python | Thin open-source client shim for compiled Vidur engine 'cloud-security-posture-audit'. | 88 | 2 | 0 | 0 |
| `skills/cloud-security-posture-audit/tests/test_security_posture_scan.py` | python | Root/Entrypoint | 28 | 2 | 0 | 0 |
| `skills/commerce-marketplace-checkout/scripts/catalog_parity_client.py` | python | Thin open-source client shim for compiled Vidur engine 'commerce-marketplace-checkout'. | 88 | 2 | 0 | 0 |
| `skills/commerce-marketplace-checkout/tests/test_catalog_parity_check.py` | python | Root/Entrypoint | 19 | 2 | 0 | 0 |
| `skills/constraint-gated-decision-brief/scripts/decision_brief_client.py` | python | Thin open-source client shim for compiled Vidur engine 'constraint-gated-decision-brief'. | 88 | 2 | 0 | 0 |
| `skills/cross-platform-installer/scripts/installer_client.py` | python | Thin open-source client shim for compiled Vidur engine 'cross-platform-installer'. | 88 | 2 | 0 | 0 |
| `skills/cross-platform-installer/tests/test_installer_cli.py` | python | Automated tests for cross-platform-installer scripts/installer_cli.py. | 303 | 10 | 0 | 0 |
| `skills/docs-hub-and-pdf-viewer/scripts/docs_link_client.py` | python | Thin open-source client shim for compiled Vidur engine 'docs-hub-and-pdf-viewer'. | 88 | 2 | 0 | 0 |
| `skills/docs-hub-and-pdf-viewer/tests/test_docs_link_audit.py` | python | Root/Entrypoint | 17 | 1 | 0 | 0 |
| `skills/geospatial-3d-simulator/scripts/geospatial_client.py` | python | Thin open-source client shim for compiled Vidur engine 'geospatial-3d-simulator'. | 88 | 2 | 0 | 0 |
| `skills/i18n-theme-parity/scripts/i18n_parity_client.py` | python | Thin open-source client shim for compiled Vidur engine 'i18n-theme-parity'. | 88 | 2 | 0 | 0 |
| `skills/i18n-theme-parity/tests/test_i18n_asset_audit.py` | python | Root/Entrypoint | 33 | 2 | 0 | 0 |
| `skills/llm-eval-probe-architect/scripts/eval_probe_client.py` | python | Thin open-source client shim for compiled Vidur engine 'llm-eval-probe-architect'. | 88 | 2 | 0 | 0 |
| `skills/llm-eval-probe-architect/tests/test_eval_suite_scaffold.py` | python | Root/Entrypoint | 18 | 2 | 0 | 0 |
| `skills/multi-repo-release-distribution/scripts/release_client.py` | python | Thin open-source client shim for compiled Vidur engine 'multi-repo-release-distribution'. | 88 | 2 | 0 | 0 |
| `skills/multi-repo-release-distribution/tests/test_release_flow_cli.py` | python | Automated tests for multi-repo-release-distribution/scripts/release_flow_cli.py. | 256 | 5 | 0 | 0 |
| `skills/parametric-3d-cad-workbench/scripts/cad_client.py` | python | Thin open-source client shim for compiled Vidur engine 'parametric-3d-cad-workbench'. | 88 | 2 | 0 | 0 |
| `skills/repo-history-sanitizer/scripts/repo_sanitize.py` | python | Stdlib-only Git repository sanitizer: detects oversized blobs, secret leaks, and .git/LFS bloat. | 375 | 14 | 0 | 0 |
| `skills/repo-history-sanitizer/tests/test_repo_sanitize.py` | python | Root/Entrypoint | 76 | 5 | 0 | 0 |
| `skills/scientific-aerodynamics-cfd/scripts/aero_client.py` | python | Thin open-source client shim for compiled Vidur engine 'scientific-aerodynamics-cfd'. | 88 | 2 | 0 | 0 |
| `skills/scientific-aerodynamics-cfd/tests/test_aero_calc.py` | python | Root/Entrypoint | 28 | 4 | 0 | 0 |
| `skills/scientific-drug-discovery/scripts/drug_client.py` | python | Thin open-source client shim for compiled Vidur engine 'scientific-drug-discovery'. | 88 | 2 | 0 | 0 |
| `skills/scientific-drug-discovery/tests/test_lipinski_check.py` | python | Root/Entrypoint | 17 | 2 | 0 | 0 |
| `skills/scientific-orbital-mechanics/scripts/orbit_client.py` | python | Thin open-source client shim for compiled Vidur engine 'scientific-orbital-mechanics'. | 88 | 2 | 0 | 0 |
| `skills/scientific-orbital-mechanics/tests/test_orbit_calc.py` | python | Root/Entrypoint | 30 | 4 | 0 | 0 |
| `skills/scientific-signal-and-telemetry/scripts/signal_client.py` | python | Thin open-source client shim for compiled Vidur engine 'scientific-signal-and-telemetry'. | 88 | 2 | 0 | 0 |
| `skills/scientific-signal-and-telemetry/tests/test_signal_calc.py` | python | Root/Entrypoint | 31 | 3 | 0 | 0 |
| `skills/spatial-sensor-fusion/scripts/fusion_client.py` | python | Thin open-source client shim for compiled Vidur engine 'spatial-sensor-fusion'. | 88 | 2 | 0 | 0 |
| `skills/spatial-sensor-fusion/tests/test_track_schema_check.py` | python | Root/Entrypoint | 18 | 2 | 0 | 0 |
| `skills/supabase-auth-email-migration/scripts/supabase_migration_client.py` | python | Thin open-source client shim for compiled Vidur engine 'supabase-auth-email-migration'. | 88 | 2 | 0 | 0 |
| `skills/supabase-auth-email-migration/tests/test_supabase_migration_audit.py` | python | Root/Entrypoint | 21 | 2 | 0 | 0 |

## External APIs & Background Services

_No external HTTP API or IPC service calls detected._

## Orphan Candidates (Confirm Before Deleting)

- **Module**: `plugins/arch-graph-suite/install.ps1`
- **Module**: `plugins/arch-graph-suite/install.sh`
- **Module**: `plugins/arch-graph-suite/skills/demo-video-creator/install.ps1`
- **Module**: `plugins/arch-graph-suite/skills/demo-video-creator/install.sh`
- **Module**: `plugins/arch-graph-suite/skills/demo-video-creator/templates/capture_gui.ps1`
- **Symbol**: `plugins/arch-graph-suite/skills/demo-video-creator/templates/capture_gui.ps1:65` (`Save-WindowFrame`)
