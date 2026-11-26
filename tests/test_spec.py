"""The declarative JSON spec pipeline: parse -> validate -> build, export and schema."""
import json
from pathlib import Path

import pytest

from diagrams_as_code import Diagram, Shape
from diagrams_as_code.audit import audit_findings
from diagrams_as_code.spec import (SpecError, build_diagram, compact, load_diagram, load_spec,
                                   parse_spec, spec_schema, to_spec, validate_spec)
from diagrams_as_code.spec import model as m

REPO = Path(__file__).resolve().parents[1]
SPECS = sorted((REPO / "examples" / "specs").glob("*.json"))
MINI = {"version": 1, "nodes": [{"id": "a"}, {"id": "b"}], "edges": [{"from": "a", "to": "b"}]}


def issues(source):
    with pytest.raises(SpecError) as info:
        load_spec(source)
    assert info.value.code == "invalid_spec"
    return {i["path"]: i["message"] for i in info.value.issues}


# --- valid specs ---------------------------------------------------------------

def test_minimal_spec_fills_defaults():
    spec = load_spec(MINI)
    assert spec["title"] == "Diagram" and spec["layout"] == "auto" and spec["direction"] == "LR"
    assert spec["theme"] == "iiot_dark_gold"  # the library's own default
    assert spec["nodes"][0] == {"id": "a", "label": "a", "kind": "box", "width": 130.0, "height": 60.0}
    assert spec["edges"][0] == {"from": "a", "to": "b", "label": "", "style": "solid", "arrow": "forward"}


def test_load_spec_does_not_keep_the_callers_objects():
    raw = json.loads(json.dumps(MINI))
    spec = load_spec(raw)
    spec["nodes"][0]["label"] = "changed"
    assert "label" not in raw["nodes"][0]


def test_text_bytes_and_dict_give_the_same_spec():
    text = json.dumps(MINI)
    assert load_spec(text) == load_spec(text.encode()) == load_spec(MINI)
    assert load_spec("﻿" + text) == load_spec(MINI)


def test_build_matches_the_equivalent_python_script():
    spec = {"version": 1, "title": "Request path", "theme": "paper", "nodes": [
        {"id": "web", "label": "Web"}, {"id": "db", "label": "Database", "kind": "database",
                                         "icon": "database"}],
            "edges": [{"from": "web", "to": "db", "label": "SQL", "style": "dashed"}]}
    with Diagram("Request path", theme="paper", layout="auto", direction="LR") as d:
        web = d.shape("Web", id="web")
        db = d.shape("Database", kind="database", icon="database", id="db")
        web >> d.edge("SQL", style="dashed") >> db
    assert load_diagram(spec).render_svg() == d.render_svg()


def test_groups_nest_and_edges_reach_groups():
    spec = {"version": 1, "theme": "paper",
            "groups": [{"id": "outer", "label": "Outer"}, {"id": "inner", "parent": "outer"}],
            "nodes": [{"id": "a", "group": "inner"}, {"id": "b", "group": "outer"}, {"id": "c"}],
            "edges": [{"from": "a", "to": "b"}, {"from": "outer", "to": "c", "arrow": "both"}]}
    d = load_diagram(spec)
    groups = {g.id: g for g in d.groups}
    shapes = {s.id: s for s in d.shapes}
    assert shapes["a"].parent is groups["inner"] and groups["inner"].parent is groups["outer"]
    assert shapes["b"].parent is groups["outer"] and shapes["c"].parent is None
    assert d.edges[1].source is groups["outer"] and d.edges[1].arrow_tail and d.edges[1].arrow_head
    assert groups["inner"].label == "inner"
    assert audit_findings(d) == []


def test_edge_options_reach_the_edge():
    spec = {**MINI, "edges": [{"from": "a", "to": "b", "label": "x", "style": "dotted",
                               "color": "#c00", "routing": "curve", "arrow": "none"}]}
    e = load_diagram(spec).edges[0]
    assert (e.label, e.style, e.color, e.routing.value, e.arrow_head, e.arrow_tail) == \
        ("x", "dotted", "#c00", "curve", False, False)


def test_manual_layout_pins_every_node():
    spec = {"version": 1, "layout": "manual", "nodes": [
        {"id": "a", "at": [40, 40]}, {"id": "b", "at": [300, 40], "width": 90, "height": 50}]}
    d = load_diagram(spec)
    a, b = d.shapes
    assert (a.bounds.x, a.bounds.y) == (40, 40) and (b.bounds.x, b.bounds.y) == (300, 40)
    assert d.layout == "manual"


def test_caption_and_metadata(tmp_path):
    spec = {**MINI, "caption": "**Figure 1:** $x^2$",
            "nodes": [{"id": "a", "metadata": {"vendor": "ACME"}}, {"id": "b"}]}
    d = load_diagram(spec)
    assert d.shapes[0].metadata == {"vendor": "ACME"}
    d.generate_readme("x.svg", tmp_path / "x_README.md")
    assert "vendor: ACME" in (tmp_path / "x_README.md").read_text()
    assert any(type(s).__name__ == "Caption" for s in d.shapes)


def test_declaration_order_is_kept_around_groups():
    spec = {"version": 1, "groups": [{"id": "g"}],
            "nodes": [{"id": "a"}, {"id": "b", "group": "g"}, {"id": "c"}, {"id": "d", "group": "g"}]}
    assert [s.id for s in load_diagram(spec).shapes] == ["a", "b", "d", "c"]


def test_icon_aliases_are_accepted():
    from diagrams_as_code.shapes import ShapeLibrary
    alias = next(iter(ShapeLibrary._ICON_ALIASES))
    load_spec({"version": 1, "nodes": [{"id": "a", "icon": alias}]})


# --- invalid specs: precise, collected errors ----------------------------------

def test_every_problem_is_reported_with_a_pointer():
    found = issues({"version": 2, "title": 5, "theme": "dark", "layout": "grid",
                    "nodes": [{"id": "1x", "shape": "box"}, {"id": "ok", "kind": "hexagon",
                                                              "width": -1, "at": [1]}],
                    "edges": [{"from": "a"}], "extra": True})
    assert set(found) >= {"/version", "/title", "/theme", "/layout", "/nodes/0/id",
                          "/nodes/0/shape", "/nodes/1/kind", "/nodes/1/width", "/nodes/1/at",
                          "/edges/0/to", "/extra"}
    assert "use 'kind'" in found["/nodes/0/shape"]
    assert "iiot_dark_gold" in found["/theme"]


@pytest.mark.parametrize("data, path, words", [
    ({"nodes": [{"id": "a"}]}, "/version", "required"),
    ({"version": True, "nodes": [{"id": "a"}]}, "/version", "not supported"),
    ({"version": 1}, "/nodes", "at least one"),
    ({"version": 1, "nodes": []}, "/nodes", "at least one"),
    ({"version": 1, "nodes": {}}, "/nodes", "array"),
    ({"version": 1, "nodes": [1]}, "/nodes/0", "object"),
    ({"version": 1, "nodes": [{"label": "x"}]}, "/nodes/0/id", "required"),
    ({"version": 1, "nodes": [{"id": "a", "icon": "nope"}]}, "/nodes/0/icon", "unknown icon"),
    ({"version": 1, "nodes": [{"id": "a", "label": "$\\nosuch$"}]}, "/nodes/0/label", "markup"),
    ({"version": 1, "nodes": [{"id": "a", "width": True}]}, "/nodes/0/width", "number"),
    ({"version": 1, "nodes": [{"id": "a", "height": 5000}]}, "/nodes/0/height", "outside"),
    ({"version": 1, "nodes": [{"id": "a", "at": [1, -1]}]}, "/nodes/0/at/1", "outside"),
    ({"version": 1, "nodes": [{"id": "a", "metadata": {"k": 1}}]}, "/nodes/0/metadata/k", "string"),
    ({"version": 1, "nodes": [{"id": "a", "metadata": []}]}, "/nodes/0/metadata", "object"),
    ({"version": 1, "nodes": [{"id": "a", "label": "x\x00"}]}, "/nodes/0/label", "NUL"),
    ({"version": 1, "nodes": [{"id": "a"}], "edges": [{"from": "a", "to": "a"}]}, "/edges/0", "itself"),
    ({"version": 1, "nodes": [{"id": "a"}], "edges": [{"from": "a", "to": "b"}]}, "/edges/0/to", "no node"),
    ({**MINI, "edges": [{"from": "a", "to": "b", "color": "red;x"}]}, "/edges/0/color", "colour"),
    ({**MINI, "edges": [{"from": "a", "to": "b", "routing": "spline"}]}, "/edges/0/routing", "one of"),
    ({"version": 1, "nodes": [{"id": "a"}, {"id": "a"}]}, "/nodes/1/id", "duplicate"),
    ({"version": 1, "groups": [{"id": "a"}], "nodes": [{"id": "a"}]}, "/nodes/0/id", "namespace"),
    ({"version": 1, "nodes": [{"id": "a", "group": "g"}]}, "/nodes/0/group", "no group"),
    ({"version": 1, "groups": [{"id": "g"}], "nodes": [{"id": "a"}]}, "/groups/0", "no nodes"),
    ({"version": 1, "groups": [{"id": "g", "parent": "h"}, {"id": "h", "parent": "g"}],
      "nodes": [{"id": "a", "group": "g"}]}, "/groups/0/parent", "cycle"),
    ({"version": 1, "groups": [{"id": "g", "parent": "x"}], "nodes": [{"id": "a", "group": "g"}]},
     "/groups/0/parent", "no group"),
    ({"version": 1, "groups": [{"id": "g"}], "nodes": [{"id": "a", "group": "g"}],
      "edges": [{"from": "g", "to": "a"}]}, "/edges/0", "inside it"),
    ({"version": 1, "layout": "manual", "nodes": [{"id": "a"}]}, "/nodes/0/at", "manual"),
])
def test_one_problem(data, path, words):
    found = issues(data)
    assert path in found, found
    assert words in found[path]


def test_group_depth_is_capped():
    groups = [{"id": f"g{i}", **({"parent": f"g{i - 1}"} if i else {})}
              for i in range(m.MAX_GROUP_DEPTH + 2)]
    found = issues({"version": 1, "groups": groups,
                    "nodes": [{"id": "a", "group": groups[-1]["id"]}]})
    assert any("nest" in msg for msg in found.values())


def test_error_shape_matches_agent_api():
    with pytest.raises(SpecError) as info:
        load_spec('{"version": 1,\n "nodes": [}')
    err = info.value.to_dict()
    assert err["code"] == "invalid_spec" and err["line"] == 2
    assert set(err) == {"code", "message", "line", "issues"}
    from diagrams_as_code.agent_api import ERROR_CODES
    assert "invalid_spec" in ERROR_CODES


def test_issue_count_is_capped():
    nodes = [{"id": f"n{i}", "kind": "nope"} for i in range(m.MAX_ISSUES + 20)]
    with pytest.raises(SpecError) as info:
        load_spec({"version": 1, "nodes": nodes})
    assert len(info.value.issues) == m.MAX_ISSUES
    assert "more problems" in str(info.value)


# --- hostile input -----------------------------------------------------------------

@pytest.mark.parametrize("text, words", [
    ("", "empty"),
    ("   ", "empty"),
    ("[" * 100_000 + "]" * 100_000, "deeper"),
    ('{"a": ' * 50 + "1" + "}" * 50, "deeper"),
    ('{"version": 1, "version": 1, "nodes": [{"id": "a"}]}', "duplicate"),
    ('{"version": 1, "nodes": [{"id": "a", "width": NaN}]}', "NaN"),
    ('{"version": 1, "nodes": [{"id": "a", "width": Infinity}]}', "Infinity"),
    ('{"version": 1, "nodes": [{"id": "a", "width": 1' + "0" * 5000 + "}]}", "invalid JSON"),
    ("x" * (m.MAX_SPEC_CHARS + 1), "limit"),
    ("__import__('os').system('true')", "invalid JSON"),
    ("version: 1\nnodes: []\n", "invalid JSON"),
])
def test_hostile_text_is_refused(text, words):
    with pytest.raises(SpecError) as info:
        parse_spec(text)
    assert words in str(info.value)


def test_bad_bytes_and_types():
    with pytest.raises(SpecError, match="UTF-8"):
        parse_spec(b"\xff\xfe\x00")
    with pytest.raises(SpecError, match="str or bytes"):
        parse_spec(42)
    with pytest.raises(SpecError, match="JSON object"):
        validate_spec([1, 2])


def test_depth_check_ignores_brackets_inside_strings():
    label = "[" * 100 + '\\"{{{'
    load_spec(json.dumps({"version": 1, "nodes": [{"id": "a", "label": label}]}))


def test_huge_numbers_are_refused_not_crashed():
    found = issues('{"version": 1, "nodes": [{"id": "a", "width": 1e999}]}')
    assert "/nodes/0/width" in found


@pytest.mark.parametrize("key, limit", [("nodes", m.MAX_NODES), ("edges", m.MAX_EDGES),
                                        ("groups", m.MAX_GROUPS)])
def test_collection_caps(key, limit):
    data = {"version": 1, "nodes": [{"id": "a"}], key: [{}] * (limit + 1)}
    found = issues(data)
    assert f"the limit is {limit}" in found[f"/{key}"]


def test_long_strings_are_capped():
    found = issues({"version": 1, "title": "t" * (m.MAX_TITLE_CHARS + 1),
                    "nodes": [{"id": "a", "label": "x" * (m.MAX_LABEL_CHARS + 1),
                               "metadata": {"k" * 65: "v", "ok": "v" * 501}}]})
    assert {"/title", "/nodes/0/label"} <= set(found)
    assert any(p.startswith("/nodes/0/metadata/") for p in found)


def test_markup_in_labels_is_escaped_in_svg():
    spec = {**MINI, "title": "<script>", "nodes": [{"id": "a", "label": "<b>&\"'"}, {"id": "b"}]}
    svg = load_diagram(spec).render_svg()
    assert "<script>" not in svg and "<b>" not in svg


def test_pointer_segments_are_escaped():
    found = issues({"version": 1, "nodes": [{"id": "a", "a/b~c": 1}]})
    assert "/nodes/0/a~1b~0c" in found


# --- round trip ---------------------------------------------------------------------

@pytest.mark.parametrize("path", SPECS, ids=lambda p: p.name)
def test_example_specs_round_trip(path):
    spec = load_spec(path.read_bytes())
    d = build_diagram(spec)
    svg = d.render_svg()
    back = to_spec(d)
    assert back == compact(spec)
    assert load_diagram(back).render_svg() == svg
    assert load_spec(back) == spec


def test_to_spec_of_a_python_diagram():
    with Diagram("Py", theme="paper", layout="auto") as d:
        with d.group("G", id="g"):
            a = d.shape("A", id="a", icon="server")
        b = d.add(Shape("b", "B"))
        a >> d.edge("x", style="dashed") >> b
    spec = to_spec(d)
    assert spec["nodes"][1]["width"] == 120.0  # Shape's own default, kept
    assert load_diagram(spec).render_svg() == d.render_svg()


@pytest.mark.parametrize("make, words", [
    (lambda d: d.text("note"), "Text"),
    (lambda d: d.connect(d.shape("A", id="a"), d.shape("B", id="b"), source_port="north"), "ports"),
    (lambda d: d.shape("B", id="b").right_of(d.shape("A", id="a")), "relative"),
    (lambda d: (d.caption("one"), d.caption("two")), "one caption"),
])
def test_to_spec_refuses_what_it_cannot_express(make, words):
    with Diagram("t", theme="paper") as d:
        make(d)
    with pytest.raises(ValueError, match=words):
        to_spec(d)


def test_to_spec_refuses_a_custom_theme():
    d = Diagram("t", theme_overrides={"background": "#fff"})
    d.shape("A")
    with pytest.raises(ValueError, match="theme"):
        to_spec(d)


# --- the JSON Schema agrees with the validator ------------------------------------------

def test_committed_schema_is_current():
    committed = json.loads((REPO / "docs" / "diagram-spec.schema.json").read_text())
    assert committed == spec_schema()


def test_schema_enums_and_caps_match_the_model():
    s = spec_schema()
    props = s["properties"]
    node = props["nodes"]["items"]["properties"]
    edge = props["edges"]["items"]["properties"]
    assert set(props) == set(m.ROOT_KEYS) and s["required"] == ["version", "nodes"]
    assert set(node) == set(m.NODE_KEYS) and set(edge) == set(m.EDGE_KEYS)
    assert set(props["groups"]["items"]["properties"]) == set(m.GROUP_KEYS)
    assert node["kind"]["enum"] == list(m.KINDS) and edge["style"]["enum"] == list(m.EDGE_STYLES)
    assert edge["routing"]["enum"] == list(m.ROUTINGS) and edge["arrow"]["enum"] == list(m.ARROWS)
    assert props["nodes"]["maxItems"] == m.MAX_NODES and props["edges"]["maxItems"] == m.MAX_EDGES
    from diagrams_as_code.theme import list_themes
    assert props["theme"]["enum"] == list(list_themes())
    assert all(o.get("additionalProperties") is False
               for o in (s, props["nodes"]["items"], props["edges"]["items"], props["groups"]["items"]))


@pytest.mark.parametrize("path", SPECS, ids=lambda p: p.name)
def test_examples_use_only_schema_keys(path):
    data = json.loads(path.read_text())
    s = spec_schema()["properties"]
    assert set(data) <= set(s)
    for kind in ("nodes", "edges", "groups"):
        for item in data.get(kind, []):
            assert set(item) <= set(s[kind]["items"]["properties"])


@pytest.mark.parametrize("path", SPECS, ids=lambda p: p.name)
def test_example_outputs_are_committed_and_current(path):
    from diagrams_as_code.output import render_all
    stem = path.name.removesuffix(".json")
    d = load_diagram(path.read_bytes())
    assert audit_findings(d) == []
    assert (path.parent / f"{stem}.svg").read_text() == d.render_svg()
    assert (path.parent / f"{stem}_README.md").is_file()


def test_docs_examples_are_valid():
    """Every ```json block in docs/diagram-spec.md that has a version key is a valid spec."""
    import re
    text = (REPO / "docs" / "diagram-spec.md").read_text()
    blocks = [json.loads(b) for b in re.findall(r"```json\n(.*?)```", text, re.S)]
    specs = [b for b in blocks if "version" in b]
    assert specs
    for spec in specs:
        load_diagram(spec).render_svg()
    error = next(b for b in blocks if "failed" in b)["failed"][0]
    with pytest.raises(SpecError) as info:
        load_spec({"version": 1, "nodes": [{"id": "a", "kind": "hexagon"}], "edges": [{"from": "a"}]})
    assert {k: v for k, v in error.items() if k != "file"} == info.value.to_dict()
