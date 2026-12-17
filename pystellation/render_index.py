from __future__ import annotations

from dataclasses import dataclass

from .model import SourceNetwork


@dataclass(slots=True)
class GraphRenderIndex:
    degrees: dict[str, int]
    neighbours: dict[str, set[str]]
    metadata: dict[str, dict[str, str]]


def build_render_index(network: SourceNetwork) -> GraphRenderIndex:
    """Build O(1) renderer lookups in one O(nodes + edges) pass."""
    degrees = {node_id: 0 for node_id in network.nodes}
    neighbours = {node_id: set() for node_id in network.nodes}
    for edge in network.edges:
        if edge.source in degrees:
            degrees[edge.source] += 1
            neighbours[edge.source].add(edge.target)
        if edge.target in degrees:
            degrees[edge.target] += 1
            neighbours[edge.target].add(edge.source)
    metadata = {node_id: dict(node.metadata) for node_id, node in network.nodes.items()}
    return GraphRenderIndex(degrees, neighbours, metadata)
