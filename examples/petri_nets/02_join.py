"""Release waits for a reservation. Six orders are already ready."""
from __future__ import annotations

import sys
from pathlib import Path

from diagrams_as_code import Diagram
from diagrams_as_code.petri_nets import Arc, Place, petri_net
from diagrams_as_code.output import render_all


def diagram() -> Diagram:
    d = petri_net(
        "Order release",
        {"paid": Place("Paid", 1), "stock": Place("Reserved"), "queue": Place("Ready", 6)},
        {"join": "Release"},
        [Arc("paid", "join"), Arc("stock", "join"), Arc("join", "queue")],
        theme="paper",
    )
    d.caption("Release waits for a reservation. Six orders are already ready.")
    return d


def build_diagram(output_dir: Path | str = Path(__file__).parent) -> Path:
    return render_all(diagram(), output_dir, Path(__file__).stem, formats=("svg", "bom"))["svg"]


if __name__ == "__main__":
    build_diagram(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent)
