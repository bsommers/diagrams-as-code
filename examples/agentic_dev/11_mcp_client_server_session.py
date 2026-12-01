"""An MCP session between a client and a server, as a UML sequence diagram.

The client opens with ``initialize`` and confirms with the
``notifications/initialized`` notification (no id, no reply). It lists the
server's tools, then calls one; while the tool runs the server streams
``notifications/progress`` messages tied to the call's progress token. Later
the server's tool set changes and it sends ``notifications/tools/list_changed``,
which makes the client list the tools again. Requests carry an id and get a
reply with the same id; notifications do not.
"""
from __future__ import annotations

import sys
from pathlib import Path

from diagrams_as_code import Diagram
from diagrams_as_code.output import render_all
from diagrams_as_code.sequence import SequenceDiagram


def diagram() -> Diagram:
    seq = SequenceDiagram("MCP client and server session", theme="iiot_light")
    client = seq.participant("MCP client")
    server = seq.participant("MCP server")
    tool = seq.participant("Tool implementation")

    seq.note([client, server], "1. Initialize", side="over")
    seq.message(client, server, "initialize (id 1): protocolVersion, capabilities, clientInfo",
                activate=True)
    seq.reply(server, client, "result (id 1): protocolVersion, capabilities, serverInfo")
    seq.message(client, server, "notifications/initialized", style="async")
    seq.note([client, server], "2. Discover", side="over")
    seq.message(client, server, "tools/list (id 2)", activate=True)
    seq.reply(server, client, "result (id 2): tools with name, description, inputSchema")
    seq.note([client, server], "3. Call a tool", side="over")
    seq.message(client, server, "tools/call (id 3): name, arguments, progressToken", activate=True)
    seq.message(server, tool, "validate arguments, run", activate=True)
    with seq.loop("while the tool runs"):
        seq.message(tool, server, "report progress")
        seq.message(server, client, "notifications/progress (token, progress, total)", style="async")
    seq.reply(tool, server, "output")
    with seq.alt("tool succeeded") as outcome:
        seq.reply(server, client, "result (id 3): content blocks, isError false", deactivate=False)
        outcome.branch("tool failed")
        seq.reply(server, client, "result (id 3): content blocks, isError true", deactivate=False)
    seq.deactivate(server)
    seq.note([client, server], "4. The tool set changes", side="over")
    seq.message(server, client, "notifications/tools/list_changed", style="async")
    seq.message(client, server, "tools/list (id 4)", activate=True)
    seq.reply(server, client, "result (id 4): updated tools")
    diag = seq.build()
    diag.caption("**Figure 11:** MCP lifecycle: initialize, discover, call with progress notifications, "
                 "and a list-changed refresh", small_caps=True)
    return diag


def build_diagram(output_dir: Path | str = "examples/agentic_dev") -> Path:
    return render_all(diagram(), output_dir, "11_mcp_client_server_session")["svg"]


if __name__ == "__main__":
    dest = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("examples/agentic_dev")
    build_diagram(dest)
