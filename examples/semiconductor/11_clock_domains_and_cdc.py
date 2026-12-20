"""A clock tree from PLL to clock domains, with the timing of one clock domain crossing (SEMICONDUCTOR domain).

Top: a 25 MHz crystal drives PLL A (x80 = 2.0 GHz VCO), whose dividers feed the
core (1 GHz), bus (500 MHz) and peripheral (250 MHz) domains. A second PLL, locked
to a separate 100 MHz reference clock, feeds the IO domain at 400 MHz. The first three
domains share one VCO, so crossings between them are synchronous (a fixed 2:1 ratio,
handled by static timing). The IO domain has no fixed phase relation to them, so
the crossing into it is asynchronous and needs a synchronizer for control bits and an
asynchronous FIFO for data.
Bottom: the timing of a one-bit request launched in the 500 MHz bus domain and
captured through a two-flop synchronizer in the 400 MHz IO domain. The first flop
may go metastable; it gets a full IO clock period to resolve before the second flop
samples it. Edge times and the added latency are computed once in the script, so the
numbers quoted are the ones drawn. All frequencies are illustrative.
"""
from __future__ import annotations

import sys
from pathlib import Path

from diagrams_as_code import Diagram, Style
from diagrams_as_code.draft import Draft
from diagrams_as_code.output import render_all

INK = "#1F2F57"
SYNC_COL = "#2E7D4F"
ASYNC_COL = "#B03060"
F_XTAL, F_REF, MULT_A, MULT_B = 25.0, 100.0, 80, 4  # MHz, MHz, x, x
F_VCO = F_XTAL * MULT_A  # 2000 MHz
DIV = {"core": 2, "periph": 8, "bus": 4}
F_DOM = {k: F_VCO / v for k, v in DIV.items()}
F_IO = F_REF * MULT_B  # 400 MHz

# --- timing of the crossing (ns) -------------------------------------------------
T_BUS = 1000.0 / F_DOM["bus"]  # 2.0
T_IO = 1000.0 / F_IO  # 2.5
PHASE_IO = 0.6  # io_clk rising edges at PHASE_IO + n * T_IO: no fixed relation to the bus clock
T_CQ = 0.15
T_REQ = T_BUS  # bus edge that launches the request
REQ_Q = T_REQ + T_CQ
IO_EDGES = [PHASE_IO + n * T_IO for n in range(5)]
CAP1 = next(t for t in IO_EDGES if t > REQ_Q + 0.1)  # first io edge after the request settles
CAP2 = CAP1 + T_IO
T_RESOLVE = 0.45  # window in which ff1 may be metastable
LATENCY = CAP2 + T_CQ - REQ_Q
WINDOW = 9.0
PX_PER_NS = 80.0
X0 = 190.0


def diagram() -> Diagram:
    with Diagram("Clock tree, clock domains and a clock domain crossing (schematic, illustrative numbers)",
                 theme="paper") as diag:
        k = Draft(diag, size=11.5)

        def node(label, x, y, w=140, h=50, fill="#FFFFFF"):
            return diag.shape(label, w, h, style=Style(fill=fill, stroke=INK, stroke_width=1.3)).at(x, y)

        # ------------------------------------------------------------------ clock tree
        xtal = node("Crystal\n25 MHz", 40, 40, 110, 50, "#EEEEEE")
        pll_a = node(f"PLL A  (x{MULT_A})\nVCO {F_VCO / 1000:.1f} GHz", 220, 40, 160, 56, "#DDE6F5")
        ref = node("Ref clock\n100 MHz", 790, 40, 110, 50, "#EEEEEE")
        pll_b = node(f"PLL B  (x{MULT_B})\n{F_IO:.0f} MHz", 940, 40, 130, 56, "#DDE6F5")
        xtal >> diag.edge(width=1.4, color="#555555") >> pll_a
        ref >> diag.edge(width=1.4, color="#555555") >> pll_b

        dom_x = {"core": 40, "periph": 300, "bus": 560, "io": 940}
        dom_y, dom_w, dom_h = 290, 150, 64
        div_nodes = {}
        for name, x in list(dom_x.items())[:3]:
            div_nodes[name] = node(f"/{DIV[name]}", x + 35, 170, 80, 40, "#F4E3C1")
        doms = {
            "core": node(f"core_clk\n{F_DOM['core']:.0f} MHz, T = {1000 / F_DOM['core']:.1f} ns", dom_x["core"], dom_y, dom_w, dom_h, "#DCEBFA"),
            "bus": node(f"bus_clk\n{F_DOM['bus']:.0f} MHz, T = {1000 / F_DOM['bus']:.1f} ns", dom_x["bus"], dom_y, dom_w, dom_h, "#DCEBFA"),
            "periph": node(f"periph_clk\n{F_DOM['periph']:.0f} MHz, T = {1000 / F_DOM['periph']:.1f} ns", dom_x["periph"], dom_y, dom_w, dom_h, "#DCEBFA"),
            "io": node(f"io_clk\n{F_IO:.0f} MHz, T = {T_IO:.1f} ns", dom_x["io"], dom_y, dom_w, dom_h, "#F5D5DE"),
        }
        for name, d_node in div_nodes.items():
            pll_a.anchor("bottom", {"core": 0.2, "periph": 0.5, "bus": 0.8}[name]) >> diag.edge(
                width=1.4, color="#555555", routing="orthogonal") >> d_node.anchor("top", 0.5)
            d_node >> diag.edge(width=1.4, color="#555555") >> doms[name]
        pll_b.anchor("bottom", 0.5) >> diag.edge(width=1.4, color="#555555", routing="orthogonal") >> doms["io"].anchor("top", 0.5)

        # clock domain crossings
        doms["core"] >> diag.edge("sync 4:1", width=2.0, color=SYNC_COL) >> doms["periph"]
        doms["periph"] >> diag.edge("sync 1:2", width=2.0, color=SYNC_COL) >> doms["bus"]
        doms["bus"] >> diag.edge("async: 2-FF sync (control)\nasync FIFO (data)", width=2.0, color=ASYNC_COL,
                                    style="dashed") >> doms["io"]
        diag.text("Same VCO, fixed ratio: timed by STA, no synchronizer.", size=11, color=SYNC_COL).at(
            40, 375, anchor="left_center")
        diag.text("Separate PLL, no phase relation: the crossing is a CDC.", size=11, color=ASYNC_COL).at(
            560, 375, anchor="left_center")

        # ------------------------------------------------------------------ timing diagram
        def X(t_ns: float) -> float:
            return X0 + t_ns * PX_PER_NS

        H = 30.0
        lanes = {"bus": 470.0, "io": 535.0, "req": 600.0, "ff1": 665.0, "ff2": 730.0}
        labels = {"bus": "bus_clk (500 MHz)", "io": "io_clk (400 MHz)", "req": "req  (bus domain)",
                  "ff1": "sync_ff1  (io domain)", "ff2": "sync_ff2  (io domain)"}
        for key, y in lanes.items():
            diag.text(labels[key], size=12.5).at(X0 - 175, y - H / 2, anchor="left_center")
        wave = Style(fill="none", stroke=INK, stroke_width=1.8)

        def clock(y: float, period: float, phase: float) -> list[tuple[float, float]]:
            pts = [(X(0), y)]
            t = phase
            while t < WINDOW:
                pts += [(X(t), y), (X(t + 0.01), y - H), (X(t + period / 2), y - H), (X(t + period / 2 + 0.01), y),
                        (X(t + period), y)]
                t += period
            return [(min(px, X(WINDOW)), py) for px, py in pts]

        diag.polyline(clock(lanes["bus"], T_BUS, 0.0), style=wave)
        diag.polyline(clock(lanes["io"], T_IO, PHASE_IO), style=wave)

        def step(y: float, t_rise: float) -> None:
            diag.polyline([(X(0), y), (X(t_rise), y), (X(t_rise + 0.02), y - H), (X(WINDOW), y - H)], style=wave)

        step(lanes["req"], REQ_Q)
        # ff1: high after capture edge; unstable (metastable) for T_RESOLVE after the edge
        y1 = lanes["ff1"]
        meta = [(X(CAP1 + T_CQ), y1), (X(CAP1 + T_CQ + T_RESOLVE), y1), (X(CAP1 + T_CQ + T_RESOLVE), y1 - H), (X(CAP1 + T_CQ), y1 - H)]
        diag.polyline([(X(0), y1), (X(CAP1 + T_CQ), y1)], style=wave)
        diag.polyline([(X(CAP1 + T_CQ + T_RESOLVE), y1 - H), (X(WINDOW), y1 - H)], style=wave)
        diag.polygon(meta, style=Style(fill="#FBFBFB", stroke=INK, stroke_width=1.0), z=-3)
        k.hatch(meta, angle=45, gap=5, width=0.6)
        diag.polyline([(X(CAP1 + T_CQ), y1), (X(CAP1 + T_CQ + T_RESOLVE), y1)], style=wave)
        diag.polyline([(X(CAP1 + T_CQ), y1 - H), (X(CAP1 + T_CQ + T_RESOLVE), y1 - H)], style=wave)
        diag.text("may be metastable", size=11, color="#444444").at(X(CAP1 + T_CQ + T_RESOLVE / 2), y1 - H - 10,
                                                                    anchor="bottom_center")
        step(lanes["ff2"], CAP2 + T_CQ)

        # guides at the edges that matter
        top, bot = lanes["bus"] - H - 24, lanes["ff2"] + 16
        for t, name in ((T_REQ, "launch\n(bus edge)"), (CAP1, "capture 1\n(io edge)"), (CAP2, "capture 2\n(io edge)")):
            k.hidden_line([(X(t), top), (X(t), bot)])
            diag.text(name, size=11).at(X(t), top - 2, anchor="bottom_center")
        k.dimension((X(REQ_Q), lanes["ff2"] + 24), (X(CAP2 + T_CQ), lanes["ff2"] + 24),
                    f"CDC latency = {LATENCY:.2f} ns", offset=18, side=1)

        diag.text("The request reaches the io domain 2 io_clk edges after it was launched; the synchronizer trades\n"
                  "that latency for a metastability resolution time of one full period: "
                  f"$t_r \\approx T_{{io}} - t_{{cq}} - t_{{su}} \\le {T_IO:.1f}$ ns.\n"
                  "$MTBF = e^{t_r / \\tau} / (T_0 \\, f_{clk} \\, f_{data})$, so each added synchronizer stage multiplies it by $e^{T/\\tau}$.",
                  size=12.5).at(X0 - 175, lanes["ff2"] + 70, anchor="top_left")
        diag.caption("**Figure 11:** A clock tree from PLL to clock domains, the synchronous and asynchronous "
                     "crossings between them, and the timing of one crossing through a two-flop synchronizer. "
                     "Schematic with illustrative numbers.", small_caps=True)
    return diag


def build_diagram(output_dir: Path | str = "examples/semiconductor") -> Path:
    return render_all(diagram(), output_dir, "11_clock_domains_and_cdc")["svg"]


if __name__ == "__main__":
    dest = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("examples/semiconductor")
    build_diagram(dest)
