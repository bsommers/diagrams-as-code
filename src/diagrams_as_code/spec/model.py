"""The vocabulary and size limits of the declarative diagram spec, version 1.

Every other stage (parse, validate, build, export, the JSON Schema) reads its
enums and caps from here, so they cannot disagree. A spec is untrusted input:
the caps bound both memory and the auto-layout's running time, which grows
faster than linearly with the number of edges (measured on this engine: 100
nodes and 120 edges lay out in about 5 s; 100 nodes and 200 dense random edges
in about 50 s).
"""
from __future__ import annotations

import re
from typing import Any, Optional

#: The one spec version this release reads and writes.
SPEC_VERSION = 1

#: Error code of every spec problem (see ``agent_api.ERROR_CODES``).
ERROR_CODE = "invalid_spec"

MAX_SPEC_CHARS = 1_000_000   # characters of spec text
MAX_DEPTH = 12               # nesting of JSON arrays and objects
MAX_NODES = 250
MAX_EDGES = 500
MAX_GROUPS = 100
MAX_GROUP_DEPTH = 8          # groups inside groups
MAX_TITLE_CHARS = 200
MAX_LABEL_CHARS = 500
MAX_CAPTION_CHARS = 1000
MAX_METADATA_ITEMS = 20
MAX_METADATA_KEY_CHARS = 64
MAX_METADATA_VALUE_CHARS = 500
MAX_ISSUES = 50              # problems reported for one spec
MIN_SIZE, MAX_SIZE = 20.0, 1000.0      # node width and height, px
MAX_COORD = 10_000.0                   # largest ``at`` coordinate, px

DEFAULT_NODE_WIDTH = 130.0   # the defaults of ``Diagram.shape``
DEFAULT_NODE_HEIGHT = 60.0

KINDS: tuple[str, ...] = ("box", "icon", "cylinder", "database", "server_rack", "cloud", "diamond")
LAYOUTS: tuple[str, ...] = ("auto", "manual")
DIRECTIONS: tuple[str, ...] = ("LR", "TB")
EDGE_STYLES: tuple[str, ...] = ("solid", "dashed", "dotted")
ROUTINGS: tuple[str, ...] = ("orthogonal", "direct", "curve")
ARROWS: tuple[str, ...] = ("forward", "back", "both", "none")

ID_PATTERN = r"^[A-Za-z_][A-Za-z0-9_-]{0,63}$"
COLOR_PATTERN = r"^(#[0-9A-Fa-f]{3}|#[0-9A-Fa-f]{6}|[A-Za-z]{1,30})$"
ID_RE = re.compile(ID_PATTERN)
COLOR_RE = re.compile(COLOR_PATTERN)

ROOT_KEYS = ("$schema", "version", "title", "theme", "layout", "direction", "caption",
             "groups", "nodes", "edges")
NODE_KEYS = ("id", "label", "kind", "icon", "group", "width", "height", "at", "metadata")
GROUP_KEYS = ("id", "label", "parent")
EDGE_KEYS = ("from", "to", "label", "style", "color", "routing", "arrow")

#: Spec defaults; a normalized spec omits a key whose value equals its default.
ROOT_DEFAULTS: dict[str, Any] = {"title": "Diagram", "theme": "iiot_dark_gold",
                                 "layout": "auto", "direction": "LR"}
NODE_DEFAULTS: dict[str, Any] = {"kind": "box", "width": DEFAULT_NODE_WIDTH,
                                 "height": DEFAULT_NODE_HEIGHT}
EDGE_DEFAULTS: dict[str, Any] = {"label": "", "style": "solid", "arrow": "forward"}

#: ``arrow`` -> (arrow_head, arrow_tail) of ``Diagram.edge``.
ARROW_FLAGS: dict[str, tuple[bool, bool]] = {"forward": (True, False), "back": (False, True),
                                             "both": (True, True), "none": (False, False)}


class SpecError(ValueError):
    """A spec that cannot be parsed, validated or built.

    ``issues`` lists every problem found (up to ``MAX_ISSUES``) as
    ``{"path": JSON pointer, "message": ...}``; ``line`` is set for a JSON syntax
    error. :meth:`to_dict` gives the structured error the CLI and MCP return.
    """

    code = ERROR_CODE

    def __init__(self, issues: list[dict[str, str]], line: Optional[int] = None) -> None:
        self.issues = issues[:MAX_ISSUES]
        self.line = line
        first = self.issues[0] if self.issues else {"path": "", "message": "invalid spec"}
        more = len(issues) - 1
        where = first["path"] or "/"
        super().__init__(f"{where}: {first['message']}"
                         + (f" (and {more} more problem{'s' if more != 1 else ''})" if more else ""))

    def to_dict(self) -> dict[str, Any]:
        """``{code, message, line?, issues}``: the shape of ``agent_api.error_dict`` plus issues."""
        out: dict[str, Any] = {"code": self.code, "message": str(self)}
        if self.line is not None:
            out["line"] = self.line
        out["issues"] = list(self.issues)
        return out


def issue(path: str, message: str) -> dict[str, str]:
    """One problem: a JSON pointer into the spec and what is wrong there."""
    return {"path": path, "message": message}
