"""The hall switch is shown open. Switch positions are illustrative."""
from __future__ import annotations

import sys
from pathlib import Path

from diagrams_as_code import Diagram
from diagrams_as_code.electrical_power import Device, single_line
from diagrams_as_code.output import render_all


def diagram() -> Diagram:
    d = single_line(
        "Campus distribution",
        {"grid": Device("source", "Grid"), "bus": Device("bus", "Main bus"),
         "a": Device("closed_switch", "Closed"), "b": Device("open_switch", "Open"),
         "lab": Device("load", "Lab"), "hall": Device("load", "Hall")},
        [("grid", "bus"), ("bus", "a"), ("bus", "b"), ("a", "lab"), ("b", "hall")],
        theme="paper",
    )
    d.caption("The hall switch is shown open. Switch positions are illustrative.")
    return d


def build_diagram(output_dir: Path | str = Path(__file__).parent) -> Path:
    return render_all(diagram(), output_dir, Path(__file__).stem, formats=("svg", "bom"))["svg"]


if __name__ == "__main__":
    build_diagram(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent)
