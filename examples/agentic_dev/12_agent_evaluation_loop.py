"""An agent evaluation loop with a regression gate.

A versioned dataset of cases (input, expected outcome, rubric) is run through
the agent under test. Each run leaves a trace of messages, tool calls and the
final output. Graders score the trace three ways: deterministic code checks,
an LLM judge applying a rubric, and a small human spot-check that calibrates
the judge. Scores roll up into metrics (pass rate, cost, latency), and a
regression gate compares them with the baseline of the last released version.
A pass ships; a fail sends findings back to the prompt and tools, and the
failing cases join the dataset so the same regression cannot return unseen.
"""
from __future__ import annotations

import sys
from pathlib import Path

from diagrams_as_code import Diagram, Style
from diagrams_as_code.output import render_all

BODY = 14.0
BOX = Style(font_size=BODY)
HOT = Style(font_size=BODY, fill="#E9E9EC", stroke="#14213D", stroke_width=1.6)
W, H = 176, 84


def diagram() -> Diagram:
    with Diagram("Agent evaluation loop", theme="paper") as diag:

        def box(label: str, x: float, y: float, w: float = W, h: float = H, style: Style = BOX):
            return diag.shape(label, w, h, style=style).at(x, y, anchor="center")

        dataset = box("**Dataset**\ncases: input,\nexpected outcome, rubric", 130, 170)
        run = box("**Agent run**\nagent under test,\ntools in a sandbox", 400, 170)
        trace = box("**Trace**\nmessages, tool calls,\nfinal output, cost", 670, 170)

        with diag.group("Graders") as graders:
            code = box("**Code checks**\nschema, tests pass,\nforbidden calls", 960, 70, 200, 70)
            judge = box("**LLM judge**\nrubric score with\nreason per case", 960, 188, 200, 70)
            human = box("**Human spot-check**\nsample, calibrates\nthe judge", 960, 306, 200, 70)

        metrics = box("**Metrics**\npass rate, cost,\nlatency, tool errors", 1250, 170)
        gate = box("**Regression gate**\nmetrics vs. baseline\nof last release", 1250, 400, style=HOT)
        ship = box("**Ship**\nrecord as new\nbaseline", 1250, 590)
        feedback = box("**Feedback**\nread failing traces,\nfix prompt or tools", 670, 400)
        grow = box("**Grow the dataset**\nadd the failing cases", 130, 400)

        dataset >> diag.edge("run") >> run
        run >> diag.edge("record") >> trace
        trace >> diag.edge("score", target_port="west") >> graders
        graders >> diag.edge("scores") >> metrics
        metrics >> diag.edge("compare") >> gate
        gate >> diag.edge("pass") >> ship
        gate >> diag.edge("fail") >> feedback
        feedback >> diag.edge("new agent version", source_port="north", target_port="south") >> run
        feedback >> diag.edge("cases that failed") >> grow
        grow >> diag.edge("versioned", source_port="north", target_port="south") >> dataset
        human >> diag.edge("calibrate", style="dashed", source_port="north", target_port="south") >> judge

        diag.caption(
            "**Figure 12:** The evaluation loop: a release ships only when it does not regress against the baseline",
            size=16, gap=18,
        )
    return diag


def build_diagram(output_dir: Path | str = "examples/agentic_dev") -> Path:
    return render_all(diagram(), output_dir, "12_agent_evaluation_loop")["svg"]


if __name__ == "__main__":
    dest = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("examples/agentic_dev")
    build_diagram(dest)
