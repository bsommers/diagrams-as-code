"""The JSON Schema (draft 2020-12) of spec version 1, built from :mod:`.model`.

``docs/diagram-spec.schema.json`` is this dict, written by
``tools/build_agent_docs.py``. The schema states shapes, enums and size caps;
the checks a schema cannot state (ids unique across nodes and groups,
references that resolve, no group cycles, known icons, math markup that
typesets) are made by :func:`~diagrams_as_code.spec.validate_spec`, which is the
authority.
"""
from __future__ import annotations

from typing import Any

from diagrams_as_code.spec import model as m

SCHEMA_ID = "https://bsommers.github.io/diagrams-as-code/diagram-spec.schema.json"


def _text(limit: int, description: str) -> dict[str, Any]:
    return {"type": "string", "maxLength": limit, "description": description}


def _id(description: str) -> dict[str, Any]:
    return {"type": "string", "pattern": m.ID_PATTERN, "description": description}


def _obj(props: dict[str, Any], required: tuple[str, ...] = ()) -> dict[str, Any]:
    out: dict[str, Any] = {"type": "object", "properties": props, "additionalProperties": False}
    if required:
        out["required"] = list(required)
    return out


def spec_schema() -> dict[str, Any]:
    """The JSON Schema document for a version-1 diagram spec."""
    from diagrams_as_code.theme import list_themes

    label = "Shown text. Label markup works: **bold**, $math$."
    node = _obj({
        "id": _id("Unique among nodes and groups; edges refer to it."),
        "label": _text(m.MAX_LABEL_CHARS, label + " Default: the id."),
        "kind": {"enum": list(m.KINDS), "default": "box", "description": "Outline drawn."},
        "icon": {"type": "string", "maxLength": 64,
                 "description": "A built-in icon name (diagrams-as-code icons)."},
        "group": _id("Id of the group this node sits in."),
        "width": {"type": "number", "minimum": m.MIN_SIZE, "maximum": m.MAX_SIZE,
                  "default": m.DEFAULT_NODE_WIDTH, "description": "Minimum width, px."},
        "height": {"type": "number", "minimum": m.MIN_SIZE, "maximum": m.MAX_SIZE,
                   "default": m.DEFAULT_NODE_HEIGHT, "description": "Minimum height, px."},
        "at": {"type": "array", "prefixItems": [{"type": "number", "minimum": 0,
                                                  "maximum": m.MAX_COORD}] * 2,
               "minItems": 2, "maxItems": 2,
               "description": "Top-left corner [x, y] in px: pins the node. Required on "
                              "every node when layout is 'manual'."},
        "metadata": {"type": "object", "maxProperties": m.MAX_METADATA_ITEMS,
                     "propertyNames": {"minLength": 1, "maxLength": m.MAX_METADATA_KEY_CHARS},
                     "additionalProperties": {"type": "string",
                                              "maxLength": m.MAX_METADATA_VALUE_CHARS},
                     "description": "Facts listed in the bill of materials."},
    }, ("id",))
    group = _obj({
        "id": _id("Unique among nodes and groups."),
        "label": _text(m.MAX_LABEL_CHARS, "Group title. Default: the id."),
        "parent": _id("Id of the enclosing group."),
    }, ("id",))
    edge = _obj({
        "from": _id("Id of the source node or group."),
        "to": _id("Id of the target node or group."),
        "label": _text(m.MAX_LABEL_CHARS, label),
        "style": {"enum": list(m.EDGE_STYLES), "default": "solid"},
        "color": {"type": "string", "pattern": m.COLOR_PATTERN,
                  "description": "#rgb, #rrggbb or a CSS colour name; default the theme's."},
        "routing": {"enum": list(m.ROUTINGS), "description": "Default: orthogonal."},
        "arrow": {"enum": list(m.ARROWS), "default": "forward",
                  "description": "Which ends carry an arrowhead."},
    }, ("from", "to"))
    root = _obj({
        "$schema": {"type": "string"},
        "version": {"const": m.SPEC_VERSION},
        "title": _text(m.MAX_TITLE_CHARS, "Diagram title."),
        "theme": {"enum": list(list_themes()), "default": m.ROOT_DEFAULTS["theme"]},
        "layout": {"enum": list(m.LAYOUTS), "default": m.ROOT_DEFAULTS["layout"],
                   "description": "auto places unpinned nodes from the edges; manual needs "
                                  "'at' on every node."},
        "direction": {"enum": list(m.DIRECTIONS), "default": m.ROOT_DEFAULTS["direction"]},
        "caption": _text(m.MAX_CAPTION_CHARS, "Figure caption under the drawing."),
        "groups": {"type": "array", "maxItems": m.MAX_GROUPS, "items": group},
        "nodes": {"type": "array", "minItems": 1, "maxItems": m.MAX_NODES, "items": node},
        "edges": {"type": "array", "maxItems": m.MAX_EDGES, "items": edge},
    }, ("version", "nodes"))
    return {"$schema": "https://json-schema.org/draft/2020-12/schema", "$id": SCHEMA_ID,
            "title": "diagrams-as-code diagram spec", **root,
            "description": f"Declarative diagram spec, version {m.SPEC_VERSION}. Checks a "
                           "schema cannot state (unique ids, resolvable references, no group "
                           "cycles, known icons, valid math markup) are made by "
                           "diagrams_as_code.spec.validate_spec."}
