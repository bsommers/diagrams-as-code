"""Exercise the audit CLI on tiny synthetic results without rendering the gallery."""
from __future__ import annotations

import importlib.util
import json
from collections import Counter
from pathlib import Path

import pytest


@pytest.fixture
def audit(tmp_path, monkeypatch):
    path = Path(__file__).resolve().parents[1] / "tools" / "audit_gallery.py"
    spec = importlib.util.spec_from_file_location("audit_gallery", path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    tool.REPO = tmp_path
    tool.BASELINE = tmp_path / "baseline.json"
    tool.DEFECTS = ("label_overflow", "node_overlap")
    tool.BASELINE.write_text(json.dumps({"node_overlap": 1, "label_overflow": 0}))
    monkeypatch.setattr(tool, "run", lambda: (Counter(), Counter(), {"examples/a.py": Counter()}))
    return tool


def test_json_clean_and_update(audit, capsys):
    before = audit.BASELINE.read_bytes()
    assert audit.main(["--json", "--check"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report == {
        "schema_version": 1,
        "diagrams": 1,
        "counts": {"label_overflow": 0, "node_overlap": 0},
        "affected_scripts": {"label_overflow": [], "node_overlap": []},
        "baseline": json.loads(before),
        "regressions": {},
        "passed": True,
    }
    assert audit.BASELINE.read_bytes() == before
    assert audit.main(["--json", "--update"]) == 0
    assert json.loads(capsys.readouterr().out) == report
    assert json.loads(audit.BASELINE.read_text()) == report["counts"]


def test_json_regression_is_deterministic_and_only_check_fails(audit, capsys):
    paths = ["examples/z.py", "examples/a.py"]

    def results():
        print("script noise")
        scripts = {path: Counter(node_overlap=2) for path in paths}
        return Counter(node_overlap=4), Counter(node_overlap=2), scripts

    audit.run = results
    assert audit.main(["--json"]) == 0
    first = capsys.readouterr()
    assert "script noise" in first.err
    report = json.loads(first.out)
    assert report["passed"] is False
    assert report["regressions"] == {"node_overlap": {"baseline": 1, "count": 4}}
    assert report["affected_scripts"]["node_overlap"] == sorted(paths)
    paths.reverse()
    assert audit.main(["--json", "--check", "--verbose"]) == 1
    assert capsys.readouterr().out == first.out


def test_default_text_report(audit, capsys):
    assert audit.main([]) == 0
    out = capsys.readouterr().out
    assert out.startswith("1 diagrams\n")
    assert "node_overlap" in out and "baseline" in out


@pytest.mark.parametrize("data", ["{", "[]", "{}", '{"node_overlap":1,"label_overflow":false}',
                                  '{"node_overlap":1,"label_overflow":-1}'])
def test_invalid_baseline_fails_before_rendering(audit, capsys, data):
    audit.BASELINE.write_text(data)
    audit.run = lambda: pytest.fail("should not render")
    assert audit.main(["--check", "--json"]) == 2
    error = json.loads(capsys.readouterr().out)
    assert error["schema_version"] == 1 and error["passed"] is False
    assert "invalid baseline" in error["error"]
    assert audit.BASELINE.read_text() == data


def test_check_and_update_are_mutually_exclusive(audit):
    before = audit.BASELINE.read_bytes()
    with pytest.raises(SystemExit) as exc:
        audit.main(["--check", "--update"])
    assert exc.value.code == 2
    assert audit.BASELINE.read_bytes() == before


def test_check_requires_existing_baseline(audit, capsys):
    audit.BASELINE = audit.REPO / "missing.json"
    assert audit.main(["--check"]) == 2
    assert "invalid baseline" in capsys.readouterr().err
    assert not audit.BASELINE.exists()


def test_script_error_does_not_emit_a_partial_success(audit, capsys):
    def broken():
        print("script noise")
        raise RuntimeError("diagram failed")

    audit.run = broken
    assert audit.main(["--json", "--check"]) == 1
    out, err = capsys.readouterr()
    assert "script noise" in err
    assert json.loads(out) == {"schema_version": 1, "passed": False, "error": "diagram failed"}
