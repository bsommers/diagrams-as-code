# Declarative diagram specs (JSON)

A *spec* describes a diagram as data: a JSON object with nodes, edges and optional groups. It is for programs and agents that want a diagram without writing Python. A spec is never executed; it is parsed, checked and turned into the same `Diagram` the Python API would build, so the output is byte-identical to the equivalent script.

- JSON Schema: [`diagram-spec.schema.json`](diagram-spec.schema.json) (draft 2020-12, served at <https://bsommers.github.io/diagrams-as-code/diagram-spec.schema.json>). It is generated from `diagrams_as_code.spec.model` by `tools/build_agent_docs.py`.
- Examples: [`examples/specs/`](../examples/specs/), each with its rendered SVG and bill of materials beside it.
- JSON only. The standard library has no YAML parser and this project takes no runtime dependencies; convert YAML to JSON first if you have it.

An MCP client can request the schema from the installed server without access to these files. Call `get_spec_schema` with `{}`, read `structuredContent.schema` and use `structuredContent.version` as the spec version. Follow with `validate_spec` for semantic checks such as edge references, then `lint_spec` for layout and `render_spec` for output. See the [runnable MCP example](for-agents.md).

## A minimal spec

```json
{
  "version": 1,
  "title": "Request path",
  "theme": "paper",
  "nodes": [
    {"id": "web", "label": "Web"},
    {"id": "api", "label": "API", "icon": "server"},
    {"id": "db", "label": "Database", "kind": "database", "icon": "database"}
  ],
  "edges": [
    {"from": "web", "to": "api", "label": "HTTPS"},
    {"from": "api", "to": "db", "label": "SQL"}
  ]
}
```

## Three ways to render it

| Interface | Command or call |
|---|---|
| CLI | `diagrams-as-code render-spec spec.json --format svg,png` (or `-` for stdin); `lint-spec` reports visual defects; `validate-spec` only checks. All take `--json`. |
| MCP | `validate_spec`, `render_spec`, `lint_spec`, with `spec` (the object, or its JSON text) or `path` (a file under `--root`). |
| Python | `from diagrams_as_code.spec import load_diagram; d = load_diagram(text_or_dict)`. |

`render-spec` honours the same flags as `render`: `--out`, `--format`, `--theme` (overrides the spec), `--layout`, `--direction`, `--layout-file`, `--interactive`, `--json`, `--debug`, plus `--name STEM` for the output file name (default: the file's stem, or `spec` for stdin). Output goes beside the spec file unless `--out` is given. A directory argument means every `*.json` file under it except `*.layout.json` and `*.schema.json`.

## The schema, version 1

Top level:

| Key | Type | Default | Meaning |
|---|---|---|---|
| `version` | `1` | required | The spec version. Anything else is refused. |
| `$schema` | string | | Ignored; lets editors find the schema. |
| `title` | string | `"Diagram"` | Diagram title (used by the bill of materials). |
| `theme` | theme name | `"iiot_dark_gold"` | One of `diagrams-as-code themes`. Use `paper` for print. Unknown names are an error here, unlike the Python API. |
| `layout` | `auto` or `manual` | `auto` | `auto` places nodes from the edges; `manual` needs `at` on every node. |
| `direction` | `LR` or `TB` | `LR` | Flow direction of the auto layout. |
| `caption` | string | | A figure caption under the drawing. |
| `nodes` | array | required, at least 1 | See below. |
| `edges` | array | `[]` | See below. |
| `groups` | array | `[]` | See below. |

A node:

| Key | Type | Default | Meaning |
|---|---|---|---|
| `id` | id | required | Letters, digits, `_` and `-`, starting with a letter or `_`, at most 64 characters. Unique across nodes **and** groups. |
| `label` | string | the id | Label markup works: `**bold**`, `$math$`. |
| `kind` | `box` `icon` `cylinder` `database` `server_rack` `cloud` `diamond` | `box` | The outline. |
| `icon` | icon name | | One of `diagrams-as-code icons` (aliases accepted). |
| `group` | group id | | The group the node sits in. |
| `width`, `height` | number, 20 to 1000 | 130, 60 | Minimum size in px; a long label still grows the node. |
| `at` | `[x, y]`, 0 to 10000 | | Pins the node's top-left corner. Required for every node when `layout` is `manual`. |
| `metadata` | object of strings | | Up to 20 facts listed in the bill of materials. |

An edge:

| Key | Type | Default | Meaning |
|---|---|---|---|
| `from`, `to` | node or group id | required | The ends. Self-loops and edges between a group and something inside it are refused. |
| `label` | string | `""` | The badge on the line. |
| `style` | `solid` `dashed` `dotted` | `solid` | Line style. |
| `color` | `#rgb`, `#rrggbb` or a CSS name | theme | Line colour. |
| `routing` | `orthogonal` `direct` `curve` | `orthogonal` | Path shape. |
| `arrow` | `forward` `back` `both` `none` | `forward` | Which ends get an arrowhead. |

A group:

| Key | Type | Default | Meaning |
|---|---|---|---|
| `id` | id | required | Unique across nodes and groups. |
| `label` | string | the id | The group's title. |
| `parent` | group id | | The enclosing group. Groups nest up to 8 deep; cycles are refused. |

Every group must contain at least one node, directly or through a child group. Unknown keys anywhere are an error (a common slip, `"shape"` for `"kind"`, says so).

## Errors

An invalid spec reports **every** problem at once (up to 50), each with a [JSON pointer](https://www.rfc-editor.org/rfc/rfc6901) to the offending value. The error code is `invalid_spec`; a JSON syntax error also carries `line`. From the CLI with `--json`:

```json
{"written": [], "failed": [{"file": "bad.json", "code": "invalid_spec",
  "message": "/nodes/0/kind: 'hexagon' is not one of: box, icon, cylinder, database, server_rack, cloud, diamond (and 1 more problem)",
  "issues": [
    {"path": "/nodes/0/kind", "message": "'hexagon' is not one of: box, icon, cylinder, database, server_rack, cloud, diamond"},
    {"path": "/edges/0/to", "message": "is required"}]}]}
```

Without `--json` each issue is one stderr line, `error: bad.json: /nodes/0/kind: ...`, and the exit code is 1. Through MCP the same object is the tool result's `error`, with `issues` beside `code` and `message`.

## Limits (the input is untrusted)

| Limit | Value |
|---|---|
| Spec text | 1,000,000 characters |
| JSON nesting | 12 levels (checked before decoding) |
| Nodes / edges / groups | 250 / 500 / 100 |
| Label / title / caption | 500 / 200 / 1000 characters |
| Metadata | 20 entries, keys 64 and values 500 characters |

Duplicate object keys, `NaN` and `Infinity` are refused. The caps bound memory and layout time: auto-layout cost grows faster than linearly with edges (on this engine, 100 nodes and 120 edges take about 5 s; 100 nodes and 200 dense random edges about 50 s). The MCP tools therefore lay the spec out in the same resource-limited child process as `render_source` (wall-clock `--timeout`, CPU and memory caps), even though no user code runs. Validation alone (`validate_spec`, `validate-spec`) is fast and runs in-process.

## Going back: a Diagram as a spec

`diagrams_as_code.spec.to_spec(diagram)` returns the compact spec of a diagram built from the parts a spec can express (built-in node kinds, groups, plain edges, `.at()` pins, one caption). It raises `ValueError` naming the first thing it cannot express (free text, drawing primitives, relative placement, ports, waypoints, custom arrowheads, group styles) rather than dropping it. Diagram-wide tuning such as gaps, default routing or theme overrides is not part of a spec. For a spec-built diagram, `to_spec(load_diagram(s)) == compact(load_spec(s))`.
