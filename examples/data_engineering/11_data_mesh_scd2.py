"""A data mesh, and the slowly changing dimension (SCD Type 2) that one domain publishes (DATA ENGINEERING domain).

Left: the four data mesh principles as layers. Domain teams own their data as products
(Orders, Customers, Payments), each with a schema contract and an SLA. A self-serve
platform gives every team the same storage, pipelines and catalog, so no team builds its
own. Federated governance sets the global rules (PII, retention, interoperability) as
policy as code that the platform enforces. Consumers read products, not source tables.
Right: inside the Customers product, `dim_customer` keeps history as SCD Type 2. When a
customer's tier changes, the current row is closed (`valid_to` = the change date,
`is_current` = false) and a new row is inserted, so a fact can join to the tier the customer
had on the day of the order. The rows are computed once in the script; the tables drawn
and the as-of lookup quoted are the same data.
"""
from __future__ import annotations

import sys
from pathlib import Path

from diagrams_as_code import Diagram, Style
from diagrams_as_code.output import render_all

INK = "#1F2F57"
OPEN_END = "9999-12-31"
# (surrogate key, customer id, tier, valid_from, valid_to, is_current)
ROWS = [
    (1, "C-1001", "Silver", "2023-01-15", "2024-03-01", False),
    (2, "C-1001", "Gold", "2024-03-01", "2025-06-10", False),
    (3, "C-1001", "Platinum", "2025-06-10", OPEN_END, True),
    (4, "C-1002", "Silver", "2024-02-20", OPEN_END, True),
]
HEADER = ("customer_sk", "customer_id", "tier", "valid_from", "valid_to", "is_current")
COL_W = (92, 92, 84, 100, 100, 84)
ORDER_DATE = "2024-09-30"
# the version in force on ORDER_DATE: valid_from <= date < valid_to
AS_OF = next(r for r in ROWS if r[1] == "C-1001" and r[3] <= ORDER_DATE < r[4])

PRODUCT = Style(fill="#DCEBFA", stroke=INK, stroke_width=1.3, font_size=12)
PLATFORM = Style(fill="#FBEFCB", stroke=INK, stroke_width=1.3, font_size=12)
GOV = Style(fill="#E9DDF3", stroke=INK, stroke_width=1.3, font_size=12)
CONSUMER = Style(fill="#E2F0E0", stroke=INK, stroke_width=1.3, font_size=12)
ARROW = {"routing": "orthogonal", "width": 1.5}
TX, TY, RH = 980.0, 110.0, 30.0  # table origin and row height


def diagram() -> Diagram:
    with Diagram("Data mesh and an SCD Type 2 dimension (schematic, illustrative data)", theme="paper") as diag:
        with diag.band("Domain data products (contract + SLA each)", min_width=880):
            src = diag.shape("Operational\nsources", 150, 56, style=Style(fill="#EEEEEE", stroke=INK, stroke_width=1.3, font_size=12)).at(60, 80)
            orders = diag.shape("**Orders** (Sales)\nfact_orders\nowner: Sales team", 190, 76, style=PRODUCT).at(300, 70)
            payments = diag.shape("**Payments** (Finance)\nfact_payments\nowner: Finance team", 190, 76, style=PRODUCT).at(510, 70)
            customers = diag.shape("**Customers** (CRM)\ndim_customer, SCD Type 2\nowner: CRM team", 190, 76, style=PRODUCT).at(720, 70)

        with diag.band("Self-serve platform", min_width=880):
            ingest = diag.shape("Ingest\nCDC + streams", 130, 56, style=PLATFORM).at(60, 260)
            lake = diag.shape("Lakehouse storage\nIceberg tables", 190, 56, style=PLATFORM).at(330, 260)
            cat = diag.shape("Catalog + lineage\nsearch, owners", 150, 56, style=PLATFORM).at(580, 260)
            comp = diag.shape("Compute\nSQL + Spark", 130, 56, style=PLATFORM).at(770, 260)

        with diag.band("Federated governance (policy as code)", min_width=880):
            diag.shape("PII masking\n+ retention", 150, 56, style=GOV).at(60, 430)
            diag.shape("Schema contracts\n+ quality checks", 150, 56, style=GOV).at(290, 430)
            diag.shape("Access control\n(per product)", 150, 56, style=GOV).at(520, 430)
            diag.shape("Interoperability\nstandards", 150, 56, style=GOV).at(750, 430)

        src >> diag.edge("CDC / events", **ARROW) >> orders
        for prod, port in ((orders, 0.2), (payments, 0.5), (customers, 0.8)):
            prod.anchor("bottom", 0.5) >> diag.edge(**ARROW) >> lake.anchor("top", port)
        ingest >> diag.edge(**ARROW) >> lake
        lake >> diag.edge(**ARROW) >> cat
        cat >> diag.edge(**ARROW) >> comp

        # consumers
        bi = diag.shape("BI dashboards", 140, 56, style=CONSUMER).at(980, 420)
        ml = diag.shape("ML features", 140, 56, style=CONSUMER).at(1150, 420)
        api = diag.shape("Data apps", 140, 56, style=CONSUMER).at(1320, 420)
        comp.anchor("right", 0.5) >> diag.edge(**ARROW) >> bi.anchor("left", 0.5)

        # ------------------------------------------------------------------ SCD2 table
        diag.text("Inside the Customers product: `dim_customer`, SCD Type 2", size=13).at(TX, TY - 28, anchor="left_center")
        x = TX
        for name, w in zip(HEADER, COL_W):
            diag.shape(name, w, RH, style=Style(fill="#C8D6EC", stroke=INK, stroke_width=1.1, font_size=11)).at(x, TY)
            x += w
        for r, row in enumerate(ROWS):
            x, y = TX, TY + RH * (r + 1)
            current = row[5]
            fill = "#E2F0E0" if current else "#FFFFFF"
            for c, (val, w) in enumerate(zip(row, COL_W)):
                cell = str(val).lower() if isinstance(val, bool) else str(val)
                diag.shape(cell, w, RH, style=Style(fill=fill, stroke=INK, stroke_width=1.0, font_size=11)).at(x, y)
                x += w
        diag.text("On a tier change: close the current row (set `valid_to` and\n"
                  "`is_current` = false), then insert the new row. Green = current.",
                  size=11.5).at(TX, TY + RH * (len(ROWS) + 1) + 12, anchor="top_left")
        diag.text(f"As-of join: an order of C-1001 on {ORDER_DATE} gets tier {AS_OF[2]} (sk {AS_OF[0]}),\n"
                  f"because `valid_from` <= {ORDER_DATE} < `valid_to`. Today's tier is "
                  f"{next(r for r in ROWS if r[1] == 'C-1001' and r[5])[2]}.",
                  size=11.5).at(TX, TY + RH * (len(ROWS) + 1) + 58, anchor="top_left")
        diag.caption("**Figure 11:** A data mesh (domain-owned products on a self-serve platform under federated "
                     "governance) and the SCD Type 2 history one product keeps. Illustrative data.", small_caps=True)
    return diag


def build_diagram(output_dir: Path | str = "examples/data_engineering") -> Path:
    return render_all(diagram(), output_dir, "11_data_mesh_scd2")["svg"]


if __name__ == "__main__":
    dest = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("examples/data_engineering")
    build_diagram(dest)
