"""A stepped bearing block, drawn cut open two ways.

The block is a concave solid: a base with a raised boss in the middle, made by
``Solid.stepped``. View A takes one corner out of the boss with three cutting
planes (``Solid.cutaway``); view B keeps the back half behind a single plane
(``Solid.clip``), so the stepped profile shows as one section. The faces each
cut leaves are hatched with section lining, and the edges hidden behind nearer
faces are dashed.
"""
from __future__ import annotations

import sys
from pathlib import Path

from diagrams_as_code import Diagram, Style
from diagrams_as_code.output import render_all
from diagrams_as_code.solids import Solid, corner_planes, isometric, oblique

#: Base 50 wide and 40 high either side of a boss 70 wide and 110 high; 90 deep.
BLOCK = Solid.stepped([(50, 40), (70, 110), (50, 40)], 90)
CORNER = (85.0, 55.0, 45.0)
PART = Style(fill="#F4F4F4", stroke="#111111", stroke_width=1.3)
SECTION = {"cap_fill": "#D6D6D6", "cap_hatch": 45.0, "cap_gap": 5.0}
NOTE = {"size": 11, "edge": {"color": "#333333"}}


def diagram() -> Diagram:
    with Diagram("Cutaway of a stepped bearing block", theme="paper") as diag:
        corner = diag.solid(
            BLOCK.cutaway(corner_planes(CORNER)), "A   corner cut away, isometric",
            projection=isometric(), scale=1.5, style=PART, **SECTION,
        ).at(170, 90)
        half = diag.solid(
            BLOCK.clip((0, 0, 45), (0, 0, -1)), "B   half section, oblique",
            projection=oblique(35, 0.55), scale=1.5, style=PART, **SECTION,
        ).at(640, 120)

        def on(view, point):
            """A point on the drawn solid for a leader to end at, nested so the line may enter the view."""
            at = view.locate(point)
            return diag.point(0, 0).inside(view, "top_left", at.x - view.bounds.x, at.y - view.bounds.y)

        # View A: what the cut shows, and the edges it leaves hidden.
        diag.leader("section lining on the\nthree cut faces", on(corner, (102, 80, 45)), (395, 36),
                    head="circle", **NOTE)
        diag.leader("cutting planes meet at\n$x = 85,\\ y = 55,\\ z = 45$", on(corner, CORNER), (160, 318), anchor="top_right",
                    head="circle", **NOTE)
        diag.leader("hidden edge, dashed", on(corner, (0, 0, 45)), (40, 262), anchor="bottom_left",
                    head="circle", **NOTE)

        # View B: the profile of the block as one section.
        diag.leader("boss", on(half, (85, 90, 45)), (930, 90), head="circle", **NOTE)
        diag.leader("base", on(half, (150, 20, 45)), (930, 330), head="circle", **NOTE)

        diag.caption(
            "**Figure 12:** A concave part cut open: a corner removed by three planes (A), "
            "and the back half kept behind one plane (B)",
            small_caps=True,
        )
    return diag


def build_diagram(output_dir: Path | str = "examples/technical") -> Path:
    return render_all(diagram(), output_dir, "12_cutaway_bearing_block")["svg"]


if __name__ == "__main__":
    dest = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("examples/technical")
    build_diagram(dest)
