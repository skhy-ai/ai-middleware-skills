import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from triage_review import generate_triage, main as cli_main, package_review_context, render_triage_md


def _sample_graph(root: Path) -> dict:
    (root / "a.py").write_text("import b\ndef fn_a():\n    pass\n", encoding="utf-8")
    (root / "b.py").write_text("import a\ndef fn_b():\n    pass\n", encoding="utf-8")
    (root / "hot.py").write_text('"""Hotspot."""\ndef core():\n    return 1\n', encoding="utf-8")
    (root / "main.py").write_text('"""Entry."""\ndef cli():\n    pass\n', encoding="utf-8")
    (root / ".arch-graph-ignore.json").write_text(json.dumps({"ignore_dirs": ["Vendor"], "roots": ["main.py"]}), encoding="utf-8")
    return {
        "repo": str(root),
        "parse_errors": [],
        "orphans": {"modules": ["a.py"], "symbols": []},
        "modules": {
            "a.py": {"lines": 3, "docstring": "", "imports": ["b.py"], "imported_by": ["b.py"], "is_root": False, "symbols": [{"name": "fn_a", "start_line": 2, "end_line": 3, "docstring": "", "decorators": []}]},
            "b.py": {"lines": 3, "docstring": "", "imports": ["a.py"], "imported_by": ["a.py"], "is_root": False, "symbols": [{"name": "fn_b", "start_line": 2, "end_line": 3, "docstring": "", "decorators": []}]},
            "hot.py": {"lines": 700, "docstring": "Hotspot.", "imports": [], "imported_by": ["m1.py", "m2.py", "m3.py"], "is_root": False, "symbols": [{"name": "core", "start_line": 2, "end_line": 3, "docstring": "Core", "decorators": []}]},
            "main.py": {"lines": 3, "docstring": "Entry.", "imports": [], "imported_by": [], "is_root": True, "symbols": [{"name": "cli", "start_line": 2, "end_line": 3, "docstring": "", "decorators": ["@app.command"]}]},
        },
    }


def test_triage_separates_fix_and_do_not_fix(tmp_path: Path):
    g = _sample_graph(tmp_path)
    triage = generate_triage(g, tmp_path)

    fix = triage["what_to_fix"]
    skip = triage["what_not_to_fix"]
    assert len(fix["import_cycles"]) == 1
    assert fix["import_cycles"][0]["cycle"] == ["a.py", "b.py"]
    assert len(fix["oversized_modules"]) == 1
    assert fix["oversized_modules"][0]["module"] == "hot.py"
    assert len(fix["untested_hotspots"]) == 1
    assert len(fix["orphan_candidates"]) == 1

    assert len(skip["declared_roots"]) == 1
    assert skip["ignored_directories"][0]["path"] == "Vendor"
    assert len(skip["dynamic_hooks"]) == 1

    md = render_triage_md(triage)
    assert "## What to Fix" in md
    assert "## What NOT to Fix" in md

    ctx = package_review_context(triage, tmp_path, max_items=10, max_slice_lines=50)
    assert ctx["packaged_items"] >= 3
    assert any("fn_a" in s["excerpt"] for s in ctx["slices"])


def test_triage_consumes_canonical_doc_status(tmp_path: Path):
    # Canonical doc_tier/doc_status from arch_graph.py is consumed as-is:
    # an "exempt" symbol with an empty docstring must NOT be flagged,
    # and tier-1 gaps are surfaced separately from tier-2 gaps.
    g = {
        "repo": str(tmp_path),
        "parse_errors": [],
        "orphans": {"modules": [], "symbols": []},
        "modules": {
            "api.py": {
                "lines": 10, "docstring": "", "imports": [], "imported_by": [],
                "is_root": False,
                "symbols": [
                    {"name": "public_api", "start_line": 2, "end_line": 3, "docstring": "", "decorators": [], "doc_tier": 1, "doc_status": "missing", "doc_exempt_reason": ""},
                    {"name": "Helper.method", "start_line": 5, "end_line": 6, "docstring": "", "decorators": [], "doc_tier": 2, "doc_status": "missing", "doc_exempt_reason": ""},
                    {"name": "_private", "start_line": 8, "end_line": 9, "docstring": "", "decorators": [], "doc_tier": 3, "doc_status": "exempt", "doc_exempt_reason": "private_or_dunder"},
                ],
            },
        },
    }
    triage = generate_triage(g, tmp_path)
    doc_items = triage["what_to_fix"]["missing_docstrings"]
    assert len(doc_items) == 1
    item = doc_items[0]
    assert item["module"] == "api.py"
    assert item["missing_symbols"] == ["public_api", "Helper.method"]
    assert item["tier1_symbols"] == ["public_api"]
    assert "_private" not in item["missing_symbols"]


def test_cli_fails_loudly_on_missing_graph(tmp_path: Path):
    assert cli_main(["generate", "--graph", str(tmp_path / "missing.json"), "--repo", str(tmp_path)]) == 1
