# Phase 3 architecture plan

Keep the core dependency-free and the current public defaults stable. Implement each step independently, with its own acceptance tests. References below use the a7c9b2b source tree under `src/diagrams_as_code/` unless prefixed by `tests/` or `tools/`.

## 1. Allow custom automatic placement

`layout/base.py:36–49` already defines an immutable scope graph and an engine protocol. Yet `layout/pipeline.py:409–457` constructs `LayeredLayout` twice, including a replacement that assumes the engine has a `sweeps` field when an LR label needs extra space. Group flow registration in `groups.py:13–33` has a different contract.

- Add a Python-only, per-diagram `layout_factory` keyword defaulting to `LayeredLayout`. Define the factory protocol in `layout/base.py` with keyword inputs `direction`, `rank_gap`, `node_gap` and a `LayoutEngine` return. Keep arbitrary callables out of JSON specs.
- Compute the effective rank gap before calling the factory once per scope. For LR preserve the existing maximum of the configured gap and widest qualifying badge plus both margins. Keep TB unchanged. Require exactly the free node IDs and finite coordinates before adding constraints. The pipeline retains pins, group offsets, solving and routing.
- Support replacement via `Diagram.configure` and invalidate the cached solve there (`diagram.py:490–551,877–901`). Include the factory identity in the signature if direct assignment is supported. Per-scope construction costs an allocation but avoids shared mutable configuration and hidden dependence on a concrete engine.

**Acceptance** Use a spy factory returning an engine with only `arrange`. Cover nested groups, pinned nodes, layout files, wide LR labels, TB, empty scopes, manual bypass, invalid coordinates, missing or extra IDs, and replacing the factory after rendering. Existing examples should regenerate byte-for-byte with the default factory. Extend `tests/test_layout_pipeline.py` and retain `tests/test_groups.py:487` for group flow.

## 2. Separate script and transport dependencies

`cli.py:510` imports the MCP server. Both `mcp.py:36` and `sandbox.py:157` import the CLI. `mcp.py:37` imports spec tools which import server helpers back in `mcp_spec.py:30,55,70`. Lazy loading postpones these dependencies.

1. Move scanning, discovery, the module counter and script loading from `cli.py:190–262` into `scripts.py` above Diagram and below all adapters. Preserve CLI import aliases. Switch MCP discovery and sandbox loading to the shared module.
2. Move tool errors, path checks, sandbox error conversion, render planning and delivery into `mcp_common.py` above sandbox and below both MCP modules. Keep the server responsible for registration and transport. Preserve the inline response cap, including the override exercised by `tests/test_agent_interfaces.py:109`.
3. In `tests/test_module_boundaries.py:48–69`, classify the new modules and place CLI above MCP. Remove the two adapter exceptions. Keep the unrelated edge-operator exception. Merely moving discovery leaves the sandbox-to-CLI path intact.

**Acceptance** Run the boundary, CLI, MCP, agent interface and spec interface suites. Include fresh-process imports in both orders, sibling helper imports, malformed script diagnostics, refusal of paths outside the root, and an inline SVG preview alongside a saved BOM without an image. The extra modules cost two internal boundaries but permit testing loading and delivery without server registration.

## 3. Package optional outputs predictably

`pyproject.toml:29–38` keeps resvg-py in development dependencies. `rasterize.py:13–85` loads optional backends on demand. Offer a `png` project extra for resvg-py, keep the existing fallback order and update installation guidance. Preserve the library's SVG/PNG/BOM default and the CLI's SVG/BOM default (`output.py:10–48`, `cli.py:34`).

Define one ordered table for format name, suffix and inline eligibility in `output.py`. Derive `FORMATS`, CLI help including `cli_spec.py:38`, and MCP output checks and inline eligibility (`mcp.py:92–101,208–232,246–266`). Keep explicit writers and BOM image preference. Check every supported suffix for unsafe destinations as today. A small static table preserves predictable ordering without loading plugins.

**Acceptance** Exercise an installed wheel in a clean environment without dev packages or external converters. Explicit SVG, PDF and BOM exports must work and PNG must explain the extra. Repeat with the PNG extra. Check format order, invalid names, all eight BOM combinations, and CLI/MCP parity including binary output requirements.

## 4. Test one domain through existing APIs

Prototype two provenance examples with entities, activities and agents. Verify relation direction, stable IDs and BOM metadata. Extract repeated construction into a kit above Diagram using the pattern in `plot.py:27,80` or `sequence.py:38,289,794`. Keep layout and output generic. Delay a public kit until a second diagram shows which parts need reuse.

**Acceptance** Register any extracted kit in the boundary tests and expose it through the agent and documentation catalogs. `agent_api.py:45,172` and `tools/build_agent_docs.py:46–50,182–186,420` currently enumerate kits separately. Share the four kit names and preserve the documentation-only text.math and spec entries and the separate math detector. Verify index flags, API discovery, SVG regeneration, gallery audit and a reviewed pixel fixture. Run `uv run python tools/build_agent_docs.py` followed by its `--check` mode.
