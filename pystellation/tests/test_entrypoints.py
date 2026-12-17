import ast
from pathlib import Path

from pystellation.analyser import PythonSourceAnalyser
from pystellation.entrypoints import has_main_guard, script_targets


def test_main_guard_detection():
    tree = ast.parse('if __name__ == "__main__":\n    main()\n')
    assert has_main_guard(tree)


def test_pyproject_script_is_primary_entry(tmp_path: Path):
    package = tmp_path / 'src' / 'demo'
    package.mkdir(parents=True)
    (package / '__init__.py').write_text('', encoding='utf-8')
    (package / 'cli.py').write_text('def main():\n    return 0\n', encoding='utf-8')
    (tmp_path / 'main.py').write_text('print("fallback")\n', encoding='utf-8')
    (tmp_path / 'pyproject.toml').write_text('[project.scripts]\ndemo = "demo.cli:main"\n', encoding='utf-8')
    network = PythonSourceAnalyser().analyse(tmp_path)
    cli = next(n for n in network.nodes.values() if n.path == 'src/demo/cli.py')
    fallback = next(n for n in network.nodes.values() if n.path == 'main.py')
    assert cli.meta().get('entry_primary') == 'yes'
    assert 'console script: demo' in cli.meta().get('entry_reason', '')
    assert fallback.meta().get('entry_primary') != 'yes'


def test_tied_main_guards_remain_ambiguous(tmp_path: Path):
    code = 'if __name__ == "__main__":\n    print("x")\n'
    (tmp_path / 'one.py').write_text(code, encoding='utf-8')
    (tmp_path / 'two.py').write_text(code, encoding='utf-8')
    network = PythonSourceAnalyser().analyse(tmp_path)
    primaries = [n for n in network.nodes.values() if n.kind == 'file' and n.meta().get('entry_primary') == 'yes']
    assert {n.path for n in primaries} == {'one.py', 'two.py'}
