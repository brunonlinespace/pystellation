from pathlib import Path

from pystellation.model import Edge, Node, SourceNetwork
from pystellation.network import (
    connection_network,
    file_network,
    flow_network,
    focus_network,
    primary_entry_node,
)


def make_network() -> SourceNetwork:
    net = SourceNetwork("demo", Path("."))
    net.add_node(Node("file:main", "main.py", "file", "main.py", metadata=(("entry_primary", "yes"), ("entry_score", "100"))))
    net.add_node(Node("file:service", "service.py", "file", "service.py"))
    net.add_node(Node("fn:main", "main", "function", "main.py", 3))
    net.add_node(Node("fn:run", "run", "function", "service.py", 3))
    net.add_node(Node("fn:helper", "helper", "function", "service.py", 7))
    net.add_node(Node("external:json", "json", "external", external=True))
    net.add_node(Node("unresolved:hook", "hook", "unresolved", unresolved=True))
    net.add_edge(Edge("file:main", "file:service", "imports"))
    net.add_edge(Edge("file:main", "external:json", "imports"))
    net.add_edge(Edge("file:main", "fn:main", "contains"))
    net.add_edge(Edge("file:service", "fn:run", "contains"))
    net.add_edge(Edge("file:service", "fn:helper", "contains"))
    net.add_edge(Edge("fn:main", "fn:run", "calls"))
    net.add_edge(Edge("fn:run", "fn:helper", "calls"))
    net.add_edge(Edge("fn:run", "unresolved:hook", "calls", resolved=False))
    return net


def test_files_mode_respects_relationship_type_filter():
    net = make_network()
    assert len(file_network(net).edges) == 2
    assert not file_network(net, {"calls"}).edges


def test_connections_mode_respects_relationship_type_filter():
    net = make_network()
    calls = connection_network(net, {"calls"})
    assert calls.edges
    assert all(edge.kind == "calls" for edge in calls.edges)


def test_focus_mode_depth_and_direction():
    net = make_network()
    focus = focus_network(net, "fn:run", direction="outgoing", depth=1, relationship_kinds={"calls"})
    assert set(focus.nodes) == {"fn:run", "fn:helper", "unresolved:hook"}
    incoming = focus_network(net, "fn:run", direction="incoming", depth=1, relationship_kinds={"calls"})
    assert set(incoming.nodes) == {"fn:run", "fn:main"}


def test_focus_mode_all_depth_reaches_chain():
    net = make_network()
    focus = focus_network(net, "fn:main", direction="outgoing", depth=None, relationship_kinds={"calls"})
    assert {"fn:main", "fn:run", "fn:helper", "unresolved:hook"} <= set(focus.nodes)


def test_flow_mode_uses_reachability_and_filtering():
    net = make_network()
    flow = flow_network(net, "file:main", direction="outgoing", depth=2, relationship_kinds={"imports", "contains"})
    assert "file:service" in flow.nodes
    assert "fn:main" in flow.nodes
    assert "fn:run" in flow.nodes
    assert "fn:helper" in flow.nodes
    assert "fn:run" not in focus_network(net, "file:main", direction="outgoing", depth=1, relationship_kinds={"contains"}).nodes


def test_primary_entry_node_prefers_primary_marker():
    assert primary_entry_node(make_network()) == "file:main"
