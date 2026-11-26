"""Stage 3: a normalized spec -> a :class:`~diagrams_as_code.diagram.Diagram`.

Only the public API is used (``Diagram``, ``d.group``, ``d.shape``, ``a >> d.edge() >> b``,
``d.caption``), so a spec diagram is exactly what the equivalent Python script
would draw. Declaration order is kept: nodes are created in spec order, and a
group (with everything inside it) is opened where its first node appears, since
auto-layout breaks ties by declaration order.
"""
from __future__ import annotations

from typing import Any

from diagrams_as_code.diagram import Diagram
from diagrams_as_code.spec.model import ARROW_FLAGS


def _contents(spec: dict[str, Any]) -> dict[Any, list[tuple[str, dict]]]:
    """Group id (``None`` for the top level) -> its nodes and child groups, in order."""
    groups = {g["id"]: g for g in spec["groups"]}
    out: dict[Any, list[tuple[str, dict]]] = {None: [], **{g: [] for g in groups}}
    placed: set[str] = set()

    def place_group(gid: str) -> None:
        if gid in placed:
            return
        placed.add(gid)
        parent = groups[gid].get("parent")
        if parent is not None:
            place_group(parent)
        out[parent].append(("group", groups[gid]))

    for node in spec["nodes"]:
        gid = node.get("group")
        if gid is not None:
            place_group(gid)
        out[gid].append(("node", node))
    return out


def build_diagram(spec: dict[str, Any]) -> Diagram:
    """Build the diagram a validated spec (from :func:`validate_spec`) describes."""
    contents = _contents(spec)
    made: dict[str, Any] = {}
    d = Diagram(spec["title"], theme=spec["theme"], layout=spec["layout"],
                direction=spec["direction"])

    def emit(items: list[tuple[str, dict]]) -> None:
        for what, item in items:
            if what == "group":
                with d.group(item["label"], id=item["id"]) as g:
                    made[item["id"]] = g
                    emit(contents[item["id"]])
                continue
            shape = d.shape(item["label"], width=item["width"], height=item["height"],
                            kind=item["kind"], icon=item.get("icon"), id=item["id"],
                            metadata=dict(item["metadata"]) if "metadata" in item else None)
            if "at" in item:
                shape.at(*item["at"])
            made[item["id"]] = shape

    with d:
        emit(contents[None])
        for e in spec["edges"]:
            head, tail = ARROW_FLAGS[e["arrow"]]
            made[e["from"]] >> d.edge(e["label"], color=e.get("color"), style=e["style"],
                                      routing=e.get("routing"), arrow_head=head,
                                      arrow_tail=tail) >> made[e["to"]]
        if "caption" in spec:
            d.caption(spec["caption"])
    return d
