from pathlib import Path

from pystellation.analyser import PythonSourceAnalyser
from pystellation.project_tree import build_project_tree


def test_project_tree_uses_same_nodes_and_contains_hierarchy(tmp_path: Path):
    (tmp_path / 'main.py').write_text(
        'class App:\n    def run(self):\n        return helper()\n\ndef helper():\n    return 1\n',
        encoding='utf-8',
    )
    source = PythonSourceAnalyser().analyse(tmp_path)
    roots = build_project_tree(source)
    assert len(roots) == 1
    file_entry = roots[0]
    assert file_entry.label == 'main.py'
    assert file_entry.entry
    labels = [child.label for child in file_entry.children]
    assert labels == ['App', 'helper']
    app = next(child for child in file_entry.children if child.label == 'App')
    assert [child.label for child in app.children] == ['run']
    all_ids = {file_entry.node_id, *(child.node_id for child in file_entry.children), *(child.node_id for child in app.children)}
    assert all(node_id in source.nodes for node_id in all_ids)
