"""Conceptual radial single-line diagrams."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence

from diagrams_as_code._schematic import SchematicLayout, Symbol
from diagrams_as_code.diagram import Diagram
from diagrams_as_code.drawing import PathItem, ellipse, polyline, rect
from diagrams_as_code.layout.base import LayoutFactory

__all__ = ["Device", "single_line"]


@dataclass(frozen=True)
class Device:
    """A source, transformer, bus, open_switch, closed_switch or load."""

    kind: str
    label: str


_WIDTH = {"source": 44, "transformer": 60, "bus": 8, "open_switch": 46,
          "closed_switch": 46, "load": 40}


class _Equipment(Symbol):
    def glyph(self, x, y, ink):
        def line(path):
            return PathItem(path, stroke=ink, stroke_width=2.5)

        if self.kind == "source":
            return [line(ellipse(x, y, 22)),
                    line((("M", x - 14, y), ("C", x - 5, y - 26, x + 5, y + 26, x + 14, y)))]
        if self.kind == "transformer":
            return [line(ellipse(x + dx, y, 18)) for dx in (-12, 12)]
        if self.kind == "bus":
            return [PathItem(rect(x - 4, y - 32, 8, 64), fill=ink)]
        if self.kind == "load":
            return [line(polyline([(x - 20, y - 19), (x + 20, y), (x - 20, y + 19)], closed=True))]
        end = (x + 14, y - 19) if self.kind == "open_switch" else (x + 19, y)
        return [line(polyline([(x - 19, y), end])),
                *(PathItem(ellipse(x + dx, y, 4), fill=ink) for dx in (-19, 19))]


def single_line(title: str, devices: Mapping[str, Device], connections: Sequence[tuple[str, str]],
                *, theme: str = "paper", layout_factory: LayoutFactory = SchematicLayout) -> Diagram:
    """Draw a conceptual single-line tree from one source, with branching at buses.

    Supply upstream/downstream ID pairs. Loads are terminal. Switch position
    changes the glyph only. No electrical or protection analysis is performed.
    """
    roots = [k for k, device in devices.items() if device.kind == "source"]
    if len(roots) != 1:
        raise ValueError("provide exactly one source")
    children = {k: [] for k in devices}
    incoming = set()
    for a, b in connections:
        if a not in devices or b not in devices:
            raise ValueError(f"unknown device in {a} -> {b}")
        if b in incoming or b == roots[0]:
            raise ValueError(f"invalid additional feed to {b}")
        if devices[a].kind == "load" or (children[a] and devices[a].kind != "bus"):
            raise ValueError("loads are terminal and only buses can branch")
        children[a].append(b)
        incoming.add(b)
    pending = roots.copy()
    reached = set()
    while pending:
        key = pending.pop()
        reached.add(key)
        pending.extend(children[key])
    if len(reached) != len(devices):
        raise ValueError("every device must be reachable from the source")
    with Diagram(title, theme=theme, layout="auto", layout_factory=layout_factory,
                 rank_gap=44, node_gap=52) as d:
        nodes = {}
        for key, device in devices.items():
            kind = device.kind
            if kind not in _WIDTH:
                raise ValueError(f"unknown device kind {kind!r}")
            nodes[key] = d.add(_Equipment(key, device.label, kind, _WIDTH[kind],
                                          64 if kind == "bus" else 44, equipment=kind))
        for a, feeds in children.items():
            for i, b in enumerate(feeds, 1):
                d.connect(nodes[a].anchor("right", i / (len(feeds) + 1)), nodes[b].anchor("left"),
                          arrow_head=False, routing="orthogonal", width=2.5)
    return d
