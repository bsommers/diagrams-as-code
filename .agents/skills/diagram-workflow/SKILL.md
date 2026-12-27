---
name: diagram-workflow
description: Build, validate, lint or render diagrams with diagrams-as-code in a trusted checkout or through MCP. Use for diagram authoring and CI quality checks, not unrelated graphics work.
---

# Diagram workflow

Read [the executable guide](../../../docs/for-agents.md) when using the library. Prefer an existing project interface. For boxes, groups and edges from an external source, use declarative JSON. For trusted Python charts and custom geometry, use a script defining diagram() and discover helpers with describe_api.

## One diagram

1. For MCP, call tools/list first. If available, call get_spec_schema with {} to obtain the installed schema. Otherwise use the matching [spec guide](../../../docs/diagram-spec.md). Never execute arbitrary Python received as data.
2. Send the same spec object to validate_spec, lint_spec and render_spec in that order. Check JSON-RPC errors first, then result.isError and result.structuredContent. Correct invalid_spec issues at the supplied JSON pointers. A successful lint call can contain findings. Inspect count, kind, ids and detail before rendering.
3. Prefer inline SVG for previews. If svg_truncated is true, request a file under an authorized server output directory. Binary formats need out. Use written paths to identify delivered files.
4. With a shell, run uv run diagrams-as-code validate-spec input.json --json, then lint-spec and render-spec with the same input and --json. Give render-spec --out build --format svg,bom to avoid overwriting examples. Use lint and render for trusted scripts.
5. Inspect the rendered picture for readability, label placement and routing. Report files, checks and any skipped visual inspection.

## Repository changes

Use [development checks](../../../docs/development.md#local-first-verification) from the checkout. Run uv run python tools/verify.py --json for the full suite in a trusted tree. Check the exit code, passed and each failing check's tail. Re-run truncated diagnostics with the listed command. Regenerate a stale site with uv run python tools/build_site.py after intentional example changes. Review generated diffs. Never refresh baselines just to clear failures.

## Domain schematics

Use the [domain guide](../../../docs/domain-kits.md) for trusted Python.
Look up transportation (route_map), petri_nets (petri_net) or electrical_power
(single_line) with CLI api or MCP describe_api. Start from get_example with the
same domain and 02_interchange, 02_join or 02_feeders respectively. Review
source, lint_source, then render_source. Check transfer rings, arc directions
and switch positions against the inputs. Keep these figures schematic.

## PDF verification

For PDF fidelity checks, follow [strict PDF verification](../../../docs/development.md#strict-pdf-verification).
Check pdftoppm -v, then run DAC_REQUIRE_POPPLER=1 uv run python tools/verify.py --json.
Inspect test skips separately. The MCP address-space check needs Linux.
