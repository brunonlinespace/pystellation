from __future__ import annotations

from dataclasses import dataclass

from .model import SourceNetwork


@dataclass(frozen=True, slots=True)
class TreeEntry:
    node_id: str
    label: str
    kind: str
    entry: bool = False
    children: tuple['TreeEntry', ...] = ()


def build_project_tree(source: SourceNetwork) -> tuple[TreeEntry, ...]:
    """Build a deterministic file/symbol tree from the same SourceNetwork as the 3D scene."""
    contains: dict[str, list[str]] = {}
    for edge in source.edges:
        if edge.kind == 'contains':
            contains.setdefault(edge.source, []).append(edge.target)

    def child_key(node_id: str) -> tuple[int, int, str, str]:
        node = source.nodes[node_id]
        kind_order = {'class': 0, 'function': 1, 'method': 2}
        return (kind_order.get(node.kind, 9), node.line or 0, node.label.lower(), node.id)

    def build(node_id: str) -> TreeEntry:
        node = source.nodes[node_id]
        child_ids = [nid for nid in contains.get(node_id, []) if nid in source.nodes]
        child_ids.sort(key=child_key)
        return TreeEntry(
            node_id=node.id,
            label=node.label,
            kind=node.kind,
            entry=node.meta().get('entry_primary') == 'yes',
            children=tuple(build(nid) for nid in child_ids),
        )

    files = [node.id for node in source.nodes.values() if node.kind == 'file']
    files.sort(key=lambda nid: (source.nodes[nid].path.lower(), nid))
    return tuple(build(nid) for nid in files)
