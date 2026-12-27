# Development Guidelines

[← Back to Documentation Hub](README.md) · [Project README](../README.md)

How to work on **diagrams-as-code** itself. Agent-facing rules are in [AGENTS.md](../AGENTS.md) (also reachable as `CLAUDE.md` and `GEMINI.md`); this page is the human-readable version. For internals read [architecture.md](architecture.md) first.

## Table of Contents
- [Ground rules](#ground-rules)
- [Setup](#setup)
- [Repository layout](#repository-layout)
- [Daily workflow](#daily-workflow)
- [Local-first verification](#local-first-verification)
- [Testing](#testing)
- [Architecture constraints](#architecture-constraints)
- [Generated artifacts](#generated-artifacts)
- [Documentation sync](#documentation-sync)
- [Commits, branches and releases](#commits-branches-and-releases)

## Ground rules

1. **Always use `uv`.** Never run bare `pip`, `python` or `pytest` outside it.
2. **Zero runtime dependencies.** The core engine is pure standard library; do not add to `dependencies = []` in `pyproject.toml` without an explicit decision. Dev-only tools go in the `dev` dependency group.
3. **Verify locally before pushing.** Remote CI minutes are constrained.
4. **Deterministic output.** Rendering the same input must give byte-identical SVG and BOM files.

## Setup

```bash
git clone https://github.com/bsommers/diagrams-as-code
cd diagrams-as-code
uv sync                    # creates .venv and installs the dev group (pytest, resvg-py)
```

Python 3.10 to 3.13 are exercised in CI. Docker is optional: `./docker-build-n-run.sh` or `docker compose run --rm diagram-gen`.

## Repository layout

| Path | Contents |
|---|---|
| `src/diagrams_as_code/` | The engine: geometry, elements, shapes, groups, constraints, router, theme, layout/, text/, renderer_svg, rasterize, pdf, audit, bom, plot, draft, sequence, gantt, transportation, petri_nets, electrical_power, output, cli, sandbox, mcp |
| `src/iiot_diagrams/` | Backward-compatibility facade that re-exports the engine |
| `examples/` | Runnable diagram scripts (380) with their rendered SVG, PNG and BOM beside each, which must not drift. Thirteen domain directories (ai, business_process, cloud, computer, computer_science, cybersecurity, database, datacenter, enterprise_architecture, iiot, manufacturing, mind_map, network_engineering), plus primitives, technical, the textbook galleries (calculus_math, differential_equations, physics, finance, logic) medical, engineering and cad, and the newer galleries (agentic_dev, semiconductor, chemistry, data_engineering, ml_models, devops, biology, chemical_engineering, org, electronics, sequence, project_management, provenance, transportation, petri_nets, electrical_power) |
| `icons/` | Source SVG icons, `icons.yaml` and `icons.csv` catalogs |
| `tools/` | `generate_icons.py`, `eval_bezier.py`, `audit_gallery.py` (visual defect ratchet), `golden_images.py` (golden pictures of the technical figures and ai/12), `generate_text_data.py` |
| `tests/` | pytest suite, including module-boundary and repo-hygiene checks |
| `docs/` | Living documentation; `docs/plans`, `docs/reviews` and `docs/superpowers` are historical working notes |
| `.planning/`, `.issues/` | Agent and planning notes, and `.planning/archive/legacy/` (archived prototypes; do not build on them); ignored by CI triggers |

## Daily workflow

1. Branch from the default branch; keep one logical change per branch.
2. Write or update a failing test first (`tests/`).
3. Implement the smallest change that passes.
4. Run the [verification gate](#local-first-verification).
5. Update docs in the same change ([sync checklist](#documentation-sync)).

## Local-first verification

In a trusted checkout run `uv run python tools/verify.py` before pushing. This runs the suite, regenerates the reference example, checks generated files and reports failures together. For a quick check after a documentation edit use `uv run python tools/verify.py --only docs site`. A selection only verifies those steps.

For pipelines, redirect stdout to an artifact and keep stderr for progress.

```bash
uv run python tools/verify.py --json > verification.json
uv run python tools/audit_gallery.py --check --json > gallery.json
uv run python tools/benchmark_layout.py --sizes 8 16 --repeat 5 > layout.json
```

- **Verification** returns `schema_version: 1`, `passed` and an ordered `checks` array. Each record includes `name`, `command`, `exit_code`, `tail` (last 4096 bytes, decoded as UTF-8) and `truncated`. Run the listed command to see full diagnostics. A missing executable gives the check code 127. Test skips appear in the pytest summary. Use [strict PDF verification](#strict-pdf-verification) for raster comparisons. The MCP address-space test runs only on Linux.
- **Gallery** returns `schema_version: 1`, `passed`, `diagrams`, `counts`, `baseline`, `regressions` and sorted `affected_scripts` by defect. On failure check `error` before reading counts. Use `--check` to fail on a regression. Without it the report is informational. Use `--update` only after reviewing an improvement.
- **Benchmarks** return `schema_version: 1`, interpreter and platform metadata, `repeat` and `results`. Each case records `solve_ns` and `peak_bytes` samples, their medians and defect counts. Use `--format text` for a table in milliseconds and KiB. Memory measures Python allocations during a separate solve. Defects and timings are informational. Compare the same workloads on the same machine.
- **Exit codes** for verification are 0 for success, 1 for a failed check and 2 for argument errors. The gallery also exits 2 for invalid baseline data. Check the process status even if no JSON is available. Restrict repository checks to trusted code because tests and examples execute Python. For a single diagram, use the [CLI or MCP spec workflow](diagram-spec.md).

Individual commands for diagnosing a failure follow.

```bash
uv run pytest                                   # full suite must pass
uv run python main.py                           # regenerate reference output
uv run python tools/generate_icons.py --check   # icons match their catalog
uv run python tools/build_site.py --check       # GitHub Pages data and gallery match the tree (omit --check to refresh)
uv run python tools/build_agent_docs.py --check # llms.txt, API reference and examples index match the code (omit --check to refresh)
uv run python tools/audit_gallery.py --check    # visual defect counts have not risen
uv run diagrams-as-code lint examples           # the same checks, each finding named
uv run python tools/golden_images.py --check   # compare technical and selected domain figures
uv run python tools/eval_bezier.py             # routing scenarios
git diff --exit-code -- examples/ icons/ README.md docs/   # must produce no diff
```

Do not push WIP or intermediate commits; batch work and push only green changesets. Planning notes and agent files do not trigger CI (`paths-ignore` in `.github/workflows/`).

### Strict PDF verification

Poppler is a collection of PDF utilities. Tests use its `pdftoppm` command
to rasterize exported PDFs at 96 dpi. They compare the result with the same
SVG rendered independently by resvg. PDF generation itself uses only the
Python standard library.

Install Poppler with `brew install poppler` on macOS or
`sudo apt-get install poppler-utils` on Debian and Ubuntu. Run `uv sync`
to install the development dependencies, including resvg-py.

```sh
pdftoppm -v
DAC_REQUIRE_POPPLER=1 uv run pytest tests/test_pdf.py -rs
DAC_REQUIRE_POPPLER=1 uv run python tools/verify.py --json > verification.json
```

The environment variable makes missing rasterizers fail the comparison tests.
Include the tests check when selecting verification steps. Without the variable,
missing rasterizers skip these tests. The Python 3.13 Linux CI job requires them.
The suite compares 11 technical drawings and six domain schematics. Less than
1% of tiles may differ significantly. A deliberately missing shape checks that
the comparison detects a visible defect.

## Testing

- `tests/test_module_boundaries.py` enforces that imports point downward and that every module is classified. A new module must be added to its layer table.
- `tests/test_repo_hygiene.py` rejects case-only path collisions and tracked duplicate files.
- `tests/test_domain_examples.py` and `tests/test_examples.py` render every example and check for stacked or clipped elements.
- Layout, routing, theme, icon, BOM, CLI and renderer each have a dedicated test file.

Run a subset with `uv run pytest tests/test_routing.py -v`. Prefer asserting geometry and structure over comparing whole SVG strings.

## Architecture constraints

- Layering: geometry at the bottom, then elements/shapes/groups, constraints, layout and routing, then rendering and output, then CLI. Imports may only point down.
- Coordinates resolve at `solve()`; renderers must not mutate the model.
- Edge routing detail lives in `router.py`; layout strategies live under `layout/` (`LayeredLayout`; `GridLayout` and the row/column flow layouts in `layout/flow.py`).
- All text written into SVG must be XML-escaped.

Rationale and invariants: [architecture.md](architecture.md#6-key-architectural-invariants).

## Generated artifacts

`examples/*.svg`, `examples/*_README.md`, `icons/icons.csv` and `icons/README.md` are generated. Regenerate them with `uv run python main.py` and `tools/generate_icons.py`; never hand-edit. PNG output is opt-in and not byte-compared because backends differ.

## Documentation sync

| You changed | Update |
|---|---|
| CLI flags or commands | `docs/running.md`, `docs/user-guide.md`, `README.md`, `docs/CHANGELOG.md` |
| Public API, shape or edge options | `docs/user-guide.md`, `docs/how-to.md`, `docs/CAPABILITIES.md` |
| Modules or subsystems | `docs/architecture.md`, `docs/diagrams/`, the layer table in `tests/test_module_boundaries.py` |
| Themes, icons or example counts | `README.md`, `docs/CAPABILITIES.md`, `docs/capabilities.json`; derive counts, do not guess them |
| Behaviour or limits | `docs/purpose.md`, `docs/how-to.md` troubleshooting matrix |

Use relative links only. Mark old plans and reviews as historical rather than editing them to look current.

## Commits, branches and releases

- Imperative, scoped commit subjects (for example `fix(router): ...`, `docs: ...`).
- Record user-visible changes in `docs/CHANGELOG.md` with the commands you ran and their results.
- The version lives in `pyproject.toml`; bump it with the changelog entry.
- Confirm before pushing, tagging or other outward-facing actions.
