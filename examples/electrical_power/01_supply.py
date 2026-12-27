"""Conceptual single-line diagram with one feeder."""
from __future__ import annotations

import sys
from pathlib import Path

from diagrams_as_code import Diagram
from diagrams_as_code.electrical_power import Device, single_line
from diagrams_as_code.output import render_all


def diagram() -> Diagram:
    d = single_line(
        "Workshop supply",
        {"grid": Device("source", "Grid"), "tx": Device("transformer", "Transformer"),
         "sw": Device("closed_switch", "Closed"), "load": Device("load", "Workshop")},
        [("grid", "tx"), ("tx", "sw"), ("sw", "load")],
        theme="paper",
    )
    d.caption("Conceptual single-line diagram with one feeder.")
    return d


def build_diagram(output_dir: Path | str = Path(__file__).parent) -> Path:
    return render_all(diagram(), output_dir, Path(__file__).stem, formats=("svg", "bom"))["svg"]


if __name__ == "__main__":
    build_diagram(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent)
