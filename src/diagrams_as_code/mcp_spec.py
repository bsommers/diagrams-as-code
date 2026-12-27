"""Discover, validate, render and lint declarative specs through MCP.

Split out of :mod:`diagrams_as_code.mcp`, which registers them in ``TOOLS``. The shared
helpers (``ToolError``, path and sandbox handling) live in ``mcp`` and are imported
lazily inside each function, so there is no import cycle.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from diagrams_as_code import agent_api
from diagrams_as_code.sandbox import Limits, SandboxError
from diagrams_as_code.sandbox import run as run_sandboxed

_STR = {"type": "string"}

_ISSUES = {"type": "array", "description": "invalid_spec only: every problem found",
           "items": {"type": "object", "properties": {
               "path": {**_STR, "description": "JSON pointer into the spec"}, "message": _STR}}}
_SPEC = {"type": ["object", "string"], "description": "A declarative diagram spec (version 1): "
         "the JSON object itself, or its JSON text. Schema: docs/diagram-spec.schema.json. It "
         "is data; nothing in it is executed. Give this or 'path'"}
_SPEC_PATH = {**_STR, "description": "a .json spec file relative to the root, instead of 'spec'"}

def _spec(root: Path, args: dict) -> dict:
    """The validated spec named by ``spec`` (object or JSON text) or ``path`` (a file)."""
    from diagrams_as_code import spec as dspec
    from diagrams_as_code.mcp import ToolError, _inside

    if ("spec" in args) == ("path" in args):
        raise ToolError("give exactly one of 'spec' (the spec itself) or 'path' (a spec file)")
    try:
        if "path" in args:
            target = _inside(root, args["path"], "path")
            if not target.is_file():
                raise ToolError(f"{args['path']!r} is not a file", "not_found")
            if target.stat().st_size > 4 * dspec.model.MAX_SPEC_CHARS:
                raise ToolError(f"{args['path']!r} is too large to be a spec", "invalid_spec")
            return dspec.load_spec(target.read_bytes())
        return dspec.load_spec(args["spec"])
    except dspec.SpecError as exc:
        raise ToolError(str(exc), exc.code, exc.line, exc.issues) from None


def tool_get_spec_schema(root: Path, args: dict, limits: Limits = Limits()) -> dict:
    """Return the installed schema without requiring a checkout or a worker."""
    from diagrams_as_code.spec import SPEC_VERSION, spec_schema

    return {"version": SPEC_VERSION, "schema": spec_schema()}


def tool_validate_spec(root: Path, args: dict, limits: Limits = Limits()) -> Any:
    from diagrams_as_code import spec as dspec

    spec = _spec(root, args)
    return {**dspec.spec_summary(spec), "normalized": dspec.compact(spec)}


def tool_render_spec(root: Path, args: dict, limits: Limits = Limits()) -> Any:
    from diagrams_as_code.mcp import _deliver, _from_sandbox, _render_plan

    spec = _spec(root, {k: v for k, v in args.items() if k in ("spec", "path")})
    formats, theme, out_dir, inline, name = _render_plan(root, args)
    if theme:
        spec["theme"] = theme
    try:
        result = run_sandboxed({"op": "render", "spec": spec, "formats": formats, "inline": inline,
                                "stem": name}, limits)
    except SandboxError as exc:
        raise _from_sandbox(root, exc) from None
    return _deliver(root, result, formats, out_dir, inline)


def tool_lint_spec(root: Path, args: dict, limits: Limits = Limits()) -> Any:
    from diagrams_as_code.mcp import _from_sandbox

    spec = _spec(root, {k: v for k, v in args.items() if k in ("spec", "path")})
    ignore = set(args.get("ignore") or [])
    try:
        result = run_sandboxed({"op": "lint", "spec": spec, "ignore": sorted(ignore)}, limits)
    except SandboxError as exc:
        raise _from_sandbox(root, exc) from None
    findings = result["findings"] + agent_api.findings_json((), result["warnings"])
    return {"checked": 1, "count": len(findings), "findings": findings}
