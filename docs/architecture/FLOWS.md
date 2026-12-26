# Runtime Sequence Flows

## `plugins/arch-graph-suite/skills/arch-graph-code-review-and-quality/scripts/triage_client.py:main`

```mermaid
sequenceDiagram
  participant plugins_arch_graph_suite_skills_arch_graph_code_review_and_quality_scripts_triage_client_py as plugins/arch-graph-suite/skills/arch-graph-code-review-and-quality/scripts/triage_client.py
  participant skills__shared_vidur_client_py as skills/_shared/vidur_client.py
  plugins_arch_graph_suite_skills_arch_graph_code_review_and_quality_scripts_triage_client_py->>plugins_arch_graph_suite_skills_arch_graph_code_review_and_quality_scripts_triage_client_py: _parse_kv_args() [L27-L58]
  plugins_arch_graph_suite_skills_arch_graph_code_review_and_quality_scripts_triage_client_py->>skills__shared_vidur_client_py: run_via_vidur() [L58-L94]
  skills__shared_vidur_client_py->>skills__shared_vidur_client_py: _resolve_client_paths() [L44-L55]
  skills__shared_vidur_client_py->>skills__shared_vidur_client_py: discover_vidur_url() [L17-L33]
  skills__shared_vidur_client_py->>skills__shared_vidur_client_py: _http_json() [L36-L41]
  Note over skills__shared_vidur_client_py,skills__shared_vidur_client_py: cycle -> _http_json() [L36-L41]
```

## `plugins/arch-graph-suite/skills/arch-graph-code-review-and-quality/tests/test_triage_review.py:test_triage_separates_fix_and_do_not_fix`

```mermaid
sequenceDiagram
  participant plugins_arch_graph_suite_skills_arch_graph_code_review_and_quality_tests_test_triage_review_py as plugins/arch-graph-suite/skills/arch-graph-code-review-and-quality/tests/test_triage_review.py
  plugins_arch_graph_suite_skills_arch_graph_code_review_and_quality_tests_test_triage_review_py->>plugins_arch_graph_suite_skills_arch_graph_code_review_and_quality_tests_test_triage_review_py: _sample_graph() [L9-L25]
```

## `plugins/arch-graph-suite/skills/arch-graph-planner/scripts/arch_graph_client.py:main`

```mermaid
sequenceDiagram
  participant plugins_arch_graph_suite_skills_arch_graph_planner_scripts_arch_graph_client_py as plugins/arch-graph-suite/skills/arch-graph-planner/scripts/arch_graph_client.py
  participant skills__shared_vidur_client_py as skills/_shared/vidur_client.py
  plugins_arch_graph_suite_skills_arch_graph_planner_scripts_arch_graph_client_py->>plugins_arch_graph_suite_skills_arch_graph_planner_scripts_arch_graph_client_py: _parse_kv_args() [L27-L58]
  plugins_arch_graph_suite_skills_arch_graph_planner_scripts_arch_graph_client_py->>skills__shared_vidur_client_py: run_via_vidur() [L58-L94]
  skills__shared_vidur_client_py->>skills__shared_vidur_client_py: _resolve_client_paths() [L44-L55]
  skills__shared_vidur_client_py->>skills__shared_vidur_client_py: discover_vidur_url() [L17-L33]
  skills__shared_vidur_client_py->>skills__shared_vidur_client_py: _http_json() [L36-L41]
  Note over skills__shared_vidur_client_py,skills__shared_vidur_client_py: cycle -> _http_json() [L36-L41]
```

## `plugins/arch-graph-suite/skills/arch-graph-planner/tests/test_arch_graph.py:test_polyglot_methods_sequence_class_and_explorer`

```mermaid
sequenceDiagram
  participant plugins_arch_graph_suite_skills_arch_graph_planner_tests_test_arch_graph_py as plugins/arch-graph-suite/skills/arch-graph-planner/tests/test_arch_graph.py
  plugins_arch_graph_suite_skills_arch_graph_planner_tests_test_arch_graph_py->>plugins_arch_graph_suite_skills_arch_graph_planner_tests_test_arch_graph_py: _create_polyglot_repo() [L25-L104]
```

## `plugins/arch-graph-suite/skills/demo-video-creator/scripts/demo_creator_client.py:main`

```mermaid
sequenceDiagram
  participant plugins_arch_graph_suite_skills_demo_video_creator_scripts_demo_creator_client_py as plugins/arch-graph-suite/skills/demo-video-creator/scripts/demo_creator_client.py
  participant skills__shared_vidur_client_py as skills/_shared/vidur_client.py
  plugins_arch_graph_suite_skills_demo_video_creator_scripts_demo_creator_client_py->>plugins_arch_graph_suite_skills_demo_video_creator_scripts_demo_creator_client_py: _parse_kv_args() [L27-L58]
  plugins_arch_graph_suite_skills_demo_video_creator_scripts_demo_creator_client_py->>skills__shared_vidur_client_py: run_via_vidur() [L58-L94]
  skills__shared_vidur_client_py->>skills__shared_vidur_client_py: _resolve_client_paths() [L44-L55]
  skills__shared_vidur_client_py->>skills__shared_vidur_client_py: discover_vidur_url() [L17-L33]
  skills__shared_vidur_client_py->>skills__shared_vidur_client_py: _http_json() [L36-L41]
  Note over skills__shared_vidur_client_py,skills__shared_vidur_client_py: cycle -> _http_json() [L36-L41]
```

## `plugins/arch-graph-suite/skills/e2e-test-scaffold-and-autofix/scripts/e2e_triage_client.py:main`

```mermaid
sequenceDiagram
  participant plugins_arch_graph_suite_skills_e2e_test_scaffold_and_autofix_scripts_e2e_triage_client_py as plugins/arch-graph-suite/skills/e2e-test-scaffold-and-autofix/scripts/e2e_triage_client.py
  participant skills__shared_vidur_client_py as skills/_shared/vidur_client.py
  plugins_arch_graph_suite_skills_e2e_test_scaffold_and_autofix_scripts_e2e_triage_client_py->>plugins_arch_graph_suite_skills_e2e_test_scaffold_and_autofix_scripts_e2e_triage_client_py: _parse_kv_args() [L27-L58]
  plugins_arch_graph_suite_skills_e2e_test_scaffold_and_autofix_scripts_e2e_triage_client_py->>skills__shared_vidur_client_py: run_via_vidur() [L58-L94]
  skills__shared_vidur_client_py->>skills__shared_vidur_client_py: _resolve_client_paths() [L44-L55]
  skills__shared_vidur_client_py->>skills__shared_vidur_client_py: discover_vidur_url() [L17-L33]
  skills__shared_vidur_client_py->>skills__shared_vidur_client_py: _http_json() [L36-L41]
  Note over skills__shared_vidur_client_py,skills__shared_vidur_client_py: cycle -> _http_json() [L36-L41]
```

## `skills/ai-provider-gateway-routing/scripts/provider_routing_client.py:main`

```mermaid
sequenceDiagram
  participant skills_ai_provider_gateway_routing_scripts_provider_routing_client_py as skills/ai-provider-gateway-routing/scripts/provider_routing_client.py
  participant skills__shared_vidur_client_py as skills/_shared/vidur_client.py
  skills_ai_provider_gateway_routing_scripts_provider_routing_client_py->>skills_ai_provider_gateway_routing_scripts_provider_routing_client_py: _parse_kv_args() [L27-L58]
  skills_ai_provider_gateway_routing_scripts_provider_routing_client_py->>skills__shared_vidur_client_py: run_via_vidur() [L58-L94]
  skills__shared_vidur_client_py->>skills__shared_vidur_client_py: _resolve_client_paths() [L44-L55]
  skills__shared_vidur_client_py->>skills__shared_vidur_client_py: discover_vidur_url() [L17-L33]
  skills__shared_vidur_client_py->>skills__shared_vidur_client_py: _http_json() [L36-L41]
  Note over skills__shared_vidur_client_py,skills__shared_vidur_client_py: cycle -> _http_json() [L36-L41]
```

## `skills/ai-search-seo-geo/scripts/seo_geo_client.py:main`

```mermaid
sequenceDiagram
  participant skills_ai_search_seo_geo_scripts_seo_geo_client_py as skills/ai-search-seo-geo/scripts/seo_geo_client.py
  participant skills__shared_vidur_client_py as skills/_shared/vidur_client.py
  skills_ai_search_seo_geo_scripts_seo_geo_client_py->>skills_ai_search_seo_geo_scripts_seo_geo_client_py: _parse_kv_args() [L27-L58]
  skills_ai_search_seo_geo_scripts_seo_geo_client_py->>skills__shared_vidur_client_py: run_via_vidur() [L58-L94]
  skills__shared_vidur_client_py->>skills__shared_vidur_client_py: _resolve_client_paths() [L44-L55]
  skills__shared_vidur_client_py->>skills__shared_vidur_client_py: discover_vidur_url() [L17-L33]
  skills__shared_vidur_client_py->>skills__shared_vidur_client_py: _http_json() [L36-L41]
  Note over skills__shared_vidur_client_py,skills__shared_vidur_client_py: cycle -> _http_json() [L36-L41]
```
