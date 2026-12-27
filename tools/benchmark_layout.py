"""Measure auto-layout on chains and fully connected adjacent layers.

Run with uv run python tools/benchmark_layout.py --sizes 8 16 --repeat 5
Timing excludes graph construction, auditing and the separate tracemalloc runs.
Peak bytes measure Python allocations during solve, not process RSS.
Output defaults to JSON. Use --format text for medians and defect counts.
Nonzero defect counts are informational. Counts must agree across runs.
"""
from __future__ import annotations

import argparse
import gc
import json
import platform
import statistics
import sys
import tracemalloc
from pathlib import Path
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from diagrams_as_code import Diagram, __version__
from diagrams_as_code.audit import audit_diagram


def graph(size: int, width: int) -> Diagram:
    diagram = Diagram(layout="auto")
    nodes = [diagram.shape(f"N{i}", id=f"n{i}") for i in range(size)]
    for start in range(width, size, width):
        for source in nodes[start - width:start]:
            for target in nodes[start:start + width]:
                diagram.connect(source, target)
    return diagram


def benchmark(size: int, width: int, repeat: int) -> dict:
    warmup = graph(size, width)
    warmup.solve()
    defects = audit_diagram(warmup)
    times = []
    peaks = []
    for _ in range(repeat):
        diagram = graph(size, width)
        gc.collect()
        start = perf_counter_ns()
        diagram.solve()
        times.append(perf_counter_ns() - start)
        if audit_diagram(diagram) != defects:
            raise RuntimeError("defect counts changed across repeated solves")

        diagram = graph(size, width)
        gc.collect()
        tracemalloc.start()
        try:
            diagram.solve()
            peaks.append(tracemalloc.get_traced_memory()[1])
        finally:
            tracemalloc.stop()
    return {
        "case": "chain" if width == 1 else "layered",
        "layer_width": width,
        "nodes": size,
        "edges": len(warmup.edges),
        "defects": defects,
        "solve_ns": times,
        "median_solve_ns": statistics.median(times),
        "peak_bytes": peaks,
        "median_peak_bytes": statistics.median(peaks),
    }


def print_summary(report: dict) -> None:
    print(f"diagrams-as-code {report['diagrams_as_code']} | Python {report['python']} | {report['platform']}")
    print(f"Medians | trials per case = {report['repeat']}")
    print(f"{'Case':<10} {'Nodes':>5} {'Edges':>6} {'Solve (ms)':>12} {'Peak (KiB)':>12}  Defects")
    for row in report["results"]:
        defects = ", ".join(f"{key}={n}" for key, n in sorted(row["defects"].items()))
        print(f"{row['case']:<10} {row['nodes']:>5} {row['edges']:>6} "
              f"{row['median_solve_ns'] / 1_000_000:>12.3f} "
              f"{row['median_peak_bytes'] / 1024:>12.1f}  {defects or '0'}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sizes", nargs="+", type=int, default=[8, 16])
    parser.add_argument("--repeat", type=int, default=5)
    parser.add_argument("--format", choices=("json", "text"), default="json")
    args = parser.parse_args()
    if min(args.sizes) < 4 or args.repeat < 1:
        parser.error("sizes must be at least 4 and repeat must be positive")
    report = {
        "schema_version": 1,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "diagrams_as_code": __version__,
        "repeat": args.repeat,
        "results": [benchmark(n, width, args.repeat) for n in args.sizes for width in (1, 3)],
    }
    if args.format == "text":
        print_summary(report)
    else:
        print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
