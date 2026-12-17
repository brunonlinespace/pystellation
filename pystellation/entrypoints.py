from __future__ import annotations

import ast
import tomllib
from pathlib import Path


ENTRY_FILENAMES = {
    '__main__.py': (90, 'package __main__'),
    'main.py': (70, 'main.py'),
    'app.py': (60, 'app.py'),
    'run.py': (55, 'run.py'),
}


def script_targets(root: Path) -> dict[str, list[str]]:
    """Return module -> script names declared by common pyproject script tables."""
    pyproject = root / 'pyproject.toml'
    if not pyproject.is_file():
        return {}
    try:
        data = tomllib.loads(pyproject.read_text(encoding='utf-8'))
    except (OSError, UnicodeError, tomllib.TOMLDecodeError):
        return {}
    result: dict[str, list[str]] = {}
    project_scripts = data.get('project', {}).get('scripts', {})
    if isinstance(project_scripts, dict):
        for name, target in project_scripts.items():
            if isinstance(target, str):
                _add_script(result, str(name), target)
    poetry_scripts = data.get('tool', {}).get('poetry', {}).get('scripts', {})
    if isinstance(poetry_scripts, dict):
        for name, target in poetry_scripts.items():
            if isinstance(target, str):
                _add_script(result, str(name), target)
            elif isinstance(target, dict) and isinstance(target.get('callable'), str):
                _add_script(result, str(name), target['callable'])
    return result


def _add_script(result: dict[str, list[str]], name: str, target: str) -> None:
    module = target.split(':', 1)[0].strip()
    if module:
        result.setdefault(module, []).append(name)


def entry_evidence(path: Path, module_name: str, tree: ast.Module | None, scripts: dict[str, list[str]]) -> tuple[int, list[str]]:
    score = 0
    reasons: list[str] = []
    names = scripts.get(module_name, [])
    if names:
        score = max(score, 100)
        reasons.append('console script: ' + ', '.join(sorted(names)))
    filename = path.name.lower()
    if filename in ENTRY_FILENAMES:
        value, reason = ENTRY_FILENAMES[filename]
        score = max(score, value)
        reasons.append(reason)
    if tree is not None and has_main_guard(tree):
        score = max(score, 80)
        reasons.append('__main__ guard')
    return score, reasons


def has_main_guard(tree: ast.Module) -> bool:
    for stmt in tree.body:
        if not isinstance(stmt, ast.If):
            continue
        test = stmt.test
        if not isinstance(test, ast.Compare) or len(test.ops) != 1 or not isinstance(test.ops[0], ast.Eq):
            continue
        if len(test.comparators) != 1:
            continue
        left, right = test.left, test.comparators[0]
        if _is_name_dunder(left) and _is_main_literal(right):
            return True
        if _is_name_dunder(right) and _is_main_literal(left):
            return True
    return False


def _is_name_dunder(node: ast.AST) -> bool:
    return isinstance(node, ast.Name) and node.id == '__name__'


def _is_main_literal(node: ast.AST) -> bool:
    return isinstance(node, ast.Constant) and node.value == '__main__'
