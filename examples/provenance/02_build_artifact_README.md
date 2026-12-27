# Release archive provenance

![Architecture Diagram](./02_build_artifact.svg)

## Bill of Materials

| Symbol / ID | Label | Kind | Group | Technical Notes / Metadata |
| :--- | :--- | :--- | :--- | :--- |
| `archive` | **Release archive atlas-2.1.tar.gz** | box | - | prov:type: Entity, artifact: atlas-2.1.tar.gz |
| `build` | **Package release Build 418** | box | - | prov:type: Activity, run: 418 |
| `source` | **Source tree Commit a42be71** | box | - | prov:type: Entity, repository: atlas, commit: a42be71 |
| `lock` | **Dependency lock uv.lock** | box | - | prov:type: Entity, path: uv.lock, commit: a42be71 |
| `runner` | **Linux runner 03** | box | - | prov:type: Agent, role: build runner, platform: linux-x86_64 |

## Connections

| Source | Target | Protocol / Label | Style | Routing |
| :--- | :--- | :--- | :--- | :--- |
| **Release archive atlas-2.1.tar.gz** (`archive`) | **Package release Build 418** (`build`) | wasGeneratedBy | solid | orthogonal |
| **Package release Build 418** (`build`) | **Source tree Commit a42be71** (`source`) | used | solid | orthogonal |
| **Package release Build 418** (`build`) | **Dependency lock uv.lock** (`lock`) | used | solid | orthogonal |
| **Package release Build 418** (`build`) | **Linux runner 03** (`runner`) | wasAssociatedWith | solid | orthogonal |
