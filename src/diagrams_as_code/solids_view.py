"""Hidden lines for any closed polyhedron, convex or not.

``visibility`` orders faces back to front from where their outlines overlap,
and splits each edge into the stretches nearer faces hide, by testing it
against every face that looks towards the viewer. Plain tuples in and out,
like ``solids_mesh``.
"""
from __future__ import annotations

import heapq
import math
from typing import Callable, Optional, Sequence

from diagrams_as_code.solids_mesh import EPS, Face, Pt2, Vec3, dot, edge_faces, extent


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
                  polys: Sequence[Sequence[Pt2]], depth_at: Callable[[int, Pt2], float],
                  tol: float) -> list[tuple[float, float]]:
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
