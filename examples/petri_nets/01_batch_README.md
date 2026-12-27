# Batch packing

![Architecture Diagram](./01_batch.svg)

## Bill of Materials

| Symbol / ID | Label | Kind | Group | Technical Notes / Metadata |
| :--- | :--- | :--- | :--- | :--- |
| `parts` | **Parts** | place | - | tokens: 4 |
| `boxes` | **Boxes** | place | - | tokens: 1 |
| `pack` | **Pack** | transition | - | - |

## Connections

| Source | Target | Protocol / Label | Style | Routing |
| :--- | :--- | :--- | :--- | :--- |
| **Parts** (`parts`) | **Pack** (`pack`) | 2 | solid | direct |
| **Pack** (`pack`) | **Boxes** (`boxes`) | - | solid | direct |
