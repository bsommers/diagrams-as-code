"""Exercise the benchmark CLI without imposing machine-dependent time limits."""
import json
import runpy
import statistics
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "tools" / "benchmark_layout.py"


def test_layout_benchmark():
    raw = subprocess.check_output([sys.executable, str(SCRIPT), "--sizes", "6", "--repeat", "2"])
    report = json.loads(raw)
    assert report["schema_version"] == 1
    rows = report["results"]
    assert [(r["case"], r["nodes"], r["edges"]) for r in rows] == [
        ("chain", 6, 5), ("layered", 6, 9),
    ]
    assert rows[0]["defects"] == {}
    for row in rows:
        for metric in ("solve_ns", "peak_bytes"):
            samples = row[metric]
            assert len(samples) == report["repeat"] == 2
            assert min(samples) > 0
            assert row["median_" + metric] == statistics.median(samples)


def test_text_summary_includes_units_and_cases():
    text = subprocess.check_output(
        [sys.executable, str(SCRIPT), "--format", "text", "--sizes", "6", "--repeat", "1"],
        text=True,
    )
    assert "Solve (ms)" in text and "Peak (KiB)" in text and "Defects" in text
    assert [line.split()[:3] for line in text.splitlines()[-2:]] == [
        ["chain", "6", "5"], ["layered", "6", "9"],
    ]


@pytest.mark.parametrize("args", [
    ["--sizes", "6", "3"], ["--repeat", "0"], ["--format", "csv"],
])
def test_rejects_invalid_arguments(args):
    result = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True)
    assert result.returncode == 2
    assert b"error:" in result.stderr
    assert not result.stdout


@pytest.mark.parametrize("output", ["json", "text"])
def test_nonzero_defects_are_reported_without_failing(monkeypatch, capsys, output):
    monkeypatch.setattr("diagrams_as_code.audit.audit_diagram", lambda diagram: {"node_overlap": 2})
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), "--sizes", "4", "--repeat", "1", "--format", output])
    monkeypatch.setattr(sys, "path", sys.path.copy())
    runpy.run_path(str(SCRIPT), run_name="__main__")
    stdout = capsys.readouterr().out
    if output == "json":
        assert json.loads(stdout)["results"][0]["defects"] == {"node_overlap": 2}
    else:
        assert "node_overlap=2" in stdout
