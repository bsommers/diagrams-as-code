"""The declarative spec through the CLI (render-spec, lint-spec, validate-spec) and MCP."""
import io
import json
from pathlib import Path

import pytest

from diagrams_as_code import cli
from diagrams_as_code.mcp import TOOLS, Server
from diagrams_as_code.sandbox import Limits
from diagrams_as_code.spec import load_diagram

REPO = Path(__file__).resolve().parents[1]
EXAMPLE = REPO / "examples" / "specs" / "01_web_request_path.json"
GOOD = {"version": 1, "theme": "paper", "nodes": [{"id": "a", "label": "A"}, {"id": "b"}],
        "edges": [{"from": "a", "to": "b", "label": "x"}]}
BAD = {"version": 1, "nodes": [{"id": "a", "kind": "hexagon"}], "edges": [{"from": "a"}]}
OVERLAP = {"version": 1, "layout": "manual", "nodes": [{"id": "a", "at": [40, 40]},
                                                       {"id": "b", "at": [60, 50]}]}


def run_cli(capsys, *argv, stdin=None, monkeypatch=None):
    if stdin is not None:
        monkeypatch.setattr("sys.stdin", io.TextIOWrapper(io.BytesIO(stdin.encode())))
    code = cli.main(list(argv))
    out, err = capsys.readouterr()
    return code, out, err


def write(tmp_path, name, data):
    path = tmp_path / name
    path.write_text(data if isinstance(data, str) else json.dumps(data))
    return path


# --- CLI ------------------------------------------------------------------------

def test_render_spec_writes_beside_the_file(tmp_path, capsys):
    spec = write(tmp_path, "good.json", GOOD)
    code, out, err = run_cli(capsys, "render-spec", str(spec))
    assert code == 0 and err == ""
    assert (tmp_path / "good.svg").read_text() == load_diagram(GOOD).render_svg()
    assert (tmp_path / "good_README.md").is_file()
    assert out.splitlines() == [f"wrote {tmp_path / 'good.svg'}", f"wrote {tmp_path / 'good_README.md'}"]


def test_render_spec_matches_the_committed_example(tmp_path, capsys):
    code, _, _ = run_cli(capsys, "render-spec", str(EXAMPLE), "--out", str(tmp_path))
    assert code == 0
    assert (tmp_path / "01_web_request_path.svg").read_text() == \
        EXAMPLE.with_name("01_web_request_path.svg").read_text()


def test_render_spec_from_stdin_with_flags(tmp_path, capsys, monkeypatch):
    code, out, _ = run_cli(capsys, "render-spec", "-", "--out", str(tmp_path), "--name", "piped",
                           "--format", "svg,pdf", "--theme", "nord", "--direction", "TB", "--json",
                           stdin=json.dumps(GOOD), monkeypatch=monkeypatch)
    doc = json.loads(out)
    assert code == 0 and doc["failed"] == []
    assert {w["format"] for w in doc["written"]} == {"svg", "pdf"}
    assert all(w["spec"] == "<stdin>" for w in doc["written"])
    d = load_diagram(GOOD).configure(theme="nord", direction="TB")
    assert (tmp_path / "piped.svg").read_text() == d.render_svg()


def test_render_spec_invalid_reports_every_issue(tmp_path, capsys):
    spec = write(tmp_path, "bad.json", BAD)
    code, out, err = run_cli(capsys, "render-spec", str(spec), "--json")
    assert code == 1
    failed = json.loads(out)["failed"][0]
    assert failed["code"] == "invalid_spec" and failed["file"] == str(spec)
    assert [i["path"] for i in failed["issues"]] == ["/nodes/0/kind", "/edges/0/to"]
    assert f"error: {spec}: /nodes/0/kind:" in err and f"error: {spec}: /edges/0/to:" in err
    assert not (tmp_path / "bad.svg").exists()


def test_render_spec_json_syntax_error_has_a_line(tmp_path, capsys):
    spec = write(tmp_path, "broken.json", '{"version": 1,\n\n "nodes": [}\n')
    code, out, _ = run_cli(capsys, "render-spec", str(spec), "--json")
    failed = json.loads(out)["failed"][0]
    assert code == 1 and failed["line"] == 3 and failed["code"] == "invalid_spec"


def test_render_spec_directory_continues_past_a_bad_spec(tmp_path, capsys):
    write(tmp_path, "a.json", GOOD)
    write(tmp_path, "b.json", BAD)
    write(tmp_path, "x.layout.json", "{}")
    code, out, _ = run_cli(capsys, "render-spec", str(tmp_path), "--out", str(tmp_path / "o"), "--json")
    doc = json.loads(out)
    assert code == 1 and (tmp_path / "o" / "a.svg").is_file()
    assert [f["file"] for f in doc["failed"]] == [str(tmp_path / "b.json")]


@pytest.mark.parametrize("argv, words", [
    (["--name", "../x"], "not a plain name"),
    (["--format", "gif"], "choose from"),
    (["--theme", "dark"], "invalid choice"),
])
def test_render_spec_usage_errors(tmp_path, capsys, argv, words):
    spec = write(tmp_path, "good.json", GOOD)
    code, _, err = run_cli(capsys, "render-spec", str(spec), *argv)
    assert code == 2 and words in err


def test_render_spec_name_needs_one_spec(tmp_path, capsys):
    a, b = write(tmp_path, "a.json", GOOD), write(tmp_path, "b.json", GOOD)
    assert run_cli(capsys, "render-spec", str(a), str(b), "--name", "x")[0] == 2


def test_render_spec_missing_file_and_empty_dir(tmp_path, capsys):
    code, out, _ = run_cli(capsys, "render-spec", str(tmp_path / "nope.json"), "--json")
    assert code == 1 and json.loads(out)["failed"][0]["code"] == "not_found"
    (tmp_path / "empty").mkdir()
    code, out, _ = run_cli(capsys, "render-spec", str(tmp_path / "empty"), "--json")
    assert code == 1 and json.loads(out)["failed"][0]["code"] == "no_scripts"


def test_lint_spec_clean_and_defective(tmp_path, capsys):
    good, bad = write(tmp_path, "good.json", GOOD), write(tmp_path, "overlap.json", OVERLAP)
    code, out, _ = run_cli(capsys, "lint-spec", str(good))
    assert code == 0 and out.strip() == "1 spec checked, 0 findings"
    code, out, _ = run_cli(capsys, "lint-spec", str(bad), "--json")
    doc = json.loads(out)
    assert code == 1 and doc["checked"] == 1
    assert any(f["kind"] == "node_overlap" and set(f["ids"]) == {"a", "b"} for f in doc["findings"])
    assert run_cli(capsys, "lint-spec", str(bad), "--ignore", "node_overlap", "--quiet")[0] == 0


def test_lint_spec_examples_are_clean(capsys):
    code, out, _ = run_cli(capsys, "lint-spec", str(REPO / "examples" / "specs"))
    assert code == 0 and "3 specs checked, 0 findings" in out


def test_validate_spec(tmp_path, capsys):
    good, bad = write(tmp_path, "good.json", GOOD), write(tmp_path, "bad.json", BAD)
    code, out, _ = run_cli(capsys, "validate-spec", str(good))
    assert code == 0 and out.strip() == f"{good}: valid (2 nodes, 1 edges, 0 groups)"
    code, out, _ = run_cli(capsys, "validate-spec", str(good), str(bad), "--json")
    doc = json.loads(out)
    assert code == 1 and doc["specs"][0]["nodes"] == 2 and doc["failed"][0]["code"] == "invalid_spec"


def test_cli_json_stdout_is_one_document_even_when_invalid(tmp_path):
    import subprocess
    import sys
    spec = write(tmp_path, "bad.json", BAD)
    p = subprocess.run([sys.executable, "-m", "diagrams_as_code", "render-spec", str(spec), "--json"],
                       capture_output=True, text=True, cwd=tmp_path)
    assert p.returncode == 1 and json.loads(p.stdout)["failed"]


# --- MCP ------------------------------------------------------------------------

def call(server, _tool, **args):
    reply = server.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                           "params": {"name": _tool, "arguments": args}})
    return reply["result"]


def test_spec_tools_are_listed():
    tools = {t["name"]: t for t in Server(REPO).handle(
        {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})["result"]["tools"]}
    for name in ("validate_spec", "render_spec", "lint_spec"):
        assert name in TOOLS and tools[name]["outputSchema"]["type"] == "object"
        props = tools[name]["inputSchema"]["properties"]
        assert props["spec"]["type"] == ["object", "string"] and "path" in props
        assert all(p.get("description") or "enum" in p or "items" in p for p in props.values())
    assert "issues" in tools["validate_spec"]["outputSchema"]["properties"]["error"]["properties"]


def test_mcp_render_spec_inline_is_byte_identical_to_cli(tmp_path, capsys):
    spec = write(tmp_path, "good.json", GOOD)
    assert run_cli(capsys, "render-spec", str(spec))[0] == 0
    s = Server(tmp_path)
    for arg in ({"spec": GOOD}, {"spec": json.dumps(GOOD)}, {"path": "good.json"}):
        res = call(s, "render_spec", **arg)
        assert res["isError"] is False, res
        assert res["structuredContent"]["svg"] == (tmp_path / "good.svg").read_text()
        assert res["structuredContent"]["stem"] == "spec"


def test_mcp_render_spec_writes_files(tmp_path):
    res = call(Server(tmp_path), "render_spec", spec=GOOD, out="o", name="n",
               formats=["svg", "pdf", "bom"], theme="nord")
    sc = res["structuredContent"]
    assert res["isError"] is False and "svg" not in sc
    assert {w["file"] for w in sc["written"]} == {"o/n.svg", "o/n.pdf", "o/n_README.md"}
    assert (tmp_path / "o" / "n.svg").read_text() == \
        load_diagram({**GOOD, "theme": "nord"}).render_svg()


def test_mcp_invalid_spec_error_has_issues(tmp_path):
    for tool in ("validate_spec", "render_spec", "lint_spec"):
        res = call(Server(tmp_path), tool, spec=BAD)
        err = res["structuredContent"]["error"]
        assert res["isError"] and err["code"] == "invalid_spec"
        assert [i["path"] for i in err["issues"]] == ["/nodes/0/kind", "/edges/0/to"]
        assert json.loads(res["content"][0]["text"])["error"] == err


def test_mcp_validate_spec_summary(tmp_path):
    sc = call(Server(tmp_path), "validate_spec", spec=GOOD)["structuredContent"]
    assert sc["valid"] and sc["nodes"] == 2 and sc["edges"] == 1
    assert sc["normalized"] == {"version": 1, "theme": "paper",
                                "nodes": [{"id": "a", "label": "A"}, {"id": "b"}],
                                "edges": [{"from": "a", "to": "b", "label": "x"}]}
    text = call(Server(tmp_path), "validate_spec", spec='{"version": 1,\n "nodes": [}')
    assert text["structuredContent"]["error"]["line"] == 2


def test_mcp_lint_spec_findings(tmp_path):
    sc = call(Server(tmp_path), "lint_spec", spec=OVERLAP)["structuredContent"]
    assert sc["count"] >= 1 and any(f["kind"] == "node_overlap" for f in sc["findings"])
    assert call(Server(tmp_path), "lint_spec", spec=GOOD)["structuredContent"]["count"] == 0


@pytest.mark.parametrize("args, code", [
    ({}, "invalid_argument"),
    ({"spec": GOOD, "path": "x.json"}, "invalid_argument"),
    ({"spec": 5}, "invalid_argument"),
    ({"spec": [1]}, "invalid_argument"),
    ({"path": "../outside.json"}, "path_outside_root"),
    ({"path": "missing.json"}, "not_found"),
    ({"spec": "not json"}, "invalid_spec"),
    ({"spec": GOOD, "out": "../x"}, "path_outside_root"),
    ({"spec": GOOD, "name": "../x", "out": "o"}, "invalid_argument"),
    ({"spec": GOOD, "formats": ["png"]}, "invalid_argument"),
    ({"spec": GOOD, "theme": "dark"}, "invalid_argument"),
    ({"spec": GOOD, "bogus": 1}, "invalid_argument"),
])
def test_mcp_render_spec_refusals(tmp_path, args, code):
    res = call(Server(tmp_path), "render_spec", **args)
    assert res["isError"], res
    assert res["structuredContent"]["error"]["code"] == code


def test_mcp_spec_layout_is_time_limited(tmp_path):
    nodes = [{"id": f"n{i}"} for i in range(60)]
    edges = [{"from": f"n{i}", "to": f"n{(i * 7 + 3) % 60}"} for i in range(60) if i != (i * 7 + 3) % 60]
    s = Server(tmp_path, Limits(timeout=0.05, cpu=1))
    err = call(s, "render_spec", spec={"version": 1, "nodes": nodes, "edges": edges})
    assert err["isError"] and err["structuredContent"]["error"]["code"] == "timeout"


def test_mcp_spec_never_executes_code(tmp_path):
    marker = tmp_path / "pwned"
    hostile = {"version": 1, "title": f"__import__('pathlib').Path({str(marker)!r}).touch()",
               "nodes": [{"id": "a", "label": "{{7*7}} `id` %s %(x)s"}]}
    res = call(Server(tmp_path), "render_spec", spec=hostile)
    assert res["isError"] is False and not marker.exists()
    assert "{{7*7}}" in res["structuredContent"]["svg"]


def test_mcp_schema_discovery_in_empty_root(tmp_path):
    server = Server(tmp_path)
    result = call(server, "get_spec_schema")
    assert result["isError"] is False
    data = result["structuredContent"]
    assert data == json.loads(result["content"][0]["text"])
    assert data["schema"] == json.loads((REPO / "docs/diagram-spec.schema.json").read_text())
    assert data["version"] == data["schema"]["properties"]["version"]["const"]
    spec = {"version": data["version"], "nodes": [{"id": "demo"}]}
    assert call(server, "validate_spec", spec=spec)["structuredContent"]["valid"]
    assert call(server, "lint_spec", spec=spec)["structuredContent"]["count"] == 0
    assert call(server, "render_spec", spec=spec)["structuredContent"]["svg"].startswith("<svg")
    assert not list(tmp_path.iterdir())
    assert call(server, "get_spec_schema", path="unused")["isError"]
