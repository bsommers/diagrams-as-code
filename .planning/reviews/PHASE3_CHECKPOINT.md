---
status: IMPLEMENTED
next: uv run python tools/verify.py --json
---
# Extension checkpoint — 2026-12-27

**Status:** IMPLEMENTED on feature/phase3-extensions, based on test/phase2-quality at c77b82a.

## History

[PR 67](https://github.com/bsommers/diagrams-as-code/pull/67) contains the stabilization fixes. [PR 68](https://github.com/bsommers/diagrams-as-code/pull/68) targets that branch. Phase 2 passed all ten verification steps on both machines, with 2,442 tests passing on Linux and 2,429 on macOS plus 13 platform skips. See the [baseline](../reports/layout-baseline.md).

## Changes since Phase 2

- Implemented the [extension plan](PHASE3.md). Custom automatic layout factories are local to each diagram and available only in Python. Default layouts still use LayeredLayout.
- Shared script discovery, MCP output handling and format metadata. Removed both adapter exceptions from the dependency tests. Retained the diagram-free edge shorthand.
- Verified a clean consumer install with the PNG extra and all four formats. The base project keeps its empty dependency list.
- Added a real stdio MCP and CLI round trip, an executable layout example and a pair of provenance diagrams. The pilot uses existing shapes and metadata. There is no RDF exporter or plugin loader.

## Next steps

1. Use the verification command above from a trusted checkout and inspect the returned JSON. Run on Linux with Poppler for all checks.
2. Review the extension changes relative to c77b82a. Keep publication and merge decisions separate from local verification.
3. Use the provenance examples as a pattern when assessing a transit or Petri net kit. Require repeated use cases before adding public abstractions.
