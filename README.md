# Diagrams as Code

**Draw diagrams in Python.** Export SVG, PDF and PNG, or generate a bill of materials from the same script. The core runs on the Python standard library.

[![Python 3.10+](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13-blue)](pyproject.toml)
[![Zero C-Dependencies](https://img.shields.io/badge/core%20deps-zero%20C--libraries-brightgreen)](src/diagrams_as_code/)
[![Package Manager](https://img.shields.io/badge/package%20manager-uv-purple)](https://docs.astral.sh/uv/)
[![Themes](https://img.shields.io/badge/themes-14%20palettes-orange)](src/diagrams_as_code/theme.py)
[![Vector Icons](https://img.shields.io/badge/icons-92%20SVG-informational)](icons/)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

[**Explore the interactive gallery ↗**](https://bsommers.github.io/diagrams-as-code/) · [Quickstart](docs/user-guide.md) · [For agents & MCP](docs/for-agents.md) · [All examples](examples/README.md)

## Three diagrams to try

<table>
  <tr>
    <td colspan="2" align="center">
      <a href="examples/transportation/02_interchange.svg"><img width="100%" src="examples/transportation/02_interchange.svg" alt="Teal and orange lines cross at the double ring for Central station."></a><br>
      <strong>Transit · Crosstown services</strong><br>
      Follow the H and S lines to the transfer at Central.<br>
      <a href="examples/transportation/02_interchange.py">Python</a> · <a href="examples/transportation/02_interchange_README.md">Bill of materials</a> · <a href="examples/transportation/">More examples</a>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center" valign="bottom">
      <a href="examples/petri_nets/02_join.svg"><img width="100%" src="examples/petri_nets/02_join.svg" alt="Paid has one token. Reserved is empty, so Release must wait."></a><br>
      <strong>Petri nets · Order release</strong><br>
      Release waits for a stock reservation.<br>
      <a href="examples/petri_nets/02_join.py">Python</a> · <a href="examples/petri_nets/02_join_README.md">Bill of materials</a> · <a href="examples/petri_nets/">More examples</a>
    </td>
    <td width="50%" align="center" valign="bottom">
      <a href="examples/electrical_power/02_feeders.svg"><img width="100%" src="examples/electrical_power/02_feeders.svg" alt="The lab switch is closed and the hall switch is open."></a><br>
      <strong>Power · Campus distribution</strong><br>
      One bus, two buildings and an open switch at the hall.<br>
      <a href="examples/electrical_power/02_feeders.py">Python</a> · <a href="examples/electrical_power/02_feeders_README.md">Bill of materials</a> · <a href="examples/electrical_power/">More examples</a>
    </td>
  </tr>
</table>

## See What It Draws

<p align="center">
  <img src="examples/mind_map/01_product_launch_plan.svg" alt="A colour-coded mind map with curved branches, drawn from a Python script" width="100%">
</p>

<p align="center"><sub>One script, one SVG. No Graphviz, no Cairo, no browser. Every picture below is a committed example you can regenerate with <code>uv run python main.py</code>.</sub></p>

<table>
  <tr>
    <td width="50%"><img src="examples/cloud/05_microservices_service_mesh.svg" alt="Dark-theme microservices mesh with grouped layers and labelled edges"><br><sub><b>Architecture</b> · service mesh, <code>nord</code> theme</sub></td>
    <td width="50%"><img src="examples/manufacturing/01_wafer_fab_process_loop.svg" alt="Semiconductor wafer-fab process loop with cross-sections under each step"><br><sub><b>Process</b> · wafer-fab loop with cross-sections, <code>paper</code> theme</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="examples/engineering/06_mohr_circle.svg" alt="Mohr's circle computed from stress inputs"><br><sub><b>Computed</b> · Mohr's circle, plotted by <code>Plot</code></sub></td>
    <td width="50%"><img src="examples/cad/01_third_angle_projection.svg" alt="Third-angle orthographic projection of an L-bracket with dimensions"><br><sub><b>Drafting</b> · third-angle projection, drawn with <code>Draft</code></sub></td>
  </tr>
</table>

The reference architecture that `main.py` renders is [`examples/main_architecture.svg`](examples/main_architecture.svg).

---

## Key Features

- **Pure Python Standard Library Core**: The vector rendering engine, geometric calculations, constraint solver, orthogonal Manhattan router, cubic Bezier curve engine, and SVG generation require zero external C-dependencies.
- **Cubic Bezier Curves & Obstacle Deflection**: Native cubic Bezier edge routing (`Routing.CURVE`) with cardinal port normal tangents, AABB broadphase + recursive De Casteljau collision detection, minimal-deviation C1-continuous spline deflection around intervening obstacles, and lateral escape corridors for reverse-flow edges.
- **Smooth Rounded Corner Fillets**: Analytical quadratic corner fillets (`corner_radius` / `arc_radius`) on Manhattan orthogonal paths with dynamic 50% segment budget clamping (`min(R, L_in/2, L_out/2)`), straight port lead-ins, 2.0px suppression threshold, and native SVG `Q` path emission.
- **Interactive SVG Engine**: Client-side interactive pan-and-zoom with SVG matrix transforms, real-time node search highlighting with auto-focus, reset viewport controls, and miniature minimap navigator HUD embedded directly into vector outputs without external JS libraries.
- **Always Powered by `uv`**: Fast, deterministic package management, virtual environment provisioning, and test runs via [`uv`](https://docs.astral.sh/uv/).
- **14 Built-in Theme Palettes**:
  - **Dark Themes:** `iiot_dark_gold`, `blueprint`, `cyber_slate`, `nord`, `emerald`, `crimson`, `dracula`, `synthwave`.
  - **Light Themes:** `iiot_light`, `monochrome`, `solarized_light`, `pastel_light`, `paper` (black on white, hairlines, square corners, no shadows — for figures in papers).
  - **Accessibility Themes:** `high_contrast` (WCAG AAA compliant).
- **Zero-Clipping Text Engine**: Multi-line word-wrapping via SVG `<tspan>` elements, dynamic font scaling, and support for `label_position="bottom"` (text below graphic tiles).
- **Standalone Vector Icons & Pure Icon Nodes**: Built-in library of 92 handcrafted 24x24 open-source vector icons across 10 domains, with support for `kind="icon"` (borderless icon graphics).
- **Living Documentation & Automated BOM**: Instant emission of Markdown component tables and machine-readable JSON schemas tracking hardware, protocols, and infrastructure specs.
- **Topological Constraint Solving**: Decouples shape instantiation from placement. Elements can be positioned with relative constraints (`right_of`, `below`, `above`, `left_of`) and negative coordinate auto-framing.
- **Technical Drawing Primitives**: free text, captions, brackets, polygons and SVG paths, dashed layer bands with side notes, shapes nested in shapes, double borders, line weights and arrowhead styles, lines attached anywhere on a side or at bare points, shared trunks, leaders, splines, and solids in oblique or isometric projection, convex or not, with hidden edges dashed, clipping planes and corner cutaways with hatched section faces. Eleven focused figures in [`examples/primitives/`](examples/primitives/).
- **Technical Figures, Lint & Golden Images**: eleven complete paper-style figures in [`examples/technical/`](examples/technical/) (a control loop, a transformer block, a state machine, a protocol stack, a memory layout, a timing diagram, a training pipeline, tensor shapes, a geometric construction, a constraint region, a cutaway part). `diagrams-as-code lint` reports visual defects by name, and golden-image tests catch any change to how a figure looks. See the [technical figures guide](docs/technical-figures.md) and the [math markup reference](docs/math-markup.md).
- **Vector PDF Export**: `diag.render_pdf("figure.pdf")` or `--format pdf` writes a one-page vector PDF with the standard library alone — no Cairo, Ghostscript or LaTeX. It is drawn from the same SVG, so lines, arrowheads, text and formulas match; see [Export a PDF](docs/technical-figures.md#8-export-a-pdf).
- [**Domain kits**](docs/domain-kits.md) include six figures for transit maps, Petri nets and electrical single-lines.
- **380 Example Figures**: 144 reference diagrams across 13 domains (11 each, one auto-laid-out per domain; `ai` has a twelfth, the composition-enforcement figure), six domain kit examples, two provenance diagrams, 107 more in ten newer domain galleries (agentic development, semiconductor, chemistry, data engineering, ML models, DevOps, biology, chemical engineering, organisations, electronics; 10 each, plus a clock-domain-crossing figure in semiconductor, a container supply-chain figure in DevOps and a data mesh figure in data engineering), 3 sequence diagrams and 12 project-management figures (Gantt charts, timelines, kanban, burndown, risk matrix, PERT), plus 50 textbook, 30 medical/engineering/CAD, 11 technical, 11 primitive and 4 top-level figures, all in [`examples/`](examples/README.md) with the rendered SVG and BOM beside each script.
- **Sequence Diagrams**: `SequenceDiagram` draws UML sequence diagrams (participants, sync/async/reply messages, self-calls, activation bars, notes, and `loop`/`alt`/`opt`/`par`/`critical`/`break` frames) with the standard library alone; the layout is computed, not hand-placed. See the [sequence diagram guide](docs/sequence-diagrams.md) and [`examples/sequence/`](examples/sequence/).
- **Gantt Charts & Timelines**: `GanttChart` schedules tasks from durations and dependencies (lag, phases, milestones, percent done, a status line) and computes and highlights the critical path; `Timeline` stacks dated event labels so none overlap. Both draw on an ordinary `Diagram`, so themes, lint, SVG, PNG and PDF all apply. See the [Gantt and timeline guide](docs/gantt-timelines.md) and [`examples/project_management/`](examples/project_management/).
- **MCP Server**: `diagrams-as-code mcp [--root DIR]` serves `list_examples`, `render`, `lint`, `list_themes` and `list_icons` to any MCP client over stdio, with the standard library alone. Each script runs in a resource-limited child process (wall-clock `--timeout`, CPU and `--memory-mb` caps, closed stdin, discarded stdout, scrubbed environment). That limits resources; it is not file or network isolation, so use a trusted root or a container. See [Running](docs/running.md).
- **Medical, Engineering & CAD Galleries**: 30 more figures (anatomy, ECG, pharmacokinetics, sectioned and dimensioned drawings, GD&T, beams, Mohr, Bode, exploded assemblies, fits) using the `diagrams_as_code.draft.Draft` drafting helper.
- **Math Markup**: TeX-like labels with `\frac`, `\binom`, `\sqrt[n]{x}`, accents (`\hat \widehat \tilde \widetilde \dot \ddot \vec \grave`), `\rightleftharpoons`/`\rightleftarrows` and the chemistry helper `\ce{H2O}`; see the [math markup reference](docs/math-markup.md).
- **Textbook Galleries**: 50 computed figures for calculus, differential equations, physics, finance and logic in [`examples/`](examples/README.md), drawn with the stdlib-only `diagrams_as_code.plot.Plot` helper.
- **Auto-Layout Engine**: `Diagram(layout="auto")` places unpinned shapes and groups deterministically from the edge structure; pinned shapes can still coexist via `.at()` / `.right_of()`.
- **Declarative JSON Specs**: describe a diagram as data (nodes, edges, nested groups, a caption) instead of Python, and render it with `diagrams-as-code render-spec spec.json`, the MCP `render_spec` tool or `diagrams_as_code.spec.load_diagram()`. Nothing in a spec is executed; it is validated against a versioned [JSON Schema](docs/diagram-spec.schema.json) with size caps, and every problem comes back at once with a JSON pointer. See the [spec guide](docs/diagram-spec.md) and [`examples/specs/`](examples/specs/).
- **CLI**: `diagrams-as-code render|layout export|themes|icons` for batch rendering, layout-file export, and catalog discovery without writing a script.

---

## Gallery: 13 Domains, 144 Diagrams

Every diagram is a script in [`examples/`](examples/README.md); its SVG and BOM sit next to it.

| Domain | Focus & Architectures | Key Built-in Icons |
|---|---|---|
| [**Cloud**](examples/cloud/) | Multi-region VPCs, serverless event pipelines, edge CDNs, hybrid VPNs, service meshes. | `vpc`, `serverless`, `storage`, `api_gateway`, `cdn`, `firewall`, `dns` |
| [**AI / Machine Learning**](examples/ai/) | RAG pipelines, multimodal vision inference, agent swarms, distributed GPU training, GraphRAG. | `brain`, `model`, `agent`, `chip`, `vector_db`, `vision`, `workflow` |
| [**Computer & Systems**](examples/computer/) | Workstations, embedded RTOS, developer toolchains, mobile offline sync, thin client VDI. | `server`, `terminal`, `laptop`, `mobile`, `plc`, `router` |
| [**Datacenter**](examples/datacenter/) | Leaf-Spine Clos fabrics, Fibre Channel SANs, 2N UPS power, in-row CRAC cooling, bare-metal K8s. | `server_rack`, `cluster`, `storage_array`, `cooling`, `ups`, `container`, `kubernetes` |
| [**Business Process**](examples/business_process/) | Order-to-Cash, Procure-to-Pay, regulatory audits, release gates, incident escalations. | `user`, `document`, `decision`, `message`, `shield`, `analytics` |
| [**Cybersecurity**](examples/cybersecurity/) | DMZ perimeter defense, SOC SIEM pipelines, ZTNA, PKI CA hierarchy, optical airgap vaults. | `lock`, `key`, `shield_check`, `siem`, `malware_scan`, `vault` |
| [**Network Engineering**](examples/network_engineering/) | Campus 3-tier LAN, dual eBGP WAN, MPLS VPN, EVPN-VXLAN, DWDM optical rings, Anycast DNS. | `switch`, `optical`, `wan`, `vpn`, `dns_mesh`, `auth_server` |
| [**Industrial IoT (IIoT)**](examples/iiot/) | Plant-to-cloud, broker HA clusters, Sparkplug B UNS, OPC UA TSN, predictive maintenance, SCADA. | `sensor`, `gateway`, `broker`, `plc`, `scada`, `hmi`, `historian`, `robot` |
| [**Databases**](examples/database/) | Database design and operations: ER and star schemas, replication and failover, sharding, CDC, lakehouse, B+-tree, LSM and query-plan figures, backup/PITR. | `database`, `storage`, `storage_array`, `queue`, `cluster`, `load_balancer` |
| [**Enterprise Architecture**](examples/enterprise_architecture/) | C4 context and container views, ArchiMate layers, capability heatmaps, TIME portfolio, value streams, transition plateaus, integration, MDM, landing zones. | `user`, `api_gateway`, `workflow`, `shield_check`, `key`, `database`, `vpc` |
| [**Manufacturing & Semiconductor**](examples/manufacturing/) | Wafer-fab process loop, lithography cell, MES/AMHS/SECS-GEM automation, run-to-run + FDC, yield, back-end test, ISA-95, OEE, SPC, ISA-88. | `chip`, `robot`, `vision`, `plc`, `workflow`, `server`, `analytics` |
| [**Mind Maps**](examples/mind_map/) | Launch plans, brainstorms, study notes, OKRs, risk registers, five-whys retros, system-design breakdowns, concept maps. | — (styles and curved branches, no icons) |
| [**Computer Science**](examples/computer_science/) | Hash tables, red-black trees, merge sort, Dijkstra, regex NFA→DFA, CPU pipeline hazards, virtual memory and caches, TCP, scheduling, Raft. | `chip`, `server`, `laptop`, `document`, `analytics` |

### More domain galleries

Ten figures per domain unless noted. Most use the `paper` theme and computed values; every figure is lint-clean and its committed SVG is checked against its script.

| Domain | Focus & Architectures |
|---|---|
| [**Agentic Development**](examples/agentic_dev/) | The five Anthropic agent patterns (chaining, routing, parallelization, orchestrator-workers, evaluator-optimizer), supervisor vs swarm, planner-executor, agentic RAG, spec-driven loop, coding-agent harness, MCP session, evaluation loop, OTel span waterfall. |
| [**Semiconductor**](examples/semiconductor/) | RTL-to-GDSII flow, lithography steps, CMOS/FinFET/GAA cross-sections, BEOL stack, damascene, wafer map, CoWoS package, chiplet floorplan, clock tree. |
| [**Chemistry**](examples/chemistry/) | Reaction energy profiles, titration curves, Maxwell-Boltzmann, water phase diagram, SN2, distillation and titration apparatus, molecular orbitals, reaction orders (uses `\ce{}` and `\rightleftharpoons`). |
| [**Provenance**](examples/provenance/) | Two examples trace a revised rainfall dataset to its original release and a build artifact to source code, a lockfile and a runner. |
| [**Data Engineering**](examples/data_engineering/) | dbt lineage, Airflow task states, Kafka partitions, stream windows, Lambda vs Kappa, column lineage, data contracts, backfill, exactly-once, ingestion to BI. |
| [**ML Models**](examples/ml_models/) | Decoder block, multi-head attention, mixture of experts, diffusion, PPO, RLHF/DPO, CNN feature pyramid, VAE, LoRA, KV cache and speculative decoding. |
| [**DevOps**](examples/devops/) | GitOps, CI quality gates, trunk vs GitFlow, canary vs blue-green, Kubernetes, ingress, OpenTelemetry, SLO burn, incident timeline, Terraform. |
| [**Biology**](examples/biology/) | Central dogma, ribosome, glycolysis and TCA, MAPK cascade, cells, phylogeny, food web, Punnett squares, PCR, population dynamics. |
| [**Chemical Engineering**](examples/chemical_engineering/) | Process flow, distillation column, CSTR control, exchanger network, mass balance, Haber-Bosch loop, PID level control, pump curve, McCabe-Thiele, residence time. |
| [**Organisations**](examples/org/) | Org chart, matrix, Team Topologies, RACI, squads and tribes, span of control, stakeholder grid, on-call rotation, hiring funnel, Conway's law. |
| [**Electronics**](examples/electronics/) | RC and Bode, op-amps, MOSFET amplifier, buck converter, bridge rectifier, 555 timer, SPI and I2C timing, PCB stackup, PDN impedance. |
| [**Sequence Diagrams**](examples/sequence/) | 3 `SequenceDiagram` figures: HTTP retry, OAuth 2.0 with PKCE, an MCP tool call. |
| [**Project Management**](examples/project_management/) | 12 figures: Gantt with critical path, release trains, incident timeline, roadmap, kanban WIP, cumulative flow, burndown, risk matrix, RACI, value stream map, PERT, icon set reference. |

### Figures for papers and textbooks

These use the `paper` theme and the stdlib-only `Plot` and `Draft` helpers; values are computed by the scripts, and every figure is lint-clean.

| Gallery | Contents | Helper |
|---|---|---|
| [**Calculus & Math**](examples/calculus_math/) | Derivative as a limit, Riemann and upper/lower sums, area between curves, Taylor series of sine, epsilon-delta, IVT and MVT, the unit circle. | `Plot` |
| [**Differential Equations**](examples/differential_equations/) | Slope field, exponential and logistic growth, damped oscillator, saddle, spiral and center phase portraits, Lotka-Volterra, pendulum, Euler vs RK4. | `Plot` |
| [**Physics**](examples/physics/) | Free-body incline, projectile motion, series RLC circuit, thin-lens rays, Snell refraction, standing waves and beats, Carnot cycle, dipole field, hydrogen levels. | `Plot`, shapes |
| [**Finance**](examples/finance/) | Candlesticks, compound interest, present value, yield curve, option payoffs, efficient frontier, amortization, supply and demand, Black-Scholes, bond convexity. | `Plot` |
| [**Logic**](examples/logic/) | Truth tables, gates, full adder, De Morgan Venn diagram, Karnaugh map, latch and flip-flop, BDD, proof tree, syllogism, finite automaton. | shapes |
| [**Medical**](examples/medical/) | Heart chambers, ECG, Wiggers diagram, pharmacokinetics, dose-response, neuron action potential, SIR epidemic, cell cycle, oxygen dissociation, Michaelis-Menten. | `Draft`, `Plot` |
| [**Engineering**](examples/engineering/) | Sectioned plate, GD&T shaft, beam shear and moment, truss, stress-strain, Mohr's circle, spur gears, Otto cycle, feedback step response, Bode plot. | `Draft`, `Plot` |
| [**CAD**](examples/cad/) | Third-angle projection, isometric bracket, exploded assembly, fits and tolerances, thread detail, sketch constraints, fillet and chamfer, extrude/revolve/sweep, section views, title block. | `Draft` |
| [**Technical**](examples/technical/) and [**Primitives**](examples/primitives/) | Paper-style architecture, control, protocol, memory and timing figures; one figure per drawing primitive. | shapes |

---

## Quickstart

### 1. Installation

```bash
# Clone and sync with uv
git clone https://github.com/bsommers/diagrams-as-code.git
cd diagrams-as-code
uv sync
```

For a minimal runtime use `uv sync --no-dev`. Add `--extra png` when exporting PNG. See [installation options](docs/running.md) and the [custom placement example](docs/for-agents.md#custom-placement-in-trusted-python).

### 2. Generate a Diagram

```python
from diagrams_as_code import Diagram, Shape

with Diagram("Zero Trust Microservices", theme="nord") as diag:
    with diag.group("Security Perimeter") as g_ingress:
        client = diag.add(Shape("client", "Web Client", icon="mobile"))
        waf = diag.add(Shape("waf", "WAF / Edge Shield", icon="firewall"))
        waf.below(client, margin=30)

    with diag.group("Internal Mesh") as g_mesh:
        api = diag.add(Shape("api", "API Gateway", icon="api_gateway"))
        auth = diag.add(Shape("auth", "Auth Service", icon="key"))
        auth.below(api, margin=30)

    g_ingress.at(60.0, 80.0)
    g_mesh.right_of(g_ingress, margin=90)

    client >> diag.edge("HTTPS :443") >> waf
    waf >> diag.edge("mTLS :8443") >> api
    api >> diag.edge("Verify Token") >> auth

# Render vector SVG, high-DPI PNG, vector PDF, and Bill of Materials
diag.render_svg("examples/quickstart.svg")
diag.render_png("examples/quickstart.png")
diag.render_pdf("examples/quickstart.pdf")
diag.generate_readme("examples/quickstart.svg", "examples/quickstart_README.md")
```

### 3. Or Let the Engine Lay It Out

```python
from diagrams_as_code import Diagram

with Diagram("Auto-Laid-Out Pipeline", theme="nord", layout="auto") as diag:
    gw = diag.shape("API Gateway", icon="api_gateway")
    worker = diag.shape("Worker", icon="server")
    gw >> diag.edge("invoke") >> worker
```

No `.at()` or `.right_of()` needed — `layout="auto"` places every unpinned
shape and group from the edge structure. Render it (and any script) from the
command line:

```bash
uv run diagrams-as-code render my_diagram.py
```

### Rendering style: shadow, scale and fonts

Defaults are crisp: no blurred node shadow, and the SVG `width`/`height` are
1.5x the `viewBox` (vector, so no quality loss). Every option can be set per
diagram (`Diagram(..., shadow=, scale=, font_family=, font_file=)` or
`diag.configure(...)`), on the CLI, or through an environment variable. Explicit
arguments win over env vars.

| Option | CLI flag | Env var | Values / default |
|---|---|---|---|
| Node shadow | `--shadow` | `DIAGRAMS_AS_CODE_SHADOW` | `none` (default), `offset` (hard 3px shadow), `soft` (legacy blur) |
| Output scale | `--scale` | `DIAGRAMS_AS_CODE_SCALE` | positive number, default `1.5` |
| Font family | `--font` | `DIAGRAMS_AS_CODE_FONT` | CSS stack, default `Inter, 'DejaVu Sans', 'Liberation Sans', ..., sans-serif` |
| Font file | `--font-file` | `DIAGRAMS_AS_CODE_FONT_FILE` | `.woff2/.woff/.ttf/.otf` path (embedded as base64) or http(s) URL (linked) |

The default stack names only freely licensed fonts first (Inter, SIL OFL 1.1;
DejaVu Sans and Liberation Sans, free licenses) and falls back to system fonts;
no font binary is bundled. To get identical text everywhere, install Inter or
supply your own font; the first family in the stack is the name the embedded
`@font-face` is registered under:

```bash
uv run diagrams-as-code render examples --font "'Inter', sans-serif" --font-file ./Inter.woff2
DIAGRAMS_AS_CODE_FONT="Lato, sans-serif" DIAGRAMS_AS_CODE_SCALE=2 uv run python main.py
```

PNG output uses the same SVG, so it is scaled too; fonts must be installed on
the rasterizing machine (resvg/cairosvg may ignore embedded `@font-face`).

### 4. Run and Verify

```bash
# Run reference architecture
uv run python main.py

# Run the full test suite
uv run pytest
```

### 5. Drive It From an MCP Client

```bash
# Serve the repository's examples to an MCP client over stdio
uv run diagrams-as-code mcp --root .
```

The client can call `list_examples`, `render`, `lint`, `list_themes` and `list_icons`, the file-free `render_source`, `lint_source`, `get_example`, `list_domains`, `describe_api` and `capabilities`, and `get_spec_schema`, `validate_spec`, `render_spec` and `lint_spec` for [declarative JSON specs](docs/diagram-spec.md). Paths are confined to `--root`, and each script runs in a resource-limited child process (`--timeout`, default 60 s; `--memory-mb`, default 2048). That is a resource limit, not file or network isolation, so point `--root` only at content you trust, or run the server in a container.

### 6. For AI Agents and Tools

For repository checks, run `uv run python tools/verify.py` or add `--json` for a pipeline. See [report fields and exit codes](docs/development.md#local-first-verification) and the [diagram workflow skill](.agents/skills/diagram-workflow/SKILL.md).

Writing diagrams from an agent or a program? Start with [`docs/for-agents.md`](docs/for-agents.md): which interface to use, a verified quickstart, the calls you need, the render-and-lint feedback loop and the pitfalls. Machine-readable entry points:

- [`docs/llms.txt`](docs/llms.txt) and [`docs/llms-full.txt`](docs/llms-full.txt): the documentation in the [llms.txt](https://llmstxt.org) format (also at <https://bsommers.github.io/diagrams-as-code/llms.txt>).
- [`docs/api-reference.md`](docs/api-reference.md): every public name with its signature and docstring.
- [`examples/index.json`](examples/index.json): one record per example script, with domain, title, theme and the kits it uses.
- [`docs/diagram-spec.schema.json`](docs/diagram-spec.schema.json): the JSON Schema of the declarative diagram spec, for agents that would rather send data than Python ([guide](docs/diagram-spec.md)).

The package ships a `py.typed` marker, so type checkers see its annotations. `uv run python tools/build_agent_docs.py --check` keeps the generated files in step with the code.

---

## Documentation Hub

Comprehensive architectural, operational, and how-to guides are available in [`docs/`](docs/README.md):

- [**Purpose & Threat Model**](docs/purpose.md): Architectural motivation, pure Python philosophy, and security posture.
- [**System Architecture**](docs/architecture.md): Technical specifications on solver, router, SVG renderer, and BOM engine.
- [**Project site**](https://bsommers.github.io/diagrams-as-code/): the gallery, kits and quickstart on GitHub Pages (source: `docs/index.html`).
- [**Guide for AI agents**](docs/for-agents.md): Interfaces, verified quickstart, API cheat sheet, lint loop and pitfalls, with [`llms.txt`](docs/llms.txt) and the [API reference](docs/api-reference.md).
- [**Declarative JSON Specs**](docs/diagram-spec.md): Describe a diagram as JSON data; schema, CLI, MCP, errors and limits.
- [**User Guide**](docs/user-guide.md): Concepts, first diagram, positioning, routing, themes, icons, outputs, and CLI.
- [**Sequence Diagrams**](docs/sequence-diagrams.md) and [**Gantt Charts & Timelines**](docs/gantt-timelines.md): The `SequenceDiagram`, `GanttChart` and `Timeline` kits.
- [**Development Guidelines**](docs/development.md): Contributor workflow, local-first verification, testing, and doc sync (see also [CONTRIBUTING.md](CONTRIBUTING.md)).
- [**Running & Installation Guide**](docs/running.md): Virtualenv setup with `uv`, CLI commands, Docker execution, and exit codes.
- [**How-To Recipes & Troubleshooting**](docs/how-to.md): Practical recipes for themes, icons, text layouts, CI/CD integration, and troubleshooting.
- [**Visual Architecture Diagrams**](docs/diagrams/README.md): Visual models in ASCII plain text, Mermaid flowcharts, Mermaid sequence lifecycles, and native draw.io XML.
- [**Layout Root Cause Post-Mortem**](docs/LAYOUT_ROOT_CAUSE.md): Context manager coordinate resolution and negative auto-framing post-mortem.
- [**Open-Source Sources & Provenance**](docs/sources.md): Upstream repositories, specifications, and open-source licenses for all icons and tooling.
- [**Changelog**](docs/CHANGELOG.md): Version history, new capabilities, and release notes.

---

## License

Apache-2.0 License. See [LICENSE](LICENSE) for details.
