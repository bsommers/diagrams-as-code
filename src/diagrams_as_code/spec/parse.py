"""Stage 1: spec text -> plain Python data, refusing anything JSON should not carry.

Only JSON is read (the standard library has no YAML parser, and this package
takes no dependencies). On top of ``json.loads`` this refuses text over
``MAX_SPEC_CHARS``, nesting deeper than ``MAX_DEPTH`` (checked before decoding,
so a hostile ``[[[[...`` never reaches the recursive decoder), duplicate object
keys, and the non-standard ``NaN`` / ``Infinity`` literals. Nothing is evaluated.
"""
from __future__ import annotations

import json
from typing import Any, Union

from diagrams_as_code.spec.model import MAX_DEPTH, MAX_SPEC_CHARS, SpecError, issue


def _depth_ok(text: str) -> bool:
    """True if no array/object nests deeper than ``MAX_DEPTH``, strings ignored."""
    depth, in_str, escaped = 0, False, False
    for ch in text:
        if in_str:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_str = False
        elif ch == '"':
            in_str = True
        elif ch in "[{":
            depth += 1
            if depth > MAX_DEPTH:
                return False
        elif ch in "]}":
            depth -= 1
    return True


def _no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate key {key!r}")
        out[key] = value
    return out


def _no_constant(name: str) -> Any:
    raise ValueError(f"{name} is not valid JSON")


def parse_spec(text: Union[str, bytes]) -> Any:
    """Decode spec ``text`` (UTF-8 bytes or str). Raises :class:`SpecError`."""
    if isinstance(text, (bytes, bytearray)):
        if len(text) > 4 * MAX_SPEC_CHARS:
            raise SpecError([issue("", f"spec is over {MAX_SPEC_CHARS} characters")])
        try:
            text = bytes(text).decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise SpecError([issue("", f"spec is not UTF-8 text: {exc.reason}")]) from None
    if not isinstance(text, str):
        raise SpecError([issue("", f"spec text must be str or bytes, not {type(text).__name__}")])
    text = text.removeprefix("﻿")  # a byte-order mark some editors write
    if len(text) > MAX_SPEC_CHARS:
        raise SpecError([issue("", f"spec is {len(text)} characters; the limit is {MAX_SPEC_CHARS}")])
    if not text.strip():
        raise SpecError([issue("", "spec is empty")])
    if not _depth_ok(text):
        raise SpecError([issue("", f"spec nests deeper than {MAX_DEPTH} levels")])
    try:
        return json.loads(text, object_pairs_hook=_no_duplicates, parse_constant=_no_constant)
    except json.JSONDecodeError as exc:
        raise SpecError([issue("", f"invalid JSON: {exc.msg} at line {exc.lineno} column "
                                   f"{exc.colno}")], line=exc.lineno) from None
    except (ValueError, RecursionError) as exc:
        raise SpecError([issue("", f"invalid JSON: {exc}")]) from None
