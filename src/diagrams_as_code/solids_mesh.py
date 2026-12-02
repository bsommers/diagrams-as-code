"""Mesh algorithms behind ``solids``: checks, orientation, plane cuts and hidden lines.

Everything here works on plain tuples (a vertex list and faces as loops of
vertex indices) and does not assume the solid is convex, so ``solids`` can
wrap it for any closed polyhedron:

- ``check_closed`` and ``orient``: planar faces, every edge shared by exactly
  two faces, loops wound so their normals point out.
- ``clip_mesh``, ``split_mesh`` and ``cutaway_mesh``: cut faces by planes,
  piece by piece, and close the cut with cap faces (several for a concave
  solid).
- ``visibility``: back-to-front face order from pairwise overlaps, and each
  edge split into the stretches that nearer faces hide.
"""
from __future__ import annotations

import heapq
import math
from collections import Counter, deque
from typing import Optional, Sequence

Vec3 = tuple[float, float, float]
Pt2 = tuple[float, float]
Face = tuple[int, ...]
EPS = 1e-7


def sub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def cross(a: Vec3, b: Vec3) -> Vec3:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def dot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def unit(a: Vec3) -> Vec3:
    n = math.sqrt(dot(a, a))
    return (a[0] / n, a[1] / n, a[2] / n) if n > EPS else (0.0, 0.0, 0.0)


def extent(verts: Sequence[Vec3]) -> float:
    """The largest side of the bounding box, at least 1, as a length scale for tolerances."""
    if not verts:
        return 1.0
    return max(1.0, max(max(v[i] for v in verts) - min(v[i] for v in verts) for i in range(3)))


def newell(verts: Sequence[Vec3], face: Sequence[int]) -> Vec3:
    """Twice the face's vector area: points along its normal, by the loop's winding."""
    nx = ny = nz = 0.0
    m = len(face)
    for k in range(m):
        p, q = verts[face[k]], verts[face[(k + 1) % m]]
        nx += (p[1] - q[1]) * (p[2] + q[2])
        ny += (p[2] - q[2]) * (p[0] + q[0])
        nz += (p[0] - q[0]) * (p[1] + q[1])
    return (nx, ny, nz)


def edge_faces(faces: Sequence[Face]) -> dict[tuple[int, int], list[int]]:
    """Each edge as a sorted vertex pair, with the faces that meet along it."""
    out: dict[tuple[int, int], list[int]] = {}
    for fi, face in enumerate(faces):
        for a, b in zip(face, face[1:] + face[:1]):
            out.setdefault((min(a, b), max(a, b)), []).append(fi)
    return out


def _loop_edges(face: Face) -> list[tuple[int, int]]:
    return list(zip(face, face[1:] + face[:1]))


def _reversed(face: Face) -> Face:
    return (face[0],) + tuple(reversed(face[1:]))


# ----------------------------------------------------------------- checks


def check_closed(verts: Sequence[Vec3], faces: Sequence[Face]) -> None:
    """Raise ValueError unless the faces are planar and close up into a solid."""
    if len(verts) < 4 or len(faces) < 4:
        raise ValueError("a polyhedron needs at least four vertices and four faces")
    size = extent(verts)
    for fi, face in enumerate(faces):
        if len(face) < 3:
            raise ValueError(f"face {fi} has {len(face)} vertices; a face needs at least three")
        if any(not 0 <= i < len(verts) for i in face):
            raise ValueError(f"face {fi} {tuple(face)!r} refers to a vertex that does not exist")
        if len(set(face)) != len(face):
            raise ValueError(f"face {fi} {tuple(face)!r} repeats a vertex")
        area = newell(verts, face)
        if math.sqrt(dot(area, area)) <= 1e-12 * size * size:
            raise ValueError(f"face {fi} {tuple(face)!r} has no area")
        n = unit(area)
        level = sum(dot(n, verts[i]) for i in face) / len(face)
        for i in face:
            off = dot(n, verts[i]) - level
            if abs(off) > 1e-6 * size:
                raise ValueError(f"face {fi} is not planar: vertex {i} is {abs(off):.3g} off its plane")
    for edge, meeting in sorted(edge_faces(faces).items()):
        if len(meeting) != 2:
            raise ValueError(
                f"edge {edge} is shared by {len(meeting)} face(s); a closed solid needs every edge "
                "shared by exactly two"
            )


def signed_volume(verts: Sequence[Vec3], faces: Sequence[Face]) -> float:
    """Volume enclosed by the faces (divergence theorem); positive when they wind outwards."""
    if not faces:
        return 0.0
    o = verts[faces[0][0]]
    total = 0.0
    for face in faces:
        a = sub(verts[face[0]], o)
        for k in range(1, len(face) - 1):
            total += dot(a, cross(sub(verts[face[k]], o), sub(verts[face[k + 1]], o)))
    return total / 6.0


def orient(verts: Sequence[Vec3], faces: Sequence[Face]) -> list[Face]:
    """The faces rewound so each edge is walked once each way and every normal points out."""
    meeting = edge_faces(faces)
    directed = [set(_loop_edges(f)) for f in faces]
    flip: list[Optional[bool]] = [None] * len(faces)
    shells: list[list[int]] = []
    for start in range(len(faces)):
        if flip[start] is not None:
            continue
        flip[start] = False
        shell, queue = [start], deque([start])
        while queue:
            fi = queue.popleft()
            face = _reversed(faces[fi]) if flip[fi] else faces[fi]
            for a, b in _loop_edges(face):
                for gj in meeting[(min(a, b), max(a, b))]:
                    if gj == fi:
                        continue
                    need = (a, b) in directed[gj]  # walks the edge the same way: turn it round
                    if flip[gj] is None:
                        flip[gj] = need
                        shell.append(gj)
                        queue.append(gj)
                    elif flip[gj] != need:
                        raise ValueError("the faces cannot be wound consistently (the surface is not orientable)")
        shells.append(shell)
    out = [_reversed(f) if flip[i] else tuple(f) for i, f in enumerate(faces)]
    for shell in shells:
        volume = signed_volume(verts, [out[i] for i in shell])
        if abs(volume) <= 1e-12 * extent(verts) ** 3:
            raise ValueError("the faces enclose no volume")
        if volume < 0:
            for i in shell:
                out[i] = _reversed(out[i])
    return out


# ------------------------------------------------------------ plane cuts


class _Builder:
    """Vertices of a mesh being cut, with each edge's crossing point made once."""

    def __init__(self, verts: Sequence[Vec3]) -> None:
        self.verts: list[Vec3] = list(verts)
        self.cache: dict[tuple[object, int, int], int] = {}
        self.tol = EPS * extent(self.verts)

    def crossing(self, a: int, b: int, d: Sequence[float], inside: bool, tag: object) -> int:
        """Where edge a-b meets the plane. ``inside`` says a is on the kept side."""
        key = (tag, min(a, b), max(a, b))
        if key in self.cache:
            return self.cache[key]
        on = a if inside else b
        if abs(d[on]) <= self.tol:
            index = on  # the kept end lies in the plane
        else:
            # Interpolate from the lexically smaller end, so both faces get the same bits.
            lo, hi = sorted((a, b), key=lambda i: self.verts[i])
            t = d[lo] / (d[lo] - d[hi])
            p, q = self.verts[lo], self.verts[hi]
            self.verts.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1]), p[2] + t * (q[2] - p[2])))
            index = len(self.verts) - 1
        self.cache[key] = index
        return index

    def pieces(
        self, face: Face, d: Sequence[float], side: int, normal: Vec3, tag: object
    ) -> list[Face]:
        """The parts of ``face`` with ``side * d <= tol`` (on the plane counts as kept)."""
        ins = [side * d[i] <= self.tol for i in face]
        if all(ins):
            return [face]
        if not any(ins):
            return []
        m = len(face)
        seq: list[tuple[int, str]] = []
        for k in range(m):
            a, b = face[k], face[(k + 1) % m]
            if ins[k]:
                seq.append((a, "v"))
            if ins[k] != ins[(k + 1) % m]:
                seq.append((self.crossing(a, b, d, ins[k], tag), "exit" if ins[k] else "entry"))
        out_dir = (side * normal[0], side * normal[1], side * normal[2])
        line = cross(out_dir, newell(self.verts, face))
        spots = sorted(
            (j for j, (_, kind) in enumerate(seq) if kind != "v"),
            key=lambda j: dot(line, self.verts[seq[j][0]]),
        )
        spots = self._alternate(spots, seq, line)
        jump = {spots[k + 1]: spots[k] for k in range(0, len(spots), 2)}  # exit -> entry
        used: set[int] = set()
        out: list[Face] = []
        for start in range(len(seq)):
            if start in used or seq[start][1] == "exit":
                continue
            loop, j = [], start
            while True:
                used.add(j)
                loop.append(seq[j][0])
                nxt = jump[j] if seq[j][1] == "exit" else (j + 1) % len(seq)
                if nxt == start:
                    break
                if nxt in used:
                    raise ValueError("a face could not be cut cleanly (degenerate crossing)")
                j = nxt
            piece = _despike(self.verts, _dedupe(loop), self.tol)
            if len(piece) >= 3:
                area = newell(self.verts, piece)
                if math.sqrt(dot(area, area)) > self.tol * self.tol:
                    out.append(piece)
        return out

    def _alternate(self, spots: list[int], seq: list[tuple[int, str]], line: Vec3) -> list[int]:
        """Order tied crossings so the kinds run entry, exit, entry, exit along the line."""
        scale = math.sqrt(dot(line, line)) or 1.0
        out: list[int] = []
        k = 0
        while k < len(spots):
            group = [spots[k]]
            s0 = dot(line, self.verts[seq[spots[k]][0]]) / scale
            k += 1
            while k < len(spots) and abs(dot(line, self.verts[seq[spots[k]][0]]) / scale - s0) <= self.tol:
                group.append(spots[k])
                k += 1
            entries = [j for j in group if seq[j][1] == "entry"]
            exits = [j for j in group if seq[j][1] == "exit"]
            for pos in range(len(out), len(out) + len(group)):
                pool = entries if pos % 2 == 0 else exits
                if not pool:
                    raise ValueError("a face could not be cut cleanly (crossings do not pair up)")
                out.append(pool.pop(0))
        return out


def _dedupe(loop: Sequence[int]) -> Face:
    out: list[int] = []
    for i in loop:
        if not out or out[-1] != i:
            out.append(i)
    while len(out) > 1 and out[0] == out[-1]:
        out.pop()
    return tuple(out)


def _despike(verts: Sequence[Vec3], loop: Face, tol: float) -> Face:
    """Drop zero-width spikes: a vertex the loop runs out to and straight back from.

    They appear where a face's own side lies in the cutting plane.
    """
    out = list(loop)
    changed = True
    while changed and len(out) >= 3:
        changed = False
        for k in range(len(out)):
            a, b, c = verts[out[k - 1]], verts[out[k]], verts[out[(k + 1) % len(out)]]
            ab, bc = sub(b, a), sub(c, b)
            bent = cross(ab, bc)
            if dot(ab, bc) < 0 and math.sqrt(dot(bent, bent)) <= tol * math.sqrt(dot(ab, ab) + dot(bc, bc)):
                out.pop(k)
                out = list(_dedupe(out))
                changed = True
                break
    return tuple(out)


def _inside2(pt: Pt2, poly: Sequence[Pt2], tol: float) -> bool:
    """Strictly inside (even-odd), and more than ``tol`` from every side."""
    m = len(poly)
    hit = False
    for k in range(m):
        (x0, y0), (x1, y1) = poly[k], poly[(k + 1) % m]
        dx, dy = x1 - x0, y1 - y0
        ll = dx * dx + dy * dy
        t = 0.0 if ll == 0 else max(0.0, min(1.0, ((pt[0] - x0) * dx + (pt[1] - y0) * dy) / ll))
        if math.hypot(pt[0] - x0 - t * dx, pt[1] - y0 - t * dy) <= tol:
            return False
        if (y0 > pt[1]) != (y1 > pt[1]) and pt[0] < x0 + (pt[1] - y0) * dx / dy:
            hit = not hit
    return hit


def _open_loops(faces: Sequence[Face]) -> list[Face]:
    """The holes in a mesh of outward faces, each as a loop wound to close it."""
    directed = Counter(e for f in faces for e in _loop_edges(f))
    succ: dict[int, list[int]] = {}
    for a, b in sorted(directed):
        if (b, a) not in directed:
            succ.setdefault(b, []).append(a)  # walked backwards, so the cap winds outwards too
    loops: list[Face] = []
    for start in sorted(succ):
        while succ[start]:
            loop, cur = [start], succ[start].pop(0)
            while cur != start:
                if not succ.get(cur):
                    raise ValueError("the cut does not close up (the solid may not be closed)")
                loop.append(cur)
                cur = succ[cur].pop(0)
            loops.append(tuple(loop))
    return loops


def _compact(verts: Sequence[Vec3], faces: Sequence[Face]) -> tuple[list[Vec3], list[Face]]:
    used = sorted({i for f in faces for i in f})
    remap = {old: new for new, old in enumerate(used)}
    return [verts[i] for i in used], [tuple(remap[i] for i in f) for f in faces]


def clip_mesh(
    verts: Sequence[Vec3], faces: Sequence[Face], point: Vec3, normal: Vec3, tag: object = 0
) -> tuple[list[Vec3], list[Face], list[int]]:
    """Keep the part behind the plane (``normal`` points at what goes); faces must wind outwards.

    Returns the vertices, the faces (cut faces first, then caps) and, for each
    face, the index of the face it came from, or -1 for a cap. Empty when
    nothing is left.
    """
    n = unit(normal)
    if n == (0.0, 0.0, 0.0):
        raise ValueError("the cutting plane needs a non-zero normal")
    b = _Builder(verts)
    d = [dot(n, sub(v, point)) for v in verts]
    if all(x <= b.tol for x in d):
        return list(verts), list(faces), list(range(len(faces)))
    if all(x >= -b.tol for x in d):
        return [], [], []
    kept: list[Face] = []
    source: list[int] = []
    for fi, face in enumerate(faces):
        if all(abs(d[i]) <= b.tol for i in face):  # the face lies in the plane:
            if dot(newell(verts, face), n) > 0:  # it stays if the solid is behind it
                kept.append(face)
                source.append(fi)
            continue
        parts = b.pieces(face, d, 1, n, tag)
        kept += parts
        source += [fi] * len(parts)
    if not kept:
        return [], [], []
    # The caps close whatever the cut left open.
    caps: list[Face] = []
    for loop in _open_loops(kept):
        loop = _despike(b.verts, loop, b.tol)
        if len(loop) < 3:
            continue
        area = newell(b.verts, loop)
        if math.sqrt(dot(area, area)) <= b.tol * b.tol:
            continue
        if dot(area, n) < 0:
            raise ValueError("the section through this solid has a hole, which cutting does not support")
        caps.append(loop)
    out_verts, out_faces = _compact(b.verts, kept + caps)
    return out_verts, out_faces, source + [-1] * len(caps)


def split_mesh(
    verts: Sequence[Vec3], faces: Sequence[Face], point: Vec3, normal: Vec3, tag: object
) -> tuple[list[Vec3], list[Face], list[int]]:
    """Every face cut in two along the plane, both sides kept; returns each piece's source face."""
    n = unit(normal)
    b = _Builder(verts)
    d = [dot(n, sub(v, point)) for v in verts]
    out: list[Face] = []
    source: list[int] = []
    for fi, face in enumerate(faces):
        if all(abs(d[i]) <= b.tol for i in face):
            out.append(face)
            source.append(fi)
            continue
        behind = b.pieces(face, d, 1, n, tag)
        ahead = b.pieces(face, d, -1, n, tag)
        out += behind + ahead
        source += [fi] * (len(behind) + len(ahead))
    return b.verts, out, source


def _merge(verts: Sequence[Vec3], faces: Sequence[Face]) -> list[Face]:
    """Coplanar pieces of one face joined again where they share edges (left alone around a hole)."""
    if len(faces) < 2:
        return list(faces)
    directed = Counter(e for f in faces for e in _loop_edges(f))
    rest = [(a, b) for (a, b) in directed if (b, a) not in directed]
    succ: dict[int, list[int]] = {}
    for a, b in rest:
        succ.setdefault(a, []).append(b)
    if any(len(v) != 1 for v in succ.values()):
        return list(faces)
    loops: list[Face] = []
    seen: set[int] = set()
    for start in sorted(succ):
        if start in seen:
            continue
        loop, cur = [], start
        while cur not in seen:
            seen.add(cur)
            loop.append(cur)
            cur = succ[cur][0]
        loops.append(tuple(loop))
    ref = newell(verts, faces[0])
    if any(len(loop) < 3 or dot(newell(verts, loop), ref) <= 0 for loop in loops):
        return list(faces)
    return loops


def _weld(verts: Sequence[Vec3], faces: Sequence[Face], tol: float) -> tuple[list[Vec3], list[Face]]:
    out: list[Vec3] = []
    remap: dict[int, int] = {}
    for i, p in enumerate(verts):
        for j, q in enumerate(out):
            if max(abs(p[0] - q[0]), abs(p[1] - q[1]), abs(p[2] - q[2])) <= tol:
                remap[i] = j
                break
        else:
            remap[i] = len(out)
            out.append(p)
    welded = [_dedupe([remap[i] for i in f]) for f in faces]
    return out, [f for f in welded if len(f) >= 3]


def cutaway_mesh(
    verts: Sequence[Vec3], faces: Sequence[Face], planes: Sequence[tuple[Vec3, Vec3]]
) -> tuple[list[Vec3], list[Face], list[int]]:
    """Remove the part in front of every plane at once (a wedge or a corner); returns caps' indices.

    Faces must wind outwards. The removed chunk is found by clipping to the
    front of each plane in turn; its faces in the planes become the caps.
    """
    if not planes:
        raise ValueError("a cutaway needs at least one plane")
    normals = [unit(n) for _, n in planes]
    if any(n == (0.0, 0.0, 0.0) for n in normals):
        raise ValueError("every cutaway plane needs a non-zero normal")
    # The removed chunk, remembering which plane each of its caps lies in.
    chunk_v, chunk_f = list(verts), list(faces)
    tags: list[int] = [-1] * len(faces)
    for k, ((p, _), n) in enumerate(zip(planes, normals)):
        chunk_v, chunk_f, src = clip_mesh(chunk_v, chunk_f, p, (-n[0], -n[1], -n[2]), ("chunk", k))
        if not chunk_f:
            return list(verts), list(faces), []
        tags = [tags[s] if s >= 0 else k for s in src]
    caps = [_reversed(f) for f, t in zip(chunk_f, tags) if t >= 0]
    # The surface outside the chunk: every face split by every plane, pieces inside dropped.
    surf_v, surf_f, src_f = list(verts), list(faces), list(range(len(faces)))
    for k, ((p, _), n) in enumerate(zip(planes, normals)):
        surf_v, surf_f, src = split_mesh(surf_v, surf_f, p, n, ("split", k))
        src_f = [src_f[s] for s in src]
    tol = EPS * extent(verts)
    groups: dict[int, list[Face]] = {}
    for face, origin in zip(surf_f, src_f):
        if not _in_wedge(surf_v, face, planes, normals, tol):
            groups.setdefault(origin, []).append(face)
    kept = [f for origin in sorted(groups) for f in _merge(surf_v, groups[origin])]
    offset = len(surf_v)
    all_v = surf_v + chunk_v
    all_f = kept + [tuple(i + offset for i in f) for f in caps]
    out_v, out_f = _weld(all_v, all_f, tol * 10)
    out_v, out_f = _compact(out_v, _drop_collinear(out_v, out_f, tol))
    check_closed(out_v, out_f)
    return out_v, out_f, list(range(len(kept), len(out_f)))


def _drop_collinear(verts: Sequence[Vec3], faces: Sequence[Face], tol: float) -> list[Face]:
    """Remove vertices left partway along a straight edge (two neighbours, in line)."""
    out = [tuple(f) for f in faces]
    while True:
        near: dict[int, set[int]] = {}
        for f in out:
            for a, b in _loop_edges(f):
                near.setdefault(a, set()).add(b)
                near.setdefault(b, set()).add(a)
        drop = None
        for v in sorted(near):
            if len(near[v]) == 2:
                a, b = sorted(near[v])
                gap = cross(sub(verts[v], verts[a]), sub(verts[b], verts[a]))
                if math.sqrt(dot(gap, gap)) <= tol * math.sqrt(dot(sub(verts[b], verts[a]), sub(verts[b], verts[a]))):
                    drop = v
                    break
        if drop is None:
            return out
        out = [tuple(i for i in f if i != drop) for f in out]


def _in_wedge(
    verts: Sequence[Vec3], face: Face, planes: Sequence[tuple[Vec3, Vec3]], normals: Sequence[Vec3], tol: float
) -> bool:
    for (p, _), n in zip(planes, normals):
        ds = [dot(n, sub(verts[i], p)) for i in face]
        if min(ds) < -tol:
            return False
        if max(ds) <= tol and dot(newell(verts, face), n) > 0:
            return False  # lies in the plane with the solid behind it: it stays
    return True


# ------------------------------------------------------------ hidden lines


def _fit_depth(pts: Sequence[Pt2], zs: Sequence[float], tol: float) -> Optional[tuple[float, float, float]]:
    """Depth as ``A*x + B*y + C`` over a planar face, from its widest corner triple."""
    best, pick = 0.0, None
    m = len(pts)
    for i in range(m):
        for j in range(i + 1, m):
            for k in range(j + 1, m):
                (x0, y0), (x1, y1), (x2, y2) = pts[i], pts[j], pts[k]
                det = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
                if abs(det) > best:
                    best, pick = abs(det), (i, j, k, det)
    if pick is None or best <= tol * tol:
        return None  # seen edge-on
    i, j, k, det = pick
    (x0, y0), (x1, y1), (x2, y2) = pts[i], pts[j], pts[k]
    z0, z1, z2 = zs[i], zs[j], zs[k]
    a = ((z1 - z0) * (y2 - y0) - (z2 - z0) * (y1 - y0)) / det
    bb = ((x1 - x0) * (z2 - z0) - (x2 - x0) * (z1 - z0)) / det
    return a, bb, z0 - a * x0 - bb * y0


def _overlap_point(pa: Sequence[Pt2], pb: Sequence[Pt2], tol: float) -> Optional[Pt2]:
    """A point inside both polygons, if their insides overlap."""
    cands: list[Pt2] = list(pa) + list(pb)
    for poly in (pa, pb):
        cands.append((sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)))
    step = 1e3 * tol
    for i in range(len(pa)):
        a0, a1 = pa[i], pa[(i + 1) % len(pa)]
        for j in range(len(pb)):
            b0, b1 = pb[j], pb[(j + 1) % len(pb)]
            r = (a1[0] - a0[0], a1[1] - a0[1])
            s = (b1[0] - b0[0], b1[1] - b0[1])
            den = r[0] * s[1] - r[1] * s[0]
            if abs(den) <= tol * tol:
                continue
            t = ((b0[0] - a0[0]) * s[1] - (b0[1] - a0[1]) * s[0]) / den
            u = ((b0[0] - a0[0]) * r[1] - (b0[1] - a0[1]) * r[0]) / den
            if 0.0 <= t <= 1.0 and 0.0 <= u <= 1.0:
                x, y = a0[0] + t * r[0], a0[1] + t * r[1]
                rl, sl = math.hypot(*r), math.hypot(*s)
                for su in (-1, 1):
                    for sv in (-1, 1):
                        cands.append((x + step * (su * r[0] / rl + sv * s[0] / sl),
                                      y + step * (su * r[1] / rl + sv * s[1] / sl)))
    for i in range(len(pa)):
        for j in range(len(pb)):
            cands.append(((pa[i][0] + pb[j][0]) / 2, (pa[i][1] + pb[j][1]) / 2))
    for c in cands:
        if _inside2(c, pa, tol) and _inside2(c, pb, tol):
            return c
    return None


def visibility(
    verts: Sequence[Vec3],
    faces: Sequence[Face],
    normals: Sequence[Vec3],
    x_axis: Vec3,
    y_axis: Vec3,
    view: Vec3,
) -> tuple[list[bool], list[int], list[tuple[int, int, float, float, bool]]]:
    """Which faces are seen, the faces back to front, and each edge in visible/hidden stretches.

    Stretches are ``(a, b, t0, t1, visible)`` along edge a-b (a < b). Edges
    between two faces in one plane are not drawn. Correct for any closed
    solid: nothing assumes convexity.
    """
    tol = EPS * extent(verts)
    scr = [(dot(x_axis, v), dot(y_axis, v)) for v in verts]
    zs = [dot(view, v) for v in verts]
    front = [dot(n, view) > EPS for n in normals]
    polys = [[scr[i] for i in f] for f in faces]
    planes = [_fit_depth(polys[fi], [zs[i] for i in f], tol) for fi, f in enumerate(faces)]
    mean = [sum(zs[i] for i in f) / len(f) for f in faces]

    def depth_at(fi: int, p: Pt2) -> float:
        a, b, c = planes[fi]  # type: ignore[misc]
        return a * p[0] + b * p[1] + c

    # Face order: back faces, then front faces; within each, a face goes before any it hides.
    order: list[int] = []
    for group_front in (False, True):
        group = [fi for fi in range(len(faces)) if front[fi] == group_front]
        after: dict[int, list[int]] = {fi: [] for fi in group}
        indeg = {fi: 0 for fi in group}
        for x in range(len(group)):
            for y in range(x + 1, len(group)):
                fa, fb = group[x], group[y]
                if planes[fa] is None or planes[fb] is None:
                    continue
                p = _overlap_point(polys[fa], polys[fb], tol)
                if p is None:
                    continue
                gap = depth_at(fa, p) - depth_at(fb, p)
                if abs(gap) <= tol:
                    continue
                near, far = (fa, fb) if gap > 0 else (fb, fa)
                after[far].append(near)
                indeg[near] += 1
        heap = [(mean[fi], fi) for fi in group if indeg[fi] == 0]
        heapq.heapify(heap)
        done: set[int] = set()
        while len(done) < len(group):
            if not heap:  # a cycle: break it at the farthest face left
                fi = min((fi for fi in group if fi not in done), key=lambda f: (mean[f], f))
            else:
                fi = heapq.heappop(heap)[1]
                if fi in done:
                    continue
            done.add(fi)
            order.append(fi)
            for nxt in after[fi]:
                indeg[nxt] -= 1
                if indeg[nxt] == 0 and nxt not in done:
                    heapq.heappush(heap, (mean[nxt], nxt))

    stretches: list[tuple[int, int, float, float, bool]] = []
    occluders = [fi for fi in range(len(faces)) if front[fi] and planes[fi] is not None]
    for (a, b), meeting in sorted(edge_faces(faces).items()):
        if len(meeting) == 2 and dot(normals[meeting[0]], normals[meeting[1]]) > 1.0 - 1e-9:
            continue  # a seam inside one flat face
        if not any(front[fi] for fi in meeting):
            stretches.append((a, b, 0.0, 1.0, False))
            continue
        hidden = _hidden_spans(scr[a], scr[b], zs[a], zs[b],
                               [fi for fi in occluders if fi not in meeting], polys, depth_at, tol)
        stretches += [(a, b, t0, t1, vis) for t0, t1, vis in _spans(hidden)]
    return front, order, stretches


def _hidden_spans(p0: Pt2, p1: Pt2, z0: float, z1: float, faces: Sequence[int],
                  polys: Sequence[Sequence[Pt2]], depth_at, tol: float) -> list[tuple[float, float]]:  # type: ignore[no-untyped-def]
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    length = math.hypot(dx, dy)
    if length <= tol:
        return []
    out: list[tuple[float, float]] = []
    for fi in faces:
        poly = polys[fi]
        ts = {0.0, 1.0}
        for k in range(len(poly)):
            q0, q1 = poly[k], poly[(k + 1) % len(poly)]
            sx, sy = q1[0] - q0[0], q1[1] - q0[1]
            den = dx * sy - dy * sx
            if abs(den) <= tol * tol:
                continue
            t = ((q0[0] - p0[0]) * sy - (q0[1] - p0[1]) * sx) / den
            u = ((q0[0] - p0[0]) * dy - (q0[1] - p0[1]) * dx) / den
            if 0.0 < t < 1.0 and -1e-9 <= u <= 1.0 + 1e-9:
                ts.add(t)
        g0 = depth_at(fi, p0) - z0
        g1 = depth_at(fi, p1) - z1
        if (g0 > 0) != (g1 > 0) and g0 != g1:
            t = g0 / (g0 - g1)
            if 0.0 < t < 1.0:
                ts.add(t)
        cuts = sorted(ts)
        for t0, t1 in zip(cuts, cuts[1:]):
            if (t1 - t0) * length <= tol:
                continue
            tm = (t0 + t1) / 2
            m = (p0[0] + tm * dx, p0[1] + tm * dy)
            if g0 + tm * (g1 - g0) > tol and _inside2(m, poly, tol):
                out.append((t0, t1))
    return out


def _spans(hidden: Sequence[tuple[float, float]]) -> list[tuple[float, float, bool]]:
    """[0, 1] cut into alternating visible and hidden stretches."""
    merged: list[list[float]] = []
    for t0, t1 in sorted(hidden):
        if merged and t0 <= merged[-1][1] + 1e-9:
            merged[-1][1] = max(merged[-1][1], t1)
        else:
            merged.append([t0, t1])
    out: list[tuple[float, float, bool]] = []
    at = 0.0
    for t0, t1 in merged:
        if t0 > at + 1e-9:
            out.append((at, t0, True))
        out.append((max(at, t0), t1, False))
        at = t1
    if at < 1.0 - 1e-9:
        out.append((at, 1.0, True))
    return out
