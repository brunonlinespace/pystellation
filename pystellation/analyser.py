from __future__ import annotations

import ast
import tokenize
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

from .entrypoints import entry_evidence, script_targets
from .model import Edge, Node, SourceNetwork


@dataclass(slots=True)
class SymbolRecord:
    node_id: str
    file_id: str
    qualname: str
    kind: str
    lineno: int
    ast_node: ast.AST


class PythonSourceAnalyser:
    """Static-only Python source analyser. Target code is never imported or executed."""

    def analyse(self, root: Path) -> SourceNetwork:
        root = root.resolve()
        network = SourceNetwork(project_name=root.name, root=root)
        files = sorted(p for p in root.rglob("*.py") if self._wanted(p, root))
        module_by_path: dict[Path, str] = {}
        module_by_name: dict[str, str] = {}
        trees: dict[Path, ast.Module] = {}
        symbols: dict[str, SymbolRecord] = {}
        simple_symbols: dict[str, list[str]] = {}
        scripts = script_targets(root)
        entry_candidates: dict[str, tuple[int, list[str]]] = {}

        for path in files:
            rel = path.relative_to(root)
            module_name = self._module_name(rel)
            file_id = f"file:{rel.as_posix()}"
            tree: ast.Module | None = None
            try:
                with tokenize.open(path) as handle:
                    text = handle.read()
                tree = ast.parse(text, filename=str(path))
                trees[path] = tree
            except (OSError, SyntaxError, UnicodeError) as exc:
                network.warnings.append(f"{rel}: {exc}")
            score, reasons = entry_evidence(path, module_name, tree, scripts)
            entry_candidates[file_id] = (score, reasons)
            metadata = (("entry_score", str(score)), ("entry_reason", "; ".join(reasons))) if score else ()
            node = Node(file_id, rel.as_posix(), "file", rel.as_posix(), qualname=module_name, metadata=metadata)
            network.add_node(node)
            module_by_path[path] = file_id
            module_by_name[module_name] = file_id
            if tree is not None:
                self._collect_symbols(tree, rel, module_name, file_id, network, symbols, simple_symbols)

        self._mark_primary_entries(network, entry_candidates)

        for path, tree in trees.items():
            rel = path.relative_to(root)
            file_id = module_by_path[path]
            module_name = self._module_name(rel)
            self._collect_imports(tree, module_name, file_id, module_by_name, network)
            self._collect_relationships(
                tree, rel, module_name, file_id, network, symbols, simple_symbols
            )
        return network


    @staticmethod
    def _mark_primary_entries(network: SourceNetwork, candidates: dict[str, tuple[int, list[str]]]) -> None:
        best = max((score for score, _ in candidates.values()), default=0)
        if best <= 0:
            return
        for node_id, (score, reasons) in candidates.items():
            if score != best or node_id not in network.nodes:
                continue
            node = network.nodes[node_id]
            meta = dict(node.metadata)
            meta["entry_primary"] = "yes"
            meta["entry_score"] = str(score)
            if reasons:
                meta["entry_reason"] = "; ".join(reasons)
            network.nodes[node_id] = Node(
                node.id, node.label, node.kind, node.path, node.line, node.qualname,
                node.external, node.unresolved, tuple(meta.items())
            )

    @staticmethod
    def _wanted(path: Path, root: Path) -> bool:
        try:
            rel = path.relative_to(root)
        except ValueError:
            return False
        blocked = {".git", ".hg", ".svn", "__pycache__", ".venv", "venv", "build", "dist"}
        return not any(part in blocked or part.endswith(".egg-info") for part in rel.parts)

    @staticmethod
    def _module_name(rel: Path) -> str:
        parts = list(rel.with_suffix("").parts)
        # Treat the conventional repository-level src/ directory as a source root.
        if parts and parts[0] == "src":
            parts.pop(0)
        if parts and parts[-1] == "__init__":
            parts.pop()
        return ".".join(parts) or rel.parent.name or rel.stem

    def _collect_symbols(
        self,
        tree: ast.Module,
        rel: Path,
        module_name: str,
        file_id: str,
        network: SourceNetwork,
        symbols: dict[str, SymbolRecord],
        simple_symbols: dict[str, list[str]],
    ) -> None:
        stack: list[tuple[str, str]] = []

        def walk(body: list[ast.stmt]) -> None:
            for stmt in body:
                if isinstance(stmt, ast.ClassDef):
                    qual = ".".join([module_name, *(name for name, _ in stack), stmt.name])
                    nid = f"class:{qual}"
                    parent = stack[-1][1] if stack else file_id
                    network.add_node(Node(nid, stmt.name, "class", rel.as_posix(), stmt.lineno, qual))
                    network.add_edge(Edge(parent, nid, "contains"))
                    symbols[qual] = SymbolRecord(nid, file_id, qual, "class", stmt.lineno, stmt)
                    simple_symbols.setdefault(stmt.name, []).append(nid)
                    stack.append((stmt.name, nid))
                    walk(stmt.body)
                    stack.pop()
                elif isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    parent_kind = network.nodes[stack[-1][1]].kind if stack else "file"
                    kind = "method" if parent_kind == "class" else "function"
                    qual = ".".join([module_name, *(name for name, _ in stack), stmt.name])
                    nid = f"{kind}:{qual}"
                    parent = stack[-1][1] if stack else file_id
                    network.add_node(Node(nid, stmt.name, kind, rel.as_posix(), stmt.lineno, qual))
                    network.add_edge(Edge(parent, nid, "contains"))
                    symbols[qual] = SymbolRecord(nid, file_id, qual, kind, stmt.lineno, stmt)
                    simple_symbols.setdefault(stmt.name, []).append(nid)
                    stack.append((stmt.name, nid))
                    walk(stmt.body)
                    stack.pop()

        walk(tree.body)

    def _collect_imports(
        self,
        tree: ast.Module,
        module_name: str,
        file_id: str,
        module_by_name: dict[str, str],
        network: SourceNetwork,
    ) -> None:
        package = module_name.split(".")[:-1]
        if module_name and module_name in module_by_name and network.nodes[file_id].label.endswith("__init__.py"):
            package = module_name.split(".")

        for node in ast.walk(tree):
            targets: list[str] = []
            if isinstance(node, ast.Import):
                targets.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                base = node.module or ""
                if node.level:
                    up = max(0, node.level - 1)
                    prefix = package[: len(package) - up] if up else package
                    full = ".".join([*prefix, base] if base else prefix)
                else:
                    full = base
                if full:
                    targets.append(full)
            for target in targets:
                local = self._nearest_module(target, module_by_name)
                if local:
                    network.add_edge(Edge(file_id, local, "imports"))
                else:
                    top = target.split(".")[0]
                    ext_id = f"external-module:{top}"
                    network.add_node(Node(ext_id, top, "external", qualname=top, external=True))
                    network.add_edge(Edge(file_id, ext_id, "imports"))

    @staticmethod
    def _nearest_module(name: str, module_by_name: dict[str, str]) -> str | None:
        candidate = name
        while candidate:
            if candidate in module_by_name:
                return module_by_name[candidate]
            candidate = candidate.rpartition(".")[0]
        return None

    def _collect_relationships(
        self,
        tree: ast.Module,
        rel: Path,
        module_name: str,
        file_id: str,
        network: SourceNetwork,
        symbols: dict[str, SymbolRecord],
        simple_symbols: dict[str, list[str]],
    ) -> None:
        for qual, record in list(symbols.items()):
            if record.file_id != file_id:
                continue
            node = record.ast_node
            if isinstance(node, ast.ClassDef):
                for base in node.bases:
                    name = self._expr_name(base)
                    if not name:
                        continue
                    target = self._resolve_symbol(name, module_name, simple_symbols, network)
                    if target:
                        network.add_edge(Edge(record.node_id, target, "inherits"))
                    else:
                        ext_id = f"unresolved-class:{name}"
                        network.add_node(Node(ext_id, name, "unresolved", unresolved=True))
                        network.add_edge(Edge(record.node_id, ext_id, "inherits", resolved=False))
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for call in (n for n in ast.walk(node) if isinstance(n, ast.Call)):
                    name = self._expr_name(call.func)
                    if not name:
                        continue
                    target = self._resolve_call_target(name, qual, module_name, simple_symbols, network)
                    if target:
                        network.add_edge(Edge(record.node_id, target, "calls"))
                    else:
                        leaf = name.split(".")[-1]
                        unresolved_id = f"unresolved-call:{record.node_id}:{leaf}"
                        network.add_node(Node(unresolved_id, leaf, "unresolved", rel.as_posix(), getattr(call, "lineno", None), unresolved=True))
                        network.add_edge(Edge(record.node_id, unresolved_id, "calls", resolved=False))

    @staticmethod
    def _expr_name(node: ast.AST) -> str:
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Attribute):
            left = PythonSourceAnalyser._expr_name(node.value)
            return f"{left}.{node.attr}" if left else node.attr
        return ""

    @staticmethod
    def _resolve_symbol(name: str, module_name: str, simple_symbols: dict[str, list[str]], network: SourceNetwork) -> str | None:
        leaf = name.split(".")[-1]
        candidates = simple_symbols.get(leaf, [])
        local = [nid for nid in candidates if network.nodes[nid].qualname.startswith(module_name + ".")]
        if len(local) == 1:
            return local[0]
        if len(candidates) == 1:
            return candidates[0]
        return None

    def _resolve_call_target(
        self,
        name: str,
        caller_qual: str,
        module_name: str,
        simple_symbols: dict[str, list[str]],
        network: SourceNetwork,
    ) -> str | None:
        leaf = name.split(".")[-1]
        candidates = simple_symbols.get(leaf, [])
        if not candidates:
            return None
        # Prefer a sibling/member in the same class, then same module. Never guess globally.
        owner = caller_qual.rpartition(".")[0]
        member = [nid for nid in candidates if network.nodes[nid].qualname.rpartition(".")[0] == owner]
        if len(member) == 1:
            return member[0]
        local = [nid for nid in candidates if network.nodes[nid].qualname.startswith(module_name + ".")]
        if len(local) == 1:
            return local[0]
        if len(candidates) == 1 and name == leaf:
            return candidates[0]
        return None
