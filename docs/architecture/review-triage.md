# Graph-Guided Code Review Triage

Generated: `2026-12-26T10:17:04+00:00` | **What to Fix:** 35 | **What NOT to Fix:** 46

## What to Fix (Actionable Targets)

### `parse_errors` (0)
- _None_

### `import_cycles` (0)
- _None_

### `oversized_modules` (1)
- **[Structural]** `plugins/arch-graph-suite/skills/demo-video-creator/scripts/record_demo.mjs` (`L1-L120`): 689 lines, 24 symbols (exceeds 600L/30 syms) -> _Decompose into cohesive single-purpose helpers/submodules_

### `untested_hotspots` (0)
- _None_

### `missing_docstrings` (28)
- **[Docs]** `plugins/arch-graph-suite/install.ps1` (`L1-L30`): Missing tier-1/2 symbol docstring / why-comment (tier-3 exempt symbols excluded) -> _Add tier-appropriate docstrings/why-comments per documentation-and-adrs §Docstring Tiers (or confirm deletion if unused/orphan)_
- **[Docs]** `plugins/arch-graph-suite/skills/arch-graph-code-review-and-quality/scripts/triage_client.py` (`L61-L84`): Missing tier-1/2 symbol docstring / why-comment (tier-3 exempt symbols excluded) -> _Add tier-appropriate docstrings/why-comments per documentation-and-adrs §Docstring Tiers (or confirm deletion if unused/orphan)_
- **[Docs]** `plugins/arch-graph-suite/skills/arch-graph-planner/scripts/arch_graph_client.py` (`L61-L84`): Missing tier-1/2 symbol docstring / why-comment (tier-3 exempt symbols excluded) -> _Add tier-appropriate docstrings/why-comments per documentation-and-adrs §Docstring Tiers (or confirm deletion if unused/orphan)_
- **[Docs]** `plugins/arch-graph-suite/skills/demo-video-creator/scripts/analyze_dom.mjs` (`L24-L45`): Missing tier-1/2 symbol docstring / why-comment (tier-3 exempt symbols excluded) -> _Add tier-appropriate docstrings/why-comments per documentation-and-adrs §Docstring Tiers (or confirm deletion if unused/orphan)_
- **[Docs]** `plugins/arch-graph-suite/skills/demo-video-creator/scripts/demo_creator_client.py` (`L61-L84`): Missing tier-1/2 symbol docstring / why-comment (tier-3 exempt symbols excluded) -> _Add tier-appropriate docstrings/why-comments per documentation-and-adrs §Docstring Tiers (or confirm deletion if unused/orphan)_
- **[Docs]** `plugins/arch-graph-suite/skills/demo-video-creator/scripts/record_demo.mjs` (`L26-L29`): Missing tier-1/2 symbol docstring / why-comment (tier-3 exempt symbols excluded) -> _Add tier-appropriate docstrings/why-comments per documentation-and-adrs §Docstring Tiers (or confirm deletion if unused/orphan)_
- **[Docs]** `plugins/arch-graph-suite/skills/demo-video-creator/templates/capture_gui.ps1` (`L65-L83`): Missing tier-1/2 symbol docstring / why-comment (tier-3 exempt symbols excluded) -> _Add tier-appropriate docstrings/why-comments per documentation-and-adrs §Docstring Tiers (or confirm deletion if unused/orphan)_
- **[Docs]** `plugins/arch-graph-suite/skills/e2e-test-scaffold-and-autofix/scripts/e2e_triage_client.py` (`L61-L84`): Missing tier-1/2 symbol docstring / why-comment (tier-3 exempt symbols excluded) -> _Add tier-appropriate docstrings/why-comments per documentation-and-adrs §Docstring Tiers (or confirm deletion if unused/orphan)_
- **[Docs]** `skills/_shared/vidur_client.py` (`L97-L107`): Missing tier-1/2 symbol docstring / why-comment (tier-3 exempt symbols excluded) -> _Add tier-appropriate docstrings/why-comments per documentation-and-adrs §Docstring Tiers (or confirm deletion if unused/orphan)_
- **[Docs]** `skills/ai-provider-gateway-routing/scripts/provider_routing_client.py` (`L61-L84`): Missing tier-1/2 symbol docstring / why-comment (tier-3 exempt symbols excluded) -> _Add tier-appropriate docstrings/why-comments per documentation-and-adrs §Docstring Tiers (or confirm deletion if unused/orphan)_
- **[Docs]** `skills/ai-search-seo-geo/scripts/seo_geo_client.py` (`L61-L84`): Missing tier-1/2 symbol docstring / why-comment (tier-3 exempt symbols excluded) -> _Add tier-appropriate docstrings/why-comments per documentation-and-adrs §Docstring Tiers (or confirm deletion if unused/orphan)_
- **[Docs]** `skills/cloud-security-posture-audit/scripts/security_posture_client.py` (`L61-L84`): Missing tier-1/2 symbol docstring / why-comment (tier-3 exempt symbols excluded) -> _Add tier-appropriate docstrings/why-comments per documentation-and-adrs §Docstring Tiers (or confirm deletion if unused/orphan)_
- **[Docs]** `skills/commerce-marketplace-checkout/scripts/catalog_parity_client.py` (`L61-L84`): Missing tier-1/2 symbol docstring / why-comment (tier-3 exempt symbols excluded) -> _Add tier-appropriate docstrings/why-comments per documentation-and-adrs §Docstring Tiers (or confirm deletion if unused/orphan)_
- **[Docs]** `skills/constraint-gated-decision-brief/scripts/decision_brief_client.py` (`L61-L84`): Missing tier-1/2 symbol docstring / why-comment (tier-3 exempt symbols excluded) -> _Add tier-appropriate docstrings/why-comments per documentation-and-adrs §Docstring Tiers (or confirm deletion if unused/orphan)_
- **[Docs]** `skills/cross-platform-installer/scripts/installer_client.py` (`L61-L84`): Missing tier-1/2 symbol docstring / why-comment (tier-3 exempt symbols excluded) -> _Add tier-appropriate docstrings/why-comments per documentation-and-adrs §Docstring Tiers (or confirm deletion if unused/orphan)_
- **[Docs]** `skills/docs-hub-and-pdf-viewer/scripts/docs_link_client.py` (`L61-L84`): Missing tier-1/2 symbol docstring / why-comment (tier-3 exempt symbols excluded) -> _Add tier-appropriate docstrings/why-comments per documentation-and-adrs §Docstring Tiers (or confirm deletion if unused/orphan)_
- **[Docs]** `skills/geospatial-3d-simulator/scripts/geospatial_client.py` (`L61-L84`): Missing tier-1/2 symbol docstring / why-comment (tier-3 exempt symbols excluded) -> _Add tier-appropriate docstrings/why-comments per documentation-and-adrs §Docstring Tiers (or confirm deletion if unused/orphan)_
- **[Docs]** `skills/i18n-theme-parity/scripts/i18n_parity_client.py` (`L61-L84`): Missing tier-1/2 symbol docstring / why-comment (tier-3 exempt symbols excluded) -> _Add tier-appropriate docstrings/why-comments per documentation-and-adrs §Docstring Tiers (or confirm deletion if unused/orphan)_
- **[Docs]** `skills/llm-eval-probe-architect/scripts/eval_probe_client.py` (`L61-L84`): Missing tier-1/2 symbol docstring / why-comment (tier-3 exempt symbols excluded) -> _Add tier-appropriate docstrings/why-comments per documentation-and-adrs §Docstring Tiers (or confirm deletion if unused/orphan)_
- **[Docs]** `skills/multi-repo-release-distribution/scripts/release_client.py` (`L61-L84`): Missing tier-1/2 symbol docstring / why-comment (tier-3 exempt symbols excluded) -> _Add tier-appropriate docstrings/why-comments per documentation-and-adrs §Docstring Tiers (or confirm deletion if unused/orphan)_
- **[Docs]** `skills/parametric-3d-cad-workbench/scripts/cad_client.py` (`L61-L84`): Missing tier-1/2 symbol docstring / why-comment (tier-3 exempt symbols excluded) -> _Add tier-appropriate docstrings/why-comments per documentation-and-adrs §Docstring Tiers (or confirm deletion if unused/orphan)_
- **[Docs]** `skills/repo-history-sanitizer/scripts/repo_sanitize.py` (`L323-L371`): Missing tier-1/2 symbol docstring / why-comment (tier-3 exempt symbols excluded) -> _Add tier-appropriate docstrings/why-comments per documentation-and-adrs §Docstring Tiers (or confirm deletion if unused/orphan)_
- **[Docs]** `skills/scientific-aerodynamics-cfd/scripts/aero_client.py` (`L61-L84`): Missing tier-1/2 symbol docstring / why-comment (tier-3 exempt symbols excluded) -> _Add tier-appropriate docstrings/why-comments per documentation-and-adrs §Docstring Tiers (or confirm deletion if unused/orphan)_
- **[Docs]** `skills/scientific-drug-discovery/scripts/drug_client.py` (`L61-L84`): Missing tier-1/2 symbol docstring / why-comment (tier-3 exempt symbols excluded) -> _Add tier-appropriate docstrings/why-comments per documentation-and-adrs §Docstring Tiers (or confirm deletion if unused/orphan)_
- **[Docs]** `skills/scientific-orbital-mechanics/scripts/orbit_client.py` (`L61-L84`): Missing tier-1/2 symbol docstring / why-comment (tier-3 exempt symbols excluded) -> _Add tier-appropriate docstrings/why-comments per documentation-and-adrs §Docstring Tiers (or confirm deletion if unused/orphan)_
- **[Docs]** `skills/scientific-signal-and-telemetry/scripts/signal_client.py` (`L61-L84`): Missing tier-1/2 symbol docstring / why-comment (tier-3 exempt symbols excluded) -> _Add tier-appropriate docstrings/why-comments per documentation-and-adrs §Docstring Tiers (or confirm deletion if unused/orphan)_
- **[Docs]** `skills/spatial-sensor-fusion/scripts/fusion_client.py` (`L61-L84`): Missing tier-1/2 symbol docstring / why-comment (tier-3 exempt symbols excluded) -> _Add tier-appropriate docstrings/why-comments per documentation-and-adrs §Docstring Tiers (or confirm deletion if unused/orphan)_
- **[Docs]** `skills/supabase-auth-email-migration/scripts/supabase_migration_client.py` (`L61-L84`): Missing tier-1/2 symbol docstring / why-comment (tier-3 exempt symbols excluded) -> _Add tier-appropriate docstrings/why-comments per documentation-and-adrs §Docstring Tiers (or confirm deletion if unused/orphan)_

### `orphan_candidates` (6)
- **[Confirm Before Delete]** `plugins/arch-graph-suite/install.ps1` (`L1-L38`): Unreferenced non-root module (0 incoming imports) -> _Confirm with user: delete dead module OR add to .arch-graph-ignore.json roots_
- **[Confirm Before Delete]** `plugins/arch-graph-suite/install.sh` (`L1-L34`): Unreferenced non-root module (0 incoming imports) -> _Confirm with user: delete dead module OR add to .arch-graph-ignore.json roots_
- **[Confirm Before Delete]** `plugins/arch-graph-suite/skills/demo-video-creator/install.ps1` (`L1-L26`): Unreferenced non-root module (0 incoming imports) -> _Confirm with user: delete dead module OR add to .arch-graph-ignore.json roots_
- **[Confirm Before Delete]** `plugins/arch-graph-suite/skills/demo-video-creator/install.sh` (`L1-L22`): Unreferenced non-root module (0 incoming imports) -> _Confirm with user: delete dead module OR add to .arch-graph-ignore.json roots_
- **[Confirm Before Delete]** `plugins/arch-graph-suite/skills/demo-video-creator/templates/capture_gui.ps1` (`L1-L60`): Unreferenced non-root module (0 incoming imports) -> _Confirm with user: delete dead module OR add to .arch-graph-ignore.json roots_
- **[Confirm Before Delete]** `plugins/arch-graph-suite/skills/demo-video-creator/templates/capture_gui.ps1` (`L65-L80`): Unreferenced function `Save-WindowFrame` (0 detected callers/handlers/API calls) -> _Confirm with user: delete dead function OR wire/export it_

## What NOT to Fix (Do Not Touch / Already Healthy)

### `declared_roots` (45)
- `plugins/arch-graph-suite/skills/arch-graph-code-review-and-quality/scripts/triage_client.py`: Declared root, test, entrypoint, or route handler
- `plugins/arch-graph-suite/skills/arch-graph-code-review-and-quality/tests/test_triage_review.py`: Declared root, test, entrypoint, or route handler
- `plugins/arch-graph-suite/skills/arch-graph-planner/scripts/arch_graph_client.py`: Declared root, test, entrypoint, or route handler
- `plugins/arch-graph-suite/skills/arch-graph-planner/tests/test_arch_graph.py`: Declared root, test, entrypoint, or route handler
- `plugins/arch-graph-suite/skills/demo-video-creator/scripts/analyze_dom.mjs`: Declared root, test, entrypoint, or route handler
- `plugins/arch-graph-suite/skills/demo-video-creator/scripts/demo_creator_client.py`: Declared root, test, entrypoint, or route handler
- `plugins/arch-graph-suite/skills/demo-video-creator/scripts/record_demo.mjs`: Declared root, test, entrypoint, or route handler
- `plugins/arch-graph-suite/skills/demo-video-creator/tests/test_demo_video_creator.py`: Declared root, test, entrypoint, or route handler
- `plugins/arch-graph-suite/skills/e2e-test-scaffold-and-autofix/scripts/e2e_triage_client.py`: Declared root, test, entrypoint, or route handler
- `skills/_shared/vidur_client.py`: Declared root, test, entrypoint, or route handler
- `skills/ai-provider-gateway-routing/scripts/provider_routing_client.py`: Declared root, test, entrypoint, or route handler
- `skills/ai-provider-gateway-routing/tests/test_provider_routing_audit.py`: Declared root, test, entrypoint, or route handler
- `skills/ai-search-seo-geo/scripts/seo_geo_client.py`: Declared root, test, entrypoint, or route handler
- `skills/ai-search-seo-geo/tests/test_seo_geo_audit.py`: Declared root, test, entrypoint, or route handler
- `skills/cloud-security-posture-audit/scripts/security_posture_client.py`: Declared root, test, entrypoint, or route handler
- `skills/cloud-security-posture-audit/tests/test_security_posture_scan.py`: Declared root, test, entrypoint, or route handler
- `skills/commerce-marketplace-checkout/scripts/catalog_parity_client.py`: Declared root, test, entrypoint, or route handler
- `skills/commerce-marketplace-checkout/tests/test_catalog_parity_check.py`: Declared root, test, entrypoint, or route handler
- `skills/constraint-gated-decision-brief/scripts/decision_brief_client.py`: Declared root, test, entrypoint, or route handler
- `skills/cross-platform-installer/scripts/installer_client.py`: Declared root, test, entrypoint, or route handler
- _...and 25 more in `review-triage.json`_

### `ignored_directories` (0)
- _None_

### `dynamic_hooks` (1)
- `skills/cross-platform-installer/tests/test_installer_cli.py`: Framework/route/CLI hook (pytest.mark.parametrize(('manifest_name', 'content', 'expected_lang', 'expected_extras'), [('package.json', '{"name":"node-tool","version":"2.0.0","bin":{"nt":"bin.js"},"optionalDependencies":{"sharp":"^0.33"}}', 'node', ['sharp']), ('Cargo.toml', '[package]\nname = "rust-tool"\nversion = "0.4.0"\n[features]\ndefault = []\ncuda = []\n', 'rust', ['cuda']), ('go.mod', 'module github.com/example/gotool\n\ngo 1.22\n', 'go', []), ('CMakeLists.txt', 'cmake_minimum_required(VERSION 3.20)\nproject(cpp_tool)\n', 'cpp', []), ('MyTool.csproj', '<Project Sdk="Microsoft.NET.Sdk"></Project>\n', 'dotnet', [])]))

### `healthy_unchanged` (0)
- _None_
