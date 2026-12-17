from pathlib import Path

from pystellation.model import Edge, Node, SourceNetwork


def test_neighbours_and_degree():
    net = SourceNetwork("x", Path("."))
    net.add_node(Node("a", "a", "file"))
    net.add_node(Node("b", "b", "file"))
    net.add_node(Node("c", "c", "file"))
    net.add_edge(Edge("a", "b", "imports"))
    net.add_edge(Edge("a", "c", "imports"))
    assert net.neighbours("a") == {"b", "c"}
    assert net.degree("a") == 2
