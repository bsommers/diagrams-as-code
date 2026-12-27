"""Change between H and S at Central, marked by a double ring."""
from __future__ import annotations

import sys
from pathlib import Path

from diagrams_as_code import Diagram
from diagrams_as_code.transportation import Line, route_map
from diagrams_as_code.output import render_all


def diagram() -> Diagram:
    d = route_map(
        "Crosstown services",
        {"p": "Pier 9", "m": "Market", "w": "West End", "o": "Opera",
         "c": "Central", "u": "University", "e": "East Park", "b": "Beach", "s": "Stadium"},
        [Line("H", ("p", "m", "c", "u", "e")),
         Line("S", ("w", "o", "c", "b", "s"), "#C45319")],
        theme="paper",
    )
    d.caption("Change between H and S at Central, marked by a double ring.")
    return d


def build_diagram(output_dir: Path | str = Path(__file__).parent) -> Path:
    return render_all(diagram(), output_dir, Path(__file__).stem, formats=("svg", "bom"))["svg"]


if __name__ == "__main__":
    build_diagram(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent)
