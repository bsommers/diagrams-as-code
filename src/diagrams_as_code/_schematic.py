"""Shared placement and symbol labels for the schematic kits."""
from dataclasses import replace

from diagrams_as_code.drawing import TextItem
from diagrams_as_code.elements import Shape
from diagrams_as_code.geometry import Point
from diagrams_as_code.labels import BELOW_GAP, node_label
from diagrams_as_code.layout.base import LayoutGraph
from diagrams_as_code.layout.layered import LayeredLayout


class SchematicLayout(LayeredLayout):
    """Use equal column widths so narrow symbols keep the same pitch as wide ones."""

    def arrange(self, graph: LayoutGraph) -> dict[str, Point]:
        width = max([90.0, *(node.width for node in graph.nodes)])
        cells = tuple(replace(node, width=width) for node in graph.nodes)
        positions = super().arrange(LayoutGraph(cells, graph.edges))
        return {
            node.id: Point(positions[node.id].x + (width - node.width) / 2, positions[node.id].y)
            for node in graph.nodes
        }


class Symbol(Shape):
    def __init__(self, key, label, kind, width, height, **metadata):
        if not isinstance(key, str) or not key.strip():
            raise ValueError("symbol IDs must be nonempty strings")
        super().__init__(key, label, width, height, kind=kind, label_position="bottom",
                         metadata=metadata)

    def glyph(self, x, y, ink):
        raise NotImplementedError

    def draw(self, style, theme):
        center = self.bounds.center
        items = self.glyph(center.x, center.y, theme.text)
        block = node_label(self).block
        if block:
            items.append(TextItem(block, center.x, self.bounds.bottom + BELOW_GAP,
                                  valign="top", fill=theme.text, font_family=theme.font_family))
        return items
