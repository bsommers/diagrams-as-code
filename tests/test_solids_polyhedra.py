"""Irregular (non-convex) polyhedra, clipping with caps, and cutaways (v0.23)."""
from __future__ import annotations

import itertools
import math

import pytest

from diagrams_as_code import Diagram, Style
from diagrams_as_code.solids import Cut, Solid, corner_planes, isometric, oblique

BOX = Solid.box(4, 3, 2)
L = Solid.stepped([(4, 1), (1, 3)], 2)  # base 4 wide and 1 high, a column 1 wide and 3 high at the right
U = Solid.prism([(0, 0), (5, 0), (5, 3), (4, 3), (4, 1), (1, 1), (1, 3), (0, 3)], 2)
CUBE_FACES = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (3, 2, 6, 7), (0, 3, 7, 4), (1, 2, 6, 5)]


# ------------------------------------------------------------------ helpers


def _area(points) -> float:
    n = (0.0, 0.0, 0.0)
    for p, q in zip(points, points[1:] + points[:1]):
        n = (n[0] + (p[1] - q[1]) * (p[2] + q[2]), n[1] + (p[2] - q[2]) * (p[0] + q[0]),
             n[2] + (p[0] - q[0]) * (p[1] + q[1]))
    return math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2) / 2


def _assert_closed_and_wound(solid: Solid) -> None:
    """Every edge in exactly two faces, walked once each way, and the volume positive."""
    assert all(len(meeting) == 2 for meeting in solid.edges().values())
    directed = [e for f in solid.faces for e in zip(f, f[1:] + f[:1])]
    assert len(directed) == len(set(directed))
    assert solid.volume() > 0


def _key(p) -> tuple[float, float]:
    return (round(p.x, 6), round(p.y, 6))


def _inside(pt, poly) -> bool:
    hit = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > pt[1]) != (y1 > pt[1]) and pt[0] < x0 + (pt[1] - y0) * (x1 - x0) / (y1 - y0):
            hit = not hit
    return hit


def _ray_depth(solid: Solid, projection, fi: int, pt) -> float:
    """Depth of face ``fi`` at screen point ``pt``, by solving its plane directly."""
    n = solid.normal(fi)
    a = solid.vertices[solid.faces[fi][0]]
    # p = pt.x * X' + pt.y * Y' + s * view; solve the plane for s, with X', Y' a basis
    # such that projection.point(X') = (1, 0), (Y') = (0, 1), projection.point(view) = 0.
    X, Y, V = projection.x_axis, projection.y_axis, projection.view
    m = [[X[0], X[1], X[2]], [Y[0], Y[1], Y[2]], [V[0], V[1], V[2]]]
    det = (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
           + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))

    def solve(rhs):
        cols = []
        for c in range(3):
            mm = [row[:] for row in m]
            for r in range(3):
                mm[r][c] = rhs[r]
            cols.append((mm[0][0] * (mm[1][1] * mm[2][2] - mm[1][2] * mm[2][1])
                         - mm[0][1] * (mm[1][0] * mm[2][2] - mm[1][2] * mm[2][0])
                         + mm[0][2] * (mm[1][0] * mm[2][1] - mm[1][1] * mm[2][0])) / det)
        return cols

    # the point with screen pt and depth s is solve((pt.x, pt.y, s)); it is linear in s.
    p0, p1 = solve((pt[0], pt[1], 0.0)), solve((pt[0], pt[1], 1.0))
    da = sum(n[i] * (p0[i] - a[i]) for i in range(3))
    db = sum(n[i] * (p1[i] - a[i]) for i in range(3))
    return -da / (db - da)


def _paint_order_is_right(solid: Solid, projection, step: float = 0.13) -> int:
    """At sample points, the last face painted is the nearest; returns how many points were checked."""
    faces, _ = solid.project(projection)
    seen = [f for f in faces if f.front]
    xs = [p.x for f in seen for p in f.points]
    ys = [p.y for f in seen for p in f.points]
    checked = 0
    x = min(xs) + step / 2
    while x < max(xs):
        y = min(ys) + step / 2
        while y < max(ys):
            covering = [f for f in seen if _inside((x, y), [(p.x, p.y) for p in f.points])]
            if covering:
                nearest = max(covering, key=lambda f: _ray_depth(solid, projection, f.index, (x, y)))
                top = covering[-1]
                gap = _ray_depth(solid, projection, nearest.index, (x, y)) - _ray_depth(solid, projection, top.index, (x, y))
                assert gap <= 1e-6, (x, y, top.index, nearest.index)
                checked += 1
            y += step
        x += step
    return checked


# ------------------------------------------------------------------ polyhedron


def test_polyhedron_winds_every_face_outwards_whatever_the_input():
    verts = BOX.vertices
    mixed = [f if i % 2 else tuple(reversed(f)) for i, f in enumerate(CUBE_FACES)]
    solid = Solid.polyhedron(verts, mixed)
    _assert_closed_and_wound(solid)
    assert solid.volume() == pytest.approx(24.0)
    assert solid.normal(0) == pytest.approx((0, 0, -1)) and solid.normal(3) == pytest.approx((0, 1, 0))


def test_polyhedron_of_an_l_block_matches_the_stepped_helper():
    solid = Solid.polyhedron(L.vertices, L.faces)
    assert not solid.convex
    _assert_closed_and_wound(solid)
    assert solid.volume() == pytest.approx(L.volume()) == pytest.approx((4 * 1 + 1 * 3) * 2)


@pytest.mark.parametrize(
    "faces, message",
    [
        (CUBE_FACES[:5], "shared by 1 face"),
        (CUBE_FACES[:5] + [(1, 2, 6)], "shared by 1 face"),
        (CUBE_FACES[:5] + [(1, 2, 6, 5, 9)], "does not exist"),
        (CUBE_FACES[:5] + [(1, 2, 6, 2)], "repeats a vertex"),
        (CUBE_FACES[:5] + [(1, 2)], "at least three"),
    ],
)
def test_polyhedron_rejects_bad_faces_with_a_clear_message(faces, message):
    with pytest.raises(ValueError, match=message):
        Solid.polyhedron(BOX.vertices, faces)


def test_polyhedron_rejects_a_bent_face_and_a_flat_solid():
    bent = list(BOX.vertices)
    bent[6] = (4, 3, 2.5)  # pulls one corner of the back, top and right faces off their planes
    with pytest.raises(ValueError, match="not planar"):
        Solid.polyhedron(bent, CUBE_FACES)
    with pytest.raises(ValueError, match="four vertices"):
        Solid.polyhedron([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [(0, 1, 2), (0, 2, 1)])
    with pytest.raises(ValueError, match="no area"):
        Solid.polyhedron([(0, 0, 0), (1, 0, 0), (2, 0, 0), (0, 1, 0)], [(0, 1, 2), (0, 1, 3), (1, 2, 3), (0, 2, 3)])


def test_edge_used_by_three_faces_is_rejected():
    # Two tetrahedra sharing an edge make it non-manifold.
    v = [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), (0, -1, 0), (0, 0, -1)]
    tet1 = [(0, 1, 2), (0, 1, 3), (0, 2, 3), (1, 2, 3)]
    tet2 = [(0, 1, 4), (0, 1, 5), (0, 4, 5), (1, 4, 5)]
    with pytest.raises(ValueError, match="shared by 4 face"):
        Solid.polyhedron(v, tet1 + tet2)


def test_stepped_and_concave_prism_checks():
    assert len(L.vertices) == 12 and len(L.faces) == 8 and not L.convex
    stair = Solid.stepped([(2, 3), (2, 2), (2, 1)], 1)
    assert stair.volume() == pytest.approx(2 * (3 + 2 + 1))
    assert len(Solid.stepped([(2, 1), (2, 1)], 1).vertices) == 8  # equal heights merge into one box
    assert Solid.stepped([(2, 1), (2, 1)], 1).convex
    with pytest.raises(ValueError):
        Solid.stepped([], 1)
    with pytest.raises(ValueError):
        Solid.stepped([(1, 0)], 1)
    with pytest.raises(ValueError, match="crosses itself"):
        Solid.prism([(0, 0), (4, 0), (0, 3), (1, 4)], 1)


# ------------------------------------------------------------------ measures


def test_volume_and_area_by_the_divergence_theorem():
    assert BOX.volume() == pytest.approx(24.0) and BOX.area() == pytest.approx(2 * (12 + 8 + 6))
    base = 4 * 1 + 1 * 3
    perimeter = 2 * (5 + 3)
    assert L.area() == pytest.approx(2 * base + perimeter * 2)
    octa = Solid.hull([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)])
    assert octa.volume() == pytest.approx(4 / 3)
    assert U.volume() == pytest.approx((15 - 6) * 2)


def test_convexity_flag():
    assert BOX.convex and Solid.hull([(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)]).convex
    assert not L.convex and not U.convex


# ------------------------------------------------------------------ clipping


def test_clip_of_a_box_keeps_the_back_and_caps_the_cut():
    cut = BOX.clip((2, 0, 0), (1, 0, 0))
    assert isinstance(cut, Cut)
    assert len(cut.solid.vertices) == 8 and len(cut.solid.faces) == 6 and len(cut.caps) == 1
    _assert_closed_and_wound(cut.solid)
    assert cut.solid.volume() == pytest.approx(12.0)
    assert _area(cut.cap_polygons()[0]) == pytest.approx(_area(BOX.section((2, 0, 0), (1, 0, 0)))) == pytest.approx(6.0)
    assert cut.solid.normal(cut.caps[0]) == pytest.approx((1, 0, 0))


@pytest.mark.parametrize(
    "point, normal",
    [((2, 1.5, 1), (1, 1, 0)), ((2, 1.5, 1), (1, 2, 3)), ((1, 1, 1), (-1, 0.3, 0.2))],
)
def test_clip_cap_area_equals_the_section_for_convex_solids(point, normal):
    for solid in (BOX, Solid.hull([(4, 0, 0), (-4, 0, 0), (0, 4, 0), (0, -4, 0), (0, 0, 4), (0, 0, -4)])):
        cut = solid.clip(point, normal)
        _assert_closed_and_wound(cut.solid)
        assert len(cut.caps) == 1
        assert _area(cut.cap_polygons()[0]) == pytest.approx(_area(solid.section(point, normal)))
        # Same solid as the convex hull-based clipped(): equal volume and vertex set.
        old = solid.clipped(point, normal)
        assert cut.solid.volume() == pytest.approx(old.volume())
        assert sorted(tuple(round(c, 6) for c in v) for v in cut.solid.vertices) == sorted(
            tuple(round(c, 6) for c in v) for v in old.vertices
        )


def test_clip_volumes_add_up_on_both_sides():
    for solid in (L, U, BOX):
        for point, normal in [((2.5, 1.5, 1), (1, 0.4, 0.2)), ((1.0, 2.0, 1), (0, 1, 0)), ((3, 0.5, 1), (1, -1, 0.5))]:
            back = solid.clip(point, normal).solid.volume()
            front = solid.clip(point, tuple(-c for c in normal)).solid.volume()
            assert back + front == pytest.approx(solid.volume())


def test_clipping_a_u_through_its_prongs_leaves_two_caps():
    cut = U.clip((0, 2, 0), (0, -1, 0))  # keep y >= 2: the two prongs
    _assert_closed_and_wound(cut.solid)
    assert len(cut.caps) == 2 and cut.solid.volume() == pytest.approx(2 * 1 * 1 * 2)
    pieces = U.sections((0, 2, 0), (0, 1, 0))
    assert len(pieces) == 2 and all(_area(p) == pytest.approx(2.0) for p in pieces)
    with pytest.raises(ValueError, match="use sections"):
        U.section((0, 2, 0), (0, 1, 0))
    assert len(U.section((0, 0.5, 0), (0, 1, 0))) == 4


def test_clip_along_an_inner_face_plane():
    cut = L.clip((4, 0, 0), (1, 0, 0))  # x = 4 is the plane of the column's inner face
    _assert_closed_and_wound(cut.solid)
    assert cut.solid.volume() == pytest.approx(8.0) and len(cut.caps) == 1
    assert _area(cut.cap_polygons()[0]) == pytest.approx(2.0)
    cut = L.clip((0, 1, 0), (0, -1, 0))  # y = 1 is the plane of the base's top: keep the column
    assert cut.solid.volume() == pytest.approx(4.0) and len(cut.solid.vertices) == 8


def test_clipped_on_a_concave_solid_uses_the_face_by_face_clip():
    assert L.clipped((2, 0, 0), (1, 0, 0)).volume() == pytest.approx(4.0)
    with pytest.raises(ValueError, match="nothing"):
        L.clip((9, 0, 0), (-1, 0, 0))
    assert L.clip((9, 0, 0), (1, 0, 0)).caps == ()


# ------------------------------------------------------------------ cutaway


def test_cutaway_takes_a_corner_out_of_a_box():
    cut = BOX.cutaway(corner_planes((2, 1.5, 1)))
    _assert_closed_and_wound(cut.solid)
    assert len(cut.solid.vertices) == 14 and len(cut.solid.faces) == 9 and len(cut.caps) == 3
    assert cut.solid.volume() == pytest.approx(24 - 2 * 1.5 * 1)
    assert sorted(round(_area(p), 6) for p in cut.cap_polygons()) == [1.5, 2.0, 3.0]
    assert {tuple(round(c, 6) for c in cut.solid.normal(i)) for i in cut.caps} == {(1, 0, 0), (0, 1, 0), (0, 0, 1)}


def test_cutaway_with_two_planes_is_a_wedge_and_one_plane_is_a_clip():
    wedge = BOX.cutaway(corner_planes((2, 1.5, 1), (1, 1, 0)))
    _assert_closed_and_wound(wedge.solid)
    assert len(wedge.caps) == 2 and wedge.solid.volume() == pytest.approx(24 - 2 * 1.5 * 2)
    one = BOX.cutaway([((2, 0, 0), (1, 0, 0))])
    assert one.solid.volume() == pytest.approx(12.0) and len(one.caps) == 1 and len(one.solid.faces) == 6


def test_cutaway_that_misses_leaves_the_solid_alone():
    cut = BOX.cutaway(corner_planes((10, 10, 10)))
    assert cut.solid == Solid(BOX.vertices, tuple(cut.solid.faces)) and cut.caps == ()
    assert cut.solid.volume() == pytest.approx(24.0)


def test_cutaway_of_a_concave_solid():
    cut = L.cutaway(corner_planes((4.5, 2, 1), (1, 1, -1)))  # a notch out of the column's top front
    _assert_closed_and_wound(cut.solid)
    assert cut.solid.volume() == pytest.approx(L.volume() - 0.5 * 1 * 1)
    assert len(cut.caps) == 3
    with pytest.raises(ValueError):
        BOX.cutaway([])


def test_corner_planes():
    assert corner_planes((1, 2, 3), (1, -1, 0)) == [((1.0, 2.0, 3.0), (1.0, 0.0, 0.0)), ((1.0, 2.0, 3.0), (0.0, -1.0, 0.0))]
    with pytest.raises(ValueError):
        corner_planes((0, 0, 0), (0, 0, 0))


# ------------------------------------------------------------------ projection


def _stretches(solid, projection, a, b):
    """The (visible, from, to) stretches of model edge a-b, as projected points."""
    pa, pb = projection.point(a), projection.point(b)
    _, edges = solid.project(projection)
    out = []
    for e in edges:
        ends = {_key(e.a), _key(e.b)}
        # On the segment pa-pb?
        if all(abs((pb.x - pa.x) * (p[1] - pa.y) - (pb.y - pa.y) * (p[0] - pa.x)) < 1e-6 for p in ends):
            if all(min(pa.x, pb.x) - 1e-6 <= p[0] <= max(pa.x, pb.x) + 1e-6 and min(pa.y, pb.y) - 1e-6 <= p[1] <= max(pa.y, pb.y) + 1e-6 for p in ends):
                out.append((e.visible, ends))
    return out


def test_l_block_in_isometric_hides_the_inner_edges_and_half_an_edge():
    iso = isometric()
    thin = Solid.stepped([(4, 1), (1, 3)], 1.5)  # depth 1.5, so no two edges fall on one screen line
    faces, edges = thin.project(iso)
    # Seen: back (z=1.5), right (x=5), column top (y=3), base top (y=1). The column's inner face (x=4) is not.
    assert {f.index for f in faces if f.front} == {1, 3, 4, 6}
    assert sum(e.visible for e in edges) == 13 and sum(not e.visible for e in edges) == 6
    # The front edge of the base top runs behind the column from x=2.5 on (a ray (1,1,1) from
    # (2.5, 1, 0) just reaches the column's back edge).
    parts = _stretches(thin, iso, (0, 1, 0), (4, 1, 0))
    mid = _key(iso.point((2.5, 1, 0)))
    assert sorted(vis for vis, _ in parts) == [False, True]
    assert all(mid in ends for _, ends in parts)
    # The inner corner edges are hidden altogether.
    assert [vis for vis, _ in _stretches(thin, iso, (4, 1, 0), (4, 1, 1.5))] == [False]
    assert [vis for vis, _ in _stretches(thin, iso, (4, 1, 0), (4, 3, 0))] == [False]
    # With depth 2 the hidden stretch of that edge shrinks to x >= 3: from 2 to 3 it lies
    # exactly under the column's back top edge, which is seen.
    parts = _stretches(L, iso, (0, 1, 0), (4, 1, 0))
    hidden = [ends for vis, ends in parts if not vis]
    assert hidden == [{_key(iso.point((3, 1, 0))), _key(iso.point((4, 1, 0)))}]


def test_l_block_in_oblique_hides_part_of_the_back_edge():
    ob = oblique()
    faces, edges = L.project(ob)
    assert {f.index for f in faces if f.front} == {0, 3, 4, 6}
    assert sum(e.visible for e in edges) == 13 and sum(not e.visible for e in edges) == 6
    k = 0.5 * math.sqrt(0.5)
    split = (4 - 2 * k, 1, 2)  # where the column's front edge, seen along the view, meets the back edge
    parts = _stretches(L, ob, (0, 1, 2), (4, 1, 2))
    assert sorted(vis for vis, _ in parts) == [False, True]
    assert all(_key(ob.point(split)) in ends for _, ends in parts)


@pytest.mark.parametrize("projection", [isometric(), oblique(), oblique(30, 1.0), oblique(60, 0.5)])
@pytest.mark.parametrize("name", ["L", "U", "stair", "corner", "notched_l"])
def test_paint_order_puts_the_nearest_face_on_top(projection, name):
    solid = {
        "L": L,
        "U": U,
        "stair": Solid.stepped([(2, 3), (2, 2), (2, 1)], 2),
        "corner": BOX.cutaway(corner_planes((2, 1.5, 1), (1, 1, -1))).solid,
        "notched_l": L.cutaway(corner_planes((4.5, 2, 1), (1, 1, -1))).solid,
    }[name]
    assert _paint_order_is_right(solid, projection) > 50


def test_concave_projection_is_deterministic_and_ignores_face_order():
    a = L.project(isometric())
    b = L.project(isometric())
    assert a == b
    shuffled = Solid.polyhedron(L.vertices, list(reversed(L.faces)))
    _, e1 = L.project(isometric())
    _, e2 = shuffled.project(isometric())
    canon = lambda edges: sorted((e.visible, tuple(sorted([_key(e.a), _key(e.b)]))) for e in edges)  # noqa: E731
    assert canon(e1) == canon(e2)


def test_seams_inside_one_flat_face_are_not_drawn():
    # A cube whose front face is split in two triangles: the diagonal is not an edge of the drawing.
    v = BOX.vertices
    faces = [(0, 1, 2), (0, 2, 3)] + CUBE_FACES[1:]
    split = Solid.polyhedron(v, faces)
    # Make it count as non-convex-path by checking the general projection directly.
    from diagrams_as_code import solids_view

    normals = [split.normal(i) for i in range(len(split.faces))]
    iso = isometric()
    _, _, stretches = solids_view.visibility(split.vertices, split.faces, normals, iso.x_axis, iso.y_axis, iso.view)
    assert len(stretches) == 12


# ------------------------------------------------------------------ convex regression


def _old_project(solid, projection, scale=1.0):
    """The pre-v0.23 algorithm, copied: convex solids must still give exactly this."""
    from diagrams_as_code.solids import ProjectedEdge, ProjectedFace

    pts = [projection.point(v) * scale for v in solid.vertices]
    front = [sum(a * b for a, b in zip(solid._centroid_normal(i), projection.view)) > 1e-7 for i in range(len(solid.faces))]
    faces = [
        ProjectedFace(tuple(pts[i] for i in face), front[fi],
                      sum(projection.depth(solid.vertices[i]) for i in face) / len(face), fi)
        for fi, face in enumerate(solid.faces)
    ]
    faces.sort(key=lambda f: (f.front, f.depth, f.index))
    edges = [ProjectedEdge(pts[a], pts[b], any(front[fi] for fi in meeting)) for (a, b), meeting in sorted(solid.edges().items())]
    return faces, edges


@pytest.mark.parametrize("projection", [isometric(), oblique(), oblique(30, 0.6), oblique(40, 0.5)])
def test_convex_solids_project_exactly_as_before(projection):
    octa = Solid.hull([(60, 0, 0), (-60, 0, 0), (0, 70, 0), (0, -70, 0), (0, 0, 60), (0, 0, -60)])
    for solid in (BOX, Solid.box(120, 80, 90), octa, Solid.prism([(0, 0), (90, 0), (45, 70)], 110),
                  Solid.pyramid([(0, 0), (4, 0), (4, 4), (0, 4)], (2, 5, 2)), octa.clipped((0, 15, 0), (0, 1, 0))):
        assert solid.convex
        assert solid.project(projection, 1.5) == _old_project(solid, projection, 1.5)
        assert [solid.normal(i) for i in range(len(solid.faces))] == [solid._centroid_normal(i) for i in range(len(solid.faces))]


# ------------------------------------------------------------------ drawing


def _paths(svg: str, element_id: str) -> list[str]:
    block = svg[svg.index(f'<g id="{element_id}"'):].split("</g>", 1)[0]
    return [line for line in block.splitlines() if "<path" in line]


def test_cut_solid_draws_tinted_hatched_caps():
    cut = Solid.box(120, 80, 90).cutaway(corner_planes((60, 40, 45), (1, 1, 1)))
    with Diagram("t", theme="paper") as d:
        d.solid(cut, id="cut", projection=isometric(), style=Style(fill="#F2F2F2"), cap_fill="#C8C8C8").at(40, 40)
        d.solid(cut.solid, id="plain", projection=isometric(), style=Style(fill="#F2F2F2")).at(400, 40)
        d.solid(cut, id="bare", projection=isometric(), style=Style(fill="#F2F2F2"), cap_hatch=None).at(700, 40)
    svg = d.render_svg()
    cut_paths, plain_paths = _paths(svg, "cut"), _paths(svg, "plain")
    assert len([p for p in cut_paths if "#C8C8C8" in p]) == 3
    assert len(cut_paths) > len(plain_paths) + 20  # the hatching
    assert not [p for p in plain_paths if "#C8C8C8" in p]
    assert len(_paths(svg, "bare")) == len(plain_paths)


def test_cut_plane_through_a_u_outlines_both_sections():
    with Diagram("t", theme="paper") as d:
        bare = d.solid(U, id="bare", scale=20).at(40, 40)
        d.solid(U, id="cut", scale=20, cut=((0, 2, 0), (0, 1, 0))).at(300, 40)
    svg = d.render_svg()
    assert len(_paths(svg, "cut")) == len(_paths(svg, "bare")) + 2
    assert bare.bounds.width > 0


def test_every_new_solid_is_closed():
    for solid in (L, U, Solid.stepped([(2, 3), (2, 2), (2, 1)], 2)):
        _assert_closed_and_wound(Solid.polyhedron(solid.vertices, solid.faces))
    for a, b in itertools.combinations([(1, 0, 0), (0, 1, 0), (0, 0, 1)], 2):
        cut = U.cutaway([((2, 2, 1), a), ((2, 2, 1), b)])
        _assert_closed_and_wound(cut.solid)


def _frame() -> Solid:
    """A square ring (a solid with a hole through it), its flat faces split into trapezoids."""
    outer = [(0, 0), (3, 0), (3, 3), (0, 3)]
    inner = [(1, 1), (2, 1), (2, 2), (1, 2)]
    v = [(x, y, z) for z in (0, 1) for x, y in outer + inner]  # 0-3 outer, 4-7 inner at z=0; +8 at z=1
    faces = []
    for k in range(4):
        o0, o1, i0, i1 = k, (k + 1) % 4, 4 + k, 4 + (k + 1) % 4
        faces += [(o0, o1, i1, i0), (o0 + 8, o1 + 8, i1 + 8, i0 + 8)]
        faces += [(o0, o1, o1 + 8, o0 + 8), (i0, i1, i1 + 8, i0 + 8)]
    return Solid.polyhedron(v, faces)


def test_a_ring_is_a_valid_solid_but_a_section_with_a_hole_is_refused():
    ring = _frame()
    _assert_closed_and_wound(ring)
    assert ring.volume() == pytest.approx(8.0) and not ring.convex
    with pytest.raises(ValueError, match="hole"):
        ring.clip((0, 0, 0.5), (0, 0, 1))
    # Cut across the ring instead: two separate caps, no hole.
    cut = ring.clip((1.5, 0, 0), (1, 0, 0))
    _assert_closed_and_wound(cut.solid)
    assert len(cut.caps) == 2 and cut.solid.volume() == pytest.approx(4.0)
    assert _paint_order_is_right(ring, isometric()) > 50


def test_locate_puts_model_points_on_the_drawn_solid():
    with Diagram("t", theme="paper") as d:
        shape = d.solid(L, scale=20, projection=isometric()).at(50, 70)
    pts = [shape.locate(v) for v in L.vertices]
    assert min(p.x for p in pts) == pytest.approx(shape.bounds.x)
    assert min(p.y for p in pts) == pytest.approx(shape.bounds.y)
    assert max(p.x for p in pts) == pytest.approx(shape.bounds.right)
