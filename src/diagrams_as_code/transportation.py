"""Schematic public transit maps."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Mapping, Sequence

from diagrams_as_code._schematic import SchematicLayout, Symbol
from diagrams_as_code.diagram import Diagram
from diagrams_as_code.drawing import PathItem, ellipse
from diagrams_as_code.layout.base import LayoutFactory

__all__ = ["Line", "route_map"]


@dataclass(frozen=True)
class Line:
    """Named service with ordered stop IDs and a six-digit hex track color."""

    name: str
    stops: tuple[str, ...]
    color: str = "#008477"


class _Station(Symbol):
    def glyph(self, x, y, ink):
        colors = self.metadata["services"]
        transfer = len(colors) > 1
        ring = ink if transfer else next(iter(colors.values()))
        items = [PathItem(ellipse(x, y, 10), fill="#FFFFFF", stroke=ring, stroke_width=4)]
        if transfer:
            items.append(PathItem(ellipse(x, y, 5), stroke=ink, stroke_width=2))
        return items


def route_map(title: str, stops: Mapping[str, str], lines: Sequence[Line], *,
              theme: str = "paper", layout_factory: LayoutFactory = SchematicLayout) -> Diagram:
    """Draw ordered services over stop ID to label pairs. Shared IDs mark transfers.

    Use distinct line names and at least two distinct stops per line. Each
    undirected segment belongs to one line. Every stop must be served.
    """
    services = {key: {} for key in stops}
    names = set()
    segments = set()
    for line in lines:
        if not line.name.strip() or line.name in names:
            raise ValueError("line names must be nonempty and unique")
        names.add(line.name)
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", line.color):
            raise ValueError("line color must be #RRGGBB")
        if len(line.stops) < 2 or len(set(line.stops)) != len(line.stops):
            raise ValueError("each line needs at least two stops with no repeats")
        for key in line.stops:
            if key not in services:
                raise ValueError(f"unknown stop {key!r}")
            services[key][line.name] = line.color
        for a, b in zip(line.stops, line.stops[1:]):
            segment = frozenset((a, b))
            if segment in segments:
                raise ValueError(f"shared segment {a!r} to {b!r}")
            segments.add(segment)
    if not names or not all(services.values()):
        raise ValueError("provide lines serving every stop")

    with Diagram(title, theme=theme, layout="auto", layout_factory=layout_factory,
                 rank_gap=48, node_gap=70) as d:
        nodes = {k: d.add(_Station(k, label, "station", 20, 20, services=services[k]))
                 for k, label in stops.items()}
        for line in lines:
            for i, (a, b) in enumerate(zip(line.stops, line.stops[1:])):
                d.connect(nodes[a], nodes[b], label=line.name if i == 0 else "",
                          color=line.color, width=6, arrow_head=False, routing="direct",
                          metadata={"service": line.name})
    return d
