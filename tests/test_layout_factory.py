"""The per-diagram layout factory supplies placement, while the pipeline owns pins and framing."""
from __future__ import annotations

import pytest

from diagrams_as_code import Diagram, LayeredLayout, Point
from diagrams_as_code.labels import badge_size
from diagrams_as_code.layout import LayoutFactory, LayoutGraph
from diagrams_as_code.layout.pipeline import BADGE_MARGIN


class Row:
    """A minimal engine with no knowledge of the built-in engine's settings."""

    def arrange(self, graph: LayoutGraph) -> dict[str, Point]:
        return {node.id: Point(i * 300, 0) for i, node in enumerate(graph.nodes)}


def test_factory_per_scope_receives_effective_gaps():
    calls = []

    def factory(*, direction, rank_gap, node_gap):
        calls.append((direction, rank_gap, node_gap))
        return Row()

    label = "A wide label between two ranks"
    with Diagram(layout="auto", layout_factory=factory, node_gap=19) as d:
        with d.group("Outer") as outer:
            with d.group("Inner") as inner:
                a, b = d.shape("A"), d.shape("B")
                a >> d.edge(label) >> b
    assert calls == [
        ("LR", badge_size(label)[0] + 2 * BADGE_MARGIN, 19),
        ("LR", 80, 19),
        ("LR", 80, 19),
    ]
    assert b.bounds.x - a.bounds.x == 300
    assert outer.bounds.x < inner.bounds.x < a.bounds.x
    d.render_svg()
    assert len(calls) == 3


def test_top_to_bottom_preserves_configured_rank_gap():
    def factory(*, direction, rank_gap, node_gap):
        assert (direction, rank_gap, node_gap) == ("TB", 45, 23)
        return Row()

    with Diagram(layout="auto", direction="TB", rank_gap=45, node_gap=23, layout_factory=factory) as d:
        a, b = d.shape("A"), d.shape("B")
        a >> d.edge("A wide label between two ranks") >> b
    assert b.bounds.x - a.bounds.x == 300


def test_manual_and_fully_pinned_scopes_skip_factory():
    def unused(**kwargs):
        pytest.fail("no free nodes to lay out")

    with Diagram(layout_factory=unused) as d:
        d.shape("Manual")
    with Diagram(layout="auto", layout_factory=unused) as d:
        d.shape("Pinned").at(100, 100)


def test_code_and_layout_file_pins_stay_out_of_graph(tmp_path):
    path = tmp_path / "pins.json"
    path.write_text('{"version":1,"positions":{"saved":{"x":700,"y":500}}}')

    class CheckPins(Row):
        def arrange(self, graph):
            assert [n.id for n in graph.nodes] == ["free"]
            return super().arrange(graph)

    with Diagram(layout="auto", layout_file=path, layout_factory=lambda **kw: CheckPins()) as d:
        d.shape("Free", id="free")
        saved = d.shape("Saved", id="saved")
        pinned = d.shape("Pinned").at(900, 600)
    assert (saved.bounds.x, saved.bounds.y) == (700, 500)
    assert (pinned.bounds.x, pinned.bounds.y) == (900, 600)


def test_replacing_factory_invalidates_only_that_diagram():
    def build():
        with Diagram(layout="auto") as d:
            d.shape("A")
            d.shape("B")
        return d

    d, other = build(), build()
    original = d.render_svg()
    d.configure(layout_factory=lambda **kw: Row())
    assert d.render_svg() != original
    assert other.render_svg() == original
    default: LayoutFactory = LayeredLayout
    d.layout_factory = default
    assert d.render_svg() == original


def test_rejects_non_callable_factory():
    with pytest.raises(TypeError, match="layout_factory"):
        Diagram(layout_factory=Row())


def test_rejects_factory_without_an_engine():
    d = Diagram(layout="auto", layout_factory=lambda **kw: None)
    d.shape("A")
    with pytest.raises(TypeError, match="arrange"):
        d.solve()


@pytest.mark.parametrize("invalid, message", [
    ({}, "node IDs"),
    ({"b": Point(0, 0), "extra": Point(0, 0)}, "node IDs"),
    ({"b": Point(float("nan"), 0)}, "finite Point"),
    ({"b": Point(0, float("inf"))}, "finite Point"),
    ({"b": (0, 0)}, "finite Point"),
])
def test_invalid_placement_adds_no_partial_constraints(invalid, message):
    class Invalid:
        def arrange(self, graph):
            return {"a": Point(0, 0), **invalid}

    d = Diagram(layout="auto", layout_factory=lambda **kw: Invalid())
    a, b = d.shape("A", id="a"), d.shape("B", id="b")
    with pytest.raises(ValueError, match=message):
        d.solve()
    assert not a.constraints and not b.constraints


def test_custom_factory_cannot_silently_round_trip_as_default():
    from diagrams_as_code.spec import SpecError, load_spec, to_spec

    d = Diagram(layout="auto", layout_factory=lambda **kw: Row())
    d.shape("Node")
    with pytest.raises(ValueError, match="layout_factory"):
        to_spec(d)
    d.configure(layout_factory=LayeredLayout)
    spec = to_spec(d)
    with pytest.raises(SpecError, match="layout_factory"):
        load_spec({**spec, "layout_factory": "custom"})
