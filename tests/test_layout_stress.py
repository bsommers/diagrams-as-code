"""Large auto-layout cases with geometric checks independent of machine speed."""
from itertools import pairwise

from diagrams_as_code import Diagram
from diagrams_as_code.audit import audit_diagram


def _check_routes(diagram: Diagram) -> None:
    for edge in diagram.edges:
        route = diagram.routes[edge]
        source, target = edge.source.bounds, edge.target.bounds
        assert source.right < target.left
        assert len(route) >= 2
        assert route[0].x == source.right
        assert source.top <= route[0].y <= source.bottom
        assert route[-1].x == target.left
        assert target.top <= route[-1].y <= target.bottom
        for point in route:
            assert 0 <= point.x <= diagram.width
            assert 0 <= point.y <= diagram.height
    assert not audit_diagram(diagram)


def test_long_chain_grows_canvas_and_routes_every_link():
    with Diagram(layout="auto", width=400) as diagram:
        nodes = [diagram.shape(f"Node {i}") for i in range(128)]
        for source, target in pairwise(nodes):
            source >> target

    assert len(diagram.edges) == 127
    assert diagram.width > nodes[-1].bounds.right > 400
    assert all(node.bounds.y == nodes[0].bounds.y for node in nodes)
    _check_routes(diagram)


def test_nested_stages_keep_parallel_chains_inside_their_groups():
    with Diagram(layout="auto") as diagram:
        stages = []
        for stage in range(4):
            lanes = []
            with diagram.group(f"Stage {stage}"):
                for row in range(3):
                    with diagram.group(f"Lane {stage}.{row}"):
                        nodes = [diagram.shape(f"{stage}.{row}.{i}") for i in range(6)]
                        for source, target in pairwise(nodes):
                            source >> target
                        lanes.append(nodes)
            stages.append(lanes)
        for left, right in pairwise(stages):
            for source_lane, target_lane in zip(left, right, strict=True):
                source_lane[-1] >> target_lane[0]

    assert len(diagram.edges) == 69  # 60 within lanes and 9 across stages
    assert len(diagram.groups) == 16
    for group in diagram.groups:
        for child in group.children:
            assert group.bounds.left < child.bounds.left < child.bounds.right < group.bounds.right
            assert group.bounds.top + group.header_height < child.bounds.top
            assert child.bounds.bottom < group.bounds.bottom
    _check_routes(diagram)
