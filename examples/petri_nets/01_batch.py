"""Packing one box consumes two parts. Dots show the current marking."""
from __future__ import annotations

import sys
from pathlib import Path

from diagrams_as_code import Diagram
from diagrams_as_code.petri_nets import Arc, Place, petri_net
from diagrams_as_code.output import render_all


def diagram() -> Diagram:
    d = petri_net(
        "Batch packing",
        {"parts": Place("Parts", 4), "boxes": Place("Boxes", 1)},
        {"pack": "Pack"},
        [Arc("parts", "pack", 2), Arc("pack", "boxes")],
        theme="paper",
    )
    d.caption("Packing one box consumes two parts. Dots show the current marking.")
    return d


def build_diagram(output_dir: Path | str = Path(__file__).parent) -> Path:
    return render_all(diagram(), output_dir, Path(__file__).stem, formats=("svg", "bom"))["svg"]


if __name__ == "__main__":
    build_diagram(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent)
