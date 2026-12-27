# Harbor line

![Architecture Diagram](./01_harbor_line.svg)

## Bill of Materials

| Symbol / ID | Label | Kind | Group | Technical Notes / Metadata |
| :--- | :--- | :--- | :--- | :--- |
| `p` | **Pier 9** | station | - | services: {'H': '#008477'} |
| `m` | **Market** | station | - | services: {'H': '#008477'} |
| `q` | **Queen St** | station | - | services: {'H': '#008477'} |
| `c` | **Central** | station | - | services: {'H': '#008477'} |
| `u` | **University** | station | - | services: {'H': '#008477'} |

## Connections

| Source | Target | Protocol / Label | Style | Routing |
| :--- | :--- | :--- | :--- | :--- |
| **Pier 9** (`p`) | **Market** (`m`) | H | solid | direct |
| **Market** (`m`) | **Queen St** (`q`) | - | solid | direct |
| **Queen St** (`q`) | **Central** (`c`) | - | solid | direct |
| **Central** (`c`) | **University** (`u`) | - | solid | direct |
