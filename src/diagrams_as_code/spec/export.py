"""The reverse direction: a :class:`Diagram` -> a compact spec, and spec compaction.

:func:`to_spec` covers exactly what spec version 1 can say: boxes and the other
built-in node kinds, nested groups, edges between nodes or groups with a label,
line style, colour, routing and arrow ends, absolute ``.at()`` pins and one
caption. Anything else (free text, drawing primitives, relative placement,
ports, waypoints, custom arrowheads, group styles) raises ``ValueError`` naming
it, rather than being dropped silently. Diagram-wide tuning (gaps, default
routing, theme overrides, fixed canvas size) is not part of the spec and is not
exported.
"""
from __future__ import annotations

from typing import Any

from diagrams_as_code.elements import Anchor, Shape
from diagrams_as_code.groups import Group
from diagrams_as_code.primitives import Caption
from diagrams_as_code.spec import model as m

_GROUP_DEFAULTS = {"padding": 25.0, "header_height": 35.0}


def compact(spec: dict[str, Any]) -> dict[str, Any]:
    """A normalized spec with every value equal to its default left out."""
    out: dict[str, Any] = {"version": spec["version"]}
    for key, default in m.ROOT_DEFAULTS.items():
        if spec.get(key, default) != default:
            out[key] = spec[key]
    if spec.get("caption"):
        out["caption"] = spec["caption"]
    if spec.get("groups"):
        out["groups"] = [{k: v for k, v in g.items() if not (k == "label" and v == g["id"])}
                         for g in spec["groups"]]
    out["nodes"] = [{k: v for k, v in n.items()
                     if not (m.NODE_DEFAULTS.get(k, object()) == v or (k == "label" and v == n["id"]))}
                    for n in spec["nodes"]]
    if spec.get("edges"):
        out["edges"] = [{k: v for k, v in e.items() if m.EDGE_DEFAULTS.get(k, object()) != v}
                        for e in spec["edges"]]
    return out


def _authored(shape: Shape) -> list[Any]:
    """The constraints the author gave, without those the layout pipeline added."""
    return [c for c in shape.constraints
            if getattr(c, "_layout_source", None) is None and not getattr(c, "_auto_layout", False)]


def _size(shape: Shape, diagram: Any) -> tuple[float, float]:
    """The size the author asked for: layout may have grown the shape to fit its label."""
    state = getattr(diagram, "_layout_state", None)
    saved = state.bounds.get(id(shape)) if state is not None else None
    if saved is not None and saved[0] is shape:
        return float(saved[2]), float(saved[3])
    return float(shape.width), float(shape.height)


def _pin(shape: Shape) -> Any:
    authored = _authored(shape)
    pins = [c for c in authored if getattr(c, "type", "") == "absolute"]
    others = [c for c in authored if c not in pins]
    if others:
        raise ValueError(f"node {shape.id!r} is placed relative to another element; "
                         "a spec can only pin nodes with 'at'")
    if not pins:
        return None
    pin = pins[-1]
    if str(getattr(pin.anchor, "value", pin.anchor)).lower() != Anchor.TOP_LEFT.value:
        raise ValueError(f"node {shape.id!r} is pinned by a non top-left anchor")
    return [float(pin.x), float(pin.y)]


def _node(shape: Any, diagram: Any) -> dict[str, Any]:
    if type(shape) is not Shape:
        raise ValueError(f"element {shape.id!r} is a {type(shape).__name__}; spec version "
                         f"{m.SPEC_VERSION} has nodes of kind {', '.join(m.KINDS)} only")
    if shape.kind not in m.KINDS:
        raise ValueError(f"node {shape.id!r} has kind {shape.kind!r}; choose from {', '.join(m.KINDS)}")
    if shape.children or shape.label_position != "auto" or shape.fit_label is not None:
        raise ValueError(f"node {shape.id!r} uses nesting or label options a spec cannot express")
    width, height = _size(shape, diagram)
    node: dict[str, Any] = {"id": shape.id, "label": shape.label, "kind": shape.kind,
                            "width": width, "height": height}
    if shape.icon:
        node["icon"] = shape.icon
    if isinstance(shape.parent, Group):
        node["group"] = shape.parent.id
    at = _pin(shape)
    if at is not None:
        node["at"] = at
    if shape.metadata:
        if not all(isinstance(k, str) and isinstance(v, str) for k, v in shape.metadata.items()):
            raise ValueError(f"node {shape.id!r} has non-string metadata")
        node["metadata"] = dict(shape.metadata)
    return node


def _group(group: Group) -> dict[str, Any]:
    if (group.padding, group.header_height) != tuple(_GROUP_DEFAULTS.values()) or group.style \
            or group.child_style or group.layout_mode:
        raise ValueError(f"group {group.id!r} has padding, style or flow settings a spec "
                         "cannot express")
    out: dict[str, Any] = {"id": group.id, "label": group.label}
    if isinstance(group.parent, Group):
        out["parent"] = group.parent.id
    return out


def _edge(edge: Any) -> dict[str, Any]:
    if (edge.source_port or edge.target_port or edge.fixed_route or edge.custom_arrows
            or edge.metadata or edge.z or edge._corner_radius is not None
            or edge._clearance is not None):
        raise ValueError(f"edge {edge.source.id!r} -> {edge.target.id!r} uses ports, waypoints, "
                         "arrowhead or routing options a spec cannot express")
    out: dict[str, Any] = {"from": edge.source.id, "to": edge.target.id, "label": edge.label,
                           "style": edge.style,
                           "arrow": {v: k for k, v in m.ARROW_FLAGS.items()}[
                               (edge.arrow_head, edge.arrow_tail)]}
    if edge.style not in m.EDGE_STYLES:
        raise ValueError(f"edge style {edge.style!r} is not one of {', '.join(m.EDGE_STYLES)}")
    if edge.color:
        out["color"] = edge.color
    if edge._routing is not None:
        if edge._routing.value not in m.ROUTINGS:
            raise ValueError(f"edge routing {edge._routing.value!r} is not one of "
                             f"{', '.join(m.ROUTINGS)}")
        out["routing"] = edge._routing.value
    return out


def to_spec(diagram: Any) -> dict[str, Any]:
    """The compact version-1 spec of ``diagram``; ``ValueError`` if it cannot be expressed."""
    from diagrams_as_code.layout.layered import LayeredLayout
    from diagrams_as_code.theme import list_themes

    if diagram.layout == "auto" and diagram.layout_factory is not LayeredLayout:
        raise ValueError("spec version 1 cannot represent a custom layout_factory")

    if diagram.theme.name not in list_themes():
        raise ValueError(f"theme {diagram.theme.name!r} is not a built-in theme")
    captions = [s for s in diagram.shapes if isinstance(s, Caption)]
    if len(captions) > 1:
        raise ValueError("a spec holds at most one caption")
    spec: dict[str, Any] = {
        "version": m.SPEC_VERSION, "title": diagram.title, "theme": diagram.theme.name,
        "layout": diagram.layout, "direction": diagram.direction,
        "groups": [_group(g) for g in diagram.groups],
        "nodes": [_node(s, diagram) for s in diagram.shapes if not isinstance(s, Caption)],
        "edges": [_edge(e) for e in diagram.edges],
    }
    if captions:
        spec["caption"] = captions[0].label
    return compact(spec)
