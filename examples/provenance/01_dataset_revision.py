"""Trace a revised rainfall dataset to its previous release and its curator.

Arrows follow the W3C PROV-O predicates (https://www.w3.org/TR/prov-o/).
In particular, wasRevisionOf points from the newer entity to the older one.
"""
from __future__ import annotations

import sys
from pathlib import Path

from diagrams_as_code import Diagram, Style
from diagrams_as_code.output import render_all

ENTITY = Style(fill="#E2EEFF", stroke="#315DA5", text_color="#173770", radius=34, font_size=15)
ACTIVITY = Style(fill="#D5F4EA", stroke="#09705E", text_color="#085044", font_size=15)
AGENT = Style(fill="#FFF0D0", stroke="#B7650A", text_color="#774007", radius=10, font_size=15)


def diagram() -> Diagram:
    with Diagram("Rainfall dataset revision", theme="paper") as d:
        revised = d.shape(
            "Rainfall v2\n12,480 records", 176, 70, id="rain_v2", style=ENTITY,
            metadata={"prov:type": "Entity", "dataset": "rainfall", "version": 2, "records": 12480},
        ).at(130, 160, anchor="center")
        clean = d.shape(
            "Remove duplicate\nstation readings", 180, 70, id="clean", style=ACTIVITY,
            metadata={"prov:type": "Activity", "key": "station + timestamp"},
        ).at(470, 160, anchor="center")
        original = d.shape(
            "Rainfall v1\n12,512 records", 176, 70, id="rain_v1", style=ENTITY,
            metadata={"prov:type": "Entity", "dataset": "rainfall", "version": 1, "records": 12512},
        ).at(810, 160, anchor="center")
        curator = d.shape(
            "Climate data team", 180, 54, id="curator", style=AGENT,
            metadata={"prov:type": "Agent", "role": "curator"},
        ).at(470, 310, anchor="center")

        revised >> d.edge("wasGeneratedBy") >> clean
        clean >> d.edge("used") >> original
        clean >> d.edge("wasAssociatedWith") >> curator
        d.connect(
            revised.anchor("top", 0.5), original.anchor("top", 0.5), label="wasRevisionOf",
            via=[(130, 55), (810, 55)], routing="direct", style="dashed", color="#315DA5",
        )
        d.caption("**Dataset revision**   The climate data team removed 32 duplicate readings from version 1.")
    return d


def build_diagram(output_dir: Path | str = Path(__file__).parent) -> Path:
    return render_all(diagram(), output_dir, Path(__file__).stem, formats=("svg", "bom"))["svg"]


if __name__ == "__main__":
    build_diagram(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent)
