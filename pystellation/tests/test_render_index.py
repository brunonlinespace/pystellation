from pathlib import Path

from pystellation.model import Edge, Node, SourceNetwork
from pystellation.render_index import build_render_index


def test_render_index_builds_degree_neighbour_and_metadata_lookups():
    network = SourceNetwork("demo", Path("."))
    network.nodes = {
        "a": Node("a", "a.py", "file", metadata=(("entry_primary", "yes"),)),
        "b": Node("b", "b.py", "file"),
        "c": Node("c", "work", "function"),
    }
    network.edges = [
        Edge("a", "b", "imports"),
        Edge("a", "c", "contains"),
        Edge("c", "b", "calls"),
    ]

    index = build_render_index(network)

    assert index.degrees == {"a": 2, "b": 2, "c": 2}
    assert index.neighbours["a"] == {"b", "c"}
    assert index.neighbours["b"] == {"a", "c"}
    assert index.metadata["a"]["entry_primary"] == "yes"
