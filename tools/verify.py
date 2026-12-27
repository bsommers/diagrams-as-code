"""Run repository checks in a trusted checkout, with one report for automation."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryFile

ROOT = Path(__file__).resolve().parents[1]
CHECKS = {
    "tests": ("uv", "run", "pytest", "-rs"),
    "main": ("uv", "run", "python", "main.py"),
    "icons": ("uv", "run", "python", "tools/generate_icons.py", "--check"),
    "docs": ("uv", "run", "python", "tools/build_agent_docs.py", "--check"),
    "site": ("uv", "run", "python", "tools/build_site.py", "--check"),
    "gallery": ("uv", "run", "python", "tools/audit_gallery.py", "--check"),
    "lint": ("uv", "run", "diagrams-as-code", "lint", "examples"),
    "goldens": ("uv", "run", "python", "tools/golden_images.py", "--check"),
    "routing": ("uv", "run", "python", "tools/eval_bezier.py"),
    "diff": ("git", "diff", "--exit-code", "--stat", "--", "examples/", "icons/", "README.md", "docs/"),
}


def run_check(name: str) -> dict:
    command = CHECKS[name]
    # Keep stdout protocol-only and bound report size even for verbose test failures.
    with TemporaryFile() as log:
        try:
            code = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT).returncode
        except OSError as exc:
            code = 127
            log.write(str(exc).encode())
        size = log.tell()
        log.seek(max(0, size - 4096))
        tail = log.read().decode("utf-8", errors="replace").strip()
    return {"name": name, "command": list(command), "exit_code": code,
            "tail": tail, "truncated": size > 4096}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, epilog="The main check regenerates the reference example.")
    parser.add_argument("--json", action="store_true", help="print a single versioned JSON report")
    parser.add_argument("--only", nargs="+", choices=tuple(CHECKS), help="run selected checks in standard order")
    args = parser.parse_args(argv)
    results = []
    for name in CHECKS:
        if args.only and name not in args.only:
            continue
        print(f"Running {name}", file=sys.stderr, flush=True)
        result = run_check(name)
        results.append(result)
        if not args.json:
            failed = result["exit_code"] != 0
            print(f"{'FAIL' if failed else 'PASS'} {name}", flush=True)
            if failed or name == "tests":
                print(result["tail"], flush=True)
    passed = all(r["exit_code"] == 0 for r in results)
    if args.json:
        print(json.dumps({"schema_version": 1, "passed": passed, "checks": results}))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
