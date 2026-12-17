from pathlib import Path

from pystellation.analyser import PythonSourceAnalyser
from pystellation.network import connection_network, file_network


def make_project(tmp_path: Path) -> Path:
    (tmp_path / "main.py").write_text(
        "from service import run\n\ndef main():\n    return run()\n",
        encoding="utf-8",
    )
    (tmp_path / "service.py").write_text(
        "class Worker:\n    def work(self):\n        return helper()\n\ndef helper():\n    return 1\n\ndef run():\n    return helper()\n",
        encoding="utf-8",
    )
    return tmp_path


def test_analysis_builds_files_symbols_and_edges(tmp_path):
    network = PythonSourceAnalyser().analyse(make_project(tmp_path))
    kinds = {n.kind for n in network.nodes.values()}
    assert {"file", "class", "function", "method"} <= kinds
    assert any(e.kind == "imports" for e in network.edges)
    assert any(e.kind == "contains" for e in network.edges)
    assert any(e.kind == "calls" for e in network.edges)


def test_file_network_only_has_file_import_nodes(tmp_path):
    source = PythonSourceAnalyser().analyse(make_project(tmp_path))
    network = file_network(source)
    assert network.nodes
    assert all(n.kind in {"file", "external"} for n in network.nodes.values())
    assert all(e.kind == "imports" for e in network.edges)


def test_connection_network_contains_symbols(tmp_path):
    source = PythonSourceAnalyser().analyse(make_project(tmp_path))
    network = connection_network(source)
    assert any(n.kind == "class" for n in network.nodes.values())
    assert any(n.kind == "method" for n in network.nodes.values())
    assert all(e.kind in {"contains", "calls", "inherits"} for e in network.edges)


def test_src_layout_module_names_do_not_include_src(tmp_path):
    package = tmp_path / "src" / "demo"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("from .worker import run\n", encoding="utf-8")
    (package / "worker.py").write_text("def run():\n    return 1\n", encoding="utf-8")
    network = PythonSourceAnalyser().analyse(tmp_path)
    worker = next(n for n in network.nodes.values() if n.path == "src/demo/worker.py")
    assert worker.qualname == "demo.worker"
    assert any(e.kind == "imports" and network.nodes[e.target].path == "src/demo/worker.py" for e in network.edges if e.source in network.nodes)
