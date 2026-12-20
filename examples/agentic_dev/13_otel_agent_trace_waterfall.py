"""An OpenTelemetry trace of one agent run, as a span waterfall.

One trace, one root span per run: ``invoke_agent`` covers the whole request and
its children are the model calls and tool calls, in the order they started,
drawn against a shared time axis. The first ``refund_api`` call fails with a
503 and is retried after a backoff wait; the retry succeeds. The ``http`` span
nested under a tool call is a child of that tool span. Span names follow the
OpenTelemetry generative-AI conventions; the timings are illustrative.
"""
from __future__ import annotations

import sys
from pathlib import Path

from diagrams_as_code import Diagram, Style
from diagrams_as_code.output import render_all

LABEL_X = 20.0  # left edge of the span-name column
AXIS_X = 330.0  # x of t = 0
PX_PER_MS = 0.078
ROW = 34.0
BAR = 20.0
TOP = 70.0  # y of the first row
INDENT = 18.0
TOTAL_MS = 9200
BODY = 13.0

KINDS = {  # kind -> (legend text, fill, stroke)
    "agent": ("agent run (root)", "#D9DEE8", "#14213D"),
    "llm": ("model call", "#C9D3E6", "#1F2F57"),
    "tool": ("tool call", "#DCDCDC", "#444444"),
    "http": ("outbound HTTP", "#EFEFEF", "#666666"),
    "wait": ("retry backoff", "#FFFFFF", "#888888"),
    "error": ("failed span (status ERROR)", "#E8C4C4", "#8A2B2B"),
}

# (depth, name, kind, start ms, end ms, note)
SPANS = [
    (0, "invoke_agent support-bot", "agent", 0, 9200, "9.2 s"),
    (1, "chat claude: plan", "llm", 50, 1800, "1.75 s, 1,204 in / 96 out tokens"),
    (1, "execute_tool search_orders", "tool", 1850, 2700, "0.85 s"),
    (2, "GET orders-api /v1/orders", "http", 1900, 2650, "0.75 s, 200"),
    (1, "execute_tool refund_api (attempt 1)", "error", 2750, 3400, "0.65 s, 503"),
    (2, "POST payments-api /v1/refunds", "error", 2800, 3350, "0.55 s, 503"),
    (1, "retry backoff", "wait", 3400, 4000, "0.6 s"),
    (1, "execute_tool refund_api (attempt 2)", "tool", 4000, 4900, "0.9 s"),
    (2, "POST payments-api /v1/refunds", "http", 4050, 4850, "0.8 s, 201"),
    (1, "chat claude: answer", "llm", 4950, 8900, "3.95 s, 2,310 in / 412 out tokens"),
]


def x_of(ms: float) -> float:
    return AXIS_X + ms * PX_PER_MS


def dashed(kind: str) -> str | None:
    return "4,3" if kind == "wait" else None


def diagram() -> Diagram:
    with Diagram("OpenTelemetry trace of an agent run", theme="paper") as diag:
        bottom = TOP + ROW * len(SPANS) + 6
        grid = Style(stroke="#C4C4C4", stroke_width=0.6)

        diag.text("**Span**", size=BODY).at(LABEL_X, TOP - 32)
        diag.text("trace_id 4bf92f3577b34da6a3ce929d0e0e4736", size=11).at(LABEL_X, 14)

        # Time axis: a baseline with a tick label and a gridline every second.
        diag.connect((AXIS_X, TOP - 12), (x_of(TOTAL_MS) + 20, TOP - 12), routing="direct", width=1.2,
                     arrow_head=False)
        for ms in range(0, TOTAL_MS + 1, 1000):
            diag.polyline([(x_of(ms), TOP - 12), (x_of(ms), bottom)], style=grid)
            diag.text(f"{ms / 1000:g}", size=11).at(x_of(ms), TOP - 16, anchor="bottom_center")
        diag.text("time since the request began (s)", size=11).at(
            x_of(TOTAL_MS) + 20, TOP - 34, anchor="bottom_right"
        )

        for row, (depth, name, kind, start, end, note) in enumerate(SPANS):
            y = TOP + row * ROW
            _, fill, stroke = KINDS[kind]
            style = Style(fill=fill, stroke=stroke, stroke_width=1.2, radius=2, dash=dashed(kind))
            diag.text(name, size=BODY).at(LABEL_X + depth * INDENT, y + BAR / 2, anchor="left_center")
            diag.shape("", (end - start) * PX_PER_MS, BAR, style=style).at(x_of(start), y)
            # The note sits beside the bar, on the side with room.
            if end > 6000:
                diag.text(note, size=11).at(x_of(start) - 6, y + BAR / 2, anchor="right_center")
            else:
                diag.text(note, size=11).at(x_of(end) + 6, y + BAR / 2, anchor="left_center")

        # Legend.
        lx, ly = LABEL_X, bottom + 24
        for kind, (text, fill, stroke) in KINDS.items():
            swatch = Style(fill=fill, stroke=stroke, stroke_width=1.2, radius=2, dash=dashed(kind))
            diag.shape("", 26, 14, style=swatch).at(lx, ly)
            diag.text(text, size=11).at(lx + 34, ly + 7, anchor="left_center")
            lx += 34 + 7.0 * len(text) + 22

        diag.caption(
            "**Figure 13:** A span waterfall for one agent request: a model call, a tool call, "
            "a failed call that is retried, and the final answer",
            size=16, gap=60,
        )
    return diag


def build_diagram(output_dir: Path | str = "examples/agentic_dev") -> Path:
    return render_all(diagram(), output_dir, "13_otel_agent_trace_waterfall")["svg"]


if __name__ == "__main__":
    dest = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("examples/agentic_dev")
    build_diagram(dest)
