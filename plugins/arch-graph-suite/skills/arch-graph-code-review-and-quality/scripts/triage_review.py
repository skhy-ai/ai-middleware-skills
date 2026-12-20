#!/usr/bin/env python3
"""Stdlib-only graph-guided code review triage generator and bounded context packager."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any


def _find_import_cycles(modules: dict[str, dict[str, Any]]) -> list[list[str]]:
    """Find strongly connected components (size >= 2) using Tarjan's algorithm."""
    index = 0
    indices: dict[str, int] = {}
    lowlink: dict[str, int] = {}
    stack: list[str] = []
    on_stack: set[str] = set()
    sccs: list[list[str]] = []

    def strongconnect(node: str) -> None:
        nonlocal index
        indices[node] = index
        lowlink[node] = index
        index += 1
        stack.append(node)
        on_stack.add(node)

        for nxt in modules.get(node, {}).get("imports", []):
            if nxt not in modules:
                continue
            if nxt not in indices:
                strongconnect(nxt)
                lowlink[node] = min(lowlink[node], lowlink[nxt])
            elif nxt in on_stack:
                lowlink[node] = min(lowlink[node], indices[nxt])

        if lowlink[node] == indices[node]:
            comp: list[str] = []
            while True:
                w = stack.pop()
                on_stack.remove(w)
                comp.append(w)
                if w == node:
                    break
            if len(comp) >= 2:
                sccs.append(sorted(comp))

    for mid in sorted(modules.keys()):
        if mid not in indices:
            strongconnect(mid)
    return sorted(sccs)


def _is_test_module(mid: str) -> bool:
    name = Path(mid).name.lower()
    return "/tests/" in f"/{mid}" or name.startswith("test_") or ".test." in name or ".spec." in name or name.endswith("_test.go")


def _symbol_missing_doc(sym: dict[str, Any]) -> bool:
    """Consume arch_graph.py's canonical doc_status; legacy fallback for pre-tier graphs only."""
    if "doc_status" in sym:
        return sym["doc_status"] == "missing"
    return not sym.get("docstring") and not sym["name"].split(".")[-1].startswith("_")


def _load_ignore_cfg(repo: Path) -> tuple[list[str], set[str]]:
    cfg_path = repo / ".arch-graph-ignore.json"
    if not cfg_path.is_file():
        return [], set()
    try:
        data = json.loads(cfg_path.read_text(encoding="utf-8"))
        return [str(x) for x in data.get("ignore_dirs", [])], {str(x).replace("\\", "/") for x in data.get("roots", [])}
    except Exception:
        return [], set()


def _changed_modules(old_graph: dict[str, Any] | None, new_graph: dict[str, Any]) -> set[str] | None:
    if old_graph is None:
        return None
    old_mods = old_graph.get("modules", {})
    changed: set[str] = set()
    for mid, mod in new_graph.get("modules", {}).items():
        prev = old_mods.get(mid)
        if prev is None or prev.get("sha256") != mod.get("sha256") or prev.get("symbols") != mod.get("symbols"):
            changed.add(mid)
    return changed


def generate_triage(
    graph: dict[str, Any],
    repo: Path,
    before_graph: dict[str, Any] | None = None,
    max_lines: int = 600,
    max_symbols: int = 30,
) -> dict[str, Any]:
    """Classify graph nodes into actionable What-to-Fix and What-NOT-to-Fix buckets."""
    modules = graph.get("modules", {})
    ignore_dirs, cfg_roots = _load_ignore_cfg(repo)
    changed = _changed_modules(before_graph, graph)

    fix: dict[str, list[dict[str, Any]]] = {
        "parse_errors": [],
        "import_cycles": [],
        "oversized_modules": [],
        "untested_hotspots": [],
        "missing_docstrings": [],
        "orphan_candidates": [],
    }
    do_not_fix: dict[str, list[dict[str, Any]]] = {
        "declared_roots": [],
        "ignored_directories": [{"path": d, "reason": "Excluded via .arch-graph-ignore.json ignore_dirs"} for d in ignore_dirs],
        "dynamic_hooks": [],
        "healthy_unchanged": [],
    }

    for err in graph.get("parse_errors", []):
        fix["parse_errors"].append({
            "module": err["module"], "line_range": "L1-L20", "severity": "Critical",
            "reason": err["error"], "recommended_action": "Fix syntax/parse failure before merge",
        })

    for comp in _find_import_cycles(modules):
        fix["import_cycles"].append({
            "module": comp[0], "cycle": comp, "line_range": "L1-L40", "severity": "Required",
            "reason": f"Circular dependency across {len(comp)} modules: {' -> '.join(comp)}",
            "recommended_action": "Extract shared types/interfaces into a lower-layer module",
        })

    orphan_mods = set(graph.get("orphans", {}).get("modules", []))
    flagged_modules: set[str] = {e["module"] for e in fix["parse_errors"]} | {m for c in fix["import_cycles"] for m in c["cycle"]}

    for mid, mod in sorted(modules.items()):
        is_test = _is_test_module(mid)
        if mod.get("is_root") or mid in cfg_roots:
            do_not_fix["declared_roots"].append({
                "module": mid, "reason": "Declared root, test, entrypoint, or route handler",
            })

        for sym in mod.get("symbols", []):
            if sym.get("decorators"):
                do_not_fix["dynamic_hooks"].append({
                    "module": mid, "symbol": sym["name"],
                    "line_range": f"L{sym['start_line']}-L{sym['end_line']}",
                    "reason": f"Framework/route/CLI hook ({', '.join(sym['decorators'][:2])})",
                })

        if not is_test and (mod.get("lines", 0) > max_lines or len(mod.get("symbols", [])) > max_symbols):
            flagged_modules.add(mid)
            fix["oversized_modules"].append({
                "module": mid, "line_range": f"L1-L{min(120, mod.get('lines', 1))}", "severity": "Structural",
                "reason": f"{mod.get('lines', 0)} lines, {len(mod.get('symbols', []))} symbols (exceeds {max_lines}L/{max_symbols} syms)",
                "recommended_action": "Decompose into cohesive single-purpose helpers/submodules",
            })

        importers = mod.get("imported_by", [])
        if not mod.get("is_root") and not is_test and len(importers) >= 3 and not any(_is_test_module(imp) for imp in importers):
            flagged_modules.add(mid)
            fix["untested_hotspots"].append({
                "module": mid, "line_range": f"L1-L{min(120, mod.get('lines', 1))}", "severity": "Required",
                "reason": f"High fan-in ({len(importers)} importers) with zero direct test importers",
                "recommended_action": "Add targeted unit/regression tests covering public interface",
            })

        in_scope_for_docs = (changed is None or mid in changed) and not is_test
        if in_scope_for_docs:
            missing_syms = [s for s in mod.get("symbols", []) if _symbol_missing_doc(s)]
            if not mod.get("docstring") or missing_syms:
                first_sym = missing_syms[0] if missing_syms else None
                lr = f"L{first_sym['start_line']}-L{first_sym['end_line']}" if first_sym else "L1-L30"
                flagged_modules.add(mid)
                fix["missing_docstrings"].append({
                    "module": mid, "line_range": lr, "severity": "Docs",
                    "missing_module_doc": not bool(mod.get("docstring")),
                    "missing_symbols": [s["name"] for s in missing_syms[:10]],
                    "tier1_symbols": [s["name"] for s in missing_syms if s.get("doc_tier", 1 if "." not in s["name"] else 2) == 1][:10],
                    "reason": "Missing tier-1/2 symbol docstring / why-comment (tier-3 exempt symbols excluded)",
                    "recommended_action": "Add tier-appropriate docstrings/why-comments per documentation-and-adrs §Docstring Tiers (or confirm deletion if unused/orphan)",
                })

        if mid in orphan_mods:
            flagged_modules.add(mid)
            fix["orphan_candidates"].append({
                "module": mid, "line_range": f"L1-L{min(60, mod.get('lines', 1))}", "severity": "Confirm Before Delete",
                "reason": "Unreferenced non-root module (0 incoming imports)",
                "recommended_action": "Confirm with user: delete dead module OR add to .arch-graph-ignore.json roots",
            })

    for sym in graph.get("orphans", {}).get("symbols", []):
        fix["orphan_candidates"].append({
            "module": sym["module"],
            "line_range": f"L{sym['line']}-L{sym['line'] + 15}",
            "severity": "Confirm Before Delete",
            "reason": f"Unreferenced function `{sym['symbol']}` (0 detected callers/handlers/API calls)",
            "recommended_action": "Confirm with user: delete dead function OR wire/export it",
        })

        if mid not in flagged_modules and not mod.get("is_root") and (changed is None or mid not in changed):
            do_not_fix["healthy_unchanged"].append({
                "module": mid, "reason": "Clean edges, within size bounds, and documented",
            })

    fix_total = sum(len(v) for v in fix.values())
    skip_total = sum(len(v) for v in do_not_fix.values())
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "repo": graph.get("repo", str(repo.resolve())),
        "summary": {
            "fix_total": fix_total,
            "do_not_fix_total": skip_total,
            "by_fix_bucket": {k: len(v) for k, v in fix.items()},
            "by_do_not_fix_bucket": {k: len(v) for k, v in do_not_fix.items()},
        },
        "what_to_fix": fix,
        "what_not_to_fix": do_not_fix,
    }


def render_triage_md(triage: dict[str, Any]) -> str:
    """Render concise Markdown triage report for code-review-and-quality and humans."""
    s = triage["summary"]
    lines = [
        "# Graph-Guided Code Review Triage",
        "",
        f"Generated: `{triage['generated_at']}` | **What to Fix:** {s['fix_total']} | **What NOT to Fix:** {s['do_not_fix_total']}",
        "",
        "## What to Fix (Actionable Targets)",
        "",
    ]
    for bucket, items in triage["what_to_fix"].items():
        lines.append(f"### `{bucket}` ({len(items)})")
        if not items:
            lines.append("- _None_")
        else:
            for it in items[:40]:
                lines.append(f"- **[{it['severity']}]** `{it['module']}` (`{it['line_range']}`): {it['reason']} -> _{it['recommended_action']}_")
            if len(items) > 40:
                lines.append(f"- _...and {len(items) - 40} more in `review-triage.json`_")
        lines.append("")

    lines.extend(["## What NOT to Fix (Do Not Touch / Already Healthy)", ""])
    for bucket, items in triage["what_not_to_fix"].items():
        lines.append(f"### `{bucket}` ({len(items)})")
        if not items:
            lines.append("- _None_")
        else:
            for it in items[:20]:
                label = it.get("module") or it.get("path") or "-"
                lines.append(f"- `{label}`: {it['reason']}")
            if len(items) > 20:
                lines.append(f"- _...and {len(items) - 20} more in `review-triage.json`_")
        lines.append("")
    return "\n".join(lines)


def _parse_range(line_range: str) -> tuple[int, int]:
    clean = line_range.replace("L", "")
    if "-" in clean:
        a, b = clean.split("-", 1)
        return max(1, int(a)), max(1, int(b))
    val = max(1, int(clean))
    return val, val


def package_review_context(
    triage: dict[str, Any],
    repo: Path,
    max_items: int = 25,
    max_slice_lines: int = 120,
) -> dict[str, Any]:
    """Bundle bounded code slices for top What-to-Fix items for code-review-and-quality."""
    priority_order = ("parse_errors", "import_cycles", "untested_hotspots", "oversized_modules", "orphan_candidates", "missing_docstrings")
    slices: list[dict[str, Any]] = []
    seen_keys: set[tuple[str, str]] = set()

    for bucket in priority_order:
        for item in triage.get("what_to_fix", {}).get(bucket, []):
            key = (item["module"], item["line_range"])
            if key in seen_keys:
                continue
            seen_keys.add(key)
            target = (repo / item["module"]).resolve()
            excerpt = ""
            if target.is_file():
                all_lines = target.read_text(encoding="utf-8", errors="ignore").splitlines()
                s_ln, e_ln = _parse_range(item["line_range"])
                e_ln = min(len(all_lines), s_ln + max_slice_lines - 1, max(e_ln, s_ln + 30))
                excerpt = "\n".join(f"{ln}: {all_lines[ln - 1]}" for ln in range(s_ln, e_ln + 1))
            slices.append({
                "bucket": bucket,
                "severity": item["severity"],
                "module": item["module"],
                "line_range": item["line_range"],
                "reason": item["reason"],
                "recommended_action": item["recommended_action"],
                "excerpt": excerpt,
            })
            if len(slices) >= max_items:
                break
        if len(slices) >= max_items:
            break

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "summary": triage.get("summary", {}),
        "do_not_fix_counts": triage.get("summary", {}).get("by_do_not_fix_bucket", {}),
        "packaged_items": len(slices),
        "slices": slices,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate Fix vs Do-Not-Fix triage artifacts from graph.json.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_gen = sub.add_parser("generate", help="Generate review-triage.json and review-triage.md")
    p_gen.add_argument("--graph", required=True)
    p_gen.add_argument("--repo", default=".")
    p_gen.add_argument("--before", default="", help="Optional pre-edit graph.json snapshot")
    p_gen.add_argument("--max-lines", type=int, default=600)
    p_gen.add_argument("--max-symbols", type=int, default=30)
    p_gen.add_argument("--output", default="docs/architecture/review-triage.json")
    p_gen.add_argument("--md-output", default="docs/architecture/review-triage.md")

    p_pkg = sub.add_parser("package-context", help="Package bounded code slices for code-review-and-quality")
    p_pkg.add_argument("--triage", required=True)
    p_pkg.add_argument("--repo", default=".")
    p_pkg.add_argument("--max-items", type=int, default=25)
    p_pkg.add_argument("--max-slice-lines", type=int, default=120)
    p_pkg.add_argument("--output", default=".build/review-context.json")

    args = parser.parse_args(argv)
    try:
        if args.cmd == "generate":
            g_path = Path(args.graph)
            if not g_path.is_file():
                raise FileNotFoundError(f"Graph file not found: {g_path}. Run arch-graph-init first.")
            graph = json.loads(g_path.read_text(encoding="utf-8"))
            before = json.loads(Path(args.before).read_text(encoding="utf-8")) if args.before and Path(args.before).is_file() else None
            triage = generate_triage(graph, Path(args.repo), before_graph=before, max_lines=args.max_lines, max_symbols=args.max_symbols)

            out_json = Path(args.output)
            out_json.parent.mkdir(parents=True, exist_ok=True)
            out_json.write_text(json.dumps(triage, indent=2), encoding="utf-8")

            out_md = Path(args.md_output)
            out_md.parent.mkdir(parents=True, exist_ok=True)
            out_md.write_text(render_triage_md(triage), encoding="utf-8")
            print(f"Success! Triage written to: {out_json} and {out_md} (fix={triage['summary']['fix_total']}, skip={triage['summary']['do_not_fix_total']})")
            return 0

        t_path = Path(args.triage)
        if not t_path.is_file():
            raise FileNotFoundError(f"Triage file not found: {t_path}")
        triage = json.loads(t_path.read_text(encoding="utf-8"))
        ctx = package_review_context(triage, Path(args.repo), max_items=args.max_items, max_slice_lines=args.max_slice_lines)
        out_ctx = Path(args.output)
        out_ctx.parent.mkdir(parents=True, exist_ok=True)
        out_ctx.write_text(json.dumps(ctx, indent=2), encoding="utf-8")
        print(f"Success! Packaged {ctx['packaged_items']} review slices to: {out_ctx}")
        return 0
    except Exception as exc:
        print(f"Error: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
