"""The CLI commands for declarative JSON specs: ``render-spec``, ``lint-spec``, ``validate-spec``.

Each takes spec files, directories of them (``*.json``, not ``*.layout.json`` or
``*.schema.json``) or ``-`` for standard input, and follows the same contract as
``render`` and ``lint``: ``--json`` prints exactly one JSON document; diagnostics
go to stderr as ``error: <file>: <problem>``; exit 0 ok, 1 an invalid spec, a
finding or a failure, 2 a usage error. A spec is data, so nothing is executed;
an invalid one reports every problem, each with a JSON pointer.
"""
from __future__ import annotations

import argparse
import sys
import warnings
from pathlib import Path
from typing import Any, Optional

from diagrams_as_code import agent_api
from diagrams_as_code import spec as dspec
from diagrams_as_code.audit import audit_findings
from diagrams_as_code.output import FORMATS, render_all

STDIN = Path("-")


def add_parsers(sub: Any, cli: Any) -> None:
    """Register the three spec commands on the CLI's subparsers (``cli`` is the cli module)."""
    paths_help = "spec file (.json), directory of spec files, or - for stdin"
    render = sub.add_parser(
        "render-spec", help="render declarative JSON diagram specs",
        description="Render diagram specs (JSON data describing nodes, edges and groups; "
        "schema: docs/diagram-spec.schema.json). Output goes beside each file, or to the "
        "current directory for stdin, unless --out is given.")
    render.add_argument("paths", nargs="+", type=Path, metavar="SPEC", help=paths_help)
    render.add_argument("--out", type=Path, default=None,
                        help="output directory (default: beside each spec)")
    render.add_argument("--format", type=cli._formats, default=cli._formats(cli.DEFAULT_FORMATS),
                        help=f"comma-separated list from {','.join(FORMATS)} (default: {cli.DEFAULT_FORMATS})")
    render.add_argument("--theme", choices=cli.list_themes(), help="overrides the spec's theme")
    render.add_argument("--name", metavar="STEM",
                        help="output file stem (one spec only; default: the file's stem, 'spec' for stdin)")
    render.add_argument("--interactive", dest="interactive", action="store_true", default=None,
                        help="emit interactive pan/zoom-enabled SVG output")
    render.add_argument("--no-interactive", dest="interactive", action="store_false",
                        help="disable interactive SVG output")
    cli._add_layout_flags(render)
    cli._add_json_flag(render)

    lint = sub.add_parser(
        "lint-spec", help="report visual defects in declarative JSON diagram specs",
        description="Validate and lay out each spec and report visual defects, as lint does "
        "for scripts. Exits 1 if a spec is invalid or anything is found.")
    lint.add_argument("paths", nargs="+", type=Path, metavar="SPEC", help=paths_help)
    lint.add_argument("--ignore", type=cli._defects, default=(), metavar="KIND[,KIND]",
                      help="defect kinds not to report")
    lint.add_argument("--quiet", action="store_true", help="print findings only, no summary")
    cli._add_layout_flags(lint)
    cli._add_json_flag(lint)

    check = sub.add_parser(
        "validate-spec", help="check declarative JSON diagram specs without rendering",
        description="Parse and validate each spec and print every problem with a JSON "
        "pointer. Nothing is laid out, so this is fast. Exits 1 if any spec is invalid.")
    check.add_argument("paths", nargs="+", type=Path, metavar="SPEC", help=paths_help)
    check.add_argument("--debug", action="store_true", help="show tracebacks")
    cli._add_json_flag(check)


def discover(paths: list[Path]) -> list[tuple[Path, Path]]:
    """``(spec file, output subdirectory)`` for each named file, directory entry or ``-``."""
    found: list[tuple[Path, Path]] = []
    for path in paths:
        if path != STDIN and path.is_dir():
            for f in sorted(path.rglob("*.json")):
                if not f.name.endswith((".layout.json", ".schema.json")):
                    found.append((f, f.parent.relative_to(path)))
        else:
            found.append((path, Path(".")))
    return found


def _read(path: Path) -> dict[str, Any]:
    if path == STDIN:
        return dspec.load_spec(sys.stdin.buffer.read(4 * dspec.model.MAX_SPEC_CHARS + 1))
    if path.stat().st_size > 4 * dspec.model.MAX_SPEC_CHARS:
        raise dspec.SpecError([{"path": "", "message": "file is too large to be a spec"}])
    return dspec.load_spec(path.read_bytes())


def _name(path: Path) -> str:
    return "<stdin>" if path == STDIN else str(path)


def _fail(path: Path, exc: Exception, debug: bool) -> dict[str, Any]:
    """Report ``exc`` on stderr; return its ``--json`` failure record."""
    if debug:
        import traceback
        traceback.print_exception(type(exc), exc, exc.__traceback__, file=sys.stderr)
    if isinstance(exc, dspec.SpecError):
        for item in exc.issues:
            print(f"error: {_name(path)}: {item['path'] or '/'}: {item['message']}", file=sys.stderr)
        return {"file": _name(path), **exc.to_dict()}
    code = "not_found" if isinstance(exc, FileNotFoundError) else (
        "output_error" if isinstance(exc, OSError) else "internal_error")
    print(f"error: {_name(path)}: {exc}", file=sys.stderr)
    return {"file": _name(path), **agent_api.error_dict(code, str(exc))}


def _no_specs(args: argparse.Namespace, cli: Any, empty: dict) -> int:
    listed = ", ".join(str(p) for p in args.paths)
    print(f"error: no spec files found in {listed}", file=sys.stderr)
    if args.json:
        cli._emit({**empty, "failed": [{"file": listed, **agent_api.error_dict(
            "no_scripts", f"no spec files found in {listed}")}]})
    return 1


def _build(path: Path, args: argparse.Namespace, cli: Any, theme: Optional[str] = None) -> Any:
    diag = dspec.build_diagram(_read(path))
    cli._configure(diag, args, theme=theme)
    return diag


def render_spec(args: argparse.Namespace, cli: Any) -> int:
    """Run ``render-spec``; returns the exit code."""
    if args.out is not None and args.out.is_file():
        print(f"error: --out: {args.out} is an existing file, not a directory", file=sys.stderr)
        return 2
    if cli._missing_layout_file(args):
        return 2
    specs = discover(args.paths)
    if args.name is not None:
        try:
            agent_api.plain_name(args.name, "--name")
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        if len(specs) != 1:
            print("error: --name needs exactly one spec", file=sys.stderr)
            return 2
    if not specs:
        return _no_specs(args, cli, {"written": []})
    status, written, failed = 0, [], []
    seen: dict[Path, Path] = {}
    for path, subdir in specs:
        try:
            stem = args.name or ("spec" if path == STDIN else path.name.removesuffix(".json"))
            base = Path(".") if path == STDIN else path.parent
            out_dir = base if args.out is None else args.out / subdir
            if out_dir / stem in seen:
                raise ValueError(f"output {out_dir / stem}.* was already written by "
                                 f"{_name(seen[out_dir / stem])}; rename one or use --out")
            seen[out_dir / stem] = path
            diag = _build(path, args, cli, theme=args.theme)
            for fmt, target in render_all(diag, out_dir, stem, args.format).items():
                if args.json:
                    written.append({"spec": _name(path), "format": fmt, "file": str(target)})
                else:
                    print(f"wrote {target}")
        except (dspec.SpecError, OSError, ValueError, KeyError, RuntimeError) as exc:
            failed.append(_fail(path, exc, args.debug))
            status = 1
    if args.json:
        cli._emit({"written": written, "failed": failed})
    return status


def lint_spec(args: argparse.Namespace, cli: Any) -> int:
    """Run ``lint-spec``; returns the exit code."""
    if cli._missing_layout_file(args):
        return 2
    specs = discover(args.paths)
    if not specs:
        return _no_specs(args, cli, {"checked": 0, "findings": []})
    checked, total, findings_out, failed = 0, 0, [], []
    for path, _ in specs:
        try:
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                diag = _build(path, args, cli)
                findings = [f for f in audit_findings(diag) if f.kind not in args.ignore]
        except (dspec.SpecError, OSError, ValueError, KeyError) as exc:
            failed.append(_fail(path, exc, args.debug))
            continue
        checked += 1
        total += len(findings) + len(caught)
        if args.json:
            findings_out += [{"file": _name(path), **f} for f in
                             agent_api.findings_json(findings, [w.message for w in caught])]
        else:
            for finding in findings:
                print(f"{_name(path)}: {finding}")
            for warning in caught:
                print(f"{_name(path)}: layout_warning: {warning.message}")
    if args.json:
        cli._emit({"checked": checked, "findings": findings_out, "failed": failed})
    elif not args.quiet:
        print(f"{checked} spec{'s' if checked != 1 else ''} checked, "
              f"{total} finding{'s' if total != 1 else ''}")
    return 1 if (total or failed) else 0


def validate_spec(args: argparse.Namespace, cli: Any) -> int:
    """Run ``validate-spec``; returns the exit code."""
    specs = discover(args.paths)
    if not specs:
        return _no_specs(args, cli, {"specs": []})
    results, failed = [], []
    for path, _ in specs:
        try:
            spec = _read(path)
        except (dspec.SpecError, OSError) as exc:
            failed.append(_fail(path, exc, args.debug))
            continue
        summary = dspec.spec_summary(spec)
        results.append({"file": _name(path), **summary})
        if not args.json:
            print(f"{_name(path)}: valid ({summary['nodes']} nodes, {summary['edges']} edges, "
                  f"{summary['groups']} groups)")
    if args.json:
        cli._emit({"specs": results, "failed": failed})
    return 1 if failed else 0
