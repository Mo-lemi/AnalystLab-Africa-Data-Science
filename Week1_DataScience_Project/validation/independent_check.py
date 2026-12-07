"""Independent reconciliation of the Week 1 notebook's key figures.

Recomputes the headline KPIs and business-question answers straight from the raw CSVs in Data/
using only Python's standard library: no pandas, NumPy or scikit-learn. A mistake in the
notebook's pandas code (a wrong join, filter or groupby) therefore cannot repeat itself here.

It checks three things:
  1. every KPI in Outputs/kpis.json,
  2. the numeric and named answers in Outputs/insights.json,
  3. the figures quoted in the README's Key findings, at the precision they are quoted.

Prints PASS/FAIL per figure and exits with status 1 if anything fails to reconcile.

Usage (from the Week1_DataScience_Project folder, after running the notebook):
    python validation/independent_check.py
"""
import csv
import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
RAW = PROJECT_DIR / "Data"
OUTPUTS = PROJECT_DIR / "Outputs"
TOLERANCE = 1e-6  # relative, for figures read from the notebook's own outputs

# Store states mapped to Nigeria's six geopolitical zones (the source "Region" field is unreliable).
GEO_ZONES = {
    "Abuja": "North Central", "Kano": "North West", "Kaduna": "North West",
    "Lagos": "South West", "Ogun": "South West", "Oyo": "South West",
    "Delta": "South South", "Rivers": "South South",
    "Enugu": "South East", "Anambra": "South East",
}


def read(name):
    """Read one raw CSV as a list of dicts (utf-8-sig drops the byte-order mark some files have)."""
    with open(RAW / name, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def parse_date(text):
    return datetime.strptime(text, "%m/%d/%Y")


def compute():
    orders = read("ShopSmart_Orders.csv")
    products = {p["Product_ID"]: p for p in read("ShopSmart_Products.csv")}
    stores = {s["Store_ID"]: s for s in read("ShopSmart_Stores.csv")}
    customers = read("ALA_ShopSmart_Customers.csv")
    inventory = read("ShopSmart_Inventory.csv")
    returned_orders = {r["Order_ID"] for r in read("ShopSmart_Returns.csv")}

    # Order lines. Discount is a percentage (0-20), so net sales = gross x (1 - discount/100).
    lines = []
    for o in orders:
        qty, price = int(o["Quantity"]), float(o["Unit_Price"])
        gross = qty * price
        net = gross - round(gross * float(o["Discount"]) / 100, 2)
        product = products[o["Product_ID"]]
        store = stores[o["Store_ID"]]
        lines.append({
            "order_id": o["Order_ID"], "customer_id": o["Customer_ID"], "qty": qty, "net": net,
            "completed": o["Order_Status"].strip().title() == "Completed",
            "returned": o["Order_ID"] in returned_orders,
            "date": parse_date(o["Order_Date"]),
            "product_name": product["Product_Name"],
            "category": product["Category"].strip().title(),
            "profit": net - qty * float(product["Cost_Price"]),
            "store_label": f"{store['City'].strip().title()} ({store['Store_ID']})",
            "zone": GEO_ZONES[store["State"].strip().title()],
        })
    done = [x for x in lines if x["completed"]]
    revenue = sum(x["net"] for x in done)

    def total_by(key, rows=done, value="net"):
        out = defaultdict(float)
        for x in rows:
            out[x[key]] += x[value]
        return out

    # Inventory: stock valued at product cost and price; stock cover = stock / reorder level.
    inv_cost = inv_retail = 0.0
    low = high = 0
    for i in inventory:
        stock, reorder = int(i["Stock_On_Hand"]), int(i["Reorder_Level"])
        product = products[i["Product_ID"]]
        inv_cost += stock * float(product["Cost_Price"])
        inv_retail += stock * float(product["Selling_Price"])
        cover = stock / reorder
        low += 0 <= cover <= 1         # same bins as the notebook: [0, 1] Low, (1, 3] Medium, (3, inf) High
        high += cover > 3

    product_rev = total_by("product_name")
    store_rev = total_by("store_label")
    month_rev = defaultdict(float)
    for x in done:
        month_rev[x["date"].strftime("%b")] += x["net"]

    quarter_cat = defaultdict(float)
    for x in done:
        quarter_cat[(x["category"], (x["date"].month - 1) // 3 + 1)] += x["net"]
    categories = sorted({x["category"] for x in done})
    growth = {c: quarter_cat[(c, 4)] / quarter_cat[(c, 1)] - 1 for c in categories}

    zone_rev = total_by("zone")
    stores_per_zone = defaultdict(int)
    for s in stores.values():
        stores_per_zone[GEO_ZONES[s["State"].strip().title()]] += 1
    zone_per_store = {z: zone_rev[z] / stores_per_zone[z] for z in zone_rev}

    below_cost = [x for x in done if x["profit"] < 0]
    figures = {
        # ---- Outputs/kpis.json
        "Total Revenue (₦, completed orders)": revenue,
        "Total Customers (registered)": len({c["Customer_ID"] for c in customers}),
        "Active Customers (≥1 completed order)": len({x["customer_id"] for x in done}),
        "Total Products": len(products),
        "Total Stores": len(stores),
        "Total Orders (all statuses)": len({x["order_id"] for x in lines}),
        "Completed Orders": len(done),
        "Average Order Value (₦)": revenue / len(done),
        "Average Selling Price (₦ per unit sold)": revenue / sum(x["qty"] for x in done),
        "Average Catalogue Selling Price (₦)": sum(float(p["Selling_Price"]) for p in products.values()) / len(products),
        "Total Quantity Sold (units, completed)": sum(x["qty"] for x in done),
        "Return Rate (returned orders / all orders)": sum(x["returned"] for x in lines) / len(lines),
        "Inventory Value at Cost (₦)": inv_cost,
        "Inventory Value at Retail (₦)": inv_retail,
        "Order Value, all statuses (₦)": sum(x["net"] for x in lines),
        # ---- Outputs/insights.json
        "top_product": max(product_rev, key=product_rev.get),
        "top_product_revenue": max(product_rev.values()),
        "best_store": max(store_rev, key=store_rev.get),
        "best_store_revenue": max(store_rev.values()),
        "worst_store": min(store_rev, key=store_rev.get),
        "worst_store_revenue": min(store_rev.values()),
        "peak_month": max(month_rev, key=month_rev.get),
        "peak_month_revenue": max(month_rev.values()),
        "low_month": min(month_rev, key=month_rev.get),
        "restock_items": low,
        "best_zone": max(zone_per_store, key=zone_per_store.get),
        "worst_zone": min(zone_per_store, key=zone_per_store.get),
        **{f"category_growth.{c}": g for c, g in growth.items()},
        # ---- extra figures quoted in the README
        "below_cost_share": len(below_cost) / len(done),
        "below_cost_loss": -sum(x["profit"] for x in below_cost),
        "overstocked_items": high,
        "unrealised_order_value": sum(x["net"] for x in lines if not x["completed"]),
    }
    return figures


# Figures as the README quotes them: (value, absolute tolerance implied by the rounding shown).
README_FIGURES = {
    "Total Revenue (₦, completed orders)": (2.25e9, 0.005e9),       # ₦2.25B
    "Completed Orders": (16_529, 0),
    "Average Order Value (₦)": (136e3, 0.5e3),                      # ₦136K
    "unrealised_order_value": (4.57e9, 0.005e9),                    # ₦4.57B
    "below_cost_share": (0.27, 0.005),                              # 27%
    "below_cost_loss": (226e6, 0.5e6),                              # ₦226M
    "Inventory Value at Cost (₦)": (3.17e9, 0.005e9),               # ₦3.17B
    "overstocked_items": (417, 0),
    "restock_items": (21, 0),
}


def main():
    got = compute()
    expected = json.loads((OUTPUTS / "kpis.json").read_text(encoding="utf-8"))
    insights = json.loads((OUTPUTS / "insights.json").read_text(encoding="utf-8"))
    for key, value in insights.items():
        if key == "category_growth":
            expected.update({f"category_growth.{c}": g for c, g in value.items()})
        elif key in got:
            expected[key] = value

    failures = 0
    print("Notebook outputs (Outputs/kpis.json, Outputs/insights.json)")
    for name, want in expected.items():
        have = got[name]
        if isinstance(want, str):
            ok = have == want
            print(f"{'PASS' if ok else 'FAIL'}  {name}: notebook {want!r}  independent {have!r}")
        else:
            ok = abs(have - want) <= TOLERANCE * max(1.0, abs(want))
            print(f"{'PASS' if ok else 'FAIL'}  {name}: notebook {want:,.6g}  independent {have:,.6g}")
        failures += not ok

    print("\nREADME key findings (at the precision quoted)")
    for name, (want, tol) in README_FIGURES.items():
        ok = abs(got[name] - want) <= tol
        print(f"{'PASS' if ok else 'FAIL'}  {name}: README {want:,.6g}  independent {got[name]:,.6g}")
        failures += not ok

    total = len(expected) + len(README_FIGURES)
    print(f"\n{total - failures} passed, {failures} failed")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
