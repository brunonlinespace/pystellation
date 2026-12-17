from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True, slots=True)
class Node:
    id: str
    label: str
    kind: str
    path: str = ""
    line: int | None = None
    qualname: str = ""
    external: bool = False
    unresolved: bool = False
    metadata: tuple[tuple[str, str], ...] = ()

    def meta(self) -> dict[str, str]:
        return dict(self.metadata)


@dataclass(frozen=True, slots=True)
class Edge:
    source: str
    target: str
    kind: str
    resolved: bool = True


@dataclass(slots=True)
class SourceNetwork:
    project_name: str
    root: Path
    nodes: dict[str, Node] = field(default_factory=dict)
    edges: list[Edge] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def add_node(self, node: Node) -> None:
        self.nodes.setdefault(node.id, node)

    def add_edge(self, edge: Edge) -> None:
        if edge.source == edge.target and edge.kind == "contains":
            return
        if edge.source in self.nodes and edge.target in self.nodes and edge not in self.edges:
            self.edges.append(edge)

    def neighbours(self, node_id: str) -> set[str]:
        result: set[str] = set()
        for edge in self.edges:
            if edge.source == node_id:
                result.add(edge.target)
            elif edge.target == node_id:
                result.add(edge.source)
        return result

    def degree(self, node_id: str) -> int:
        return sum(1 for e in self.edges if e.source == node_id or e.target == node_id)

    def subnetwork(self, node_ids: Iterable[str]) -> "SourceNetwork":
        keep = set(node_ids)
        return SourceNetwork(
            project_name=self.project_name,
            root=self.root,
            nodes={nid: node for nid, node in self.nodes.items() if nid in keep},
            edges=[e for e in self.edges if e.source in keep and e.target in keep],
            warnings=list(self.warnings),
        )
