from __future__ import annotations

from collections import deque
from collections.abc import Iterable

from .model import Edge, SourceNetwork

RELATIONSHIP_KINDS = frozenset({"imports", "contains", "calls", "inherits"})
DIRECTIONS = frozenset({"incoming", "outgoing", "both"})


def file_network(source: SourceNetwork, relationship_kinds: Iterable[str] | None = None) -> SourceNetwork:
    """Return the file/import view, keeping local files and external modules."""
    allowed = _normalise_kinds(relationship_kinds)
    keep = {nid for nid, n in source.nodes.items() if n.kind in {"file", "external"}}
    result = SourceNetwork(source.project_name, source.root, warnings=list(source.warnings))
    result.nodes = {nid: n for nid, n in source.nodes.items() if nid in keep}
    result.edges = [
        e for e in source.edges
        if e.kind == "imports" and e.kind in allowed and e.source in keep and e.target in keep
    ]
    return result


def connection_network(source: SourceNetwork, relationship_kinds: Iterable[str] | None = None) -> SourceNetwork:
    """Return the symbol/source-connection view."""
    allowed = _normalise_kinds(relationship_kinds)
    keep_kinds = {"file", "class", "function", "method", "unresolved"}
    keep = {nid for nid, n in source.nodes.items() if n.kind in keep_kinds}
    result = SourceNetwork(source.project_name, source.root, warnings=list(source.warnings))
    result.nodes = {nid: n for nid, n in source.nodes.items() if nid in keep}
    result.edges = [
        e for e in source.edges
        if e.kind in {"contains", "calls", "inherits"}
        and e.kind in allowed
        and e.source in keep
        and e.target in keep
    ]
    return result


def focus_network(
    source: SourceNetwork,
    anchor_id: str,
    *,
    direction: str = "both",
    depth: int | None = 1,
    relationship_kinds: Iterable[str] | None = None,
) -> SourceNetwork:
    """Return a neighbourhood around *anchor_id*.

    ``depth=None`` means unlimited depth. Direction controls whether traversal follows
    incoming edges, outgoing edges, or both.
    """
    return _traversed_network(
        source,
        anchor_id,
        direction=direction,
        depth=depth,
        relationship_kinds=relationship_kinds,
    )


def flow_network(
    source: SourceNetwork,
    anchor_id: str,
    *,
    direction: str = "outgoing",
    depth: int | None = None,
    relationship_kinds: Iterable[str] | None = None,
) -> SourceNetwork:
    """Return nodes reachable from *anchor_id* using the selected direction/types."""
    return _traversed_network(
        source,
        anchor_id,
        direction=direction,
        depth=depth,
        relationship_kinds=relationship_kinds,
    )


def primary_entry_node(source: SourceNetwork) -> str | None:
    """Return the strongest detected entry file, if one exists."""
    primary = [nid for nid, node in source.nodes.items() if node.meta().get("entry_primary") == "yes"]
    if primary:
        return sorted(primary, key=lambda nid: (source.nodes[nid].path.lower(), nid))[0]
    scored: list[tuple[int, str, str]] = []
    for nid, node in source.nodes.items():
        if node.kind != "file":
            continue
        raw = node.meta().get("entry_score", "0")
        try:
            score = int(raw)
        except ValueError:
            score = 0
        if score > 0:
            scored.append((-score, node.path.lower(), nid))
    return sorted(scored)[0][2] if scored else None


def _traversed_network(
    source: SourceNetwork,
    anchor_id: str,
    *,
    direction: str,
    depth: int | None,
    relationship_kinds: Iterable[str] | None,
) -> SourceNetwork:
    if anchor_id not in source.nodes:
        return SourceNetwork(source.project_name, source.root, warnings=list(source.warnings))
    if direction not in DIRECTIONS:
        raise ValueError(f"Unsupported direction: {direction}")
    if depth is not None and depth < 0:
        raise ValueError("depth must be >= 0 or None")
    allowed = _normalise_kinds(relationship_kinds)
    edges = [
        e for e in source.edges
        if e.kind in allowed and e.source in source.nodes and e.target in source.nodes
    ]
    adjacency = _adjacency(edges, direction)
    visited = {anchor_id}
    queue: deque[tuple[str, int]] = deque([(anchor_id, 0)])
    while queue:
        current, level = queue.popleft()
        if depth is not None and level >= depth:
            continue
        for neighbour in sorted(adjacency.get(current, ())):
            if neighbour in visited:
                continue
            visited.add(neighbour)
            queue.append((neighbour, level + 1))

    result = SourceNetwork(source.project_name, source.root, warnings=list(source.warnings))
    result.nodes = {nid: source.nodes[nid] for nid in source.nodes if nid in visited}
    result.edges = [e for e in edges if e.source in visited and e.target in visited]
    return result


def _adjacency(edges: Iterable[Edge], direction: str) -> dict[str, set[str]]:
    adjacency: dict[str, set[str]] = {}
    for edge in edges:
        if direction in {"outgoing", "both"}:
            adjacency.setdefault(edge.source, set()).add(edge.target)
        if direction in {"incoming", "both"}:
            adjacency.setdefault(edge.target, set()).add(edge.source)
    return adjacency


def _normalise_kinds(relationship_kinds: Iterable[str] | None) -> set[str]:
    if relationship_kinds is None:
        return set(RELATIONSHIP_KINDS)
    return set(relationship_kinds) & set(RELATIONSHIP_KINDS)
