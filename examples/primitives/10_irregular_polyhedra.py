"""Solids that are not convex, with the edges they hide dashed (PRIM-10)."""
from __future__ import annotations

import sys
from pathlib import Path

from diagrams_as_code import Diagram, Style
from diagrams_as_code.solids import Solid, isometric, oblique
from diagrams_as_code.output import render_all

# A block whose top is pressed in to a point: four sloping faces instead of a flat top.
W, H, D, DIP = 110.0, 70.0, 110.0, 30.0
DENTED = Solid.polyhedron(
    [(0, 0, 0), (W, 0, 0), (W, H, 0), (0, H, 0), (0, 0, D), (W, 0, D), (W, H, D), (0, H, D), (W / 2, H - DIP, D / 2)],
    [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (0, 3, 7, 4), (1, 2, 6, 5),
     (3, 2, 8), (2, 6, 8), (6, 7, 8), (7, 3, 8)],
)


def diagram() -> Diagram:
    grey = Style(fill="#F2F2F2")
    glass = Style(fill="#DCE6F2", fill_opacity=0.55)
    with Diagram("Irregular polyhedra", theme="paper") as diag:
        l_block = diag.solid(
            Solid.stepped([(90, 30), (35, 100)], 70), "stepped L block, isometric",
            projection=isometric(), style=grey,
        ).at(60, 60)
        channel = diag.solid(
            Solid.prism([(0, 0), (120, 0), (120, 80), (90, 80), (90, 25), (30, 25), (30, 80), (0, 80)], 90),
            "U channel (concave prism), oblique", projection=oblique(35, 0.55), style=grey,
        ).right_of(l_block, margin=60, align="bottom")
        stair = diag.solid(
            Solid.stepped([(40, 90), (40, 60), (40, 30)], 80), "stair, translucent",
            projection=isometric(), style=glass,
        ).right_of(channel, margin=60, align="bottom")
        diag.solid(
            DENTED, "Solid.polyhedron: a dented block", projection=isometric(), style=grey,
        ).right_of(stair, margin=60, align="bottom")
        diag.caption(
            "**Figure 10:** Concave solids; nearer faces hide what is behind them, and those edges are dashed",
            small_caps=True,
        )
    return diag


def build_diagram(output_dir: Path | str = "examples/primitives") -> Path:
    return render_all(diagram(), output_dir, "10_irregular_polyhedra")["svg"]


if __name__ == "__main__":
    dest = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("examples/primitives")
    build_diagram(dest)
