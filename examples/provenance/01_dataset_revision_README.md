# Rainfall dataset revision

![Architecture Diagram](./01_dataset_revision.svg)

## Bill of Materials

| Symbol / ID | Label | Kind | Group | Technical Notes / Metadata |
| :--- | :--- | :--- | :--- | :--- |
| `rain_v2` | **Rainfall v2 12,480 records** | box | - | prov:type: Entity, dataset: rainfall, version: 2, records: 12480 |
| `clean` | **Remove duplicate station readings** | box | - | prov:type: Activity, key: station + timestamp |
| `rain_v1` | **Rainfall v1 12,512 records** | box | - | prov:type: Entity, dataset: rainfall, version: 1, records: 12512 |
| `curator` | **Climate data team** | box | - | prov:type: Agent, role: curator |

## Connections

| Source | Target | Protocol / Label | Style | Routing |
| :--- | :--- | :--- | :--- | :--- |
| **Rainfall v2 12,480 records** (`rain_v2`) | **Remove duplicate station readings** (`clean`) | wasGeneratedBy | solid | orthogonal |
| **Remove duplicate station readings** (`clean`) | **Rainfall v1 12,512 records** (`rain_v1`) | used | solid | orthogonal |
| **Remove duplicate station readings** (`clean`) | **Climate data team** (`curator`) | wasAssociatedWith | solid | orthogonal |
| **Rainfall v2 12,480 records** (`rain_v2`) | **Rainfall v1 12,512 records** (`rain_v1`) | wasRevisionOf | dashed | direct |
