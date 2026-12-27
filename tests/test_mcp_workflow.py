"""Exercise the agent workflow over real stdio and compare the CLI export."""
import json
import subprocess
import sys
from pathlib import Path


def test_http_request_via_mcp_and_cli(tmp_path):
    spec = {
        "version": 1, "title": "HTTP request", "theme": "paper",
        "nodes": [{"id": "web", "label": "Browser"}, {"id": "api", "label": "API"},
                  {"id": "db", "label": "Orders", "kind": "database"}],
        "edges": [{"from": "web", "to": "api", "label": "GET /orders"},
                  {"from": "api", "to": "db", "label": "SQL"}],
    }
    command = [sys.executable, "-m", "diagrams_as_code"]
    tools = ["get_spec_schema", "validate_spec", "lint_spec", "render_spec"]
    messages = [
        {"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18",
         "capabilities": {}, "clientInfo": {"name": "workflow-test", "version": "1"}}},
        {"method": "notifications/initialized"},
        {"id": 2, "method": "tools/list"},
    ]
    for i, name in enumerate(tools, start=3):
        args = {} if name == "get_spec_schema" else {"spec": spec}
        messages.append({"id": i, "method": "tools/call", "params": {"name": name, "arguments": args}})
    stream = "".join(json.dumps({"jsonrpc": "2.0", **msg}) + "\n" for msg in messages)
    output = subprocess.run([*command, "mcp", "--root", str(tmp_path)], input=stream,
                            capture_output=True, encoding="utf-8", check=True, timeout=30)
    replies = [json.loads(line) for line in output.stdout.splitlines()]
    assert [r["id"] for r in replies] == [1, 2, 3, 4, 5, 6]
    assert all(r["jsonrpc"] == "2.0" and "error" not in r for r in replies), replies
    assert set(tools) <= {t["name"] for t in replies[1]["result"]["tools"]}
    results = [r["result"] for r in replies[2:]]
    assert all(r["isError"] is False for r in results), results
    schema, valid, lint, preview = [r["structuredContent"] for r in results]
    assert schema["schema"]["properties"]["version"]["const"] == schema["version"] == spec["version"]
    assert valid["valid"] and valid["nodes"] == 3 and valid["edges"] == 2
    assert lint["count"] == 0 and not preview["svg_truncated"]

    source = tmp_path / "request.json"
    source.write_text(json.dumps(spec), encoding="utf-8")

    def cli(action, *flags):
        process = subprocess.run([*command, action, str(source), "--json", *flags],
                                 capture_output=True, encoding="utf-8", check=True, timeout=30)
        result = json.loads(process.stdout)
        assert not result["failed"]
        return result

    assert cli("validate-spec")["specs"][0]["valid"]
    assert cli("lint-spec")["findings"] == []
    files = cli("render-spec", "--out", str(tmp_path / "build"), "--format", "svg,bom")["written"]
    paths = {f["format"]: Path(f["file"]) for f in files}
    assert paths["bom"].is_file()
    assert paths["svg"].read_text(encoding="utf-8") == preview["svg"]


def test_format_discovery_and_inline_delivery_match_written_files(tmp_path):
    from diagrams_as_code.mcp import Server
    from diagrams_as_code.output import FORMATS

    server = Server(tmp_path)
    tools = server.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})["result"]["tools"]
    for name in ("render", "render_source", "render_spec"):
        tool = next(t for t in tools if t["name"] == name)
        assert tool["inputSchema"]["properties"]["formats"]["items"]["enum"] == list(FORMATS)
    args = {"spec": {"version": 1, "nodes": [{"id": "demo"}]}, "formats": list(reversed(FORMATS)),
            "out": "result", "inline": True}
    reply = server.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                           "params": {"name": "render_spec", "arguments": args}})["result"]
    assert not reply["isError"], reply
    data = reply["structuredContent"]
    paths = {item["format"]: tmp_path / item["file"] for item in data["written"]}
    assert tuple(paths) == ("svg", "png", "pdf", "bom")
    for fmt in ("svg", "bom"):
        assert paths[fmt].read_text(encoding="utf-8") == data[fmt]
    assert paths["png"].read_bytes().startswith(b"\x89PNG") and "png" not in data
    assert paths["pdf"].read_bytes().startswith(b"%PDF") and "pdf" not in data
