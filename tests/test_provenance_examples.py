"""PROV-O arrows run from products back to activities, inputs and agents."""
from pathlib import Path
from runpy import run_path

import pytest

from diagrams_as_code.audit import audit_findings

EXAMPLES = Path(__file__).resolve().parents[1] / "examples" / "provenance"
REVISION = EXAMPLES / "01_dataset_revision.py"
BUILD = EXAMPLES / "02_build_artifact.py"


def _provenance(script):
    diagram = run_path(str(script))["diagram"]()
    items = {item["id"]: item["metadata"] for item in diagram.bom.items()}
    connections = diagram.bom.connections()
    assert all(c["arrow_head"] and not c["arrow_tail"] for c in connections)
    return items, {(c["source"], c["label"], c["target"]) for c in connections}


def test_revision_traces_newer_entity_to_previous_version():
    items, edges = _provenance(REVISION)
    assert edges == {
        ("rain_v2", "wasRevisionOf", "rain_v1"),
        ("rain_v2", "wasGeneratedBy", "clean"),
        ("clean", "used", "rain_v1"),
        ("clean", "wasAssociatedWith", "curator"),
    }
    old, new = items["rain_v1"], items["rain_v2"]
    assert old["prov:type"] == new["prov:type"] == "Entity"
    assert old["dataset"] == new["dataset"] == "rainfall"
    assert old["version"] < new["version"]
    assert old["records"] - new["records"] == 32
    assert items["clean"]["prov:type"] == "Activity"
    assert items["curator"]["prov:type"] == "Agent"


def test_build_traces_artifact_to_both_inputs_and_runner():
    items, edges = _provenance(BUILD)
    assert edges == {
        ("archive", "wasGeneratedBy", "build"),
        ("build", "used", "source"),
        ("build", "used", "lock"),
        ("build", "wasAssociatedWith", "runner"),
    }
    assert all(items[key]["prov:type"] == "Entity" for key in ("archive", "source", "lock"))
    assert items["archive"]["artifact"] == "atlas-2.1.tar.gz"
    assert items["source"]["commit"] == items["lock"]["commit"]
    assert items["build"] == {"prov:type": "Activity", "run": 418}
    assert items["runner"]["prov:type"] == "Agent"


@pytest.mark.parametrize("script", [REVISION, BUILD], ids=lambda p: p.stem)
def test_audited_outputs_match_the_examples(script, tmp_path):
    example = run_path(str(script))
    assert not audit_findings(example["diagram"]())
    assert example["build_diagram"](tmp_path) == tmp_path / script.with_suffix(".svg").name
    for suffix in (".svg", "_README.md"):
        filename = script.stem + suffix
        assert (tmp_path / filename).read_text(encoding="utf-8") == (EXAMPLES / filename).read_text(encoding="utf-8")
