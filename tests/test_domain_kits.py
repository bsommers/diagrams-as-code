"""Domain validation, placement, discovery and trusted-source round trips."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from runpy import run_path

import pytest

from diagrams_as_code.electrical_power import Device, single_line
from diagrams_as_code.layout.layered import LayeredLayout
from diagrams_as_code.mcp import Server
from diagrams_as_code.petri_nets import Arc, Place, petri_net
from diagrams_as_code.transportation import Line, route_map

ROOT = Path(__file__).resolve().parents[1]
KITS = [("transportation", "route_map", "02_interchange"),
        ("petri_nets", "petri_net", "02_join"),
        ("electrical_power", "single_line", "02_feeders")]


@pytest.mark.parametrize("lines,reason", [
    ([], "serving"), ([Line("A", ("a", "b"), "red")], "color"),
    ([Line("A", ("a", "c"))], "unknown stop"),
    ([Line("A", ("a", "a"))], "repeats"),
    ([Line("A", ("a", "b")), Line("B", ("b", "a"))], "shared segment"),
    ([Line("A", ("a", "b"))] * 2, "unique"),
])
def test_bad_service(lines, reason):
    with pytest.raises(ValueError, match=reason):
        route_map("Map", {"a": "A", "b": "B"}, lines)


@pytest.mark.parametrize("tokens,arcs,reason", [
    (-1, [], "tokens"), (True, [], "tokens"), (1.5, [], "tokens"),
    (0, [Arc("p", "t", 0)], "weight"), (0, [Arc("t", "p", True)], "weight"),
    (0, [Arc("p", "p")], "join"), (0, [Arc("p", "missing")], "join"),
    (0, [Arc("p", "t")] * 2, "duplicate"),
])
def test_bad_marking(tokens, arcs, reason):
    with pytest.raises(ValueError, match=reason):
        petri_net("Net", {"p": Place("P", tokens)}, {"t": "T"}, arcs)


@pytest.mark.parametrize("feeds,reason", [
    ([("s", "x")], "unknown"), ([("s", "a"), ("s", "b")], "branch"),
    ([("a", "b"), ("b", "a")], "reachable"), ([("s", "a"), ("a", "s")], "feed"),
    ([("s", "l"), ("l", "a")], "terminal"), ([("s", "a"), ("b", "a")], "feed"),
])
def test_bad_feeder(feeds, reason):
    with pytest.raises(ValueError, match=reason):
        single_line("Plant", {"s": Device("source", "Grid"), "a": Device("bus", "A"),
                              "b": Device("bus", "B"), "l": Device("load", "Load")}, feeds)


def test_layout_override():
    calls = []

    def factory(**kwargs):
        calls.append(kwargs["direction"])
        return LayeredLayout(**kwargs)

    route_map("Map", {"a": "A", "b": "B"}, [Line("H", ("a", "b"))], layout_factory=factory)
    petri_net("Net", {"p": Place("P")}, {"t": "T"}, [Arc("p", "t")], layout_factory=factory)
    single_line("Plant", {"s": Device("source", "S"), "l": Device("load", "L")},
                [("s", "l")], layout_factory=factory)
    assert calls == ["LR"] * 3


@pytest.mark.parametrize("domain,builder,stem", KITS)
def test_domain_interfaces(domain, builder, stem):
    server = Server(ROOT)

    def call(tool, **arguments):
        result = server.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                "params": {"name": tool, "arguments": arguments}})["result"]
        assert not result.get("isError"), result["content"]
        return result["structuredContent"]

    cli = subprocess.check_output([sys.executable, "-m", "diagrams_as_code", "api", domain, "--json"])
    reference = call("describe_api", name=domain)
    assert json.loads(cli)["entries"] == reference["entries"]
    assert builder in {entry["name"] for entry in reference["entries"]}
    assert domain in {d["domain"] for d in call("list_domains")["domains"]}
    source = call("get_example", domain=domain, name=stem)["source"]
    assert call("lint_source", source=source)["count"] == 0
    svg = call("render_source", source=source)["svg"]
    assert svg == (ROOT / "examples" / domain / (stem + ".svg")).read_text()


@pytest.mark.parametrize("script", [script for domain, _, _ in KITS
                                    for script in sorted((ROOT / "examples" / domain).glob("*.py"))])
def test_committed_domain_artifacts(script, tmp_path):
    example = run_path(str(script))
    diagram = example["diagram"]()
    assert diagram.render_pdf().startswith(b"%PDF")
    svg = example["build_diagram"](tmp_path)
    for artifact in (svg, tmp_path / (script.stem + "_README.md")):
        assert artifact.read_bytes() == (script.parent / artifact.name).read_bytes()


def test_reciprocal_arcs_preserve_direction_and_weight():
    diagram = petri_net("Loop", {"p": Place("Buffer", 3)}, {"t": "Recycle"},
                        [Arc("p", "t", 2), Arc("t", "p")])
    assert [(c["source"], c["target"], c["label"]) for c in diagram.bom.connections()] == [
        ("p", "t", "2"), ("t", "p", "")]


def test_human_quickstart(tmp_path):
    guide = (ROOT / "docs" / "domain-kits.md").read_text()
    script = guide.split("```python\n", 1)[1].split("```", 1)[0]
    (tmp_path / "route.py").write_text(script)
    commands = guide.split("```sh\n", 1)[1].split("```", 1)[0].splitlines()
    for command in commands:
        assert command.startswith("uv run diagrams-as-code ")
        args = command.split()[3:]
        result = subprocess.check_output([sys.executable, "-m", "diagrams_as_code", *args],
                                         cwd=tmp_path)
        report = json.loads(result)
        assert not report.get("failed") and not report.get("findings")
    assert (tmp_path / "build" / "route.svg").is_file()
    assert (tmp_path / "build" / "route_README.md").is_file()
