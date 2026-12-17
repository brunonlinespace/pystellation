from pathlib import Path

from pystellation.layout3d import ForceLayout3D
from pystellation.model import Edge, Node, SourceNetwork


def sample_network():
    net = SourceNetwork("sample", Path("."))
    for i in range(6):
        net.add_node(Node(f"n{i}", f"n{i}", "file"))
    for i in range(5):
        net.add_edge(Edge(f"n{i}", f"n{i+1}", "imports"))
    return net


def test_layout_is_3d_and_deterministic():
    net = sample_network()
    a = ForceLayout3D().compute(net, iterations=25)
    b = ForceLayout3D().compute(net, iterations=25)
    assert a.keys() == b.keys()
    for key in a:
        assert (a[key].x, a[key].y, a[key].z) == (b[key].x, b[key].y, b[key].z)
    assert len({round(v.z, 3) for v in a.values()}) > 1


def test_layout_recentres_cloud():
    pos = ForceLayout3D().compute(sample_network(), iterations=20)
    assert abs(sum(v.x for v in pos.values()) / len(pos)) < 1e-9
    assert abs(sum(v.y for v in pos.values()) / len(pos)) < 1e-9
    assert abs(sum(v.z for v in pos.values()) / len(pos)) < 1e-9
