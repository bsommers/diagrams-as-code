"""Local service calls at all five stops."""
from __future__ import annotations

import sys
from pathlib import Path

from diagrams_as_code import Diagram
from diagrams_as_code.transportation import Line, route_map
from diagrams_as_code.output import render_all


def diagram() -> Diagram:
    d = route_map(
        "Harbor line",
        {"p": "Pier 9", "m": "Market", "q": "Queen St", "c": "Central", "u": "University"},
        [Line("H", ("p", "m", "q", "c", "u"))],
        theme="paper",
    )
    d.caption("Local service calls at all five stops.")
    return d


def build_diagram(output_dir: Path | str = Path(__file__).parent) -> Path:
    return render_all(diagram(), output_dir, Path(__file__).stem, formats=("svg", "bom"))["svg"]


if __name__ == "__main__":
    build_diagram(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent)
