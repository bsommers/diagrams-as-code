"""Static place/transition nets."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter
from typing import Mapping, Sequence

from diagrams_as_code._schematic import SchematicLayout, Symbol
from diagrams_as_code.diagram import Diagram
from diagrams_as_code.drawing import PathItem, TextItem, ellipse, rect
from diagrams_as_code.layout.base import LayoutFactory
from diagrams_as_code.text import layout

__all__ = ["Place", "Arc", "petri_net"]


@dataclass(frozen=True)
class Place:
    """Place label and current nonnegative integer token count."""

    label: str
    tokens: int = 0


@dataclass(frozen=True)
class Arc:
    """Directed connection between a place and a transition, in either order."""

    source: str
    target: str
    weight: int = 1


class _Place(Symbol):
    def glyph(self, x, y, ink):
        count = self.metadata["tokens"]
        items = [PathItem(ellipse(x, y, self.width / 2, 24), fill="#E3F6F0",
                          stroke="#007465", stroke_width=2)]
        if count > 4:
            items.append(TextItem(layout(str(count)), x, y, fill="#005349"))
        else:
            dots = [(), ((0, 0),), ((-8, 0), (8, 0)), ((0, -8), (-8, 6), (8, 6)),
                    ((-8, -8), (8, -8), (-8, 8), (8, 8))]
            items.extend(PathItem(ellipse(x + dx, y + dy, 5), fill="#005349")
                         for dx, dy in dots[count])
        return items


class _Transition(Symbol):
    def glyph(self, x, y, ink):
        return [PathItem(rect(x - 6, y - 24, 12, 48), fill=ink)]


def petri_net(title: str, places: Mapping[str, Place], transitions: Mapping[str, str],
              arcs: Sequence[Arc], *, theme: str = "paper",
              layout_factory: LayoutFactory = SchematicLayout) -> Diagram:
    """Draw a marking without firing transitions. Map disjoint IDs to places and transition labels.

    Arcs must alternate kinds. Combine parallel arcs into a single positive
    integer weight. Only weights above one are printed.
    """
    if not places or not transitions or places.keys() & transitions.keys():
        raise ValueError("provide places and transitions with disjoint IDs")
    with Diagram(title, theme=theme, layout="auto", layout_factory=layout_factory,
                 rank_gap=48, node_gap=48) as d:
        nodes = {}
        for key, place in places.items():
            if type(place.tokens) is not int or place.tokens < 0:
                raise ValueError(f"{key}: tokens must be a nonnegative integer")
            width = max(48, layout(str(place.tokens)).width + 20)
            nodes[key] = d.add(_Place(key, place.label, "place", width, 48, tokens=place.tokens))
        for key, label in transitions.items():
            nodes[key] = d.add(_Transition(key, label, "transition", 12, 48))
        # Spread incident arcs along each bar so arrowheads stay distinct.
        incoming = Counter(arc.target for arc in arcs)
        outgoing = Counter(arc.source for arc in arcs)
        order = TopologicalSorter()
        for arc in arcs:
            order.add(arc.target, arc.source)
        try:
            order.prepare()
            cyclic = False
        except CycleError:
            cyclic = True
        inputs = Counter()
        outputs = Counter()
        seen = set()
        for arc in arcs:
            a, b = arc.source, arc.target
            if a not in nodes or b not in nodes or (a in places) == (b in places):
                raise ValueError(f"arc must join a place and a transition: {a} -> {b}")
            if type(arc.weight) is not int or arc.weight < 1:
                raise ValueError("arc weight must be a positive integer")
            if (a, b) in seen:
                raise ValueError("duplicate arc, combine weights")
            seen.add((a, b))
            source, target = nodes[a], nodes[b]
            if not cyclic and a in transitions:
                outputs[a] += 1
                source = source.anchor("right", outputs[a] / (outgoing[a] + 1))
            if not cyclic and b in transitions:
                inputs[b] += 1
                target = target.anchor("left", inputs[b] / (incoming[b] + 1))
            d.connect(source, target, label=str(arc.weight) if arc.weight > 1 else "",
                      routing="orthogonal" if cyclic else "direct", metadata={"weight": arc.weight})
    return d
