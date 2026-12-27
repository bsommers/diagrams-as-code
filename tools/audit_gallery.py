#!/usr/bin/env python3
"""Count visual defects across every example diagram.

    uv run python tools/audit_gallery.py            # print the table
    uv run python tools/audit_gallery.py --check    # fail if any count rose
    uv run python tools/audit_gallery.py --json     # write one machine-readable report
    uv run python tools/audit_gallery.py --update   # record current counts

The baseline is a ratchet: counts may only go down. After fixing defects, run
``--update`` so the lower numbers become the new ceiling.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import warnings
from collections import Counter
from contextlib import nullcontext, redirect_stdout
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))

from diagrams_as_code.audit import DEFECTS, audit_diagram  # noqa: E402

BASELINE = REPO / "tools" / "audit_baseline.json"


def example_scripts() -> list[Path]:
    return sorted(REPO.glob("examples/*/*.py")) + sorted(REPO.glob("examples/[0-9]*.py"))


def load_diagram(path: Path):
    spec = importlib.util.spec_from_file_location(f"_audit_{path.stem}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.diagram()


def run() -> tuple[Counter, Counter, dict[str, Counter]]:
    """(total defects, diagrams affected per defect, per-script counts)."""
    total: Counter = Counter()
    affected: Counter = Counter()
    per_script: dict[str, Counter] = {}
    for script in example_scripts():
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            counts = audit_diagram(load_diagram(script))
        per_script[str(script.relative_to(REPO))] = counts
        total.update(counts)
        affected.update(counts.keys())
    return total, affected, per_script


def _baseline() -> dict[str, int]:
    data = json.loads(BASELINE.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or set(data) != set(DEFECTS):
        raise ValueError("expected one count for each known defect")
    if any(type(value) is not int or value < 0 for value in data.values()):
        raise ValueError("counts must be nonnegative integers")
    return data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="fail if a count exceeds the baseline")
    mode.add_argument("--update", action="store_true", help="write current counts as the baseline")
    parser.add_argument("--verbose", action="store_true", help="list defects per script")
    parser.add_argument("--json", action="store_true", help="emit a versioned JSON report against the original baseline")
    args = parser.parse_args(argv)

    try:
        baseline = _baseline() if BASELINE.exists() or args.check else {}
    except (OSError, ValueError) as exc:
        message = f"invalid baseline {BASELINE.name}: {exc}"
        if args.json:
            print(json.dumps({"schema_version": 1, "passed": False, "error": message}))
        else:
            print(message, file=sys.stderr)
        return 2

    # Example scripts may print diagnostics while they build the diagram.
    try:
        with redirect_stdout(sys.stderr) if args.json else nullcontext():
            total, affected, per_script = run()
        if not per_script:
            raise ValueError("no gallery examples found")
    except Exception as exc:
        if not args.json:
            raise
        print(json.dumps({"schema_version": 1, "passed": False, "error": str(exc)}))
        return 1
    counts = {n: total[n] for n in DEFECTS}
    worse = {n: (total[n], baseline.get(n, 0)) for n in DEFECTS if total[n] > baseline.get(n, 0)}
    if args.update:
        BASELINE.write_text(json.dumps(counts, indent=2) + "\n", encoding="utf-8")

    if args.json:
        scripts = {name: [] for name in DEFECTS}
        for script, findings in per_script.items():
            for name, count in findings.items():
                if count:
                    scripts[name].append(Path(script).as_posix())
        report = {
            "schema_version": 1,
            "diagrams": len(per_script),
            "counts": counts,
            "affected_scripts": {name: sorted(paths) for name, paths in scripts.items()},
            "baseline": baseline,
            "regressions": {n: {"count": now, "baseline": was} for n, (now, was) in worse.items()},
            "passed": not worse,
        }
        print(json.dumps(report, sort_keys=True))
        return int(args.check and bool(worse))

    print(f"{len(per_script)} diagrams")
    print(f"{'defect':28s} {'count':>6s} {'diagrams':>9s} {'baseline':>9s}")
    for name in DEFECTS:
        print(f"{name:28s} {total[name]:6d} {affected[name]:9d} {baseline.get(name, '-')!s:>9s}")
    if args.verbose:
        for script, counts in per_script.items():
            if counts:
                print(script, dict(counts))

    if args.update:
        print(f"baseline written to {BASELINE.relative_to(REPO)}")
        return 0
    if args.check:
        if worse:
            for name, (now, was) in worse.items():
                print(f"REGRESSION {name}: {now} > baseline {was}", file=sys.stderr)
            return 1
        better = [n for n in DEFECTS if total[n] < baseline.get(n, 0)]
        if better:
            print("improved: " + ", ".join(better) + " (run --update to lock in)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
