"""Stage 2: decoded data -> a normalized spec, or every problem found.

The result is a fresh dict (never the caller's objects) with each default filled
in, so the build stage needs no checks of its own. Problems are collected rather
than raised one at a time, each with a JSON pointer, so a client can fix them all
in one round. Validation also checks what would otherwise only fail at render
time: icon names, theme names and the math markup in labels.
"""
from __future__ import annotations

import math
from typing import Any, Callable, Optional

from diagrams_as_code.spec import model as m
from diagrams_as_code.spec.model import SpecError, issue

Issues = list[dict[str, str]]


def _known_themes() -> tuple[str, ...]:
    from diagrams_as_code.theme import list_themes
    return tuple(list_themes())


def _icon_ok(name: str) -> bool:
    from diagrams_as_code.shapes import ShapeLibrary
    return ShapeLibrary().has_icon(name)


def _markup_error(text: str) -> Optional[str]:
    """The message of a math-markup error in ``text``, else ``None``."""
    if "$" not in text:
        return None
    from diagrams_as_code.text import rich
    try:
        rich.layout(text)
    except (ValueError, KeyError, RecursionError) as exc:
        return f"bad label markup: {exc}"
    return None


class _Checker:
    def __init__(self) -> None:
        self.issues: Issues = []

    def add(self, path: str, message: str) -> None:
        self.issues.append(issue(path, message))

    def keys(self, obj: dict, allowed: tuple[str, ...], path: str) -> None:
        for key in obj:
            if key not in allowed:
                hint = " (use 'kind')" if key in ("shape", "type") else ""
                self.add(f"{path}/{_esc(key)}", f"unknown key {key!r}{hint}; allowed: "
                         + ", ".join(allowed))

    def text(self, obj: dict, key: str, path: str, limit: int, default: Any = None) -> Any:
        if key not in obj:
            return default
        value = obj[key]
        if not isinstance(value, str):
            self.add(f"{path}/{key}", f"must be a string, not {_type(value)}")
            return default
        if len(value) > limit:
            self.add(f"{path}/{key}", f"is {len(value)} characters; the limit is {limit}")
            return default
        if "\x00" in value:
            self.add(f"{path}/{key}", "must not contain NUL characters")
            return default
        bad = _markup_error(value)
        if bad:
            self.add(f"{path}/{key}", bad)
        return value

    def choice(self, obj: dict, key: str, path: str, options: tuple[str, ...], default: Any) -> Any:
        if key not in obj:
            return default
        value = obj[key]
        if not isinstance(value, str) or value not in options:
            self.add(f"{path}/{key}", f"{value!r} is not one of: {', '.join(options)}")
            return default
        return value

    def ident(self, obj: dict, key: str, path: str, required: bool = True) -> Optional[str]:
        if key not in obj:
            if required:
                self.add(f"{path}/{key}", "is required")
            return None
        value = obj[key]
        if not isinstance(value, str) or not m.ID_RE.match(value):
            self.add(f"{path}/{key}", f"{value!r} is not an id (letters, digits, '_' and '-', "
                     "starting with a letter or '_', at most 64 characters)")
            return None
        return value

    def number(self, value: Any, path: str, lo: float, hi: float) -> Optional[float]:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            self.add(path, f"must be a number, not {_type(value)}")
            return None
        if not math.isfinite(value) or not lo <= value <= hi:
            self.add(path, f"{value!r} is outside {lo:g}..{hi:g}")
            return None
        return float(value)

    def array(self, obj: dict, key: str, path: str, limit: int) -> list:
        if key not in obj:
            return []
        value = obj[key]
        if not isinstance(value, list):
            self.add(f"{path}/{key}", f"must be an array, not {_type(value)}")
            return []
        if len(value) > limit:
            self.add(f"{path}/{key}", f"has {len(value)} items; the limit is {limit}")
            return []
        return value


def _esc(key: Any) -> str:
    """``key`` as one JSON-pointer segment (RFC 6901), cut to 64 characters."""
    return str(key)[:64].replace("~", "~0").replace("/", "~1")


def _type(value: Any) -> str:
    return {dict: "an object", list: "an array", str: "a string", bool: "a boolean",
            type(None): "null", int: "a number", float: "a number"}.get(type(value), "a value")


def _items(c: _Checker, raw: list, path: str, fn: Callable[[_Checker, dict, str], Optional[dict]]) -> list[dict]:
    out = []
    for i, item in enumerate(raw):
        where = f"{path}/{i}"
        if not isinstance(item, dict):
            c.add(where, f"must be an object, not {_type(item)}")
            continue
        got = fn(c, item, where)
        if got is not None:
            out.append(got)
    return out


def _group(c: _Checker, g: dict, path: str) -> Optional[dict]:
    c.keys(g, m.GROUP_KEYS, path)
    gid = c.ident(g, "id", path)
    out: dict[str, Any] = {"id": gid, "label": c.text(g, "label", path, m.MAX_LABEL_CHARS, gid)}
    parent = c.ident(g, "parent", path, required=False)
    if parent:
        out["parent"] = parent
    return out if gid else None


def _metadata(c: _Checker, raw: Any, path: str) -> Optional[dict[str, str]]:
    if not isinstance(raw, dict):
        c.add(path, f"must be an object, not {_type(raw)}")
        return None
    if len(raw) > m.MAX_METADATA_ITEMS:
        c.add(path, f"has {len(raw)} entries; the limit is {m.MAX_METADATA_ITEMS}")
        return None
    out = {}
    for key, value in raw.items():
        if len(key) > m.MAX_METADATA_KEY_CHARS or not key.strip():
            c.add(f"{path}/{_esc(key)}", f"key must be 1..{m.MAX_METADATA_KEY_CHARS} characters")
        elif not isinstance(value, str) or len(value) > m.MAX_METADATA_VALUE_CHARS:
            c.add(f"{path}/{_esc(key)}", f"must be a string of at most "
                  f"{m.MAX_METADATA_VALUE_CHARS} characters")
        else:
            out[key] = value
    return out


def _node(c: _Checker, n: dict, path: str) -> Optional[dict]:
    c.keys(n, m.NODE_KEYS, path)
    nid = c.ident(n, "id", path)
    out: dict[str, Any] = {"id": nid, "label": c.text(n, "label", path, m.MAX_LABEL_CHARS, nid),
                           "kind": c.choice(n, "kind", path, m.KINDS, "box")}
    if "icon" in n:
        icon = n["icon"]
        if not isinstance(icon, str) or len(icon) > 64 or not _icon_ok(icon):
            c.add(f"{path}/icon", f"unknown icon {icon!r}; list them with "
                  "`diagrams-as-code icons` or the list_icons MCP tool")
        else:
            out["icon"] = icon
    group = c.ident(n, "group", path, required=False)
    if group:
        out["group"] = group
    for key, default in (("width", m.DEFAULT_NODE_WIDTH), ("height", m.DEFAULT_NODE_HEIGHT)):
        size = c.number(n[key], f"{path}/{key}", m.MIN_SIZE, m.MAX_SIZE) if key in n else None
        out[key] = default if size is None else size
    if "at" in n:
        at = n["at"]
        if not isinstance(at, list) or len(at) != 2:
            c.add(f"{path}/at", "must be [x, y]")
        else:
            xy = [c.number(v, f"{path}/at/{i}", 0.0, m.MAX_COORD) for i, v in enumerate(at)]
            if None not in xy:
                out["at"] = xy
    if "metadata" in n:
        meta = _metadata(c, n["metadata"], f"{path}/metadata")
        if meta:
            out["metadata"] = meta
    return out if nid else None


def _edge(c: _Checker, e: dict, path: str) -> Optional[dict]:
    c.keys(e, m.EDGE_KEYS, path)
    out: dict[str, Any] = {"from": c.ident(e, "from", path), "to": c.ident(e, "to", path),
                           "label": c.text(e, "label", path, m.MAX_LABEL_CHARS, ""),
                           "style": c.choice(e, "style", path, m.EDGE_STYLES, "solid"),
                           "arrow": c.choice(e, "arrow", path, m.ARROWS, "forward")}
    if "color" in e:
        color = e["color"]
        if not isinstance(color, str) or not m.COLOR_RE.match(color):
            c.add(f"{path}/color", f"{color!r} is not a colour (#rgb, #rrggbb or a CSS name)")
        else:
            out["color"] = color
    routing = c.choice(e, "routing", path, m.ROUTINGS, None)
    if routing:
        out["routing"] = routing
    return out if out["from"] and out["to"] else None


def _ancestors(gid: str, parents: dict[str, Optional[str]]) -> list[str]:
    """``gid``'s ancestors, nearest first; stops (without looping) at a cycle."""
    chain: list[str] = []
    cur = parents.get(gid)
    while cur is not None and cur not in chain and cur != gid:
        chain.append(cur)
        cur = parents.get(cur)
    return chain


def _references(c: _Checker, spec: dict) -> None:
    """Uniqueness, dangling references, cycles, empty groups and impossible edges."""
    seen: dict[str, str] = {}
    for kind, items in (("groups", spec["groups"]), ("nodes", spec["nodes"])):
        for i, item in enumerate(items):
            if item["id"] in seen:
                c.add(f"/{kind}/{i}/id", f"duplicate id {item['id']!r} (first used in "
                      f"{seen[item['id']]}); node and group ids share one namespace")
            else:
                seen[item["id"]] = f"/{kind}/{i}"
    groups = {g["id"]: g for g in spec["groups"]}
    parents = {g["id"]: g.get("parent") for g in spec["groups"]}
    for i, g in enumerate(spec["groups"]):
        if g.get("parent") is not None and g["parent"] not in groups:
            c.add(f"/groups/{i}/parent", f"no group has id {g['parent']!r}")
            parents[g["id"]] = None
    for i, g in enumerate(spec["groups"]):
        cur, chain = g["id"], []
        while cur is not None and cur not in chain:
            chain.append(cur)
            cur = parents.get(cur)
        if cur is not None:
            c.add(f"/groups/{i}/parent", f"group {g['id']!r} is inside itself (a parent cycle)")
            parents[g["id"]] = None
        elif len(chain) > m.MAX_GROUP_DEPTH:
            c.add(f"/groups/{i}/parent", f"groups nest {len(chain)} deep; the limit is "
                  f"{m.MAX_GROUP_DEPTH}")
    filled: set[str] = set()
    nodes = {n["id"] for n in spec["nodes"]}
    for i, n in enumerate(spec["nodes"]):
        if "group" in n:
            if n["group"] not in groups:
                c.add(f"/nodes/{i}/group", f"no group has id {n['group']!r}")
            else:
                filled.update([n["group"], *_ancestors(n["group"], parents)])
        if spec["layout"] == "manual" and "at" not in n:
            c.add(f"/nodes/{i}/at", "is required when layout is 'manual'")
    for i, g in enumerate(spec["groups"]):
        if g["id"] not in filled:
            c.add(f"/groups/{i}", f"group {g['id']!r} contains no nodes")
    member = {n["id"]: n.get("group") for n in spec["nodes"]}
    for i, e in enumerate(spec["edges"]):
        for end in ("from", "to"):
            if e[end] not in nodes and e[end] not in groups:
                c.add(f"/edges/{i}/{end}", f"no node or group has id {e[end]!r}")
        if e["from"] == e["to"]:
            c.add(f"/edges/{i}", f"edge from {e['from']!r} to itself; self-loops are not supported")
            continue
        for outer, inner in ((e["from"], e["to"]), (e["to"], e["from"])):
            home = member.get(inner) if inner in nodes else inner
            if outer in groups and home is not None and outer in [home, *_ancestors(home, parents)]:
                c.add(f"/edges/{i}", f"edge joins group {outer!r} to {inner!r}, which is "
                      "inside it")
                break


def validate_spec(data: Any) -> dict[str, Any]:
    """Check decoded spec ``data`` and return it normalized. Raises :class:`SpecError`."""
    c = _Checker()
    if not isinstance(data, dict):
        raise SpecError([issue("", f"a spec must be a JSON object, not {_type(data)}")])
    c.keys(data, m.ROOT_KEYS, "")
    version = data.get("version")
    if "version" not in data:
        c.add("/version", f"is required; use {m.SPEC_VERSION}")
    elif isinstance(version, bool) or version != m.SPEC_VERSION:
        c.add("/version", f"{version!r} is not supported; this release reads version "
              f"{m.SPEC_VERSION}")
    if "$schema" in data and not isinstance(data["$schema"], str):
        c.add("/$schema", "must be a string")
    spec: dict[str, Any] = {
        "version": m.SPEC_VERSION,
        "title": c.text(data, "title", "", m.MAX_TITLE_CHARS, m.ROOT_DEFAULTS["title"]),
        "theme": c.choice(data, "theme", "", _known_themes(), m.ROOT_DEFAULTS["theme"]),
        "layout": c.choice(data, "layout", "", m.LAYOUTS, m.ROOT_DEFAULTS["layout"]),
        "direction": c.choice(data, "direction", "", m.DIRECTIONS, m.ROOT_DEFAULTS["direction"]),
    }
    caption = c.text(data, "caption", "", m.MAX_CAPTION_CHARS)
    if caption:
        spec["caption"] = caption
    if "nodes" not in data:
        c.add("/nodes", "is required: a spec needs at least one node")
    raw_nodes = c.array(data, "nodes", "", m.MAX_NODES)
    if "nodes" in data and isinstance(data["nodes"], list) and not data["nodes"]:
        c.add("/nodes", "must hold at least one node")
    spec["groups"] = _items(c, c.array(data, "groups", "", m.MAX_GROUPS), "/groups", _group)
    spec["nodes"] = _items(c, raw_nodes, "/nodes", _node)
    spec["edges"] = _items(c, c.array(data, "edges", "", m.MAX_EDGES), "/edges", _edge)
    if not c.issues:
        _references(c, spec)
    if c.issues:
        raise SpecError(c.issues)
    return spec
