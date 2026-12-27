"""Check exact SVG output against shared fixtures across hosts and process settings."""
from __future__ import annotations

import os
from pathlib import Path
import runpy
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
# Exercise depth ties, clipped curves, dashed paths, automatic routing and dates.
CASES = (
    "cad/08_extrude_revolve_sweep",
    "engineering/10_bode_second_order",
    "physics/07_superposition_beats",
    "iiot/11_auto_uns_backbone",
    "project_management/01_gantt_critical_path",
)


@pytest.mark.parametrize("seed,zone", [("1", "UTC0"), ("12345", "EST5")])
def test_fresh_svg_matches_committed_text(tmp_path, seed, zone):
    env = dict(os.environ, PYTHONHASHSEED=seed, TZ=zone, PYTHONPATH=str(ROOT / "src"))
    subprocess.run([sys.executable, __file__, str(tmp_path)], cwd=ROOT, env=env, check=True)
    for case in CASES:
        expected = ROOT / "examples" / f"{case}.svg"
        actual = tmp_path / expected.name
        # Universal newline reads allow either checkout line ending.
        assert actual.read_text(encoding="utf-8") == expected.read_text(encoding="utf-8"), case


if __name__ == "__main__":
    for case in CASES:
        script = ROOT / "examples" / f"{case}.py"
        diagram = runpy.run_path(str(script))["diagram"]()
        diagram.render_svg(Path(sys.argv[1]) / script.with_suffix(".svg").name)
