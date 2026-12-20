#!/usr/bin/env python3
"""Stdlib-only polyglot codebase graph indexer, incremental sync, UML sequence/class generator, and interactive HTML explorer."""

from __future__ import annotations

import argparse
import ast
from collections import deque
from datetime import datetime, timezone
import functools
import hashlib
import html
import http.server
import json
from pathlib import Path
import re
from typing import Any

SKIP_DIRS = {
    ".git", "node_modules", ".venv", "venv", "dist", "build", ".build",
    "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".next", "coverage", "target",
}

EXT_TO_LANG: dict[str, str] = {
    ".py": "python",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".js": "javascript",
    ".jsx": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".go": "go",
    ".rs": "rust",
    ".java": "java",
    ".kt": "kotlin",
    ".cs": "csharp",
    ".c": "c",
    ".h": "c",
    ".cpp": "cpp",
    ".cc": "cpp",
    ".hpp": "cpp",
    ".swift": "swift",
    ".php": "php",
    ".rb": "ruby",
    ".sh": "shell",
    ".bash": "shell",
    ".ps1": "powershell",
    ".sql": "sql",
}

CALL_KEYWORDS = {
    "if", "for", "while", "switch", "case", "catch", "return", "sizeof", "typeof",
    "new", "throw", "await", "yield", "print", "len", "str", "int", "float", "bool",
    "dict", "list", "set", "tuple", "range", "enumerate", "isinstance", "super",
    "def", "fn", "func", "function", "class", "struct", "interface", "import", "require",
}
ROUTE_DECORATOR_HINTS = ("route", "get", "post", "put", "patch", "delete", "command", "app.", "router.", "mcp", "tool")
CALL_TOKEN_RE = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*\(")
METHOD_CALL_RE = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)\.([A-Za-z_][A-Za-z0-9_]*)\s*\(")
API_CALL_RE = re.compile(r"""\b(apiClient\.(?:get|post|put|patch|delete)|fetch)\s*(?:<[^>]*>)?\s*\(\s*[`'"]([^'"`]+)[`'"]""")
IPC_CALL_RE = re.compile(r"""\b(ipcMain\.(?:handle|on)|ipcRenderer\.(?:invoke|send|on))\s*\(\s*['"]([^'"]+)['"]""")
JSX_HANDLER_RE = re.compile(r"""\bon[A-Z][A-Za-z0-9_]*\s*=\s*\{\s*(?:\([^)]*\)\s*=>\s*)?([A-Za-z_][A-Za-z0-9_]*)\b""")
JSX_COMPONENT_RE = re.compile(r"""<([A-Z][A-Za-z0-9_]*)\b""")
EVENT_LISTENER_RE = re.compile(r"""\baddEventListener\s*\(\s*['"][^'"]+['"]\s*,\s*([A-Za-z_][A-Za-z0-9_]*)""")
EXPORT_DEFAULT_RE = re.compile(r"""^\s*export\s+default\s+([A-Za-z_][A-Za-z0-9_]*)\s*;?""", re.M)
EXPORT_NAMED_RE = re.compile(r"""^\s*export\s*\{([^}]+)\}""", re.M)

BRACE_LANG_SPECS: dict[str, dict[str, Any]] = {
    "js_ts": {
        "import_re": re.compile(r"""(?:import\s+(?:[^'"]+from\s+)?|export\s+[^'"]+from\s+|require\s*\()\s*['"]([^'"]+)['"]"""),
        "class_re": re.compile(r"""^\s*(?:export\s+(?:default\s+)?)?(?:abstract\s+)?(class|interface)\s+([A-Za-z_][A-Za-z0-9_]*)(?:\s+(?:extends|implements)\s+([A-Za-z0-9_,\s<>]+))?""", re.M),
        "func_re": re.compile(r"""^\s*(?:export\s+(?:default\s+)?)?(?:async\s+)?(?:function\s+([A-Za-z_][A-Za-z0-9_]*)\s*(?:<[^>]*>)?\s*\(|const\s+([A-Za-z_][A-Za-z0-9_]*)(?:\s*:\s*[^=\n]+)?\s*=\s*(?:async\s+)?(?:\([^)]*\)|[A-Za-z_][A-Za-z0-9_]*)(?:\s*:\s*[^=\n>]+)?\s*=>)""", re.M),
    },
    "go": {
        "import_re": re.compile(r"""^\s*(?:import\s+)?"([^"]+)" """, re.M | re.X),
        "class_re": re.compile(r"""^\s*type\s+([A-Za-z_][A-Za-z0-9_]*)\s+(struct|interface)\b""", re.M),
        "func_re": re.compile(r"""^\s*func\s+(?:\([^)]+\)\s*)?([A-Za-z_][A-Za-z0-9_]*)\s*\(""", re.M),
    },
    "rust": {
        "import_re": re.compile(r"""^\s*(?:pub\s+)?use\s+([A-Za-z0-9_:]+)\s*;""", re.M),
        "class_re": re.compile(r"""^\s*(?:pub(?:\([^)]+\))?\s+)?(struct|enum|trait|impl)\s+([A-Za-z_][A-Za-z0-9_]*)""", re.M),
        "func_re": re.compile(r"""^\s*(?:pub(?:\([^)]+\))?\s+)?(?:async\s+)?fn\s+([A-Za-z_][A-Za-z0-9_]*)\s*[<(]""", re.M),
    },
    "jvm_cs": {
        "import_re": re.compile(r"""^\s*(?:import|using)\s+([A-Za-z0-9_.]+)\s*;?""", re.M),
        "class_re": re.compile(r"""^\s*(?:public|private|protected|internal|abstract|sealed|static|\s)*\b(class|interface|struct|record|enum)\s+([A-Za-z_][A-Za-z0-9_]*)(?:\s*(?::|extends|implements)\s+([A-Za-z0-9_,\s<>]+))?""", re.M),
        "func_re": re.compile(r"""^\s*(?:public|private|protected|internal|static|async|override|virtual|suspend|fun|\s)+(?:[A-Za-z0-9_<>\[\],?]+\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*\([^;]*\)\s*(?:\{|->)""", re.M),
    },
    "c_cpp": {
        "import_re": re.compile(r"""^\s*#\s*include\s+[<"]([^">]+)[">]""", re.M),
        "class_re": re.compile(r"""^\s*(?:class|struct)\s+([A-Za-z_][A-Za-z0-9_]*)(?:\s*:\s*(?:public|private|protected)?\s*([A-Za-z0-9_,\s:]+))?""", re.M),
        "func_re": re.compile(r"""^\s*(?:[A-Za-z_][A-Za-z0-9_:*&<> ]+\s+)+([A-Za-z_][A-Za-z0-9_:]*)\s*\([^;]*\)\s*(?:const\s*)?\{""", re.M),
    },
    "swift": {
        "import_re": re.compile(r"""^\s*import\s+([A-Za-z0-9_.]+)""", re.M),
        "class_re": re.compile(r"""^\s*(?:public|private|internal|open|final|\s)*(class|struct|protocol|enum)\s+([A-Za-z_][A-Za-z0-9_]*)(?:\s*:\s*([A-Za-z0-9_,\s]+))?""", re.M),
        "func_re": re.compile(r"""^\s*(?:public|private|internal|override|static|\s)*func\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(""", re.M),
    },
    "php": {
        "import_re": re.compile(r"""^\s*(?:use|require_once|require|include_once|include)\s+['"]?([^'";\s]+)['"]?""", re.M),
        "class_re": re.compile(r"""^\s*(?:abstract|final|\s)*(class|interface|trait)\s+([A-Za-z_][A-Za-z0-9_]*)(?:\s+(?:extends|implements)\s+([A-Za-z0-9_,\s\\]+))?""", re.M),
        "func_re": re.compile(r"""^\s*(?:public|private|protected|static|\s)*function\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(""", re.M),
    },
}

LANG_TO_BRACE_FAMILY = {
    "typescript": "js_ts",
    "javascript": "js_ts",
    "go": "go",
    "rust": "rust",
    "java": "jvm_cs",
    "kotlin": "jvm_cs",
    "csharp": "jvm_cs",
    "c": "c_cpp",
    "cpp": "c_cpp",
    "swift": "swift",
    "php": "php",
}


def _first_line(text: str | None) -> str:
    if not text:
        return ""
    for line in text.strip().splitlines():
        clean = line.strip().lstrip("/*#- ").rstrip("*/").strip()
        if clean:
            return clean[:160]
    return ""


def _file_fingerprint(path: Path, compute_hash: bool = True) -> dict[str, Any]:
    st = path.stat()
    digest = hashlib.sha256(path.read_bytes()).hexdigest() if compute_hash else ""
    return {"mtime_ns": st.st_mtime_ns, "size": st.st_size, "sha256": digest}


def _iter_source_files(repo: Path, extra_ignore_dirs: set[str] | None = None) -> list[Path]:
    skip = SKIP_DIRS | (extra_ignore_dirs or set())
    files: list[Path] = []
    for path in sorted(repo.rglob("*")):
        if any(part in skip for part in path.parts):
            continue
        if path.is_file() and path.suffix.lower() in EXT_TO_LANG:
            files.append(path)
    return files


def _collect_ordered_calls_py(node: ast.AST) -> list[dict[str, Any]]:
    raw_calls: list[tuple[int, int, str]] = []
    for child in ast.walk(node):
        if isinstance(child, ast.Call):
            name = ""
            if isinstance(child.func, ast.Name):
                name = child.func.id
            elif isinstance(child.func, ast.Attribute):
                name = child.func.attr
            if name and name not in CALL_KEYWORDS:
                raw_calls.append((getattr(child, "lineno", 0), getattr(child, "col_offset", 0), name))
    raw_calls.sort(key=lambda item: (item[0], item[1]))
    seen: set[tuple[int, str]] = set()
    ordered: list[dict[str, Any]] = []
    for ln, _, name in raw_calls:
        if (ln, name) not in seen:
            seen.add((ln, name))
            ordered.append({"target": name, "line": ln})
    return ordered


def _decorator_names(node: ast.AST) -> list[str]:
    names: list[str] = []
    for d in getattr(node, "decorator_list", []):
        try:
            names.append(ast.unparse(d))
        except Exception:
            pass
    return names


def _parse_python_module(path: Path, rel: str) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    lines_count = len(text.splitlines())
    fp = _file_fingerprint(path, compute_hash=True)
    try:
        tree = ast.parse(text, filename=rel)
    except SyntaxError as exc:
        return {
            "id": rel, "language": "python", "lines": lines_count, "docstring": "",
            "raw_imports": [], "symbols": [], "has_main_guard": False,
            "has_route_decorator": False, "parse_error": f"SyntaxError line {exc.lineno}: {exc.msg}", **fp,
        }

    raw_imports: list[str] = []
    symbols: list[dict[str, Any]] = []
    has_route_decorator = False
    has_main_guard = "__name__" in text and "__main__" in text

    # Walk full AST so lazy/function-scoped and try/except imports are captured
    for ast_node in ast.walk(tree):
        if isinstance(ast_node, ast.Import):
            raw_imports.extend(alias.name for alias in ast_node.names)
        elif isinstance(ast_node, ast.ImportFrom):
            prefix = "." * ast_node.level
            mod = ast_node.module or ""
            if prefix or mod:
                raw_imports.append(f"{prefix}{mod}")

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            decs = _decorator_names(node)
            if any(any(h in d.lower() for h in ROUTE_DECORATOR_HINTS) for d in decs):
                has_route_decorator = True
            symbols.append({
                "name": node.name, "kind": "function",
                "start_line": node.lineno, "end_line": getattr(node, "end_lineno", node.lineno),
                "docstring": _first_line(ast.get_docstring(node)),
                "calls": _collect_ordered_calls_py(node), "decorators": decs, "bases": [],
            })
        elif isinstance(node, ast.ClassDef):
            decs = _decorator_names(node)
            bases = []
            for b in node.bases:
                try:
                    bases.append(ast.unparse(b))
                except Exception:
                    pass
            symbols.append({
                "name": node.name, "kind": "class",
                "start_line": node.lineno, "end_line": getattr(node, "end_lineno", node.lineno),
                "docstring": _first_line(ast.get_docstring(node)),
                "calls": [], "decorators": decs, "bases": bases,
            })
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    m_decs = _decorator_names(item)
                    if any(any(h in d.lower() for h in ROUTE_DECORATOR_HINTS) for d in m_decs):
                        has_route_decorator = True
                    symbols.append({
                        "name": f"{node.name}.{item.name}", "kind": "method",
                        "start_line": item.lineno, "end_line": getattr(item, "end_lineno", item.lineno),
                        "docstring": _first_line(ast.get_docstring(item)),
                        "calls": _collect_ordered_calls_py(item), "decorators": m_decs, "bases": [],
                    })

    return {
        "id": rel, "language": "python", "lines": lines_count,
        "docstring": _first_line(ast.get_docstring(tree)),
        "raw_imports": sorted({i for i in raw_imports if i}),
        "symbols": symbols, "has_main_guard": has_main_guard,
        "has_route_decorator": has_route_decorator, "parse_error": None, **fp,
    }


def _brace_block_end(lines: list[str], start_line: int, skip_to_arrow: bool = False) -> int:
    """Find closing brace line for a block starting at 1-based start_line."""
    depth = 0
    seen_open = False
    in_block_comment = False
    passed_arrow = not skip_to_arrow
    for idx in range(start_line - 1, len(lines)):
        line = lines[idx]
        i = 0
        in_str: str | None = None
        while i < len(line):
            ch = line[i]
            nxt = line[i + 1] if i + 1 < len(line) else ""
            if in_block_comment:
                if ch == "*" and nxt == "/":
                    in_block_comment = False
                    i += 2
                    continue
                i += 1
                continue
            if in_str:
                if ch == "\\" and i + 1 < len(line):
                    i += 2
                    continue
                if ch == in_str:
                    in_str = None
                i += 1
                continue
            if ch == "/" and nxt == "*":
                in_block_comment = True
                i += 2
                continue
            if ch == "/" and nxt == "/":
                break
            if ch in ("'", '"', "`"):
                in_str = ch
            elif not passed_arrow:
                if ch == "=" and nxt == ">":
                    passed_arrow = True
                    i += 2
                    continue
            elif ch == "{":
                depth += 1
                seen_open = True
            elif ch == "}" and seen_open:
                depth -= 1
                if depth <= 0:
                    return idx + 1
            i += 1
    return start_line


def _preceding_doc(lines: list[str], start_line: int) -> str:
    comments: list[str] = []
    idx = start_line - 2
    while idx >= 0 and len(comments) < 4:
        stripped = lines[idx].strip()
        if stripped.startswith(("//", "#", "*", "/**")):
            comments.append(stripped)
            idx -= 1
        elif not stripped:
            idx -= 1
        else:
            break
    return _first_line("\n".join(reversed(comments)))


def _extract_calls_in_slice(lines: list[str], start_line: int, end_line: int, own_name: str) -> list[dict[str, Any]]:
    calls: list[dict[str, Any]] = []
    seen: set[tuple[int, str]] = set()
    short_own = own_name.split(".")[-1]
    for ln in range(max(start_line + 1, 1), min(end_line, len(lines)) + 1):
        line = lines[ln - 1]
        for m in CALL_TOKEN_RE.finditer(line):
            tok = m.group(1)
            if tok in CALL_KEYWORDS or tok == short_own:
                continue
            if (ln, tok) not in seen:
                seen.add((ln, tok))
                calls.append({"target": tok, "line": ln})
        for m in METHOD_CALL_RE.finditer(line):
            obj, meth = m.group(1), m.group(2)
            full_tok = f"{obj}.{meth}"
            if meth in CALL_KEYWORDS or meth == short_own:
                continue
            if (ln, full_tok) not in seen:
                seen.add((ln, full_tok))
                calls.append({"target": full_tok, "line": ln})
    return calls


def _extract_external_calls_in_slice(lines: list[str], start_line: int, end_line: int) -> list[dict[str, Any]]:
    """Extract external HTTP API and Electron IPC service calls inside a symbol slice."""
    ext: list[dict[str, Any]] = []
    seen: set[tuple[int, str, str]] = set()
    for ln in range(max(start_line, 1), min(end_line, len(lines)) + 1):
        line = lines[ln - 1]
        for m in API_CALL_RE.finditer(line):
            caller, endpoint = m.group(1), m.group(2).split("${")[0].rstrip("/") or m.group(2)
            method = caller.split(".")[-1].upper() if "." in caller else "FETCH"
            key = (ln, f"API:{method}", endpoint)
            if key not in seen:
                seen.add(key)
                ext.append({"kind": "api", "method": method, "target": endpoint, "line": ln})
        for m in IPC_CALL_RE.finditer(line):
            caller, channel = m.group(1), m.group(2)
            key = (ln, "IPC", channel)
            if key not in seen:
                seen.add(key)
                ext.append({"kind": "ipc", "method": caller, "target": channel, "line": ln})
    return ext


def _parse_brace_module(path: Path, rel: str, lang: str) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    lines = text.splitlines()
    fp = _file_fingerprint(path, compute_hash=True)
    spec = BRACE_LANG_SPECS[LANG_TO_BRACE_FAMILY[lang]]
    doc = _first_line("\n".join(lines[:5])) if lines and lines[0].strip().startswith(("/**", "//", "/*", "#")) else ""
    raw_imports = sorted({m.group(1) for m in spec["import_re"].finditer(text) if m.group(1)})

    classes: list[dict[str, Any]] = []
    symbols: list[dict[str, Any]] = []
    for m in spec["class_re"].finditer(text):
        start_line = text[: m.start()].count("\n") + 1
        has_arrow = "=>" in m.group(0)
        end_line = _brace_block_end(lines, start_line, skip_to_arrow=has_arrow)
        groups = [g for g in m.groups() if g]
        if lang in ("go", "rust"):
            name = groups[0] if lang == "go" else (groups[1] if len(groups) > 1 else groups[0])
            bases: list[str] = []
        else:
            name = groups[1] if len(groups) > 1 else groups[0]
            raw_bases = groups[2] if len(groups) > 2 else ""
            bases = [b.strip() for b in re.split(r"[,:]", raw_bases) if b.strip()]
        cls_rec = {
            "name": name, "kind": "class", "start_line": start_line, "end_line": end_line,
            "docstring": _preceding_doc(lines, start_line), "calls": [], "decorators": [], "bases": bases,
        }
        classes.append(cls_rec)
        symbols.append(cls_rec)

    jsx_handlers = {m.group(1) for m in JSX_HANDLER_RE.finditer(text) if m.group(1) not in CALL_KEYWORDS}
    jsx_handlers |= {m.group(1) for m in JSX_COMPONENT_RE.finditer(text) if m.group(1) not in CALL_KEYWORDS}
    jsx_handlers |= {m.group(1) for m in EVENT_LISTENER_RE.finditer(text) if m.group(1) not in CALL_KEYWORDS}
    exported_names = {m.group(1) for m in EXPORT_DEFAULT_RE.finditer(text)}
    for m in EXPORT_NAMED_RE.finditer(text):
        for part in m.group(1).split(","):
            tok = part.strip().split(" as ")[0].strip()
            if tok:
                exported_names.add(tok)

    for m in spec["func_re"].finditer(text):
        name = next((g for g in m.groups() if g), "")
        if not name or name in CALL_KEYWORDS:
            continue
        start_line = text[: m.start()].count("\n") + 1
        has_arrow = "=>" in m.group(0)
        end_line = _brace_block_end(lines, start_line, skip_to_arrow=has_arrow)
        owner = next((c["name"] for c in classes if c["start_line"] < start_line <= c["end_line"]), None)
        full_name = f"{owner}.{name}" if owner else name
        is_exported = m.group(0).lstrip().startswith("export ") or name in exported_names
        ext_calls = _extract_external_calls_in_slice(lines, start_line, end_line)
        decs: list[str] = []
        if is_exported:
            decs.append("export")
        if name in jsx_handlers:
            decs.append("ui_handler")
        if ext_calls:
            decs.append("service_call")
        symbols.append({
            "name": full_name, "kind": "method" if owner else "function",
            "start_line": start_line, "end_line": end_line,
            "docstring": _preceding_doc(lines, start_line),
            "calls": _extract_calls_in_slice(lines, start_line, end_line, full_name),
            "external_calls": ext_calls,
            "decorators": decs, "bases": [],
        })

    # Also detect class methods in JS/TS (e.g. `trimText(x: string) {`) inside class ranges
    if lang in ("typescript", "javascript") and classes:
        method_re = re.compile(r"""^\s*(?:public|private|protected|static|async|get|set|\s)*([A-Za-z_][A-Za-z0-9_]*)\s*\([^;{}]*\)(?:\s*:\s*[A-Za-z0-9_<>\[\]| ?]+)?\s*\{""", re.M)
        seen_starts = {s["start_line"] for s in symbols}
        for m in method_re.finditer(text):
            name = m.group(1)
            start_line = text[: m.start()].count("\n") + 1
            if name in CALL_KEYWORDS or start_line in seen_starts:
                continue
            owner = next((c["name"] for c in classes if c["start_line"] < start_line < c["end_line"]), None)
            if not owner:
                continue
            end_line = _brace_block_end(lines, start_line)
            full_name = f"{owner}.{name}"
            symbols.append({
                "name": full_name, "kind": "method",
                "start_line": start_line, "end_line": end_line,
                "docstring": _preceding_doc(lines, start_line),
                "calls": _extract_calls_in_slice(lines, start_line, end_line, full_name),
                "decorators": [], "bases": [],
            })

    symbols.sort(key=lambda s: s["start_line"])
    return {
        "id": rel, "language": lang, "lines": len(lines), "docstring": doc,
        "raw_imports": raw_imports, "symbols": symbols,
        "jsx_refs": sorted(jsx_handlers),
        "has_main_guard": bool(re.search(r"\bfunc\s+main\s*\(|\bfn\s+main\s*\(|\bmain\s*\(", text)),
        "has_route_decorator": False, "parse_error": None, **fp,
    }


def _parse_keyword_or_script_module(path: Path, rel: str, lang: str) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    lines = text.splitlines()
    fp = _file_fingerprint(path, compute_hash=True)
    doc = _first_line("\n".join(lines[:5])) if lines and lines[0].strip().startswith(("#", "--")) else ""
    symbols: list[dict[str, Any]] = []
    raw_imports: list[str] = []

    if lang == "ruby":
        raw_imports = sorted(re.findall(r"""^\s*require(?:_relative)?\s+['"]([^'"]+)['"]""", text, re.M))
        pat = re.compile(r"""^\s*(def|class|module)\s+([A-Za-z_][A-Za-z0-9_.:!?]*)""", re.M)
    elif lang in ("shell", "powershell"):
        raw_imports = sorted(re.findall(r"""^\s*(?:source|\.)\s+([^\s;]+)""", text, re.M))
        pat = re.compile(r"""^\s*(?:function\s+([A-Za-z_][A-Za-z0-9_-]*)|([A-Za-z_][A-Za-z0-9_-]*)\s*\(\)\s*\{)""", re.M)
    else:  # sql
        pat = re.compile(r"""^\s*CREATE\s+(?:OR\s+REPLACE\s+)?(TABLE|VIEW|FUNCTION|PROCEDURE)\s+(?:IF\s+NOT\s+EXISTS\s+)?([A-Za-z0-9_."`]+)""", re.I | re.M)

    for m in pat.finditer(text):
        start_line = text[: m.start()].count("\n") + 1
        groups = [g for g in m.groups() if g]
        name = groups[-1] if groups else "symbol"
        end_line = _brace_block_end(lines, start_line) if lang in ("shell", "powershell") else min(len(lines), start_line + 15)
        symbols.append({
            "name": name, "kind": "function" if lang != "sql" else groups[0].lower(),
            "start_line": start_line, "end_line": end_line,
            "docstring": _preceding_doc(lines, start_line),
            "calls": _extract_calls_in_slice(lines, start_line, end_line, name),
            "decorators": [], "bases": [],
        })

    return {
        "id": rel, "language": lang, "lines": len(lines), "docstring": doc,
        "raw_imports": raw_imports, "symbols": symbols,
        "has_main_guard": False, "has_route_decorator": False, "parse_error": None, **fp,
    }


def _parse_module(path: Path, rel: str) -> dict[str, Any]:
    lang = EXT_TO_LANG.get(path.suffix.lower(), "unknown")
    if lang == "python":
        return _parse_python_module(path, rel)
    if lang in LANG_TO_BRACE_FAMILY:
        return _parse_brace_module(path, rel, lang)
    return _parse_keyword_or_script_module(path, rel, lang)


def _build_module_lookups(module_ids: list[str]) -> tuple[dict[str, str], dict[str, str]]:
    py_lookup: dict[str, str] = {}
    stem_lookup: dict[str, str] = {}
    for mid in module_ids:
        stem_lookup[Path(mid).stem] = mid
        if mid.endswith(".py"):
            no_ext = mid[:-3]
            dotted = no_ext.replace("/", ".")
            py_lookup[dotted] = mid
            if dotted.endswith(".__init__"):
                py_lookup[dotted[:-9]] = mid
            # Monorepo src/ layout support (e.g., packages/vidur/src/vidur/main.py -> vidur.main)
            parts = no_ext.split("/")
            if "src" in parts:
                sub = ".".join(parts[parts.index("src") + 1 :])
                if sub:
                    py_lookup.setdefault(sub, mid)
                    if sub.endswith(".__init__"):
                        py_lookup.setdefault(sub[:-9], mid)
    return py_lookup, stem_lookup


def _resolve_import(src_id: str, raw: str, all_ids: set[str], py_lookup: dict[str, str], stem_lookup: dict[str, str]) -> str | None:
    if src_id.endswith(".py"):
        if raw.startswith("."):
            dots = len(raw) - len(raw.lstrip("."))
            rem = raw.lstrip(".")
            parts = Path(src_id).parts[:-dots] if dots <= len(Path(src_id).parts) else ()
            cand = ".".join((*parts, *([rem] if rem else [])))
            if cand in py_lookup:
                return py_lookup[cand]
        if raw in py_lookup:
            return py_lookup[raw]
        segs = raw.split(".")
        while len(segments := segs) > 1:
            segments.pop()
            if ".".join(segments) in py_lookup:
                return py_lookup[".".join(segments)]
        return None

    # TS/JS @/ alias resolution relative to nearest src/ ancestor
    if raw.startswith("@/"):
        parts = Path(src_id).parts
        src_base = "/".join(parts[: parts.index("src") + 1]) if "src" in parts else ""
        alias_rel = f"{src_base}/{raw[2:]}".lstrip("/")
        for ext in ("", *EXT_TO_LANG.keys(), "/index.ts", "/index.tsx", "/index.js"):
            if f"{alias_rel}{ext}" in all_ids:
                return f"{alias_rel}{ext}"

    if raw.startswith("."):
        rel_target = (Path(src_id).parent / raw).as_posix()
        parts_norm: list[str] = []
        for seg in rel_target.split("/"):
            if seg in ("", "."):
                continue
            if seg == ".." and parts_norm:
                parts_norm.pop()
            elif seg != "..":
                parts_norm.append(seg)
        norm = "/".join(parts_norm)
        for ext in ("", *EXT_TO_LANG.keys(), "/index.ts", "/index.tsx", "/index.js", "/mod.rs"):
            if f"{norm}{ext}" in all_ids:
                return f"{norm}{ext}"

    # Package / header / path tail match for Go/C++/Java/Rust
    tail = raw.replace("::", "/").replace(".", "/").split("/")[-1]
    if tail in stem_lookup and stem_lookup[tail] != src_id:
        return stem_lookup[tail]
    return None


def _is_root_module(mod: dict[str, Any], custom_roots: set[str]) -> bool:
    mid = mod["id"]
    name = Path(mid).name.lower()
    if mid in custom_roots or any(mid.startswith(r.rstrip("/") + "/") for r in custom_roots):
        return True
    if mod.get("has_main_guard") or mod.get("has_route_decorator"):
        return True
    if name in {
        "__init__.py", "__main__.py", "main.py", "app.py", "cli.py",
        "index.ts", "index.tsx", "index.js", "main.ts", "main.tsx",
        "main.go", "main.rs", "lib.rs", "program.cs", "main.cpp",
    }:
        return True
    if "/tests/" in f"/{mid}" or name.startswith("test_") or ".test." in name or ".spec." in name or name.endswith("_test.go"):
        return True
    return False


def _load_ignore_config(repo: Path) -> tuple[set[str], set[str]]:
    cfg = repo / ".arch-graph-ignore.json"
    if not cfg.is_file():
        return set(), set()
    try:
        data = json.loads(cfg.read_text(encoding="utf-8"))
        ignore_dirs = {str(x).strip("/") for x in data.get("ignore_dirs", [])}
        roots = {str(x).replace("\\", "/") for x in data.get("roots", [])}
        return ignore_dirs, roots
    except Exception:
        return set(), set()


def _is_test_module_id(mid: str) -> bool:
    name = Path(mid).name.lower()
    return "/tests/" in f"/{mid}" or name.startswith("test_") or ".test." in name or ".spec." in name or name.endswith("_test.go")


def _classify_symbol_doc(mid: str, lang: str, sym: dict[str, Any]) -> tuple[int, str, str]:
    """Canonical doc-gap classification (single source; see README §Modularity G1/G3).

    Tier 1: exported/top-level public API — docstring required.
    Tier 2: internal public symbol — brief why/docstring required.
    Tier 3: exempt (private/dunder, test module, property accessor) — never flagged.
    Returns (doc_tier, doc_status, doc_exempt_reason); status is documented|missing|exempt.
    """
    leaf = sym["name"].split(".")[-1]
    decs = [str(d).lower() for d in sym.get("decorators", [])]
    is_tier1_surface = "export" in decs or (lang == "python" and "." not in sym["name"])
    if sym.get("docstring"):
        return (1 if is_tier1_surface else 2), "documented", ""
    if leaf.startswith("_"):
        return 3, "exempt", "private_or_dunder"
    if _is_test_module_id(mid):
        return 3, "exempt", "test_module"
    if any(d == "property" or d.endswith("property") or ".setter" in d or ".getter" in d or ".deleter" in d for d in decs):
        return 3, "exempt", "property_accessor"
    return (1 if is_tier1_surface else 2), "missing", ""


def _symbol_missing_doc(sym: dict[str, Any]) -> bool:
    """True iff sym is a canonical doc gap. Falls back to the legacy predicate for pre-tier graphs."""
    if "doc_status" in sym:
        return sym["doc_status"] == "missing"
    return not sym.get("docstring") and not sym["name"].split(".")[-1].startswith("_")


def _finalize_graph(repo: Path, modules_map: dict[str, dict[str, Any]], custom_roots: list[str] | None = None) -> dict[str, Any]:
    _, cfg_roots = _load_ignore_config(repo)
    roots_set = cfg_roots | {r.replace("\\", "/") for r in (custom_roots or [])}
    all_ids = set(modules_map.keys())
    py_lookup, stem_lookup = _build_module_lookups(list(all_ids))
    edges: list[dict[str, str]] = []
    parse_errors = [{"module": mid, "error": m["parse_error"]} for mid, m in modules_map.items() if m.get("parse_error")]

    for mod in modules_map.values():
        mod["imports"] = []
        mod["imported_by"] = []

    for mid, mod in modules_map.items():
        targets = {
            t for raw in mod["raw_imports"]
            if (t := _resolve_import(mid, raw, all_ids, py_lookup, stem_lookup)) and t != mid
        }
        mod["imports"] = sorted(targets)
        for tgt in mod["imports"]:
            modules_map[tgt]["imported_by"].append(mid)
            edges.append({"source": mid, "target": tgt})

    for mod in modules_map.values():
        mod["imported_by"] = sorted(set(mod["imported_by"]))
        mod["is_root"] = _is_root_module(mod, roots_set)

    # Also treat modules with external cross-module method call callers as connected (not orphans)
    sym_owners: dict[str, set[str]] = {}
    for mid, m in modules_map.items():
        for s in m["symbols"]:
            sym_owners.setdefault(s["name"], set()).add(mid)
            sym_owners.setdefault(s["name"].split(".")[-1], set()).add(mid)

    externally_called_mods: set[str] = set()
    for caller_mid, m in modules_map.items():
        for s in m["symbols"]:
            for c in s.get("calls", []):
                for tgt_mid in sym_owners.get(c["target"], ()):
                    if tgt_mid != caller_mid:
                        externally_called_mods.add(tgt_mid)

    orphan_modules = sorted(
        mid for mid, m in modules_map.items()
        if not m["is_root"] and not m["imported_by"] and mid not in externally_called_mods
    )
    all_called = {c["target"] for m in modules_map.values() for s in m["symbols"] for c in s.get("calls", [])}
    all_called |= {c.split(".")[-1] for c in all_called if "." in c}
    all_called |= {ref for m in modules_map.values() for ref in m.get("jsx_refs", [])}
    external_services: dict[str, list[dict[str, Any]]] = {}
    for mid, m in sorted(modules_map.items()):
        for s in m["symbols"]:
            for ext in s.get("external_calls", []):
                svc_key = f"{ext['kind'].upper()} {ext['method']} {ext['target']}"
                external_services.setdefault(svc_key, []).append({
                    "module": mid, "symbol": s["name"], "line": ext["line"],
                })
    orphan_symbols = [
        {"module": mid, "symbol": s["name"], "line": s["start_line"]}
        for mid, m in sorted(modules_map.items()) if not m["is_root"]
        for s in m["symbols"]
        if s["kind"] == "function"
        and not s.get("decorators")
        and not s.get("external_calls")
        and s["name"].split(".")[-1] not in all_called
    ]
    for mid, mod in modules_map.items():
        for s in mod["symbols"]:
            tier, status, reason = _classify_symbol_doc(mid, mod.get("language", ""), s)
            s["doc_tier"] = tier
            s["doc_status"] = status
            s["doc_exempt_reason"] = reason
    missing_docs = sum(1 for m in modules_map.values() if not m["docstring"])
    missing_symbol_docs = sum(
        1
        for m in modules_map.values()
        for s in m["symbols"]
        if _symbol_missing_doc(s)
    )

    return {
        "repo": str(repo),
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "summary": {
            "modules": len(modules_map),
            "edges": len(edges),
            "symbols": sum(len(m["symbols"]) for m in modules_map.values()),
            "orphan_modules": len(orphan_modules),
            "orphan_symbols": len(orphan_symbols),
            "missing_docstrings": missing_docs,
            "missing_symbol_docstrings": missing_symbol_docs,
            "parse_errors": len(parse_errors),
        },
        "modules": modules_map,
        "edges": sorted(edges, key=lambda e: (e["source"], e["target"])),
        "external_services": external_services,
        "orphans": {"modules": orphan_modules, "symbols": orphan_symbols},
        "parse_errors": parse_errors,
    }


def build_graph(repo: Path, custom_roots: list[str] | None = None) -> dict[str, Any]:
    """Full repository index across supported languages."""
    repo = repo.resolve()
    ignore_dirs, _ = _load_ignore_config(repo)
    modules_map = {
        path.relative_to(repo).as_posix(): _parse_module(path, path.relative_to(repo).as_posix())
        for path in _iter_source_files(repo, ignore_dirs)
    }
    return _finalize_graph(repo, modules_map, custom_roots)


def sync_graph(repo: Path, graph_path: Path, custom_roots: list[str] | None = None) -> dict[str, Any]:
    """Incrementally update graph.json using mtime_ns/size/sha256 fingerprints."""
    repo = repo.resolve()
    if not graph_path.is_file():
        g = build_graph(repo, custom_roots)
        return {"status": "initialized", "reindexed": g["summary"]["modules"], "removed": 0, "graph": g}

    ignore_dirs, _ = _load_ignore_config(repo)
    old_g = json.loads(graph_path.read_text(encoding="utf-8"))
    old_mods: dict[str, dict[str, Any]] = old_g.get("modules", {})
    current_files = {p.relative_to(repo).as_posix(): p for p in _iter_source_files(repo, ignore_dirs)}

    removed = sorted(set(old_mods.keys()) - set(current_files.keys()))
    new_mods: dict[str, dict[str, Any]] = {}
    reindexed: list[str] = []

    for rel, path in current_files.items():
        prev = old_mods.get(rel)
        if prev is not None:
            st = path.stat()
            if prev.get("mtime_ns") == st.st_mtime_ns and prev.get("size") == st.st_size:
                new_mods[rel] = prev
                continue
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if prev.get("sha256") == digest:
                prev["mtime_ns"] = st.st_mtime_ns
                prev["size"] = st.st_size
                new_mods[rel] = prev
                continue
        new_mods[rel] = _parse_module(path, rel)
        reindexed.append(rel)

    if not reindexed and not removed:
        return {"status": "up_to_date", "reindexed": 0, "removed": 0, "graph": old_g}

    return {
        "status": "updated",
        "reindexed": len(reindexed),
        "removed": len(removed),
        "changed_modules": reindexed,
        "removed_modules": removed,
        "graph": _finalize_graph(repo, new_mods, custom_roots),
    }


def _mermaid_id(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_]", "_", name)


def build_sequence_flow(graph: dict[str, Any], entry: str, depth: int = 3) -> dict[str, Any]:
    """Trace ordered call graph from an entrypoint symbol/module into a UML sequence diagram."""
    modules = graph["modules"]
    start_mod, start_sym = "", None
    for mid, mod in sorted(modules.items()):
        for sym in mod["symbols"]:
            if sym["name"].lower() == entry.lower() or f"{mid}:{sym['name']}".lower() == entry.lower():
                start_mod, start_sym = mid, sym
                break
        if start_sym:
            break
    if not start_sym:
        for mid, mod in sorted(modules.items()):
            if entry.lower() in mid.lower() and mod["symbols"]:
                start_mod = mid
                start_sym = max(mod["symbols"], key=lambda s: len(s.get("calls", [])))
                break
    if not start_sym:
        raise ValueError(f"Entry symbol or module '{entry}' not found")

    # Index symbols by short and full name
    sym_lookup: dict[str, list[tuple[str, dict[str, Any]]]] = {}
    for mid, mod in modules.items():
        for s in mod["symbols"]:
            sym_lookup.setdefault(s["name"], []).append((mid, s))
            sym_lookup.setdefault(s["name"].split(".")[-1], []).append((mid, s))

    steps: list[dict[str, Any]] = []
    participants: list[str] = [start_mod]
    visited: set[tuple[str, str]] = set()

    def _walk(curr_mod: str, curr_sym: dict[str, Any], d: int) -> None:
        if d >= depth:
            return
        visited.add((curr_mod, curr_sym["name"]))
        preferred_mods = set(modules[curr_mod]["imports"]) | {curr_mod}
        for call in curr_sym.get("calls", []):
            cands = sym_lookup.get(call["target"], [])
            if not cands:
                continue
            target_mod, target_sym = next(
                ((m, s) for m, s in cands if m in preferred_mods),
                cands[0],
            )
            if target_mod not in participants:
                participants.append(target_mod)
            is_cycle = (target_mod, target_sym["name"]) in visited
            steps.append({
                "from": curr_mod, "to": target_mod, "caller": curr_sym["name"],
                "callee": target_sym["name"], "line": call["line"],
                "target_lines": f"L{target_sym['start_line']}-L{target_sym['end_line']}",
                "cycle": is_cycle,
            })
            if not is_cycle:
                _walk(target_mod, target_sym, d + 1)

    _walk(start_mod, start_sym, 0)
    mermaid_lines = ["sequenceDiagram"]
    for p in participants:
        mermaid_lines.append(f'  participant {_mermaid_id(p)} as {p}')
    for st in steps:
        msg = f"{st['callee']}() [{st['target_lines']}]"
        if st["cycle"]:
            mermaid_lines.append(f"  Note over {_mermaid_id(st['from'])},{_mermaid_id(st['to'])}: cycle -> {msg}")
        else:
            mermaid_lines.append(f"  {_mermaid_id(st['from'])}->>{_mermaid_id(st['to'])}: {msg}")

    return {"entry": f"{start_mod}:{start_sym['name']}", "participants": participants, "steps": steps, "mermaid": "\n".join(mermaid_lines)}


def discover_flows(graph: dict[str, Any], max_flows: int = 8) -> list[dict[str, Any]]:
    """Auto-discover primary entrypoint flows and build sequence diagrams."""
    flows: list[dict[str, Any]] = []
    for mid, mod in sorted(graph["modules"].items()):
        if not mod["is_root"]:
            continue
        candidates = [s for s in mod["symbols"] if s.get("calls") or s.get("external_calls")]
        for sym in candidates[:2]:
            seq = build_sequence_flow(graph, f"{mid}:{sym['name']}", depth=3)
            if seq["steps"]:
                flows.append(seq)
            if len(flows) >= max_flows:
                return flows
    if not flows:
        for mid, mod in sorted(graph["modules"].items()):
            candidates = [s for s in mod["symbols"] if s.get("external_calls")]
            for sym in candidates[:1]:
                participants = [mid]
                steps: list[dict[str, Any]] = []
                ext_lines = ["sequenceDiagram", f"  participant U as {mid}::{sym['name']}"]
                for ext in sym["external_calls"][:8]:
                    svc = f"{ext['kind'].upper()}:{ext['method']}"
                    if svc not in participants:
                        participants.append(svc)
                    ext_lines.append(f"  U->>+{svc.replace(':', '_')}: {ext['target']}")
                    steps.append({
                        "from": mid,
                        "to": svc,
                        "caller": sym["name"],
                        "callee": ext["target"],
                        "line": ext["line"],
                        "target_lines": f"L{ext['line']}",
                        "cycle": False,
                    })
                flows.append({
                    "entry": f"{mid}:{sym['name']}",
                    "participants": participants,
                    "steps": steps,
                    "mermaid": "\n".join(ext_lines),
                })
                if len(flows) >= max_flows:
                    return flows
    return flows


def render_flows_md(graph: dict[str, Any]) -> str:
    """Render docs/architecture/FLOWS.md with Mermaid sequence diagrams for key entrypoints."""
    flows = discover_flows(graph)
    lines = ["# Runtime Sequence Flows", ""]
    if not flows:
        lines.append("_No multi-step entrypoint call flows detected._")
        return "\n".join(lines) + "\n"
    for f in flows:
        lines.extend([f"## `{f['entry']}`", "", "```mermaid", f["mermaid"], "```", ""])
    return "\n".join(lines)


def render_class_diagram(graph: dict[str, Any], node: str = "") -> str:
    """Render UML Mermaid classDiagram for classes, inheritance, and methods."""
    lines = ["classDiagram"]
    for mid, mod in sorted(graph["modules"].items()):
        if node and node.lower() not in mid.lower():
            continue
        classes = [s for s in mod["symbols"] if s["kind"] == "class"]
        methods = [s for s in mod["symbols"] if s["kind"] == "method"]
        for c in classes:
            cid = _mermaid_id(c["name"])
            lines.append(f"  class {cid} {{")
            for m in methods:
                if m["name"].startswith(f"{c['name']}."):
                    lines.append(f"    +{m['name'].split('.', 1)[1]}()")
            lines.append("  }")
            for base in c.get("bases", []):
                lines.append(f"  {_mermaid_id(base)} <|-- {cid}")
    return "\n".join(lines)


def render_architecture_md(graph: dict[str, Any], max_diagram_edges: int = 40) -> str:
    """Render compact Markdown + Mermaid architecture overview."""
    s = graph["summary"]
    lines = [
        "# Architecture & Code Graph", "",
        f"Generated: `{graph['generated_at']}` | Modules: **{s['modules']}** | Edges: **{s['edges']}** | Symbols: **{s['symbols']}** | Missing Docs: **{s['missing_docstrings']}** | Orphan Modules: **{s['orphan_modules']}**",
        "", "## Dependency Graph", "", "```mermaid", "flowchart LR",
    ]
    for edge in graph["edges"][:max_diagram_edges]:
        lines.append(f'  {_mermaid_id(edge["source"])}["{edge["source"]}"] --> {_mermaid_id(edge["target"])}["{edge["target"]}"]')
    if len(graph["edges"]) > max_diagram_edges:
        lines.append(f"  %% Truncated: showing {max_diagram_edges} of {len(graph['edges'])} edges")
    lines.extend(["```", "", "## Modules Index", "", "| Module | Lang | Role / Summary | Lines | Symbols | In | Out |", "|---|---|---|---:|---:|---:|---:|"])
    for mid in sorted(graph["modules"].keys()):
        m = graph["modules"][mid]
        role = (m["docstring"] or ("Root/Entrypoint" if m["is_root"] else "-")).replace("|", "\\|")
        lines.append(f"| `{mid}` | {m['language']} | {role} | {m['lines']} | {len(m['symbols'])} | {len(m['imported_by'])} | {len(m['imports'])} |")
    lines.extend(["", "## External APIs & Background Services", ""])
    ext_svcs = graph.get("external_services", {})
    if not ext_svcs:
        lines.append("_No external HTTP API or IPC service calls detected._")
    else:
        lines.extend(["| Service / Endpoint | Callers |", "|---|---|"])
        for svc, callers in sorted(ext_svcs.items())[:40]:
            caller_str = ", ".join(f"`{c['module']}:{c['symbol']}`" for c in callers[:4])
            if len(callers) > 4:
                caller_str += f" (+{len(callers) - 4} more)"
            lines.append(f"| `{svc}` | {caller_str} |")
    lines.extend(["", "## Orphan Candidates (Confirm Before Deleting)", ""])
    if not graph["orphans"]["modules"] and not graph["orphans"]["symbols"]:
        lines.append("_No unreferenced orphan modules or functions detected._")
    else:
        for mid in graph["orphans"]["modules"]:
            lines.append(f"- **Module**: `{mid}`")
        for sym in graph["orphans"]["symbols"][:30]:
            lines.append(f"- **Symbol**: `{sym['module']}:{sym['line']}` (`{sym['symbol']}`)")
    return "\n".join(lines) + "\n"


def _resolve_method_links(graph: dict[str, Any], limit: int = 1500) -> list[dict[str, Any]]:
    """Resolve symbol-level call edges across modules for visual linkage rendering."""
    modules = graph["modules"]
    sym_lookup: dict[str, list[tuple[str, str]]] = {}
    for mid, mod in modules.items():
        for s in mod["symbols"]:
            sym_lookup.setdefault(s["name"], []).append((mid, s["name"]))
            sym_lookup.setdefault(s["name"].split(".")[-1], []).append((mid, s["name"]))

    links: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str, str]] = set()
    for src_mod, mod in sorted(modules.items()):
        preferred = set(mod["imports"]) | {src_mod}
        for sym in mod["symbols"]:
            for call in sym.get("calls", []):
                cands = sym_lookup.get(call["target"], [])
                if not cands:
                    continue
                tgt_mod, tgt_sym = next(((m, s) for m, s in cands if m in preferred), cands[0])
                key = (src_mod, sym["name"], tgt_mod, tgt_sym)
                if key not in seen and not (src_mod == tgt_mod and sym["name"] == tgt_sym):
                    seen.add(key)
                    links.append({"fromMod": src_mod, "fromSym": sym["name"], "toMod": tgt_mod, "toSym": tgt_sym, "line": call["line"]})
                    if len(links) >= limit:
                        return links
    return links


def render_explorer_html(graph: dict[str, Any]) -> str:
    """Generate sleek white-theme standalone interactive explorer with Global Cell Map, Auto-Fit UML Sequence & Class tabs."""
    flows = discover_flows(graph, max_flows=25)
    method_links = _resolve_method_links(graph)
    payload = json.dumps({"graph": graph, "flows": flows, "methodLinks": method_links}).replace("</", "<\\/")
    title = html.escape(Path(graph["repo"]).name or "Architecture Explorer")
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>{title} — Architecture & UML Explorer</title>
<style>
  :root {{
    --bg: #ffffff; --panel: #f8fafc; --border: #e2e8f0; --text: #0f172a; --muted: #64748b;
    --accent: #2563eb; --root: #059669; --cls: #4f46e5; --fn: #0284c7; --orphan: #e11d48; --nodoc: #d97706;
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin:0; font-family: Inter, system-ui, -apple-system, sans-serif; background:var(--bg); color:var(--text); display:grid; grid-template-columns: 300px 1fr 310px; grid-template-rows: 54px 1fr; height:100vh; overflow:hidden; }}
  header {{ grid-column: 1 / -1; display:flex; align-items:center; justify-content:space-between; padding:0 16px; border-bottom:1px solid var(--border); background:var(--bg); gap:12px; }}
  .brand {{ display:flex; align-items:center; gap:10px; font-weight:700; font-size:15px; }}
  .legend {{ display:flex; align-items:center; gap:10px; font-size:11px; color:var(--muted); flex-wrap:wrap; }}
  .dot {{ width:9px; height:9px; border-radius:50%; display:inline-block; margin-right:4px; }}
  aside.left {{ border-right:1px solid var(--border); background:var(--panel); padding:12px; overflow:auto; display:flex; flex-direction:column; gap:8px; }}
  aside.right {{ border-left:1px solid var(--border); background:var(--panel); padding:14px; overflow:auto; font-size:13px; }}
  main {{ display:flex; flex-direction:column; overflow:hidden; background:var(--bg); }}
  .toolbar {{ display:flex; align-items:center; justify-content:space-between; padding:8px 14px; border-bottom:1px solid var(--border); background:var(--bg); gap:8px; flex-wrap:wrap; }}
  .tabs, .filters, .zoom-bar {{ display:flex; gap:6px; align-items:center; flex-wrap:wrap; }}
  input, select {{ width:100%; padding:7px 9px; border-radius:6px; border:1px solid var(--border); background:#fff; color:var(--text); font-size:12px; }}
  button.pill {{ border:1px solid var(--border); background:#fff; color:#334155; padding:4px 10px; border-radius:999px; cursor:pointer; font-size:12px; font-weight:500; }}
  button.pill:hover {{ border-color:#94a3b8; }}
  button.pill.active {{ background:var(--accent); border-color:var(--accent); color:#fff; }}
  button.pill.orphan-pill.active {{ background:var(--orphan); border-color:var(--orphan); }}
  .item {{ padding:6px 8px; border-radius:6px; cursor:pointer; border:1px solid transparent; font-size:12px; word-break:break-word; background:#fff; margin-bottom:4px; }}
  .item:hover, .item.selected {{ border-color:var(--accent); background:#eff6ff; }}
  .badge {{ font-size:10px; padding:1px 5px; border-radius:4px; margin-left:4px; font-weight:600; }}
  .b-orphan {{ background:#ffe4e6; color:#be123c; }}
  .b-root {{ background:#d1fae5; color:#047857; }}
  .b-nodoc {{ background:#fef3c7; color:#b45309; }}
  .b-fix {{ background:#fee2e2; color:#991b1b; }}
  .stage-wrap {{ position:relative; flex:1; overflow:hidden; background:#ffffff; cursor:grab; }}
  .stage-wrap:active {{ cursor:grabbing; }}
  svg#stage-svg {{ width:100%; height:100%; display:block; user-select:none; }}
  .card {{ background:#fff; border:1px solid var(--border); border-radius:8px; padding:12px; margin-bottom:10px; }}
  a.link {{ color:var(--accent); cursor:pointer; text-decoration:underline; }}
  .dimmed {{ opacity:0.18; }}
  .node-rect {{ transition: opacity 0.15s; }}
  code {{ background:#f1f5f9; padding:1px 4px; border-radius:4px; font-size:11px; }}
</style>
</head>
<body>
<header>
  <div class="brand">{title} <span id="stats" style="font-weight:400;font-size:12px;color:var(--muted);"></span></div>
  <div class="legend">
    <span><i class="dot" style="background:var(--root)"></i>Root/Entry</span>
    <span><i class="dot" style="background:var(--cls)"></i>Class/Struct</span>
    <span><i class="dot" style="background:var(--fn)"></i>Method/Fn</span>
    <span><i class="dot" style="background:var(--orphan)"></i>Orphan</span>
    <span><i class="dot" style="background:var(--nodoc)"></i>Missing Doc</span>
  </div>
</header>
<aside class="left">
  <input id="search" placeholder="Search file, method, docstring..." />
  <select id="dirFilter"><option value="">All Directories</option></select>
  <div class="filters">
    <button class="pill active" data-filter="all">All</button>
    <button class="pill orphan-pill" data-filter="orphan">All Orphans</button>
    <button class="pill" data-filter="fix">Fix Targets</button>
    <button class="pill" data-filter="root">Roots</button>
    <button class="pill" data-filter="nodoc">Missing Docs</button>
  </div>
  <div id="list" style="overflow:auto;flex:1;"></div>
</aside>
<main>
  <div class="toolbar">
    <div class="tabs">
      <button class="pill active" data-tab="global">Global Map</button>
      <button class="pill" data-tab="seq">Sequence Flows (UML)</button>
      <button class="pill" data-tab="cls">Class Diagram (UML)</button>
    </div>
    <div id="tabExtras" style="min-width:220px;max-width:340px;"></div>
    <div class="zoom-bar">
      <button class="pill" onclick="fitToScreen()">Fit</button>
      <button class="pill" onclick="setZoom(1)">100%</button>
      <button class="pill" onclick="zoomBy(1.25)">+</button>
      <button class="pill" onclick="zoomBy(0.8)">-</button>
      <button class="pill active" id="bgEdgeBtn" onclick="toggleBgEdges()">Bg Edges</button>
      <button class="pill" onclick="relayoutGlobal()">Re-Layout</button>
      <button class="pill" onclick="clearSelection()">Clear Focus</button>
    </div>
  </div>
  <div class="stage-wrap" id="stageWrap">
    <svg id="stage-svg">
      <defs>
        <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#64748b" />
        </marker>
        <marker id="arrow-in" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#2563eb" />
        </marker>
        <marker id="arrow-out" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#059669" />
        </marker>
      </defs>
      <g id="viewport"></g>
    </svg>
  </div>
</main>
<aside class="right" id="inspector">
  <div class="card"><strong>Inspector</strong><p style="color:var(--muted)">Click any file cell or method node on the Global Map to inspect callers, callees, and line ranges without collapsing the graph.</p></div>
</aside>
<script>
const DATA = {payload};
const GRAPH = DATA.graph;
const FLOWS = DATA.flows;
const METHOD_LINKS = DATA.methodLinks;
const ORPHAN_MODS = new Set(GRAPH.orphans.modules);
const ORPHAN_SYMS = new Set(GRAPH.orphans.symbols.map(s => `${{s.module}}::${{s.symbol}}`));

let filterMode = "all", activeTab = "global", dirScope = "", selectedNodeKey = null, flowIdx = 0, showBgEdges = true, customSeqFlow = null;
let panX = 20, panY = 20, zoom = 1, contentW = 1000, contentH = 700;
const classPositions = new Map();

function isTestMod(mid) {{
  const name = mid.split("/").slice(-1)[0].toLowerCase();
  return ("/" + mid).includes("/tests/") || name.startsWith("test_") || name.includes(".test.") || name.includes(".spec.") || name.endsWith("_test.go");
}}
function getTriageFlags(mid) {{
  const m = GRAPH.modules[mid];
  const flags = [];
  if (!m) return flags;
  if (!isTestMod(mid) && (m.lines > 600 || m.symbols.length > 30)) flags.push("Oversized");
  if (!m.is_root && !isTestMod(mid) && m.imported_by.length >= 3 && !m.imported_by.some(isTestMod)) flags.push("Untested Hotspot");
  if (ORPHAN_MODS.has(mid)) flags.push("Orphan");
  return flags;
}}

document.getElementById("stats").textContent = `${{GRAPH.summary.modules}} files • ${{GRAPH.summary.symbols}} methods/symbols • ${{GRAPH.summary.orphan_modules}} orphan files • ${{GRAPH.summary.orphan_symbols}} orphan fns`;

const dirs = Array.from(new Set(Object.keys(GRAPH.modules).map(m => m.includes("/") ? m.split("/")[0] : "(root)"))).sort();
const dirSel = document.getElementById("dirFilter");
dirs.forEach(d => {{ const o = document.createElement("option"); o.value = d; o.textContent = d; dirSel.appendChild(o); }});
dirSel.onchange = () => {{ dirScope = dirSel.value; renderAll(); }};

const isMissingDoc = s => s.doc_status ? s.doc_status === "missing" : (!s.docstring && !s.name.split(".").pop().startsWith("_"));

function modMatchesFilter(id) {{
  const m = GRAPH.modules[id];
  const q = document.getElementById("search").value.trim().toLowerCase();
  if (dirScope) {{
    const top = id.includes("/") ? id.split("/")[0] : "(root)";
    if (top !== dirScope) return false;
  }}
  const hasOrphanSym = m.symbols.some(s => ORPHAN_SYMS.has(`${{id}}::${{s.name}}`));
  if (filterMode === "orphan" && !ORPHAN_MODS.has(id) && !hasOrphanSym) return false;
  if (filterMode === "fix" && getTriageFlags(id).length === 0) return false;
  if (filterMode === "root" && !m.is_root) return false;
  if (filterMode === "nodoc") {{
    const hasMissingSym = m.symbols.some(isMissingDoc);
    if (m.docstring && !hasMissingSym) return false;
  }}
  if (!q) return true;
  return id.toLowerCase().includes(q) || (m.docstring || "").toLowerCase().includes(q) || m.symbols.some(s => s.name.toLowerCase().includes(q));
}}

function renderSidebar() {{
  const ids = Object.keys(GRAPH.modules).sort().filter(modMatchesFilter);
  const listEl = document.getElementById("list");
  let html = "";
  if (filterMode === "orphan") {{
    html += `<div class="card" style="padding:8px;margin-bottom:8px;font-size:11px;border-color:#fecdd3;background:#fff1f2;"><strong>All Orphans:</strong> ${{GRAPH.orphans.modules.length}} files, ${{GRAPH.orphans.symbols.length}} functions</div>`;
  }}
  html += ids.map(id => {{
    const m = GRAPH.modules[id];
    const flags = getTriageFlags(id);
    const isOrph = ORPHAN_MODS.has(id);
    const missingSymCount = m.symbols.filter(isMissingDoc).length;
    const primaryBadge = isOrph ? '<span class="badge b-orphan">orphan</span>' : (flags.length ? `<span class="badge b-fix">${{flags[0]}}</span>` : (m.is_root ? '<span class="badge b-root">root</span>' : ''));
    const docBadge = (!m.docstring || missingSymCount > 0) ? `<span class="badge b-nodoc" title="Missing module or public symbol docstring/comment">no-doc${{missingSymCount ? ` (${{missingSymCount}})` : ""}}</span>` : '';
    const b = primaryBadge + docBadge;
    const sel = selectedNodeKey && selectedNodeKey.split("::")[0] === id ? "selected" : "";
    return `<div class="item ${{sel}}" onclick="focusNode('${{id}}', true)">${{id}}${{b}}</div>`;
  }}).join("");
  listEl.innerHTML = html || "<div style='color:var(--muted);font-size:12px;'>No matches.</div>";
}}

function applyTransform() {{
  document.getElementById("viewport").setAttribute("transform", `translate(${{panX}},${{panY}}) scale(${{zoom}})`);
}}

function fitToScreen() {{
  const wrap = document.getElementById("stageWrap");
  const w = Math.max(wrap.clientWidth, 300), h = Math.max(wrap.clientHeight, 300);
  const scale = Math.min((w - 32) / Math.max(contentW, 1), (h - 32) / Math.max(contentH, 1), 1.35);
  zoom = Math.max(0.08, scale);
  panX = Math.max(16, (w - contentW * zoom) / 2);
  panY = Math.max(16, (h - contentH * zoom) / 2);
  applyTransform();
}}
function setZoom(z) {{ zoom = z; applyTransform(); }}
function zoomBy(f) {{ zoom = Math.min(3.0, Math.max(0.06, zoom * f)); applyTransform(); }}
function centerOnBox(box) {{
  if (!box) return;
  const wrap = document.getElementById("stageWrap");
  const w = Math.max(wrap.clientWidth, 300), h = Math.max(wrap.clientHeight, 300);
  zoom = Math.max(zoom, 0.72);
  panX = w / 2 - (box.x + box.w / 2) * zoom;
  panY = h / 2 - (box.y + box.h / 2) * zoom;
  applyTransform();
}}
function toggleBgEdges() {{
  showBgEdges = !showBgEdges;
  document.getElementById("bgEdgeBtn").classList.toggle("active", showBgEdges);
  renderStage();
}}
function clearSelection() {{ selectedNodeKey = null; customSeqFlow = null; renderStage(); renderInspector(); renderSidebar(); }}
function focusNode(key, shouldCenter = false) {{
  selectedNodeKey = key;
  if (activeTab === "seq") {{
    const [modId, symName] = key.split("::");
    if (GRAPH.modules[modId]) {{
      const existingIdx = FLOWS.findIndex(f => f.entry === `${{modId}}:${{symName || ''}}` || (!symName && f.entry.startsWith(`${{modId}}:`)));
      if (existingIdx >= 0) {{ customSeqFlow = null; flowIdx = existingIdx; }}
      else {{ customSeqFlow = buildDynamicSequence(modId, symName || ""); }}
    }}
  }}
  renderSidebar(); renderStage(); renderInspector();
  if (activeTab === "seq") {{
    fitToScreen();
  }} else if (shouldCenter) {{
    const modId = key.split("::")[0];
    if (activeTab === "global") centerOnBox(floatingPositions.get(modId));
    else if (activeTab === "cls") centerOnBox(classPositions.get(key) || classPositions.get(modId));
  }}
}}

function esc(s) {{ return String(s || "").replace(/[&<>"]/g, c => ({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}}[c])); }}

const floatingPositions = new Map();
function relayoutGlobal() {{ floatingPositions.clear(); renderStage(); fitToScreen(); }}

function computeFloatingLayout(ids) {{
  const CELL_W = 240, NODE_H = 22, NODE_GAP = 4, HDR_H = 30, PAD = 28;
  const idSet = new Set(ids);
  const sizes = new Map();
  const connected = new Set();

  ids.forEach(mid => {{
    const syms = GRAPH.modules[mid].symbols.slice(0, 28);
    const h = HDR_H + Math.max(1, syms.length) * (NODE_H + NODE_GAP) + 12;
    sizes.set(mid, {{ w: CELL_W, h }});
  }});

  const links = [];
  GRAPH.edges.forEach(e => {{
    if (idSet.has(e.source) && idSet.has(e.target)) {{
      links.push([e.source, e.target]);
      connected.add(e.source); connected.add(e.target);
    }}
  }});
  METHOD_LINKS.forEach(l => {{
    if (idSet.has(l.fromMod) && idSet.has(l.toMod) && l.fromMod !== l.toMod) {{
      links.push([l.fromMod, l.toMod]);
      connected.add(l.fromMod); connected.add(l.toMod);
    }}
  }});

  const connIds = ids.filter(id => connected.has(id));
  const isoIds = ids.filter(id => !connected.has(id));

  const cols = Math.max(2, Math.ceil(Math.sqrt(Math.max(connIds.length, 1))));
  const pos = new Map();
  connIds.forEach((id, i) => {{
    const s = sizes.get(id);
    const cached = floatingPositions.get(id);
    pos.set(id, cached ? {{ ...cached, w: s.w, h: s.h }} : {{
      x: 40 + (i % cols) * (CELL_W + 90),
      y: 40 + Math.floor(i / cols) * 220,
      w: s.w, h: s.h,
    }});
  }});

  if (connIds.length > 1) {{
    for (let iter = 0; iter < 45; iter++) {{
      const disp = new Map(connIds.map(id => [id, {{ dx: 0, dy: 0 }}]));
      links.forEach(([a, b]) => {{
        const pa = pos.get(a), pb = pos.get(b);
        if (!pa || !pb) return;
        const cxA = pa.x + pa.w / 2, cyA = pa.y + pa.h / 2;
        const cxB = pb.x + pb.w / 2, cyB = pb.y + pb.h / 2;
        const vx = cxB - cxA, vy = cyB - cyA;
        const dist = Math.hypot(vx, vy) || 1;
        const target = (pa.w + pb.w) / 2 + 70;
        if (dist > target) {{
          const pull = (dist - target) * 0.08;
          const fx = (vx / dist) * pull, fy = (vy / dist) * pull;
          disp.get(a).dx += fx; disp.get(a).dy += fy;
          disp.get(b).dx -= fx; disp.get(b).dy -= fy;
        }}
      }});
      connIds.forEach(id => {{
        if (floatingPositions.has(id)) return;
        const p = pos.get(id), d = disp.get(id);
        p.x += Math.max(-45, Math.min(45, d.dx));
        p.y += Math.max(-45, Math.min(45, d.dy));
      }});
      for (let i = 0; i < connIds.length; i++) {{
        for (let j = i + 1; j < connIds.length; j++) {{
          const pa = pos.get(connIds[i]), pb = pos.get(connIds[j]);
          const ox = (pa.w + pb.w) / 2 + PAD - Math.abs((pa.x + pa.w / 2) - (pb.x + pb.w / 2));
          const oy = (pa.h + pb.h) / 2 + PAD - Math.abs((pa.y + pa.h / 2) - (pb.y + pb.h / 2));
          if (ox > 0 && oy > 0) {{
            if (ox < oy) {{
              const sgn = (pa.x + pa.w / 2) <= (pb.x + pb.w / 2) ? -1 : 1;
              pa.x += sgn * ox * 0.5; pb.x -= sgn * ox * 0.5;
            }} else {{
              const sgn = (pa.y + pa.h / 2) <= (pb.y + pb.h / 2) ? -1 : 1;
              pa.y += sgn * oy * 0.5; pb.y -= sgn * oy * 0.5;
            }}
          }}
        }}
      }}
    }}
  }}

  let minX = Infinity, minY = Infinity, maxClusterX = 40;
  connIds.forEach(id => {{ const p = pos.get(id); minX = Math.min(minX, p.x); minY = Math.min(minY, p.y); }});
  if (connIds.length) {{
    connIds.forEach(id => {{
      const p = pos.get(id);
      if (!floatingPositions.has(id)) {{ p.x = p.x - minX + 30; p.y = p.y - minY + 30; }}
      maxClusterX = Math.max(maxClusterX, p.x + p.w + 70);
    }});
  }}

  const isoCols = Math.max(2, Math.min(4, Math.ceil(Math.sqrt(Math.max(isoIds.length, 1)))));
  let isoY = 30, isoRowMax = 0, isoCol = 0;
  isoIds.forEach(id => {{
    const s = sizes.get(id);
    const cached = floatingPositions.get(id);
    if (cached) {{
      pos.set(id, {{ ...cached, w: s.w, h: s.h }});
    }} else {{
      const x = maxClusterX + isoCol * (CELL_W + PAD);
      pos.set(id, {{ x, y: isoY, w: s.w, h: s.h }});
      isoRowMax = Math.max(isoRowMax, s.h);
      isoCol++;
      if (isoCol >= isoCols) {{ isoCol = 0; isoY += isoRowMax + PAD; isoRowMax = 0; }}
    }}
  }});

  pos.forEach((v, k) => floatingPositions.set(k, v));
  return pos;
}}

function renderGlobalMap() {{
  const ids = Object.keys(GRAPH.modules).sort().filter(modMatchesFilter);
  const NODE_H = 22, NODE_GAP = 4, HDR_H = 30;
  const cellPos = computeFloatingLayout(ids);
  const nodePos = new Map();
  let maxX = 800, maxY = 500;

  ids.forEach(mid => {{
    const cp = cellPos.get(mid);
    maxX = Math.max(maxX, cp.x + cp.w + 40);
    maxY = Math.max(maxY, cp.y + cp.h + 40);
    GRAPH.modules[mid].symbols.slice(0, 28).forEach((s, idx) => {{
      nodePos.set(`${{mid}}::${{s.name}}`, {{ x: cp.x + 8, y: cp.y + HDR_H + idx * (NODE_H + NODE_GAP), w: cp.w - 16, h: NODE_H, sym: s, mod: mid }});
    }});
  }});
  contentW = maxX; contentH = maxY;

  const activeSet = new Set();
  const inEdges = new Set(), outEdges = new Set();
  if (selectedNodeKey) {{
    activeSet.add(selectedNodeKey);
    const selMod = selectedNodeKey.split("::")[0];
    activeSet.add(selMod);
    METHOD_LINKS.forEach((lk, idx) => {{
      const fk = `${{lk.fromMod}}::${{lk.fromSym}}`, tk = `${{lk.toMod}}::${{lk.toSym}}`;
      if (fk === selectedNodeKey || (!selectedNodeKey.includes("::") && lk.fromMod === selMod)) {{
        outEdges.add(idx); activeSet.add(fk); activeSet.add(tk); activeSet.add(lk.fromMod); activeSet.add(lk.toMod);
      }}
      if (tk === selectedNodeKey || (!selectedNodeKey.includes("::") && lk.toMod === selMod)) {{
        inEdges.add(idx); activeSet.add(fk); activeSet.add(tk); activeSet.add(lk.fromMod); activeSet.add(lk.toMod);
      }}
    }});
  }}

  let svg = "";
  ids.forEach(mid => {{
    const m = GRAPH.modules[mid];
    const cp = cellPos.get(mid);
    const isOrphMod = ORPHAN_MODS.has(mid);
    const cellDim = selectedNodeKey && !activeSet.has(mid) ? "dimmed" : "";
    const stroke = isOrphMod ? "#e11d48" : (m.is_root ? "#059669" : "#cbd5e1");
    const dash = isOrphMod ? 'stroke-dasharray="5 3"' : '';
    const hdrFill = isOrphMod ? "#fff1f2" : (m.is_root ? "#ecfdf5" : "#f1f5f9");
    const shortName = mid.split("/").slice(-1)[0];

    svg += `<g class="node-rect ${{cellDim}}" style="cursor:grab" onmousedown="startCellDrag(event,'${{mid}}')" onclick="focusNode('${{mid}}')">`;
    svg += `<rect x="${{cp.x}}" y="${{cp.y}}" width="${{cp.w}}" height="${{cp.h}}" rx="8" fill="#ffffff" stroke="${{stroke}}" stroke-width="1.5" ${{dash}}/>`;
    svg += `<rect x="${{cp.x}}" y="${{cp.y}}" width="${{cp.w}}" height="24" rx="8" fill="${{hdrFill}}"/>`;
    svg += `<text x="${{cp.x+10}}" y="${{cp.y+16}}" font-size="11" font-weight="700" fill="#0f172a">${{esc(shortName)}}</text>`;
    const hasMissingSym = m.symbols.some(isMissingDoc);
    if (!m.docstring || hasMissingSym) svg += `<circle cx="${{cp.x + cp.w - 12}}" cy="${{cp.y + 12}}" r="4" fill="#d97706"><title>${{!m.docstring ? "Missing module docstring/comment" : "Missing tier-1/2 symbol docstring/comment"}}</title></circle>`;
    svg += `</g>`;

    m.symbols.slice(0, 28).forEach(s => {{
      const nk = `${{mid}}::${{s.name}}`;
      const np = nodePos.get(nk);
      const isOrphSym = ORPHAN_SYMS.has(nk);
      const nDim = selectedNodeKey && !activeSet.has(nk) ? "dimmed" : "";
      const fill = isOrphSym ? "#fff1f2" : (s.kind === "class" ? "#eef2ff" : (m.is_root ? "#ecfdf5" : "#f0f9ff"));
      const brd = isOrphSym ? "#e11d48" : (s.kind === "class" ? "#4f46e5" : (m.is_root ? "#059669" : "#0284c7"));
      const sw = selectedNodeKey === nk ? 2.2 : 1;
      svg += `<g class="node-rect ${{nDim}}" style="cursor:pointer" onclick="event.stopPropagation();focusNode('${{nk}}')">`;
      svg += `<rect x="${{np.x}}" y="${{np.y}}" width="${{np.w}}" height="${{np.h}}" rx="5" fill="${{fill}}" stroke="${{brd}}" stroke-width="${{sw}}"/>`;
      svg += `<text x="${{np.x+7}}" y="${{np.y+15}}" font-size="10.5" fill="#0f172a">${{esc(s.name.slice(0, 26))}} <tspan fill="#64748b">L${{s.start_line}}</tspan></text>`;
      if (isMissingDoc(s)) svg += `<circle cx="${{np.x + np.w - 8}}" cy="${{np.y + 11}}" r="3" fill="#d97706"><title>Missing tier-1/2 symbol docstring/comment</title></circle>`;
      svg += `</g>`;
    }});
  }});

  METHOD_LINKS.forEach((lk, idx) => {{
    const fp = nodePos.get(`${{lk.fromMod}}::${{lk.fromSym}}`);
    const tp = nodePos.get(`${{lk.toMod}}::${{lk.toSym}}`);
    if (!fp || !tp) return;
    const isIn = inEdges.has(idx), isOut = outEdges.has(idx);
    if (selectedNodeKey && !isIn && !isOut) return;
    if (!selectedNodeKey && !showBgEdges) return;
    let x1, x2, c1x, c2x;
    const y1 = fp.y + fp.h / 2, y2 = tp.y + tp.h / 2;
    if (fp.x + fp.w <= tp.x) {{
      x1 = fp.x + fp.w; x2 = tp.x;
      const dx = Math.max(30, (x2 - x1) * 0.45);
      c1x = x1 + dx; c2x = x2 - dx;
    }} else if (tp.x + tp.w <= fp.x) {{
      x1 = fp.x; x2 = tp.x + tp.w;
      const dx = Math.max(30, (x1 - x2) * 0.45);
      c1x = x1 - dx; c2x = x2 + dx;
    }} else {{
      x1 = fp.x + fp.w; x2 = tp.x + tp.w;
      const arc = 48;
      c1x = x1 + arc; c2x = x2 + arc;
    }}
    const col = isIn ? "#2563eb" : (isOut ? "#059669" : "#94a3b8");
    const op = selectedNodeKey ? 0.92 : 0.22;
    const sw = selectedNodeKey ? 2 : 1.1;
    const mk = isIn ? "url(#arrow-in)" : (isOut ? "url(#arrow-out)" : "url(#arrow)");
    svg += `<path d="M ${{x1}} ${{y1}} C ${{c1x}} ${{y1}}, ${{c2x}} ${{y2}}, ${{x2}} ${{y2}}" fill="none" stroke="${{col}}" stroke-width="${{sw}}" stroke-opacity="${{op}}" marker-end="${{mk}}"/>`;
  }});

  document.getElementById("viewport").innerHTML = svg;
}}

function buildDynamicSequence(modId, symName) {{
  const m = GRAPH.modules[modId];
  if (!m) return null;
  const startSym = symName || (m.symbols.find(s => (s.external_calls && s.external_calls.length) || METHOD_LINKS.some(l => l.fromMod === modId && l.fromSym === s.name)) || m.symbols[0] || {{}}).name || "";
  const participants = [modId], steps = [], visited = new Set();
  function walk(cm, cs, d) {{
    if (d >= 3 || steps.length >= 35) return;
    visited.add(`${{cm}}::${{cs}}`);
    METHOD_LINKS.filter(l => l.fromMod === cm && (!cs || l.fromSym === cs)).forEach(l => {{
      if (!participants.includes(l.toMod)) participants.push(l.toMod);
      const tgtSym = (GRAPH.modules[l.toMod]?.symbols || []).find(s => s.name === l.toSym);
      const tl = tgtSym ? `L${{tgtSym.start_line}}-L${{tgtSym.end_line}}` : `L${{l.line}}`;
      const cyc = visited.has(`${{l.toMod}}::${{l.toSym}}`);
      steps.push({{ from: cm, to: l.toMod, caller: l.fromSym, callee: l.toSym, line: l.line, target_lines: tl, cycle: cyc }});
      if (!cyc) walk(l.toMod, l.toSym, d + 1);
    }});
    const modObj = GRAPH.modules[cm];
    if (modObj && steps.length < 35) {{
      const syms = cs ? modObj.symbols.filter(s => s.name === cs) : modObj.symbols;
      syms.forEach(s => {{
        (s.external_calls || []).forEach(ext => {{
          if (steps.length >= 35) return;
          const svc = `${{String(ext.kind || 'api').toUpperCase()}}:${{ext.method || 'CALL'}}`;
          if (!participants.includes(svc)) participants.push(svc);
          steps.push({{ from: cm, to: svc, caller: s.name, callee: ext.target, line: ext.line, target_lines: `L${{ext.line}}`, cycle: false }});
        }});
      }});
    }}
  }}
  walk(modId, symName ? startSym : "", 0);
  return {{ entry: `${{modId}}${{symName ? ':' + symName : ''}}`, participants, steps }};
}}

function openSequenceFor(modId, symName) {{
  const existingIdx = FLOWS.findIndex(f => f.entry === `${{modId}}:${{symName}}` || (!symName && f.entry.startsWith(`${{modId}}:`)));
  if (existingIdx >= 0) {{ customSeqFlow = null; flowIdx = existingIdx; }}
  else {{ customSeqFlow = buildDynamicSequence(modId, symName); }}
  activeTab = "seq";
  document.querySelectorAll(".tabs button.pill").forEach(b => b.classList.toggle("active", b.dataset.tab === "seq"));
  renderStage(); fitToScreen();
}}

function renderSequenceTab() {{
  const f = customSeqFlow || FLOWS[Math.min(flowIdx, Math.max(FLOWS.length - 1, 0))];
  if (!f || !f.steps.length) {{
    contentW = 600; contentH = 200;
    document.getElementById("viewport").innerHTML = `<text x="40" y="60" fill="#64748b" font-size="14">No outgoing call steps found for this selection. Pick a flow from the dropdown above.</text>`;
    return;
  }}
  const pPos = Object.fromEntries(f.participants.map((p, i) => [p, 120 + i * 230]));
  contentW = Math.max(700, f.participants.length * 230 + 60);
  contentH = Math.max(320, 110 + f.steps.length * 42);
  let svg = `<rect x="0" y="0" width="${{contentW}}" height="${{contentH}}" fill="#ffffff"/>`;
  f.participants.forEach(p => {{
    const x = pPos[p];
    svg += `<g style="cursor:pointer" onclick="focusNode('${{p}}')"><rect x="${{x-95}}" y="18" width="190" height="32" rx="6" fill="#eff6ff" stroke="#2563eb"/><text x="${{x}}" y="38" text-anchor="middle" fill="#0f172a" font-size="11" font-weight="600">${{esc(p.split("/").slice(-2).join("/"))}}</text></g>`;
    svg += `<line x1="${{x}}" y1="50" x2="${{x}}" y2="${{contentH-20}}" stroke="#cbd5e1" stroke-dasharray="5 4"/>`;
  }});
  f.steps.forEach((st, i) => {{
    const y = 84 + i * 40, x1 = pPos[st.from], x2 = pPos[st.to];
    const col = st.cycle ? "#d97706" : "#059669";
    if (x1 === x2) {{
      svg += `<g style="cursor:pointer" onclick="focusNode('${{st.to}}::${{st.callee}}')"><path d="M ${{x1}} ${{y-8}} C ${{x1+55}} ${{y-8}}, ${{x1+55}} ${{y+12}}, ${{x1}} ${{y+12}}" fill="none" stroke="${{col}}" stroke-width="1.8" marker-end="url(#arrow-out)"/><text x="${{x1+58}}" y="${{y+5}}" fill="#0f172a" font-size="11">${{esc(st.callee)}}() [${{st.target_lines}}]</text></g>`;
    }} else {{
      svg += `<g style="cursor:pointer" onclick="focusNode('${{st.to}}::${{st.callee}}')"><line x1="${{x1}}" y1="${{y}}" x2="${{x2}}" y2="${{y}}" stroke="${{col}}" stroke-width="1.8" marker-end="url(#arrow-out)"/><text x="${{(x1+x2)/2}}" y="${{y-6}}" text-anchor="middle" fill="#0f172a" font-size="11">${{esc(st.callee)}}() [${{st.target_lines}}]</text></g>`;
    }}
  }});
  document.getElementById("viewport").innerHTML = svg;
}}

function renderClassTab() {{
  const ids = Object.keys(GRAPH.modules).sort().filter(modMatchesFilter);
  const cards = [];
  classPositions.clear();
  ids.forEach(mid => {{
    const m = GRAPH.modules[mid];
    const clss = m.symbols.filter(s => s.kind === "class");
    if (clss.length) {{
      clss.forEach(c => {{
        const meths = m.symbols.filter(s => s.kind === "method" && s.name.startsWith(`${{c.name}}.`));
        cards.push({{ mod: mid, key: `${{mid}}::${{c.name}}`, title: c.name, stereotype: "class", bases: c.bases || [], methods: meths }});
      }});
    }} else if (m.symbols.length) {{
      cards.push({{ mod: mid, key: mid, title: mid.split("/").slice(-1)[0], stereotype: "module", bases: [], methods: m.symbols }});
    }}
  }});
  if (!cards.length) {{
    contentW = 600; contentH = 200;
    document.getElementById("viewport").innerHTML = `<text x="40" y="60" fill="#64748b" font-size="14">No classes or module symbols match current filter.</text>`;
    return;
  }}
  const COLS = Math.max(2, Math.min(5, Math.ceil(Math.sqrt(cards.length))));
  const W = 260, GAP = 28;
  const posByName = new Map();
  let rowY = 24, rowMax = 0, col = 0, maxX = 800;
  cards.forEach(item => {{
    const shown = item.methods.slice(0, 24);
    const h = 48 + Math.max(1, shown.length) * 20 + 14;
    const x = 24 + col * (W + GAP), y = rowY;
    const box = {{ x, y, w: W, h, item, shown }};
    posByName.set(item.title, box);
    classPositions.set(item.key, box);
    if (!classPositions.has(item.mod)) classPositions.set(item.mod, box);
    rowMax = Math.max(rowMax, h);
    maxX = Math.max(maxX, x + W + 40);
    col++;
    if (col >= COLS) {{ col = 0; rowY += rowMax + GAP; rowMax = 0; }}
  }});
  contentW = maxX; contentH = rowY + rowMax + 30;
  const selMod = selectedNodeKey ? selectedNodeKey.split("::")[0] : null;
  let svg = "";
  for (const item of cards) {{
    const p = classPositions.get(item.key);
    const isSel = selectedNodeKey && (selectedNodeKey === item.key || selMod === item.mod || selectedNodeKey.startsWith(item.key + "::"));
    const dim = selectedNodeKey && !isSel ? "dimmed" : "";
    const isCls = item.stereotype === "class";
    const brd = isSel ? "#2563eb" : (isCls ? "#4f46e5" : "#0284c7");
    const hdr = isSel ? "#dbeafe" : (isCls ? "#eef2ff" : "#f0f9ff");
    const sw = isSel ? 3 : 1.5;
    svg += `<g class="node-rect ${{dim}}" style="cursor:pointer" onclick="focusNode('${{item.key}}')">`;
    svg += `<rect x="${{p.x}}" y="${{p.y}}" width="${{p.w}}" height="${{p.h}}" rx="8" fill="#fff" stroke="${{brd}}" stroke-width="${{sw}}"/>`;
    svg += `<rect x="${{p.x}}" y="${{p.y}}" width="${{p.w}}" height="36" rx="8" fill="${{hdr}}"/>`;
    svg += `<text x="${{p.x+10}}" y="${{p.y+13}}" font-size="9.5" fill="#64748b">&lt;&lt;${{item.stereotype}}&gt;&gt;</text>`;
    svg += `<text x="${{p.x+10}}" y="${{p.y+28}}" font-size="12" font-weight="700" fill="#0f172a">${{esc(item.title.slice(0, 28))}}</text>`;
    p.shown.forEach((m, i) => {{
      const my = p.y + 52 + i * 20;
      const mlabel = m.name.includes(".") ? m.name.split(".").slice(1).join(".") : m.name;
      svg += `<text x="${{p.x+10}}" y="${{my}}" font-size="11" fill="#1e293b">+ ${{esc(mlabel.slice(0, 24))}}() <tspan fill="#64748b">L${{m.start_line}}</tspan></text>`;
    }});
    svg += `</g>`;
    item.bases.forEach(b => {{
      if (posByName.has(b)) {{
        const bp = posByName.get(b);
        svg += `<line x1="${{p.x+p.w/2}}" y1="${{p.y}}" x2="${{bp.x+bp.w/2}}" y2="${{bp.y+bp.h}}" stroke="#4f46e5" stroke-width="1.4" stroke-dasharray="4 3" marker-end="url(#arrow)"/>`;
      }}
    }});
  }}
  document.getElementById("viewport").innerHTML = svg;
}}

function renderStage() {{
  const extras = document.getElementById("tabExtras");
  if (activeTab === "seq") {{
    const flowSelect = FLOWS.length ? `<select onchange="customSeqFlow=null;flowIdx=Number(this.value);renderStage();fitToScreen()">${{FLOWS.map((f,i)=>`<option value="${{i}}" ${{!customSeqFlow && i===flowIdx?'selected':''}}>${{esc(f.entry)}} (${{f.steps.length}})</option>`).join("")}}</select>` : "";
    const customBadge = customSeqFlow ? `<span style="font-size:11px;color:#2563eb;font-weight:600;margin-left:8px;">Selected: ${{esc(customSeqFlow.entry)}} (${{customSeqFlow.steps.length}} steps)</span>` : "";
    extras.innerHTML = flowSelect + customBadge;
    renderSequenceTab();
  }} else if (activeTab === "cls") {{
    extras.innerHTML = "";
    renderClassTab();
  }} else {{
    extras.innerHTML = "";
    renderGlobalMap();
  }}
}}

function renderInspector() {{
  const el = document.getElementById("inspector");
  if (!selectedNodeKey) {{
    el.innerHTML = `<div class="card"><strong>Global Architecture</strong><p style="color:var(--muted)">Click any file cell or method node to inspect callers, callees, and line ranges. Unrelated nodes dim gently instead of collapsing.</p></div>`;
    return;
  }}
  const [mid, symName] = selectedNodeKey.split("::");
  const m = GRAPH.modules[mid];
  if (!m) return;
  const sym = symName ? m.symbols.find(s => s.name === symName) : null;
  const callers = METHOD_LINKS.filter(l => l.toMod === mid && (!symName || l.toSym === symName));
  const callees = METHOD_LINKS.filter(l => l.fromMod === mid && (!symName || l.fromSym === symName));
  const lnk = (arr, isCaller) => arr.slice(0, 20).map(l => `<div><a class="link" onclick="focusNode('${{isCaller?l.fromMod+'::'+l.fromSym:l.toMod+'::'+l.toSym}}')">${{esc(isCaller?l.fromMod+':'+l.fromSym:l.toMod+':'+l.toSym)}}</a> <span style="color:var(--muted)">L${{l.line}}</span></div>`).join("") || "<span style='color:var(--muted)'>None</span>";
  const flags = getTriageFlags(mid);
  const badgeHtml = flags.map(f => `<span class="badge b-fix">${{f}}</span>`).join(" ") + (m.is_root ? ' <span class="badge b-root">root</span>' : '');
  el.innerHTML = `
    <div class="card">
      <div style="font-size:11px;color:var(--muted)">${{esc(mid)}} ${{badgeHtml}}</div>
      <h3 style="margin:4px 0 8px 0;font-size:15px;">${{esc(sym ? sym.name : mid)}}</h3>
      ${{sym ? `<div><code>L${{sym.start_line}}-L${{sym.end_line}}</code> • ${{sym.kind}}</div>` : `<div>${{m.lines}} lines • ${{m.language}}</div>`}}
      <p>${{esc(sym ? sym.docstring : m.docstring) || (sym && sym.doc_status === "exempt" ? "<em style='color:var(--muted)'>Doc exempt (tier-3: " + esc(sym.doc_exempt_reason || "exempt") + ")</em>" : "<em style='color:var(--muted)'>No docstring</em>")}}</p>
      <button class="pill" onclick="openSequenceFor('${{mid}}','${{sym ? sym.name : ''}}')">View Sequence Flow</button>
    </div>
    <div class="card"><strong>Incoming Callers (${{callers.length}})</strong><div style="margin-top:6px;">${{lnk(callers, true)}}</div></div>
    <div class="card"><strong>Outgoing Calls (${{callees.length}})</strong><div style="margin-top:6px;">${{lnk(callees, false)}}</div></div>`;
}}

function renderAll() {{ renderSidebar(); renderStage(); fitToScreen(); renderInspector(); }}

// Pan, floating cell drag & wheel zoom
const wrap = document.getElementById("stageWrap");
let dragging = false, sx = 0, sy = 0, dragCell = null, cellStart = null;
function startCellDrag(e, mid) {{
  e.stopPropagation();
  const p = floatingPositions.get(mid);
  if (!p) return;
  dragCell = mid;
  cellStart = {{ mx: e.clientX, my: e.clientY, x: p.x, y: p.y }};
}}
wrap.onmousedown = e => {{ if (e.target.closest("g[onclick]")) return; dragging = true; sx = e.clientX - panX; sy = e.clientY - panY; }};
window.onmousemove = e => {{
  if (dragCell && cellStart) {{
    const p = floatingPositions.get(dragCell);
    p.x = cellStart.x + (e.clientX - cellStart.mx) / zoom;
    p.y = cellStart.y + (e.clientY - cellStart.my) / zoom;
    renderStage();
    return;
  }}
  if (!dragging) return;
  panX = e.clientX - sx; panY = e.clientY - sy; applyTransform();
}};
window.onmouseup = () => {{ dragging = false; dragCell = null; cellStart = null; }};
wrap.onwheel = e => {{ e.preventDefault(); const f = e.deltaY < 0 ? 1.12 : 0.89; zoomBy(f); }};

document.querySelectorAll(".filters button.pill").forEach(b => b.onclick = () => {{
  document.querySelectorAll(".filters button.pill").forEach(x => x.classList.remove("active"));
  b.classList.add("active"); filterMode = b.dataset.filter; renderAll();
}});
document.querySelectorAll(".tabs button.pill").forEach(b => b.onclick = () => {{
  document.querySelectorAll(".tabs button.pill").forEach(x => x.classList.remove("active"));
  b.classList.add("active"); activeTab = b.dataset.tab; renderStage(); fitToScreen();
}});
document.getElementById("search").oninput = () => {{ renderSidebar(); renderStage(); fitToScreen(); }};
renderAll();
</script>
</body>
</html>"""


def summarize_graph(graph: dict[str, Any]) -> str:
    """Return a compact <=30-line digest of the architecture graph."""
    s = graph["summary"]
    hubs = sorted(graph["modules"].items(), key=lambda kv: len(kv[1]["imported_by"]), reverse=True)[:5]
    missing_doc_mods = [
        mid for mid, m in sorted(graph["modules"].items())
        if not m["docstring"] or any(_symbol_missing_doc(s) for s in m["symbols"])
    ]
    lines = [
        f"Repo: {graph['repo']}",
        f"Modules: {s['modules']} | Edges: {s['edges']} | Symbols: {s['symbols']} | Missing Docs: {s['missing_docstrings']} mod / {s.get('missing_symbol_docstrings', 0)} sym | Orphans: {s['orphan_modules']}",
        "Top Hubs (most imported):",
        *[f"  - {mid} (in={len(m['imported_by'])}, out={len(m['imports'])}, lines={m['lines']})" for mid, m in hubs],
    ]
    if missing_doc_mods:
        lines.append(f"Missing Docs/Comments ({len(missing_doc_mods)} modules): " + ", ".join(missing_doc_mods[:8]))
    if graph["orphans"]["modules"]:
        lines.append(f"Orphan Modules ({len(graph['orphans']['modules'])}): " + ", ".join(graph["orphans"]["modules"][:8]))
    return "\n".join(lines)


def read_segment(
    repo: Path,
    file_rel: str = "",
    start: int = 1,
    end: int = 1,
    graph: dict[str, Any] | None = None,
    symbol: str = "",
    context: int = 0,
    max_lines: int = 150,
) -> dict[str, Any]:
    """Read a bounded, line-numbered code segment by symbol or direct file line range."""
    if symbol:
        if graph is None:
            raise ValueError("graph is required when querying by --symbol")
        hit = None
        for mid, mod in sorted(graph["modules"].items()):
            if file_rel and file_rel.lower() not in mid.lower():
                continue
            for s in mod["symbols"]:
                if s["name"].lower() == symbol.lower() or s["name"].split(".")[-1].lower() == symbol.lower():
                    hit = (mid, s["start_line"], s["end_line"])
                    break
            if hit:
                break
        if not hit:
            raise ValueError(f"Symbol '{symbol}' not found in graph")
        file_rel, start, end = hit

    target = (repo.resolve() / file_rel).resolve()
    if not target.is_file():
        raise FileNotFoundError(f"File not found: {file_rel}")
    lines = target.read_text(encoding="utf-8", errors="ignore").splitlines()
    s_line = max(1, start - context)
    e_line = min(len(lines), end + context)
    truncated = False
    if e_line - s_line + 1 > max_lines:
        e_line = s_line + max_lines - 1
        truncated = True
    numbered = [f"{ln}: {lines[ln - 1]}" for ln in range(s_line, e_line + 1)]
    return {"file": file_rel, "start_line": s_line, "end_line": e_line, "truncated": truncated, "content": "\n".join(numbered)}


def query_graph(graph: dict[str, Any], symbol: str = "", module: str = "") -> dict[str, Any]:
    matches: list[dict[str, Any]] = []
    for mid, mod in sorted(graph["modules"].items()):
        if module and module.lower() not in mid.lower():
            continue
        if symbol:
            hits = [s for s in mod["symbols"] if symbol.lower() in s["name"].lower()]
            if hits:
                matches.append({"module": mid, "docstring": mod["docstring"], "symbols": hits, "imports": mod["imports"], "imported_by": mod["imported_by"]})
        elif module:
            matches.append({"module": mid, "lines": mod["lines"], "docstring": mod["docstring"], "symbols": mod["symbols"], "imports": mod["imports"], "imported_by": mod["imported_by"]})
    return {"count": len(matches), "matches": matches}


def search_graph(graph: dict[str, Any], term: str) -> dict[str, Any]:
    q = term.lower().strip()
    hits: list[dict[str, Any]] = []
    for mid, mod in sorted(graph["modules"].items()):
        sym_hits = [
            {"name": s["name"], "kind": s["kind"], "start_line": s["start_line"], "end_line": s["end_line"], "docstring": s["docstring"]}
            for s in mod["symbols"] if q in s["name"].lower() or q in s.get("docstring", "").lower()
        ]
        if q in mid.lower() or q in mod.get("docstring", "").lower() or sym_hits:
            hits.append({"module": mid, "docstring": mod["docstring"], "symbols": sym_hits})
    return {"query": term, "count": len(hits), "results": hits}


def traverse_graph(graph: dict[str, Any], node: str, depth: int = 2, direction: str = "both") -> dict[str, Any]:
    modules = graph["modules"]
    start_nodes = [mid for mid in modules if node.lower() in mid.lower()] or [
        mid for mid, mod in modules.items() if any(node.lower() == s["name"].lower() for s in mod["symbols"])
    ]
    if not start_nodes:
        raise ValueError(f"Node or symbol '{node}' not found in graph")
    root = start_nodes[0]
    visited: dict[str, int] = {root: 0}
    sub_edges: set[tuple[str, str]] = set()
    q: deque[tuple[str, int]] = deque([(root, 0)])
    while q:
        curr, d = q.popleft()
        if d >= depth:
            continue
        mod = modules[curr]
        neighbors = []
        if direction in ("out", "both"):
            neighbors.extend((tgt, curr, tgt) for tgt in mod["imports"])
        if direction in ("in", "both"):
            neighbors.extend((src, src, curr) for src in mod["imported_by"])
        for nxt, e_src, e_tgt in neighbors:
            sub_edges.add((e_src, e_tgt))
            if nxt not in visited:
                visited[nxt] = d + 1
                q.append((nxt, d + 1))
    return {
        "root": root, "depth": depth, "direction": direction,
        "nodes": [{"module": k, "distance": v} for k, v in sorted(visited.items(), key=lambda x: (x[1], x[0]))],
        "edges": [{"source": s, "target": t} for s, t in sorted(sub_edges)],
    }


def format_traverse(sub: dict[str, Any], fmt: str) -> str:
    if fmt == "json":
        return json.dumps(sub, indent=2)
    if fmt == "mermaid":
        return "\n".join(["flowchart LR", *[f'  {_mermaid_id(e["source"])}["{e["source"]}"] --> {_mermaid_id(e["target"])}["{e["target"]}"]' for e in sub["edges"]]])
    return "\n".join([f"Traversal from {sub['root']} (depth={sub['depth']}, direction={sub['direction']}):", *[f"{'  ' * n['distance']}- [{n['distance']}] {n['module']}" for n in sub["nodes"]]])


def impact_analysis(graph: dict[str, Any], target: str) -> dict[str, Any]:
    sub = traverse_graph(graph, target, depth=99, direction="in")
    affected = [n["module"] for n in sub["nodes"] if n["module"] != sub["root"]]
    tests = [m for m in affected if "/tests/" in f"/{m}" or Path(m).name.startswith("test_") or ".test." in m]
    return {"target": sub["root"], "affected_count": len(affected), "affected_modules": affected, "affected_tests": tests}


def diff_graphs(old_g: dict[str, Any], new_g: dict[str, Any]) -> dict[str, Any]:
    old_mods, new_mods = set(old_g["modules"].keys()), set(new_g["modules"].keys())
    modified = sorted(
        m for m in (old_mods & new_mods)
        if old_g["modules"][m]["symbols"] != new_g["modules"][m]["symbols"]
        or old_g["modules"][m]["imports"] != new_g["modules"][m]["imports"]
    )
    old_o, new_o = set(old_g["orphans"]["modules"]), set(new_g["orphans"]["modules"])
    return {
        "added_modules": sorted(new_mods - old_mods),
        "removed_modules": sorted(old_mods - new_mods),
        "modified_modules": modified,
        "new_orphan_modules": sorted(new_o - old_o),
        "resolved_orphan_modules": sorted(old_o - new_o),
    }


def _write_or_print(text: str, output: str) -> None:
    if output:
        out = Path(output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        print(f"Wrote {out}")
    else:
        print(text)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Polyglot architecture & UML graph CLI.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    for cmd_name, help_txt in (("build", "Full initial graph build"), ("sync", "Incremental hash-verified sync")):
        p = sub.add_parser(cmd_name, help=help_txt)
        p.add_argument("--repo", default=".")
        p.add_argument("--roots", default="")
        p.add_argument("--output", default="docs/architecture/graph.json")
        p.add_argument("--arch-doc", default="docs/architecture/ARCHITECTURE.md")
        p.add_argument("--flows-doc", default="docs/architecture/FLOWS.md")
        p.add_argument("--html", default="docs/architecture/explorer.html")

    p_sum = sub.add_parser("summary", help="Print compact architecture summary")
    p_sum.add_argument("--graph", default="docs/architecture/graph.json")
    p_sum.add_argument("--output", default="")

    p_rs = sub.add_parser("read-segment", help="Read bounded line-numbered code slice")
    p_rs.add_argument("--repo", default=".")
    p_rs.add_argument("--graph", default="docs/architecture/graph.json")
    p_rs.add_argument("--file", default="")
    p_rs.add_argument("--symbol", default="")
    p_rs.add_argument("--start", type=int, default=1)
    p_rs.add_argument("--end", type=int, default=1)
    p_rs.add_argument("--context", type=int, default=0)
    p_rs.add_argument("--max-lines", type=int, default=150)
    p_rs.add_argument("--output", default="")

    p_seq = sub.add_parser("sequence", help="Generate Mermaid sequenceDiagram from entry")
    p_seq.add_argument("--graph", default="docs/architecture/graph.json")
    p_seq.add_argument("--entry", required=True)
    p_seq.add_argument("--depth", type=int, default=3)
    p_seq.add_argument("--format", choices=("mermaid", "json"), default="mermaid")
    p_seq.add_argument("--output", default="")

    p_fl = sub.add_parser("flows", help="Generate FLOWS.md with auto-discovered sequence diagrams")
    p_fl.add_argument("--graph", default="docs/architecture/graph.json")
    p_fl.add_argument("--output", default="docs/architecture/FLOWS.md")

    p_cd = sub.add_parser("class-diagram", help="Generate Mermaid classDiagram")
    p_cd.add_argument("--graph", default="docs/architecture/graph.json")
    p_cd.add_argument("--node", default="")
    p_cd.add_argument("--output", default="")

    p_q = sub.add_parser("query", help="Query module/symbol line ranges")
    p_q.add_argument("--graph", default="docs/architecture/graph.json")
    p_q.add_argument("--symbol", default="")
    p_q.add_argument("--module", default="")
    p_q.add_argument("--output", default="")

    p_s = sub.add_parser("search", help="Search modules, symbols, docstrings")
    p_s.add_argument("--graph", default="docs/architecture/graph.json")
    p_s.add_argument("--query", required=True)
    p_s.add_argument("--output", default="")

    p_t = sub.add_parser("traverse", help="Traverse dependency neighborhood")
    p_t.add_argument("--graph", default="docs/architecture/graph.json")
    p_t.add_argument("--node", required=True)
    p_t.add_argument("--depth", type=int, default=2)
    p_t.add_argument("--direction", choices=("in", "out", "both"), default="both")
    p_t.add_argument("--format", choices=("tree", "mermaid", "json"), default="tree")
    p_t.add_argument("--output", default="")

    p_i = sub.add_parser("impact", help="Compute upstream blast radius")
    p_i.add_argument("--graph", default="docs/architecture/graph.json")
    p_i.add_argument("--target", required=True)
    p_i.add_argument("--output", default="")

    p_d = sub.add_parser("diff", help="Diff two graph snapshots")
    p_d.add_argument("--old", required=True)
    p_d.add_argument("--new", required=True)
    p_d.add_argument("--output", default="")

    p_o = sub.add_parser("orphans", help="List orphan module and symbol candidates")
    p_o.add_argument("--graph", default="docs/architecture/graph.json")
    p_o.add_argument("--output", default="")

    p_h = sub.add_parser("export-html", help="Export interactive HTML explorer")
    p_h.add_argument("--graph", default="docs/architecture/graph.json")
    p_h.add_argument("--output", default="docs/architecture/explorer.html")

    p_srv = sub.add_parser("serve", help="Serve docs/architecture explorer locally")
    p_srv.add_argument("--dir", default="docs/architecture")
    p_srv.add_argument("--port", type=int, default=8765)

    args = parser.parse_args(argv)
    try:
        if args.cmd in ("build", "sync"):
            roots = [r for r in args.roots.split(",") if r.strip()]
            if args.cmd == "build":
                g = build_graph(Path(args.repo), custom_roots=roots)
                status = {"status": "built", "reindexed": g["summary"]["modules"], "removed": 0}
            else:
                res = sync_graph(Path(args.repo), Path(args.output), custom_roots=roots)
                g = res["graph"]
                status = {k: v for k, v in res.items() if k != "graph"}
                if status["status"] == "up_to_date":
                    print(json.dumps(status, indent=2))
                    return 0
            _write_or_print(json.dumps(g, indent=2), args.output)
            if args.arch_doc:
                _write_or_print(render_architecture_md(g), args.arch_doc)
            if args.flows_doc:
                _write_or_print(render_flows_md(g), args.flows_doc)
            if args.html:
                _write_or_print(render_explorer_html(g), args.html)
            print(json.dumps(status, indent=2))
            return 0

        if args.cmd == "diff":
            old_g = json.loads(Path(args.old).read_text(encoding="utf-8"))
            new_g = json.loads(Path(args.new).read_text(encoding="utf-8"))
            _write_or_print(json.dumps(diff_graphs(old_g, new_g), indent=2), args.output)
            return 0

        if args.cmd == "serve":
            handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(Path(args.dir).resolve()))
            with http.server.ThreadingHTTPServer(("127.0.0.1", args.port), handler) as httpd:
                port = httpd.server_address[1]
                print(f"Serving architecture explorer at http://127.0.0.1:{port}/explorer.html")
                httpd.serve_forever()
            return 0

        if args.cmd == "read-segment":
            g_data = json.loads(Path(args.graph).read_text(encoding="utf-8")) if args.symbol else None
            seg = read_segment(
                Path(args.repo), file_rel=args.file, start=args.start, end=args.end,
                graph=g_data, symbol=args.symbol, context=args.context, max_lines=args.max_lines,
            )
            _write_or_print(json.dumps(seg, indent=2), args.output)
            return 0

        g = json.loads(Path(args.graph).read_text(encoding="utf-8"))
        if args.cmd == "summary":
            _write_or_print(summarize_graph(g), args.output)
        elif args.cmd == "sequence":
            seq = build_sequence_flow(g, args.entry, depth=args.depth)
            _write_or_print(seq["mermaid"] if args.format == "mermaid" else json.dumps(seq, indent=2), args.output)
        elif args.cmd == "flows":
            _write_or_print(render_flows_md(g), args.output)
        elif args.cmd == "class-diagram":
            _write_or_print(render_class_diagram(g, node=args.node), args.output)
        elif args.cmd == "query":
            _write_or_print(json.dumps(query_graph(g, symbol=args.symbol, module=args.module), indent=2), args.output)
        elif args.cmd == "search":
            _write_or_print(json.dumps(search_graph(g, args.query), indent=2), args.output)
        elif args.cmd == "traverse":
            sub_g = traverse_graph(g, args.node, depth=args.depth, direction=args.direction)
            _write_or_print(format_traverse(sub_g, args.format), args.output)
        elif args.cmd == "impact":
            _write_or_print(json.dumps(impact_analysis(g, args.target), indent=2), args.output)
        elif args.cmd == "orphans":
            _write_or_print(json.dumps(g["orphans"], indent=2), args.output)
        elif args.cmd == "export-html":
            _write_or_print(render_explorer_html(g), args.output)
        return 0
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
