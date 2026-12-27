"""Trace a release archive to the build that used a source revision and a lockfile.

The predicate directions follow W3C PROV-O (https://www.w3.org/TR/prov-o/).
The build runner is the software agent responsible for the packaging activity.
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
    with Diagram("Release archive provenance", theme="paper") as d:
        archive = d.shape(
            "Release archive\natlas-2.1.tar.gz", 190, 70, id="archive", style=ENTITY,
            metadata={"prov:type": "Entity", "artifact": "atlas-2.1.tar.gz"},
        ).at(140, 150, anchor="center")
        build = d.shape(
            "Package release\nBuild 418", 180, 76, id="build", style=ACTIVITY,
            metadata={"prov:type": "Activity", "run": 418},
        ).at(480, 150, anchor="center")
        source = d.shape(
            "Source tree\nCommit a42be71", 190, 70, id="source", style=ENTITY,
            metadata={"prov:type": "Entity", "repository": "atlas", "commit": "a42be71"},
        ).at(800, 80, anchor="center")
        lock = d.shape(
            "Dependency lock\nuv.lock", 190, 70, id="lock", style=ENTITY,
            metadata={"prov:type": "Entity", "path": "uv.lock", "commit": "a42be71"},
        ).at(800, 220, anchor="center")
        runner = d.shape(
            "Linux runner 03", 180, 54, id="runner", style=AGENT,
            metadata={"prov:type": "Agent", "role": "build runner", "platform": "linux-x86_64"},
        ).at(480, 310, anchor="center")

        archive >> d.edge("wasGeneratedBy") >> build
        build.anchor("right", 0.25) >> d.edge("used") >> source.anchor("left", 0.5)
        build.anchor("right", 0.75) >> d.edge("used") >> lock.anchor("left", 0.5)
        build >> d.edge("wasAssociatedWith") >> runner
        d.caption("**Build provenance**   Build 418 used both the source tree and its pinned dependencies.")
    return d


def build_diagram(output_dir: Path | str = Path(__file__).parent) -> Path:
    return render_all(diagram(), output_dir, Path(__file__).stem, formats=("svg", "bom"))["svg"]


if __name__ == "__main__":
    build_diagram(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent)
