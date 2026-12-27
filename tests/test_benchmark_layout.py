"""Exercise the benchmark CLI without imposing machine-dependent time limits."""
import json
import statistics
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "tools" / "benchmark_layout.py"


def test_layout_benchmark():
    raw = subprocess.check_output([sys.executable, str(SCRIPT), "--sizes", "6", "--repeat", "2"])
    report = json.loads(raw)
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
