# Workshop supply

![Architecture Diagram](./01_supply.svg)

## Bill of Materials

| Symbol / ID | Label | Kind | Group | Technical Notes / Metadata |
| :--- | :--- | :--- | :--- | :--- |
| `grid` | **Grid** | source | - | equipment: source |
| `tx` | **Transformer** | transformer | - | equipment: transformer |
| `sw` | **Closed** | closed_switch | - | equipment: closed_switch |
| `load` | **Workshop** | load | - | equipment: load |

## Connections

| Source | Target | Protocol / Label | Style | Routing |
| :--- | :--- | :--- | :--- | :--- |
| **Grid** (`grid`) | **Transformer** (`tx`) | - | solid | orthogonal |
| **Transformer** (`tx`) | **Closed** (`sw`) | - | solid | orthogonal |
| **Closed** (`sw`) | **Workshop** (`load`) | - | solid | orthogonal |
