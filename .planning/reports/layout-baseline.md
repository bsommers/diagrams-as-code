# Layout performance baseline

Measured on Monster with an AMD Ryzen 9 7950X and CPython 3.13.7 on Linux x86-64. The source tree matched commit a7c9b2b. Reproduce with `uv run python tools/benchmark_layout.py --sizes 8 16 32 64 --repeat 5`. The [raw report](layout-baseline-linux.json) records every trial.

| Graph | Nodes | Edges | Median solve (ms) | Median peak (KiB) |
|---|---:|---:|---:|---:|
| Chain | 8 | 7 | 0.58 | 31.5 |
| Chain | 16 | 15 | 1.27 | 54.4 |
| Chain | 32 | 31 | 3.33 | 100.9 |
| Chain | 64 | 63 | 9.93 | 183.6 |
| Layered | 8 | 15 | 1.75 | 44.3 |
| Layered | 16 | 39 | 9.67 | 88.3 |
| Layered | 32 | 87 | 49.18 | 190.0 |
| Layered | 64 | 183 | 209.81 | 358.1 |

Each case warms up once, times five fresh solves, and measures peak Python allocations in five separate traced solves. Graph construction, rendering and audits are outside the timer. Layered graphs connect every pair of nodes in adjacent layers of width three, with a possibly shorter last layer. All eight cases returned zero audited defects.

Doubling the layered graph from 32 to 64 nodes increased median solve time by about 4.3×. Profile placement and routing separately before selecting an optimization. Compare repeated runs with the same interpreter, machine and sizes. These figures describe one run and are unsuitable as hard CI thresholds.
