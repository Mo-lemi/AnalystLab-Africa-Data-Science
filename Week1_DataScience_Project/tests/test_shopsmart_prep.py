"""Unit tests for shopsmart_prep. Run from Week1_DataScience_Project: python -m pytest"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import shopsmart_prep as sp  # noqa: E402


# ---------------------------------------------------------------- formatting

@pytest.mark.parametrize("value, expected", [
    (2_246_837_830.5, "₦2.25B"),
    (135_933, "₦136K"),
    (7_375_596.4, "₦7.38M"),
    (950, "₦950"),
    (-226_000_000, "₦-226.00M"),
])
def test_naira_compact_format(value, expected):
    assert sp.naira(value) == expected


def test_naira_tick_uses_shortest_exact_form():
    assert sp.naira_tick(250_000) == "₦250K"
    assert sp.naira_tick(1_250_000) == "₦1.25M"
    assert sp.naira_tick(0) == "₦0"


# ---------------------------------------------------------------- cleaning

def test_to_snake():
    assert sp.to_snake(" Order Date ") == "order_date"
    assert sp.to_snake("Customer_ID") == "customer_id"


def test_handle_missing_drops_rows_without_ids_or_dates_and_fills_the_rest():
    df = pd.DataFrame({
        "order_id": ["A", None, "C", "D"],
        "order_date": ["d1", "d2", None, "d4"],
        "quantity": [1.0, 2.0, 3.0, np.nan],
        "channel": ["Web", "Web", "Store", None],
    })
    log = []
    out = sp.handle_missing(df, "orders", log=lambda *args: log.append(args))
    assert out["order_id"].tolist() == ["A", "D"]           # B has no id, C has no date
    assert out["quantity"].tolist() == [1.0, 1.0]           # median of the remaining (1, NaN) = 1
    assert out["channel"].tolist() == ["Web", "Unknown"]
    assert [entry[3] for entry in log] == [2, 1, 1]         # dropped 2, filled 1 number, filled 1 text
    assert df["order_id"].isna().sum() == 1                 # the input is not modified


def test_handle_missing_without_a_log_still_works():
    df = pd.DataFrame({"store_id": ["S1"], "size": [np.nan]})
    assert sp.handle_missing(df, "stores")["size"].isna().all()   # median of an all-missing column is NaN


def test_add_net_sales_treats_discount_as_a_percentage():
    orders = pd.DataFrame({"quantity": [1, 3], "unit_price": [77_989.0, 11_240.0], "discount": [10, 0]})
    out = sp.add_net_sales(orders)
    assert "discount" not in out and "discount_pct" in out
    assert out["gross_sales"].tolist() == [77_989.0, 33_720.0]
    assert out["discount_amount"].tolist() == [7_798.9, 0.0]
    assert out["net_sales"].tolist() == pytest.approx([70_190.1, 33_720.0])
    assert "net_sales" not in orders                        # the input is not modified


def test_flag_returns_keeps_rows_and_flags_impossible_records():
    orders = pd.DataFrame({
        "order_id": ["O1", "O2", "O3"],
        "order_date": pd.to_datetime(["2025-03-01", "2025-03-01", "2025-03-01"]),
        "order_status": ["Completed", "Cancelled", "Completed"],
        "net_sales": [100.0, 100.0, 100.0],
    })
    returns = pd.DataFrame({
        "return_id": ["R1", "R2", "R3"],
        "order_id": ["O1", "O2", "O3"],
        "return_date": pd.to_datetime(["2025-03-05", "2025-02-01", "2025-03-05"]),
        "refund_amount": [50.0, 50.0, 150.0],
    })
    ret = sp.flag_returns(returns, orders)
    assert len(ret) == 3
    assert ret["return_before_order"].tolist() == [False, True, False]
    assert ret["order_not_completed"].tolist() == [False, True, False]
    assert ret["refund_exceeds_sale"].tolist() == [False, False, True]


def test_geo_zones_are_official_geopolitical_zones():
    official = {"North Central", "North East", "North West", "South East", "South South", "South West"}
    assert set(sp.GEO_ZONES.values()) <= official
    assert sp.GEO_ZONES["Lagos"] == "South West"
    assert sp.GEO_ZONES["Kano"] == "North West"


# ---------------------------------------------------------------- sales master and KPIs

@pytest.fixture
def tables():
    """A tiny but complete set of cleaned tables: 4 orders, 2 completed, 1 returned."""
    orders = sp.add_net_sales(pd.DataFrame({
        "order_id": ["O1", "O2", "O3", "O4"],
        "customer_id": ["C1", "C1", "C2", "C2"],
        "product_id": ["P1", "P2", "P1", "P2"],
        "store_id": ["S1", "S1", "S2", "S2"],
        "order_date": pd.to_datetime(["2025-01-10", "2025-04-02", "2025-07-15", "2025-12-30"]),
        "quantity": [2, 1, 1, 4],
        "unit_price": [100.0, 400.0, 100.0, 50.0],
        "discount": [0, 10, 0, 0],
        "order_status": ["Completed", "Completed", "Cancelled", "Pending"],
    }))
    return {
        "orders": orders,
        "products": pd.DataFrame({
            "product_id": ["P1", "P2"], "product_name": ["Beauty Item 1", "Home Item 2"],
            "category": ["Beauty", "Home"], "brand": ["A", "B"], "cost_price": [60.0, 380.0],
            "selling_price": [100.0, 400.0], "supplier_id": ["SUP1", "SUP2"],
            "supplier_name": ["A Supplies", "B Supplies"],
        }),
        "customers": pd.DataFrame({
            "customer_id": ["C1", "C2", "C3"], "first_name": ["Ada", "Bayo", "Chi"],
            "last_name": ["O", "K", "N"], "gender": ["Female", "Male", "Female"], "age": [30, 50, 70],
            "state": ["Lagos", "Kano", "Oyo"], "customer_segment": ["Gold", "Silver", "Bronze"],
            "registration_date": pd.to_datetime(["2024-01-01", "2024-06-01", "2025-01-01"]),
        }),
        "stores": pd.DataFrame({
            "store_id": ["S1", "S2"], "store_label": ["Lagos (S1)", "Kano (S2)"], "state": ["Lagos", "Kano"],
            "city": ["Lagos", "Kano"], "geo_zone": ["South West", "North West"], "region_original": ["East", "West"],
        }),
        "returns": pd.DataFrame({"order_id": ["O2"]}),
        "inventory": pd.DataFrame({
            "product_id": ["P1", "P2", "P2"], "store_id": ["S1", "S1", "S2"],
            "stock_on_hand": [10, 0, 50], "reorder_level": [10, 5, 10],
        }),
    }


def test_build_sales_master_keeps_one_row_per_order(tables):
    sales = sp.build_sales_master(tables)
    assert len(sales) == 4
    assert sales["is_completed"].tolist() == [1, 1, 0, 0]
    assert sales["is_returned"].tolist() == [0, 1, 0, 0]
    assert sales.loc[0, "customer_name"] == "Ada O"
    assert {"customer_state", "store_state", "store_label", "geo_zone"} <= set(sales.columns)


def test_compute_kpis_counts_revenue_from_completed_orders_only(tables):
    kpis = sp.compute_kpis(sp.build_sales_master(tables), tables)
    revenue = 2 * 100.0 + 400.0 * 0.9                       # O1 + O2 (10% off); O3 and O4 are not completed
    assert kpis["Total Revenue (₦, completed orders)"] == pytest.approx(revenue)
    assert kpis["Completed Orders"] == 2
    assert kpis["Total Orders (all statuses)"] == 4
    assert kpis["Average Order Value (₦)"] == pytest.approx(revenue / 2)
    assert kpis["Average Selling Price (₦ per unit sold)"] == pytest.approx(revenue / 3)
    assert kpis["Active Customers (≥1 completed order)"] == 1
    assert kpis["Total Customers (registered)"] == 3
    assert kpis["Return Rate (returned orders / all orders)"] == pytest.approx(0.25)
    assert kpis["Inventory Value at Cost (₦)"] == pytest.approx(10 * 60 + 0 * 380 + 50 * 380)
    assert kpis["Order Value, all statuses (₦)"] == pytest.approx(revenue + 100 + 200)


# ---------------------------------------------------------------- features

def test_add_order_features_profit_and_calendar(tables):
    fe = sp.add_order_features(sp.build_sales_master(tables))
    o2 = fe.set_index("order_id").loc["O2"]
    assert o2["profit"] == pytest.approx(360 - 380)        # sold below cost after the discount
    assert o2["below_cost"] == 1
    assert o2["discount_percentage"] == pytest.approx(0.10)
    assert o2["order_quarter"] == "Q2"
    assert o2["order_month_name"] == "Apr"
    assert fe.set_index("order_id").loc["O1", "below_cost"] == 0
    assert fe["customer_age_group"].astype(str).tolist() == ["25-34", "25-34", "45-54", "45-54"]


def test_age_groups_put_boundary_ages_in_the_lower_group():
    groups = pd.cut(pd.Series([18, 24, 25, 64, 65]), bins=sp.AGE_BINS, labels=sp.AGE_LABELS)
    assert groups.astype(str).tolist() == ["18-24", "18-24", "25-34", "55-64", "65+"]


def test_build_customer_features_includes_customers_without_orders(tables):
    fe = sp.add_order_features(sp.build_sales_master(tables))
    feats = sp.build_customer_features(fe, tables["customers"], pd.Timestamp("2026-01-01"))
    assert len(feats) == 3
    c1, c3 = feats.loc["C1"], feats.loc["C3"]
    assert c1["completed_orders"] == 2 and c1["total_orders"] == 2
    assert c1["days_since_last_purchase"] == (pd.Timestamp("2026-01-01") - pd.Timestamp("2025-04-02")).days
    # CLV = average order value x completed orders x margin x 3 years; C1 made 60 profit on 560 revenue
    assert c1["clv_estimate"] == pytest.approx(280 * 2 * (60 / 560) * 3)
    assert c3["completed_orders"] == 0 and c3["clv_estimate"] == 0
    assert feats.loc["C2", "completion_rate"] == 0


def test_build_inventory_features_status_bins(tables):
    fe = sp.add_order_features(sp.build_sales_master(tables))
    inv = sp.build_inventory_features(tables["inventory"], fe)
    # cover = 1.0 -> Low (at the reorder level), 0 -> Low (out of stock), 5.0 -> High
    assert inv["inventory_status"].astype(str).tolist() == ["Low", "Low", "High"]
    assert inv["avg_daily_units_sold"].tolist() == pytest.approx([2 / 365, 1 / 365, 1 / 365])
    assert inv.loc[0, "days_of_supply"] == pytest.approx(10 / (2 / 365))
