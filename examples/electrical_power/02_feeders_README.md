# Campus distribution

![Architecture Diagram](./02_feeders.svg)

## Bill of Materials

| Symbol / ID | Label | Kind | Group | Technical Notes / Metadata |
| :--- | :--- | :--- | :--- | :--- |
| `grid` | **Grid** | source | - | equipment: source |
| `bus` | **Main bus** | bus | - | equipment: bus |
| `a` | **Closed** | closed_switch | - | equipment: closed_switch |
| `b` | **Open** | open_switch | - | equipment: open_switch |
| `lab` | **Lab** | load | - | equipment: load |
| `hall` | **Hall** | load | - | equipment: load |

## Connections

| Source | Target | Protocol / Label | Style | Routing |
| :--- | :--- | :--- | :--- | :--- |
| **Grid** (`grid`) | **Main bus** (`bus`) | - | solid | orthogonal |
| **Main bus** (`bus`) | **Closed** (`a`) | - | solid | orthogonal |
| **Main bus** (`bus`) | **Open** (`b`) | - | solid | orthogonal |
| **Closed** (`a`) | **Lab** (`lab`) | - | solid | orthogonal |
| **Open** (`b`) | **Hall** (`hall`) | - | solid | orthogonal |
