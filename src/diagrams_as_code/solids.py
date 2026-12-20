"""Solids drawn in parallel projection: convex ones, and any closed polyhedron.

A ``Solid`` is a set of 3D vertices and the faces that join them. A
``Projection`` flattens it; ``project()`` returns the faces back to front and
every edge marked visible or hidden, so a figure can dash the hidden ones.
For a solid that is not convex, an edge comes back in stretches, hidden where
a nearer face covers it.

``Solid.polyhedron`` checks and winds an irregular solid; ``clip`` and
``cutaway`` cut it and say which faces are the caps the cut leaves, so a
figure can hatch them. The mesh work is in ``solids_mesh``, hidden lines in
``solids_view``.

Model axes: x to the right, y up, z away from the viewer.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from functools import cached_property
from typing import Optional, Sequence

from diagrams_as_code import solids_mesh as _mesh
from diagrams_as_code import solids_view as _view
from diagrams_as_code.geometry import Point

Vec3 = tuple[float, float, float]
EPS = 1e-7


def _sub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _cross(a: Vec3, b: Vec3) -> Vec3:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _dot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _unit(a: Vec3) -> Vec3:
    n = math.sqrt(_dot(a, a))
    return (a[0] / n, a[1] / n, a[2] / n) if n > EPS else (0.0, 0.0, 0.0)


@dataclass(frozen=True)
class Projection:
    """A parallel projection: screen x and y as linear functions of model x, y, z.

    ``view`` points from the solid towards the viewer; a face is seen when its
    outward normal has a positive component along it.
    """

    name: str
    x_axis: Vec3  # screen x = x_axis . p
    y_axis: Vec3  # screen y = y_axis . p   (screen y grows downwards)
    view: Vec3

    def point(self, p: Vec3) -> Point:
        """Project a 3D point to 2D using the projection's x and y axes."""
        return Point(_dot(self.x_axis, p), _dot(self.y_axis, p))

    def depth(self, p: Vec3) -> float:
        """Larger is nearer the viewer."""
        return _dot(self.view, p)


def oblique(angle: float = 45.0, depth_scale: float = 0.5) -> Projection:
    """Front face drawn true; depth recedes up and to the right at ``angle`` degrees.

    ``depth_scale`` 0.5 is a cabinet projection, 1.0 a cavalier one.
    """
    a = math.radians(angle)
    kx, ky = depth_scale * math.cos(a), depth_scale * math.sin(a)
    return Projection("oblique", (1.0, 0.0, kx), (0.0, -1.0, -ky), (kx, ky, -1.0))


def isometric() -> Projection:
    """The three axes drawn 120 degrees apart, equally foreshortened; the top is seen.

    Here z comes towards the viewer's left and x towards the right.
    """
    c, s = math.cos(math.radians(30.0)), math.sin(math.radians(30.0))
    return Projection("isometric", (c, 0.0, -c), (s, -1.0, s), (1.0, 1.0, 1.0))


@dataclass(frozen=True)
class ProjectedFace:
    """A projected face: 2D points, whether it faces the viewer, its depth and its index in ``Solid.faces``."""
    points: tuple[Point, ...]
    front: bool  # faces the viewer
    depth: float
    index: int  # position in ``Solid.faces``


@dataclass(frozen=True)
class ProjectedEdge:
    """A projected edge between 2D points a and b, with whether it is visible."""
    a: Point
    b: Point
    visible: bool


@dataclass(frozen=True)
class Cut:
    """A solid after a cut, and the indices in ``solid.faces`` of the caps the cut leaves."""

    solid: Solid
    caps: tuple[int, ...]

    def cap_polygons(self) -> list[list[Vec3]]:
        """Each cap face as its 3D points."""
        return [[self.solid.vertices[i] for i in self.solid.faces[c]] for c in self.caps]


@dataclass(frozen=True)
class Solid:
    """A polyhedron: vertices, and faces as loops of vertex indices.

    The constructor only checks indices. ``Solid.polyhedron`` also checks the
    faces are flat and close up, and winds them outwards.
    """

    vertices: tuple[Vec3, ...]
    faces: tuple[tuple[int, ...], ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "vertices", tuple(tuple(float(c) for c in v) for v in self.vertices))
        object.__setattr__(self, "faces", tuple(tuple(int(i) for i in f) for f in self.faces))
        for face in self.faces:
            if len(face) < 3 or any(not 0 <= i < len(self.vertices) for i in face):
                raise ValueError(f"face {face!r} needs at least three valid vertex indices")

    # ---------------------------------------------------------------- constructors

    @classmethod
    def box(cls, width: float, height: float, depth: float) -> Solid:
        """A cuboid with one corner at the origin."""
        w, h, d = float(width), float(height), float(depth)
        v = [(0, 0, 0), (w, 0, 0), (w, h, 0), (0, h, 0), (0, 0, d), (w, 0, d), (w, h, d), (0, h, d)]
        f = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (3, 2, 6, 7), (0, 3, 7, 4), (1, 2, 6, 5)]
        return cls(tuple(v), tuple(f))

    @classmethod
    def prism(cls, base: Sequence[tuple[float, float]], depth: float) -> Solid:
        """A polygon in the x-y plane, extruded ``depth`` along z. The base may be concave (an L, a U)."""
        n = len(base)
        if n < 3:
            raise ValueError("a prism needs a base of at least three points")
        _check_simple(base)
        v = [(x, y, 0.0) for x, y in base] + [(x, y, float(depth)) for x, y in base]
        f = [tuple(range(n)), tuple(range(n, 2 * n))]
        f += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        return cls(tuple(v), tuple(f))

    @classmethod
    def pyramid(cls, base: Sequence[tuple[float, float]], apex: Vec3) -> Solid:
        """A convex polygon in the x-z plane (the floor) joined to ``apex``."""
        n = len(base)
        if n < 3:
            raise ValueError("a pyramid needs a base of at least three points")
        v = [(x, 0.0, z) for x, z in base] + [tuple(apex)]
        f = [tuple(range(n))] + [(i, (i + 1) % n, n) for i in range(n)]
        return cls(tuple(v), tuple(f))

    @classmethod
    def polyhedron(cls, vertices: Sequence[Vec3], faces: Sequence[Sequence[int]]) -> Solid:
        """Any closed polyhedron, convex or not, from vertices and faces as vertex loops.

        Each face must be flat and every edge shared by exactly two faces;
        loops may wind either way and are turned so their normals point out.
        Raises ValueError saying which face or edge is wrong.
        """
        verts = tuple((float(v[0]), float(v[1]), float(v[2])) for v in vertices)
        loops = [tuple(int(i) for i in f) for f in faces]
        _mesh.check_closed(verts, loops)
        return cls(verts, tuple(_mesh.orient(verts, loops)))

    @classmethod
    def stepped(cls, steps: Sequence[tuple[float, float]], depth: float) -> Solid:
        """A block of steps: each ``(width, height)`` is a column, left to right, extruded along z.

        ``[(60, 20), (30, 50)]`` is an L; three falling heights make a stair.
        """
        if not steps:
            raise ValueError("a stepped block needs at least one step")
        if any(w <= 0 or h <= 0 for w, h in steps):
            raise ValueError("every step needs a positive width and height")
        edges = [0.0]
        for w, _ in steps:
            edges.append(edges[-1] + float(w))
        base: list[tuple[float, float]] = [(0.0, 0.0), (edges[-1], 0.0)]
        for k in range(len(steps) - 1, -1, -1):
            h = float(steps[k][1])
            base += [(edges[k + 1], h), (edges[k], h)]
        return cls.prism(_tidy(base), depth)

    @classmethod
    def hull(cls, points: Sequence[Vec3]) -> Solid:
        """The convex hull of ``points``. Meant for the few dozen points of a figure."""
        pts: list[Vec3] = []
        for p in points:
            q = (float(p[0]), float(p[1]), float(p[2]))
            if all(max(abs(q[i] - o[i]) for i in range(3)) > EPS for o in pts):
                pts.append(q)
        n = len(pts)
        scale = max((abs(c) for p in pts for c in p), default=1.0) or 1.0
        tol = 1e-9 * scale * scale * scale + 1e-9
        faces: dict[frozenset[int], tuple[int, ...]] = {}
        for i in range(n):
            for j in range(i + 1, n):
                for k in range(j + 1, n):
                    normal = _cross(_sub(pts[j], pts[i]), _sub(pts[k], pts[i]))
                    if _dot(normal, normal) < tol * tol:
                        continue
                    sides = [_dot(normal, _sub(p, pts[i])) for p in pts]
                    if any(s > tol for s in sides) and any(s < -tol for s in sides):
                        continue
                    on = frozenset(m for m, s in enumerate(sides) if abs(s) <= tol)
                    if on not in faces:
                        faces[on] = _ordered(pts, sorted(on), _unit(normal))
        if len(faces) < 4:
            raise ValueError("points do not span a solid (need four that are not coplanar)")
        used = sorted({i for f in faces.values() for i in f})
        remap = {old: new for new, old in enumerate(used)}
        return cls(
            tuple(pts[i] for i in used),
            tuple(tuple(remap[i] for i in f) for f in sorted(faces.values())),
        )

    # ------------------------------------------------------------------- geometry

    @property
    def centroid(self) -> Vec3:
        """Mean of the solid's vertices."""
        n = float(len(self.vertices))
        return (
            sum(v[0] for v in self.vertices) / n,
            sum(v[1] for v in self.vertices) / n,
            sum(v[2] for v in self.vertices) / n,
        )

    @cached_property
    def convex(self) -> bool:
        """True when every vertex lies on or behind the plane of every face."""
        tol = EPS * max(1.0, max((abs(c) for v in self.vertices for c in v), default=1.0))
        for fi, face in enumerate(self.faces):
            n, a = self._centroid_normal(fi), self.vertices[face[0]]
            if any(_dot(n, _sub(v, a)) > tol for v in self.vertices):
                return False
        return True

    @cached_property
    def _outward(self) -> Optional[tuple[tuple[int, ...], ...]]:
        """The faces wound outwards, or None when they do not close up."""
        try:
            return tuple(_mesh.orient(self.vertices, self.faces))
        except ValueError:
            return None

    def _closed(self) -> list[tuple[int, ...]]:
        _mesh.check_closed(self.vertices, self.faces)
        return list(_mesh.orient(self.vertices, self.faces))

    def normal(self, face_index: int) -> Vec3:
        """Outward unit normal of a face, whichever way its loop is wound."""
        if not self.convex and self._outward is not None:
            return _unit(_mesh.newell(self.vertices, self._outward[face_index]))
        return self._centroid_normal(face_index)

    def _centroid_normal(self, face_index: int) -> Vec3:
        face = self.faces[face_index]
        a = self.vertices[face[0]]
        normal = (0.0, 0.0, 0.0)
        for i in range(1, len(face) - 1):
            part = _cross(_sub(self.vertices[face[i]], a), _sub(self.vertices[face[i + 1]], a))
            normal = (normal[0] + part[0], normal[1] + part[1], normal[2] + part[2])
        normal = _unit(normal)
        if _dot(normal, _sub(a, self.centroid)) < 0.0:
            normal = (-normal[0], -normal[1], -normal[2])
        return normal

    def edges(self) -> dict[tuple[int, int], list[int]]:
        """Each edge as a sorted vertex pair, with the faces that meet along it."""
        out: dict[tuple[int, int], list[int]] = {}
        for fi, face in enumerate(self.faces):
            for a, b in zip(face, face[1:] + face[:1]):
                out.setdefault((min(a, b), max(a, b)), []).append(fi)
        return out

    def volume(self) -> float:
        """Enclosed volume, by the divergence theorem. Raises ValueError if the solid is not closed."""
        return _mesh.signed_volume(self.vertices, self._closed())

    def area(self) -> float:
        """Total area of the faces."""
        return sum(math.sqrt(_dot(a, a)) for a in (_mesh.newell(self.vertices, f) for f in self.faces)) / 2.0

    def translated(self, dx: float, dy: float, dz: float) -> Solid:
        """Return a copy shifted by (dx, dy, dz)."""
        return Solid(tuple((x + dx, y + dy, z + dz) for x, y, z in self.vertices), self.faces)

    def section(self, point: Vec3, normal: Vec3) -> list[Vec3]:
        """The polygon where the plane through ``point`` with ``normal`` cuts the solid.

        A plane can cut a solid that is not convex in several pieces: then this
        raises ValueError and ``sections()`` gives them all.
        """
        if not self.convex:
            pieces = self.sections(point, normal)
            if len(pieces) > 1:
                raise ValueError(f"the plane cuts this solid in {len(pieces)} pieces; use sections()")
            return pieces[0] if pieces else []
        n = _unit(normal)
        hits: list[Vec3] = []
        for a, b in self.edges():
            pa, pb = self.vertices[a], self.vertices[b]
            da, db = _dot(n, _sub(pa, point)), _dot(n, _sub(pb, point))
            if abs(da) <= EPS:
                hits.append(pa)
            if abs(db) <= EPS:
                hits.append(pb)
            if da * db < -EPS * EPS and abs(da) > EPS and abs(db) > EPS:
                t = da / (da - db)
                hits.append((pa[0] + t * (pb[0] - pa[0]), pa[1] + t * (pb[1] - pa[1]), pa[2] + t * (pb[2] - pa[2])))
        unique: list[Vec3] = []
        for h in hits:
            if all(max(abs(h[i] - u[i]) for i in range(3)) > 1e-6 for u in unique):
                unique.append(h)
        if len(unique) < 3:
            return []
        order = _ordered(unique, list(range(len(unique))), n)
        return [unique[i] for i in order]

    def sections(self, point: Vec3, normal: Vec3) -> list[list[Vec3]]:
        """Every polygon where the plane cuts the solid, each wound anticlockwise about ``normal``."""
        if self.convex:
            one = self.section(point, normal)
            return [one] if one else []
        n = _unit(normal)
        d = [_dot(n, _sub(v, point)) for v in self.vertices]
        tol = EPS * _mesh.extent(self.vertices)
        if min(d) >= -tol or max(d) <= tol:
            return []
        return self.clip(point, normal).cap_polygons()

    def clipped(self, point: Vec3, normal: Vec3) -> Solid:
        """The part of the solid behind the plane (the side ``normal`` points away from)."""
        if not self.convex:
            return self.clip(point, normal).solid
        n = _unit(normal)
        keep = [v for v in self.vertices if _dot(n, _sub(v, point)) <= EPS]
        return Solid.hull(keep + self.section(point, normal))

    def clip(self, point: Vec3, normal: Vec3) -> Cut:
        """Keep the part behind the plane, faces cut one by one, and close it with cap faces.

        Works on any closed solid; a concave one can leave several caps.
        ``Cut.caps`` lists them, so a figure can hatch or tint the section.
        """
        verts, faces, source = _mesh.clip_mesh(self.vertices, self._closed(), point, normal)
        if not faces:
            raise ValueError("nothing of the solid lies behind the plane")
        return Cut(Solid(tuple(verts), tuple(faces)), tuple(i for i, s in enumerate(source) if s < 0))

    def cutaway(self, planes: Sequence[tuple[Vec3, Vec3]]) -> Cut:
        """Remove only the part in front of every one of the ``(point, normal)`` planes.

        One plane is a plain clip; two take out a wedge along an edge; three
        take out a corner, like the cut-open box of a technical drawing.
        ``corner_planes()`` builds the three for a corner. ``Cut.caps`` are
        the new faces inside the solid.
        """
        verts, faces, caps = _mesh.cutaway_mesh(self.vertices, self._closed(), list(planes))
        return Cut(Solid(tuple(verts), tuple(faces)), tuple(caps))

    # ----------------------------------------------------------------- projection

    def project(
        self, projection: Projection, scale: float = 1.0
    ) -> tuple[list[ProjectedFace], list[ProjectedEdge]]:
        """Faces sorted back to front, and every edge marked visible or hidden.

        For a solid that is not convex, faces are ordered by which hides which
        where they overlap, and an edge comes back as several stretches when a
        nearer face covers part of it. Edges inside one flat face are left out.
        """
        pts = [projection.point(v) * scale for v in self.vertices]
        if not self.convex:
            return self._project_general(projection, pts)
        front = [_dot(self.normal(i), projection.view) > EPS for i in range(len(self.faces))]
        faces = [
            ProjectedFace(
                tuple(pts[i] for i in face),
                front[fi],
                sum(projection.depth(self.vertices[i]) for i in face) / len(face),
                fi,
            )
            for fi, face in enumerate(self.faces)
        ]
        # Back faces first, then by distance, so nearer faces are painted over farther ones.
        faces.sort(key=lambda f: (f.front, f.depth, f.index))
        edges = [
            ProjectedEdge(pts[a], pts[b], any(front[fi] for fi in meeting))
            for (a, b), meeting in sorted(self.edges().items())
        ]
        return faces, edges

    def _project_general(
        self, projection: Projection, pts: list[Point]
    ) -> tuple[list[ProjectedFace], list[ProjectedEdge]]:
        loops = self._outward or self.faces
        normals = [self.normal(i) for i in range(len(self.faces))]
        front, order, stretches = _view.visibility(
            self.vertices, loops, normals, projection.x_axis, projection.y_axis, projection.view
        )
        faces = [
            ProjectedFace(
                tuple(pts[i] for i in self.faces[fi]),
                front[fi],
                sum(projection.depth(self.vertices[i]) for i in self.faces[fi]) / len(self.faces[fi]),
                fi,
            )
            for fi in order
        ]

        def at(a: int, b: int, t: float) -> Point:
            if t <= 0.0:
                return pts[a]
            if t >= 1.0:
                return pts[b]
            return Point(pts[a].x + t * (pts[b].x - pts[a].x), pts[a].y + t * (pts[b].y - pts[a].y))

        edges = [ProjectedEdge(at(a, b, t0), at(a, b, t1), vis) for a, b, t0, t1, vis in stretches]
        return faces, edges


def _check_simple(base: Sequence[tuple[float, float]]) -> None:
    """Raise ValueError if the polygon crosses itself or has no area."""
    pts = [(float(x), float(y)) for x, y in base]
    n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    if abs(area) <= EPS:
        raise ValueError("the base polygon has no area")
    for i in range(n):
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            if _segments_touch(pts[i], pts[(i + 1) % n], pts[j], pts[(j + 1) % n]):
                raise ValueError(f"the base polygon crosses itself (sides {i} and {j})")


def _segments_touch(a: tuple[float, float], b: tuple[float, float],
                    c: tuple[float, float], d: tuple[float, float]) -> bool:
    def side(p: tuple[float, float], q: tuple[float, float], r: tuple[float, float]) -> int:
        v = (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
        return 0 if abs(v) <= EPS else (1 if v > 0 else -1)

    def between(p: tuple[float, float], q: tuple[float, float], r: tuple[float, float]) -> bool:
        return (min(p[0], q[0]) - EPS <= r[0] <= max(p[0], q[0]) + EPS
                and min(p[1], q[1]) - EPS <= r[1] <= max(p[1], q[1]) + EPS)

    s1, s2, s3, s4 = side(a, b, c), side(a, b, d), side(c, d, a), side(c, d, b)
    if s1 * s2 < 0 and s3 * s4 < 0:
        return True
    return ((s1 == 0 and between(a, b, c)) or (s2 == 0 and between(a, b, d))
            or (s3 == 0 and between(c, d, a)) or (s4 == 0 and between(c, d, b)))


def _tidy(base: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Drop repeated and collinear points from a closed polygon."""
    out: list[tuple[float, float]] = []
    for p in base:
        if not out or abs(p[0] - out[-1][0]) > EPS or abs(p[1] - out[-1][1]) > EPS:
            out.append(p)
    if len(out) > 1 and abs(out[0][0] - out[-1][0]) <= EPS and abs(out[0][1] - out[-1][1]) <= EPS:
        out.pop()
    changed = True
    while changed and len(out) > 3:
        changed = False
        for i in range(len(out)):
            a, b, c = out[i - 1], out[i], out[(i + 1) % len(out)]
            if abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) <= EPS:
                out.pop(i)
                changed = True
                break
    return out


def corner_planes(point: Vec3, toward: Vec3 = (1.0, 1.0, 1.0)) -> list[tuple[Vec3, Vec3]]:
    """The three axis planes through ``point`` that fence off one corner, for ``Solid.cutaway``.

    ``toward`` picks the corner by its signs: ``(1, 1, -1)`` is the corner of
    larger x and y and smaller z. A zero leaves that axis uncut (a wedge).
    """
    p = (float(point[0]), float(point[1]), float(point[2]))
    out: list[tuple[Vec3, Vec3]] = []
    for axis in range(3):
        if toward[axis] == 0:
            continue
        n = [0.0, 0.0, 0.0]
        n[axis] = 1.0 if toward[axis] > 0 else -1.0
        out.append((p, (n[0], n[1], n[2])))
    if not out:
        raise ValueError("toward needs at least one non-zero sign")
    return out


def _ordered(pts: Sequence[Vec3], indices: list[int], normal: Vec3) -> tuple[int, ...]:
    """``indices`` sorted around their centroid, in the plane with ``normal``."""
    n = float(len(indices))
    c = (
        sum(pts[i][0] for i in indices) / n,
        sum(pts[i][1] for i in indices) / n,
        sum(pts[i][2] for i in indices) / n,
    )
    u = _unit(_sub(pts[indices[0]], c))
    v = _cross(normal, u)

    def angle(i: int) -> float:
        d = _sub(pts[i], c)
        return math.atan2(_dot(d, v), _dot(d, u))

    return tuple(sorted(indices, key=angle))


def section_points(
    solid: Solid, point: Vec3, normal: Vec3, projection: Projection, scale: float = 1.0
) -> list[Point]:
    """The cut polygon of ``Solid.section``, projected."""
    return [projection.point(p) * scale for p in solid.section(point, normal)]


def plane_points(
    point: Vec3, normal: Vec3, half_size: float, projection: Projection, scale: float = 1.0,
    up: Optional[Vec3] = None,
) -> list[Point]:
    """A square patch of the plane through ``point``, projected, for drawing a cutting plane."""
    n = _unit(normal)
    ref = up or ((0.0, 1.0, 0.0) if abs(n[1]) < 0.9 else (1.0, 0.0, 0.0))
    u = _unit(_cross(ref, n))
    v = _cross(n, u)
    out = []
    for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        p = tuple(point[i] + half_size * (su * u[i] + sv * v[i]) for i in range(3))
        out.append(projection.point(p) * scale)  # type: ignore[arg-type]
    return out
