"""Clipping planes and cutaways, with the cut faces hatched (PRIM-11)."""
from __future__ import annotations

import sys
from pathlib import Path

from diagrams_as_code import Diagram, Style
from diagrams_as_code.solids import Solid, corner_planes, isometric, oblique
from diagrams_as_code.output import render_all

CAPS = {"cap_fill": "#D9D9D9", "cap_hatch": 45.0, "cap_gap": 5.0}


def diagram() -> Diagram:
    grey = Style(fill="#F4F4F4")
    box = Solid.box(120, 80, 100)
    channel = Solid.prism([(0, 0), (120, 0), (120, 80), (90, 80), (90, 25), (30, 25), (30, 80), (0, 80)], 90)
    with Diagram("Clipping and cutaways", theme="paper") as diag:
        half = diag.solid(
            box.clip((70, 40, 50), (1.0, 1.0, 0.5)), "clip: one plane", projection=isometric(),
            style=grey, **CAPS,
        ).at(60, 60)
        corner = diag.solid(
            box.cutaway(corner_planes((60, 40, 50))), "cutaway: a corner", projection=isometric(),
            style=grey, **CAPS,
        ).right_of(half, margin=60, align="bottom")
        wedge = diag.solid(
            Solid.stepped([(90, 30), (35, 100)], 70).cutaway(corner_planes((105, 60, 35), (1, 1, 0))),
            "cutaway: a wedge (two planes)", projection=isometric(), style=grey, **CAPS,
        ).right_of(corner, margin=60, align="bottom")
        diag.solid(
            channel.clip((0, 55, 0), (0.0, 1.0, -0.4)), "clip of a U: two caps",
            projection=oblique(35, 0.55), style=grey, **CAPS,
        ).right_of(wedge, margin=60, align="bottom")
        diag.caption(
            "**Figure 11:** Cuts through solids; each cut face is a cap, filled and lined as a section",
            small_caps=True,
        )
    return diag


def build_diagram(output_dir: Path | str = "examples/primitives") -> Path:
    return render_all(diagram(), output_dir, "11_clip_and_cutaway")["svg"]


if __name__ == "__main__":
    dest = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("examples/primitives")
    build_diagram(dest)
