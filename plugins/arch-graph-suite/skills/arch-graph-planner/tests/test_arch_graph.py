import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from arch_graph import (
    build_graph,
    build_sequence_flow,
    diff_graphs,
    impact_analysis,
    main as cli_main,
    query_graph,
    read_segment,
    render_architecture_md,
    render_class_diagram,
    render_explorer_html,
    render_flows_md,
    search_graph,
    summarize_graph,
    sync_graph,
    traverse_graph,
)


def _create_polyglot_repo(root: Path) -> None:
    (root / "app").mkdir(parents=True)
    (root / "tests").mkdir(parents=True)
    (root / "ui").mkdir(parents=True)
    (root / "services").mkdir(parents=True)

    (root / "app" / "__init__.py").write_text("", encoding="utf-8")
    (root / "app" / "core.py").write_text(
        '"""Core business helpers."""\n\n'
        "class BaseScorer:\n"
        '    """Base scoring interface."""\n'
        "    def base_val(self) -> int:\n"
        "        return 1\n\n"
        "class Scorer(BaseScorer):\n"
        '    """Weighted scorer."""\n'
        "    def score(self, val: int) -> int:\n"
        '        """Double input score."""\n'
        "        return compute_score(val)\n\n"
        "def compute_score(val: int) -> int:\n"
        '    """Double input score."""\n'
        "    return val * 2\n",
        encoding="utf-8",
    )
    (root / "app" / "main.py").write_text(
        '"""CLI entrypoint."""\n\n'
        "def run() -> int:\n"
        "    from app.core import Scorer\n"
        "    from vidur.helper import vidur_ping\n"
        "    s = Scorer()\n"
        "    return s.score(21) + vidur_ping()\n\n"
        'if __name__ == "__main__":\n'
        "    run()\n",
        encoding="utf-8",
    )
    (root / "packages" / "vidur" / "src" / "vidur").mkdir(parents=True)
    (root / "packages" / "vidur" / "src" / "vidur" / "helper.py").write_text(
        '"""Monorepo src helper."""\n\ndef vidur_ping() -> int:\n    return 1\n',
        encoding="utf-8",
    )
    (root / "app" / "dead_helper.py").write_text(
        '"""Unreferenced helper module."""\n\ndef stale_fn() -> None:\n    pass\n',
        encoding="utf-8",
    )
    (root / "tests" / "test_core.py").write_text(
        "from app.core import compute_score\n\ndef test_compute():\n    assert compute_score(2) == 4\n",
        encoding="utf-8",
    )
    (root / "ui" / "helper.ts").write_text(
        "// UI formatter\n"
        "export class Formatter {\n"
        "  trimText(x: string) {\n"
        "    return x.trim();\n"
        "  }\n"
        "}\n"
        "export function formatLabel(x: string) {\n"
        "  return x.trim();\n"
        "}\n",
        encoding="utf-8",
    )
    (root / "ui" / "src" / "lib").mkdir(parents=True)
    (root / "ui" / "src" / "lib" / "util.ts").write_text(
        "export function aliasedHelper() { return 1; }\n",
        encoding="utf-8",
    )
    (root / "ui" / "src" / "index.tsx").write_text(
        "import { formatLabel } from '../../helper';\nimport { aliasedHelper } from '@/lib/util';\nexport const App = () => formatLabel('ok') + aliasedHelper();\n",
        encoding="utf-8",
    )
    (root / "services" / "worker.go").write_text(
        '// Go worker\npackage main\n\nfunc handleJob() {\n\tprocessItem()\n}\nfunc processItem() {}\nfunc main() {\n\thandleJob()\n}\n',
        encoding="utf-8",
    )
    (root / "services" / "engine.rs").write_text(
        "// Rust engine\npub struct Engine {\n    id: i32,\n}\npub fn boot_engine() -> i32 {\n    42\n}\n",
        encoding="utf-8",
    )
    (root / "services" / "schema.sql").write_text(
        "-- DB schema\nCREATE TABLE IF NOT EXISTS jobs (id INT PRIMARY KEY);\n",
        encoding="utf-8",
    )


def test_polyglot_methods_sequence_class_and_explorer(tmp_path: Path):
    _create_polyglot_repo(tmp_path)
    g = build_graph(tmp_path)

    assert g["modules"]["services/worker.go"]["language"] == "go"
    assert g["modules"]["services/engine.rs"]["language"] == "rust"
    assert g["modules"]["services/schema.sql"]["language"] == "sql"
    assert "app/dead_helper.py" in g["orphans"]["modules"]
    # Lazy import + src/ monorepo layout + @/ alias must NOT be orphans
    assert "app/core.py" not in g["orphans"]["modules"]
    assert "packages/vidur/src/vidur/helper.py" not in g["orphans"]["modules"]
    assert "ui/src/lib/util.ts" not in g["orphans"]["modules"]

    # Python class method & bases + JS/TS brace-balanced end_line
    q = query_graph(g, symbol="Scorer.score")
    assert q["count"] == 1
    assert q["matches"][0]["symbols"][0]["kind"] == "method"
    assert q["matches"][0]["symbols"][0]["start_line"] == 10

    ts_q = query_graph(g, module="ui/helper.ts")
    ts_syms = {s["name"]: s for s in ts_q["matches"][0]["symbols"]}
    assert ts_syms["Formatter"]["end_line"] == 6
    assert ts_syms["Formatter.trimText"]["kind"] == "method"

    # UML sequence diagram & classDiagram
    seq = build_sequence_flow(g, "app/main.py:run", depth=3)
    assert "sequenceDiagram" in seq["mermaid"]
    assert any(st["callee"] == "Scorer.score" for st in seq["steps"])
    assert any(st["callee"] == "compute_score" for st in seq["steps"])

    flows_md = render_flows_md(g)
    assert "sequenceDiagram" in flows_md

    cls_md = render_class_diagram(g, node="app/core.py")
    assert "BaseScorer <|-- Scorer" in cls_md
    assert "+score()" in cls_md

    # Summary & 3-tab HTML explorer
    assert "Top Hubs" in summarize_graph(g)
    html_doc = render_explorer_html(g)
    assert "Sequence Flows (UML)" in html_doc
    assert "Class Diagram (UML)" in html_doc
    assert "Global Map" in html_doc
    assert "All Orphans" in html_doc
    assert "fitToScreen" in html_doc
    assert "computeFloatingLayout" in html_doc
    assert "startCellDrag" in html_doc
    assert "relayoutGlobal" in html_doc
    assert "toggleBgEdges" in html_doc
    assert "openSequenceFor" in html_doc
    assert "<<${{item.stereotype}}>>" not in html_doc
    assert "&lt;&lt;${item.stereotype}&gt;&gt;" in html_doc
    assert "--bg: #ffffff" in html_doc
    assert "stage-svg" in html_doc


def test_incremental_sync_and_read_segment_fallback(tmp_path: Path):
    _create_polyglot_repo(tmp_path)
    g_path = tmp_path / "docs" / "architecture" / "graph.json"
    g_path.parent.mkdir(parents=True)
    g = build_graph(tmp_path)
    g_path.write_text(json.dumps(g, indent=2), encoding="utf-8")

    # Clean repo -> no-op
    res_clean = sync_graph(tmp_path, g_path)
    assert res_clean["status"] == "up_to_date"
    assert res_clean["reindexed"] == 0

    # Modify 1 file -> reindex only that 1 file
    (tmp_path / "app" / "dead_helper.py").write_text(
        '"""Updated helper."""\n\ndef stale_fn() -> int:\n    return 7\n',
        encoding="utf-8",
    )
    res_dirty = sync_graph(tmp_path, g_path)
    assert res_dirty["status"] == "updated"
    assert res_dirty["reindexed"] == 1
    assert res_dirty["changed_modules"] == ["app/dead_helper.py"]

    # read-segment by symbol and direct fallback with max_lines cap
    seg_sym = read_segment(tmp_path, graph=g, symbol="Scorer.score")
    assert "def score" in seg_sym["content"]
    assert seg_sym["start_line"] == 10

    seg_fb = read_segment(tmp_path, file_rel="services/schema.sql", start=1, end=10, max_lines=1)
    assert seg_fb["truncated"] is True
    assert seg_fb["start_line"] == 1
    assert seg_fb["end_line"] == 1


def test_doc_tier_classification_is_canonical(tmp_path: Path):
    _create_polyglot_repo(tmp_path)
    g = build_graph(tmp_path)

    def sym(mid: str, name: str) -> dict:
        return next(s for s in g["modules"][mid]["symbols"] if s["name"] == name)

    # Tier 1: Python top-level API / TS exported — documented or missing, never exempt
    assert sym("app/core.py", "compute_score")["doc_tier"] == 1
    assert sym("app/core.py", "compute_score")["doc_status"] == "documented"
    assert sym("packages/vidur/src/vidur/helper.py", "vidur_ping")["doc_tier"] == 1
    assert sym("packages/vidur/src/vidur/helper.py", "vidur_ping")["doc_status"] == "missing"
    assert sym("ui/helper.ts", "formatLabel")["doc_tier"] == 1
    assert sym("ui/helper.ts", "formatLabel")["doc_status"] == "missing"

    # Tier 2: methods/internal — brief why required, flagged when missing
    assert sym("app/core.py", "Scorer.score")["doc_status"] == "documented"
    assert sym("app/core.py", "BaseScorer.base_val")["doc_tier"] == 2
    assert sym("app/core.py", "BaseScorer.base_val")["doc_status"] == "missing"
    assert sym("ui/helper.ts", "Formatter.trimText")["doc_status"] == "missing"

    # Tier 3: test symbols are exempt and never counted as missing docs
    t = sym("tests/test_core.py", "test_compute")
    assert t["doc_tier"] == 3 and t["doc_status"] == "exempt"
    assert t["doc_exempt_reason"] == "test_module"

    # Summary count is derived from the canonical classification, not a recomputed predicate
    canonical_missing = sum(
        1 for m in g["modules"].values() for s in m["symbols"] if s["doc_status"] == "missing"
    )
    assert g["summary"]["missing_symbol_docstrings"] == canonical_missing

    # Explorer consumes doc_status via the isMissingDoc helper (single source), not the legacy predicate
    html_doc = render_explorer_html(g)
    assert "isMissingDoc" in html_doc
    assert 's.doc_status === "missing"' in html_doc
    # Legacy predicate survives only inside the isMissingDoc fallback (for pre-tier graphs), nowhere else
    assert html_doc.count('!s.docstring && !s.name.split(".").pop().startsWith("_")') == 1


def test_cli_sync_sequence_and_read_segment(tmp_path: Path):
    _create_polyglot_repo(tmp_path)
    g_path = tmp_path / "docs" / "architecture" / "graph.json"
    assert cli_main(["sync", "--repo", str(tmp_path), "--output", str(g_path), "--arch-doc", str(tmp_path / "docs/architecture/ARCHITECTURE.md"), "--flows-doc", str(tmp_path / "docs/architecture/FLOWS.md"), "--html", str(tmp_path / "docs/architecture/explorer.html")]) == 0
    assert cli_main(["sync", "--repo", str(tmp_path), "--output", str(g_path), "--arch-doc", "", "--flows-doc", "", "--html", ""]) == 0
    assert cli_main(["sequence", "--graph", str(g_path), "--entry", "run", "--format", "mermaid"]) == 0
    assert cli_main(["read-segment", "--repo", str(tmp_path), "--graph", str(g_path), "--symbol", "compute_score"]) == 0
