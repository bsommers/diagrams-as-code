"""Shared MCP argument checks and delivery for script and spec tools."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Optional

from diagrams_as_code import agent_api
from diagrams_as_code.output import FORMATS, OUTPUT_FORMATS
from diagrams_as_code.sandbox import SandboxError
from diagrams_as_code.theme import list_themes


class ToolError(Exception):
    """A failure the client should see as a tool result with ``isError`` set."""

    def __init__(self, message: str, code: str = "invalid_argument",
                 line: Optional[int] = None, issues: Optional[list] = None) -> None:
        super().__init__(message)
        self.code = code
        self.line = line
        self.issues = issues


def _inside(root: Path, raw: Any, what: str) -> Path:
    if not isinstance(raw, str):
        raise ToolError(f"{what} must be a string")
    path = (root / raw).resolve()
    if path != root and root not in path.parents:
        raise ToolError(f"{what} {raw!r} is outside the server root", "path_outside_root")
    return path


def _from_sandbox(root: Path, exc: SandboxError) -> ToolError:
    return ToolError(_clean(root, str(exc)), exc.code, exc.line)


def _check_outputs(root: Path, dest: Path, stem: str) -> None:
    """Refuse a script-chosen stem or an existing symlink that would write outside root."""
    if not stem or "/" in stem or "\\" in stem or stem in (".", "..") or ".." in Path(stem).parts:
        raise ToolError(f"output name {stem!r} is not a plain file stem", "output_error")
    for output in OUTPUT_FORMATS.values():
        target = dest / (stem + output.suffix)
        if target.is_symlink() or not (target.resolve().parent == root
                                       or root in target.resolve().parents):
            raise ToolError(f"refusing to write {_rel(root, target)}: it leaves the server root",
                            "output_error")


def _rel(root: Path, path: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return path.name  # never leak an absolute path outside the root


def _clean(root: Path, text: str) -> str:
    """Drop the server root's absolute path from a message sent to the client."""
    return agent_api.scrub(text, {str(root): ".", os.path.realpath(root): "."})


def _clip(text: str) -> tuple[str, bool]:
    return text[:agent_api.MAX_INLINE_CHARS], len(text) > agent_api.MAX_INLINE_CHARS


def _render_plan(root: Path, args: dict) -> tuple:
    """Check the output arguments of render_source / render_spec.

    Returns ``(formats, theme, out_dir, inline, name)``.
    """
    formats = args.get("formats") or ["svg"]
    bad = sorted(set(formats) - set(FORMATS))
    if bad:
        raise ToolError(f"unknown format {', '.join(bad)}; choose from {', '.join(FORMATS)}")
    theme = args.get("theme")
    if theme and theme not in list_themes():
        raise ToolError(f"unknown theme {theme!r}; choose from {', '.join(list_themes())}")
    out_dir = _inside(root, args["out"], "out") if args.get("out") else None
    inline = args.get("inline", out_dir is None)
    if out_dir is None and not inline:
        raise ToolError("nothing to return: set inline=true or give an out directory")
    if inline and not out_dir and any(not OUTPUT_FORMATS[f].inline for f in formats):
        raise ToolError("png and pdf are binary; give an out directory to write them")
    name = args.get("name")
    if name is not None:
        try:
            agent_api.plain_name(name, "name")
        except ValueError as exc:
            raise ToolError(str(exc)) from None
    return formats, theme, out_dir, inline, name


def _deliver(root: Path, result: dict, formats: list, out_dir: Optional[Path],
             inline: bool) -> dict:
    """Write a sandbox render result under ``out_dir`` and/or return its text inline."""
    wanted = set(formats)
    stem = result["stem"]
    out: dict = {"stem": stem, "written": []}
    if out_dir is not None:
        _check_outputs(root, out_dir, stem)
        out_dir.mkdir(parents=True, exist_ok=True)
        for fmt in FORMATS:
            if fmt in wanted and fmt in result["files"]:
                fname, data = result["files"][fmt]
                (out_dir / fname).write_bytes(data)
                out["written"].append({"format": fmt, "file": _rel(root, out_dir / fname)})
    if inline:
        for fmt, output in OUTPUT_FORMATS.items():
            if output.inline and fmt in result["files"] and (fmt == "svg" or fmt in wanted):
                text = result["files"][fmt][1].decode("utf-8", "replace")
                out[fmt], out[f"{fmt}_truncated"] = _clip(text)
                out[f"{fmt}_chars"] = len(text)
    return out
