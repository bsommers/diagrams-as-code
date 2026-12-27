# Transit maps, Petri nets and electrical single-lines

Use these Python kits for schematic figures. Each builder returns a standard
`Diagram`. The node IDs you supply survive in the bill of materials (BOM).
Keep them stable when editing labels. The order of the input affects placement.

| Kit | Start with | Try next |
| --- | --- | --- |
| `transportation` | [One line](../examples/transportation/01_harbor_line.py) | [Two services sharing a transfer](../examples/transportation/02_interchange.py) |
| `petri_nets` | [Weighted input](../examples/petri_nets/01_batch.py) | [Two inputs to one transition](../examples/petri_nets/02_join.py) |
| `electrical_power` | [Transformer and switch](../examples/electrical_power/01_supply.py) | [Two feeders at a bus](../examples/electrical_power/02_feeders.py) |

## Draw your first figure

Save this as `route.py` in a trusted checkout.

```python
from diagrams_as_code.transportation import Line, route_map

def diagram():
    d = route_map("Shuttle", {"a": "Depot", "b": "Pier", "c": "Hotel"},
                  [Line("S", ("a", "b", "c"), "#007766")])
    d.caption("Shuttle S calls at all three stops.")
    return d
```

Run these commands from the checkout. Omit `--json` for human-readable output.

```sh
uv run diagrams-as-code api transportation --json
uv run diagrams-as-code lint route.py --json
uv run diagrams-as-code render route.py --format svg,bom --out build --json
```

For pipelines, stop on nonzero exit, inspect `failed` and `findings` from lint,
then archive the rendered files. Check the SVG visually before publication.
All builders take optional `theme` and `layout_factory` keywords. The default
layout spaces columns evenly. Keep custom layouts left to right for switch
terminals and transition bars. Dense graphs can still have crossings.

## Read and edit each model

![Two transit services](../examples/transportation/02_interchange.svg)

**Transit.** Use the same stop ID on two services to get a double transfer
ring. The first segment carries the service name. Use unique short names
and distinct colors. Each line needs at least two stops without repeats.
Every stop must be served. Split shared tracks into separate figures because
a segment can only belong to one service in either direction. Positions are
schematic and carry no geographic distance or schedule information.

![Petri net with two input places](../examples/petri_nets/02_join.svg)

**Petri nets.** Circles represent places and bars represent transitions.
One to four tokens appear as dots and larger markings as numbers. An empty
circle has zero tokens. Supply disjoint IDs, nonnegative integer markings
and positive integer arc weights. Connect opposite kinds in either direction.
Combine parallel arcs by summing weights. Unit weights are implicit. The
figure records a snapshot and does not simulate firing.

![Bus with two switches](../examples/electrical_power/02_feeders.svg)

**Electrical power.** Use one `source`, then connect upstream and downstream
IDs in a tree. Only a `bus` can branch. A `load` ends a path. The remaining
symbols are `transformer`, `open_switch` and `closed_switch`. An open switch
changes the blade drawing while preserving the connection record. Use these
conceptual figures for communication only. They provide no wiring guidance,
standards certification, load flow or protection calculations.

## MCP and coding agents

Start the server with the repository as its root for gallery discovery.
Call `tools/list`, then use these tool names and argument objects in order.

| Tool | Arguments or action |
| --- | --- |
| `list_domains` | `{}` to confirm the gallery is available |
| `describe_api` | `{"name":"petri_nets"}` to get the installed signatures |
| `get_example` | `{"domain":"petri_nets","name":"02_join"}` |
| `lint_source` | Send the trusted example's `source` string in the `source` field |
| `render_source` | Send the same `source` with `"formats":["svg","bom"]` |

Check JSON-RPC errors and `result.isError` before reading
`result.structuredContent`. Review any nonzero lint `count`. If
`svg_truncated` or `bom_truncated` is true, supply an authorized output
directory in `out` and use `written`. For reviewed files on the server,
use `lint` and `render`. Source tools execute Python. Keep untrusted input
in the [JSON spec workflow](diagram-spec.md), which lacks these domain glyphs.
