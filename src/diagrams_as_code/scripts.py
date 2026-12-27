"""Discover diagram scripts without executing them and load trusted Python scripts.

Discovery parses candidates with the AST. Loading executes the script in the
current process, so MCP delegates that step to its resource-limited worker.
"""
from __future__ import annotations

import ast
import importlib.util
import sys
from pathlib import Path
from typing import Optional

from diagrams_as_code.diagram import Diagram


def _scan(path: Path) -> tuple[bool, Optional[Exception]]:
    """``(has_diagram, error)`` for a candidate script found while scanning a directory.

    ``error`` is set when the file could not even be parsed, as distinct from a file
    that parses cleanly but simply defines no ``diagram()`` (a helper module).
    """
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (OSError, SyntaxError, UnicodeDecodeError) as exc:
        return False, exc
    has_diagram = any(isinstance(n, ast.FunctionDef) and n.name == "diagram" for n in tree.body)
    return has_diagram, None


def discover(
    paths: list[Path], errors: Optional[list[tuple[Path, Exception]]] = None
) -> list[tuple[Path, Path]]:
    """Scripts to render, each with its output subdirectory.

    A directly named path is always included, unchecked (a syntax error there
    surfaces through the normal load path). When scanning a directory, a ``*.py``
    file that cannot be parsed is appended to ``errors`` as ``(path, exception)``
    instead of being silently dropped; a file that parses but defines no
    ``diagram()`` is skipped without error, since that's how helper modules are
    excluded.
    """
    found: list[tuple[Path, Path]] = []
    for path in paths:
        if path.is_dir():
            for script in sorted(path.rglob("*.py")):
                has_diagram, exc = _scan(script)
                if exc is not None:
                    if errors is not None:
                        errors.append((script, exc))
                    continue
                if has_diagram:
                    found.append((script, script.parent.relative_to(path)))
        else:
            found.append((path, Path(".")))
    return found


_loaded = 0


def load_script(path: Path) -> tuple[Diagram, str]:
    """Run a script and return ``(diagram(), output stem)``."""
    global _loaded
    _loaded += 1
    spec = importlib.util.spec_from_file_location(f"_dac_script_{_loaded}_{path.stem}", path)
    if spec is None or spec.loader is None:
        raise ValueError("cannot be loaded as a Python module")
    module = importlib.util.module_from_spec(spec)
    # Let the script import helper modules that sit beside it.
    script_dir = str(path.resolve().parent)
    sys.path.insert(0, script_dir)
    try:
        try:
            spec.loader.exec_module(module)
            build = getattr(module, "diagram", None)
            if not callable(build):
                raise ValueError("defines no diagram() function")
            diag = build()
        except SystemExit as exc:
            raise RuntimeError(f"script called sys.exit({exc.code!r}) while loading") from exc
    finally:
        try:
            sys.path.remove(script_dir)
        except ValueError:
            pass
    if not isinstance(diag, Diagram):
        raise ValueError(f"diagram() returned {type(diag).__name__}, not Diagram")
    return diag, str(getattr(module, "OUTPUT_STEM", path.stem))
