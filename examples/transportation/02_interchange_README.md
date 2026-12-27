# Crosstown services

![Architecture Diagram](./02_interchange.svg)

## Bill of Materials

| Symbol / ID | Label | Kind | Group | Technical Notes / Metadata |
| :--- | :--- | :--- | :--- | :--- |
| `p` | **Pier 9** | station | - | services: {'H': '#008477'} |
| `m` | **Market** | station | - | services: {'H': '#008477'} |
| `w` | **West End** | station | - | services: {'S': '#C45319'} |
| `o` | **Opera** | station | - | services: {'S': '#C45319'} |
| `c` | **Central** | station | - | services: {'H': '#008477', 'S': '#C45319'} |
| `u` | **University** | station | - | services: {'H': '#008477'} |
| `e` | **East Park** | station | - | services: {'H': '#008477'} |
| `b` | **Beach** | station | - | services: {'S': '#C45319'} |
| `s` | **Stadium** | station | - | services: {'S': '#C45319'} |

## Connections

| Source | Target | Protocol / Label | Style | Routing |
| :--- | :--- | :--- | :--- | :--- |
| **Pier 9** (`p`) | **Market** (`m`) | H | solid | direct |
| **Market** (`m`) | **Central** (`c`) | - | solid | direct |
| **Central** (`c`) | **University** (`u`) | - | solid | direct |
| **University** (`u`) | **East Park** (`e`) | - | solid | direct |
| **West End** (`w`) | **Opera** (`o`) | S | solid | direct |
| **Opera** (`o`) | **Central** (`c`) | - | solid | direct |
| **Central** (`c`) | **Beach** (`b`) | - | solid | direct |
| **Beach** (`b`) | **Stadium** (`s`) | - | solid | direct |
