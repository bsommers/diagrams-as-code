# Order release

![Architecture Diagram](./02_join.svg)

## Bill of Materials

| Symbol / ID | Label | Kind | Group | Technical Notes / Metadata |
| :--- | :--- | :--- | :--- | :--- |
| `paid` | **Paid** | place | - | tokens: 1 |
| `stock` | **Reserved** | place | - | tokens: 0 |
| `queue` | **Ready** | place | - | tokens: 6 |
| `join` | **Release** | transition | - | - |

## Connections

| Source | Target | Protocol / Label | Style | Routing |
| :--- | :--- | :--- | :--- | :--- |
| **Paid** (`paid`) | **Release** (`join`) | - | solid | direct |
| **Reserved** (`stock`) | **Release** (`join`) | - | solid | direct |
| **Release** (`join`) | **Ready** (`queue`) | - | solid | direct |
