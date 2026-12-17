from __future__ import annotations

import hashlib
import math
import random
from dataclasses import dataclass

from .model import SourceNetwork


@dataclass(slots=True)
class Vec3:
    x: float
    y: float
    z: float

    def __add__(self, other: "Vec3") -> "Vec3":
        return Vec3(self.x + other.x, self.y + other.y, self.z + other.z)

    def __sub__(self, other: "Vec3") -> "Vec3":
        return Vec3(self.x - other.x, self.y - other.y, self.z - other.z)

    def scaled(self, value: float) -> "Vec3":
        return Vec3(self.x * value, self.y * value, self.z * value)

    def length(self) -> float:
        return math.sqrt(self.x * self.x + self.y * self.y + self.z * self.z)


class ForceLayout3D:
    """Deterministic bounded 3D force layout for interactive source networks."""

    def compute(self, network: SourceNetwork, iterations: int = 120) -> dict[str, Vec3]:
        ids = sorted(network.nodes)
        if not ids:
            return {}
        seed = int(hashlib.sha256("|".join(ids).encode()).hexdigest()[:16], 16)
        rng = random.Random(seed)
        radius = max(100.0, 45.0 * math.sqrt(len(ids)))
        pos = {
            nid: Vec3(rng.uniform(-radius, radius), rng.uniform(-radius, radius), rng.uniform(-radius, radius))
            for nid in ids
        }
        adjacency = {nid: set() for nid in ids}
        for edge in network.edges:
            if edge.source in adjacency and edge.target in adjacency:
                adjacency[edge.source].add(edge.target)
                adjacency[edge.target].add(edge.source)

        k = max(55.0, radius / max(1.0, len(ids) ** (1 / 3)))
        iterations = min(iterations, 180 if len(ids) < 250 else 80)
        for step in range(iterations):
            disp = {nid: Vec3(0.0, 0.0, 0.0) for nid in ids}
            # Pairwise repulsion for modest graphs. For very large graphs, sample local pairs.
            if len(ids) <= 350:
                pairs = ((ids[i], ids[j]) for i in range(len(ids)) for j in range(i + 1, len(ids)))
            else:
                pairs = ((nid, ids[(i + off) % len(ids)]) for i, nid in enumerate(ids) for off in range(1, 18))
            seen: set[tuple[str, str]] = set()
            for a, b in pairs:
                if a == b:
                    continue
                key = (a, b) if a < b else (b, a)
                if key in seen:
                    continue
                seen.add(key)
                delta = pos[a] - pos[b]
                dist = max(1.0, delta.length())
                force = (k * k) / dist
                vec = delta.scaled(force / dist)
                disp[a] = disp[a] + vec
                disp[b] = disp[b] - vec
            for edge in network.edges:
                if edge.source not in pos or edge.target not in pos:
                    continue
                delta = pos[edge.source] - pos[edge.target]
                dist = max(1.0, delta.length())
                force = (dist * dist) / k
                vec = delta.scaled(force / dist)
                disp[edge.source] = disp[edge.source] - vec
                disp[edge.target] = disp[edge.target] + vec
            temperature = radius * (1.0 - step / max(1, iterations)) * 0.08 + 0.5
            for nid in ids:
                d = disp[nid]
                length = max(1.0, d.length())
                step_vec = d.scaled(min(length, temperature) / length)
                p = pos[nid] + step_vec
                # weak gravity prevents disconnected constellations escaping forever
                pos[nid] = p.scaled(0.995)

        # Re-centre the cloud.
        cx = sum(p.x for p in pos.values()) / len(pos)
        cy = sum(p.y for p in pos.values()) / len(pos)
        cz = sum(p.z for p in pos.values()) / len(pos)
        return {nid: Vec3(p.x - cx, p.y - cy, p.z - cz) for nid, p in pos.items()}
