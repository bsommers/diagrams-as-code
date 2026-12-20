"""Declarative diagram specs: describe a diagram as JSON data instead of Python.

A spec is a JSON object (version 1)::

    {"version": 1, "title": "Request path", "theme": "paper",
     "nodes": [{"id": "web", "label": "Web"}, {"id": "db", "kind": "database"}],
     "edges": [{"from": "web", "to": "db", "label": "SQL"}]}

The pipeline is three small stages, each usable on its own:

1. :func:`parse_spec` (:mod:`.parse`): text -> data, with size, depth, duplicate
   key and NaN checks. JSON only: no YAML, nothing is evaluated.
2. :func:`validate_spec` (:mod:`.validate`): data -> a normalized spec, or a
   :class:`SpecError` listing every problem with a JSON pointer.
3. :func:`build_diagram` (:mod:`.build`): normalized spec -> ``Diagram``.

:func:`load_diagram` runs all three. :func:`to_spec` goes back from a ``Diagram``;
:func:`spec_schema` is the JSON Schema (``docs/diagram-spec.schema.json``). The
vocabulary and limits live in :mod:`.model`.
"""
from __future__ import annotations

import json
import warnings
from pathlib import Path
from typing import Any, Iterable, Union

from diagrams_as_code.spec.build import build_diagram
from diagrams_as_code.spec.export import compact, to_spec
from diagrams_as_code.spec.model import SPEC_VERSION, SpecError
from diagrams_as_code.spec.parse import parse_spec
from diagrams_as_code.spec.schema import spec_schema
from diagrams_as_code.spec.validate import validate_spec

__all__ = ["SPEC_VERSION", "SpecError", "build_diagram", "compact", "dumps", "lint_diagram_spec",
           "load_diagram", "load_spec", "load_spec_file", "parse_spec", "spec_schema", "spec_summary",
           "to_spec", "validate_spec"]

SpecInput = Union[str, bytes, dict]


def load_spec(source: SpecInput) -> dict[str, Any]:
    """Parse (if text) and validate ``source``; returns the normalized spec."""
    data = source if isinstance(source, dict) else parse_spec(source)
    return validate_spec(data)


def load_diagram(source: SpecInput) -> Any:
    """The ``Diagram`` that spec ``source`` (JSON text, bytes or a decoded dict) describes.

    Raises :class:`SpecError` for a bad spec.
    """
    return build_diagram(load_spec(source))


def load_spec_file(path: Union[str, Path]) -> dict[str, Any]:
    """:func:`load_spec` on the bytes of ``path``."""
    return load_spec(Path(path).read_bytes())


def spec_summary(spec: dict[str, Any]) -> dict[str, Any]:
    """Counts and settings of a normalized spec, for a validation report."""
    return {"valid": True, "version": spec["version"], "title": spec["title"],
            "theme": spec["theme"], "layout": spec["layout"], "direction": spec["direction"],
            "nodes": len(spec["nodes"]), "edges": len(spec["edges"]),
            "groups": len(spec["groups"])}


def lint_diagram_spec(spec: dict[str, Any], ignore: Iterable[str] = ()) -> dict[str, Any]:
    """Lay out a normalized spec and return ``{findings, warnings}`` (as ``agent_api`` dicts)."""
    from diagrams_as_code.agent_api import findings_json
    from diagrams_as_code.audit import audit_findings

    skip = set(ignore)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        diag = build_diagram(spec)
        findings = findings_json(f for f in audit_findings(diag) if f.kind not in skip)
    return {"findings": findings, "warnings": [str(w.message) for w in caught]}


def dumps(spec: dict[str, Any]) -> str:
    """``spec`` as indented JSON text, keys in their given order."""
    return json.dumps(spec, indent=2, ensure_ascii=False) + "\n"
