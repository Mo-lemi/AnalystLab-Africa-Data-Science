"""Cleaning, feature and KPI functions for the Week 1 ShopSmart analysis.

The notebook (Week1_EDA.ipynb) imports these so the same code can be unit-tested
(tests/test_shopsmart_prep.py). Each function takes DataFrames in and returns new ones;
nothing here reads files or keeps hidden state.
"""
from typing import Callable, Optional

import numpy as np
import pandas as pd

# Nigeria's six geopolitical zones, by store state. The source "Region" field is unreliable
# (Lagos stores appear in all four regions), so zones are derived from the state instead.
GEO_ZONES = {
    "Abuja": "North Central", "Kano": "North West", "Kaduna": "North West",
    "Lagos": "South West", "Ogun": "South West", "Oyo": "South West",
    "Delta": "South South", "Rivers": "South South",
    "Enugu": "South East", "Anambra": "South East",
}

AGE_BINS = [17, 24, 34, 44, 54, 64, 120]
AGE_LABELS = ["18-24", "25-34", "35-44", "45-54", "55-64", "65+"]


# ---------------------------------------------------------------- formatting

def naira(x, _pos=None, digits=2):
    """Format naira compactly: 1_250_000 -> '₦1.25M'."""
    for div, suffix in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(x) >= div:
            return f"₦{x / div:,.{digits if div > 1e3 else 0}f}{suffix}"
    return f"₦{x:,.0f}"


def naira_tick(x, _pos=None):
    """Axis ticks: shortest exact form, e.g. ₦250K, ₦1.25M, ₦100M."""
    for div, suffix in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(x) >= div:
            return f"₦{x / div:g}{suffix}"
    return f"₦{x:g}"


# ---------------------------------------------------------------- cleaning

def to_snake(col: str) -> str:
    """'Order Date ' -> 'order_date'."""
    return col.strip().lower().replace(" ", "_")


def handle_missing(df: pd.DataFrame, table: str,
                   log: Optional[Callable[[str, str, str, int], None]] = None) -> pd.DataFrame:
    """Apply the missing-value policy and report each change through `log`.

    Rows missing an ID or a date are dropped (they cannot be joined or placed in time).
    Other numeric gaps get the column median; other text gaps get "Unknown".
    """
    log = log or (lambda *args: None)
    df = df.copy()
    critical = [c for c in df.columns if c.endswith("_id") or c.endswith("_date")]
    n_before = len(df)
    df = df.dropna(subset=critical)
    if n_before - len(df):
        log(table, "missing values", f"dropped rows missing {critical}", n_before - len(df))
    for col in df.columns.difference(critical):
        n_missing = df[col].isna().sum()
        if not n_missing:
            continue
        if pd.api.types.is_numeric_dtype(df[col]):
            df[col] = df[col].fillna(df[col].median())
        else:
            df[col] = df[col].fillna("Unknown")
        log(table, "missing values", f"filled {col}", n_missing)
    return df


def add_net_sales(orders: pd.DataFrame) -> pd.DataFrame:
    """Treat `discount` as a percentage (the source values are 0, 5, 10, 15, 20) and recompute sales.

    The source line_total subtracted the discount as naira, which understates every discount.
    """
    orders = orders.rename(columns={"discount": "discount_pct"})
    orders["gross_sales"] = orders["quantity"] * orders["unit_price"]
    orders["discount_amount"] = (orders["gross_sales"] * orders["discount_pct"] / 100).round(2)
    orders["net_sales"] = orders["gross_sales"] - orders["discount_amount"]
    return orders


def flag_returns(returns: pd.DataFrame, orders: pd.DataFrame) -> pd.DataFrame:
    """Join each return to its order and flag records that cannot be right (rows are kept)."""
    ret = returns.merge(orders[["order_id", "order_date", "order_status", "net_sales"]], on="order_id", how="left")
    ret["return_before_order"] = ret["return_date"] < ret["order_date"]
    ret["refund_exceeds_sale"] = ret["refund_amount"] > ret["net_sales"]
    ret["order_not_completed"] = ret["order_status"] != "Completed"
    return ret


def build_sales_master(t: dict) -> pd.DataFrame:
    """Join orders with their dimensions and the order-level return flag."""
    returned_orders = set(t["returns"]["order_id"])
    customers = t["customers"].assign(customer_name=lambda d: d["first_name"] + " " + d["last_name"])
    sales = (
        t["orders"]
        .merge(t["products"][["product_id", "product_name", "category", "brand", "cost_price",
                              "selling_price", "supplier_id", "supplier_name"]], on="product_id", how="left")
        .merge(customers[["customer_id", "customer_name", "gender", "age", "state", "customer_segment"]]
               .rename(columns={"state": "customer_state"}), on="customer_id", how="left")
        .merge(t["stores"][["store_id", "store_label", "state", "city", "geo_zone", "region_original"]]
               .rename(columns={"state": "store_state", "city": "store_city"}), on="store_id", how="left")
    )
    sales["is_returned"] = sales["order_id"].isin(returned_orders).astype(int)
    sales["is_completed"] = (sales["order_status"] == "Completed").astype(int)
    return sales


# ---------------------------------------------------------------- KPIs

def compute_kpis(sales: pd.DataFrame, t: dict) -> dict:
    """Return the ten headline KPIs required by the brief (plus context)."""
    done = sales[sales["is_completed"] == 1]
    inventory = t["inventory"].merge(t["products"][["product_id", "cost_price", "selling_price"]], on="product_id")
    return {
        "Total Revenue (₦, completed orders)": done["net_sales"].sum(),
        "Total Customers (registered)": t["customers"]["customer_id"].nunique(),
        "Active Customers (≥1 completed order)": done["customer_id"].nunique(),
        "Total Products": t["products"]["product_id"].nunique(),
        "Total Stores": t["stores"]["store_id"].nunique(),
        "Total Orders (all statuses)": sales["order_id"].nunique(),
        "Completed Orders": done["order_id"].nunique(),
        "Average Order Value (₦)": done["net_sales"].sum() / done["order_id"].nunique(),
        "Average Selling Price (₦ per unit sold)": done["net_sales"].sum() / done["quantity"].sum(),
        "Average Catalogue Selling Price (₦)": t["products"]["selling_price"].mean(),
        "Total Quantity Sold (units, completed)": done["quantity"].sum(),
        "Return Rate (returned orders / all orders)": sales["is_returned"].mean(),
        "Inventory Value at Cost (₦)": (inventory["stock_on_hand"] * inventory["cost_price"]).sum(),
        "Inventory Value at Retail (₦)": (inventory["stock_on_hand"] * inventory["selling_price"]).sum(),
        "Order Value, all statuses (₦)": sales["net_sales"].sum(),
    }


# ---------------------------------------------------------------- feature engineering

def add_order_features(df: pd.DataFrame) -> pd.DataFrame:
    """Profitability, discount and calendar features for each order line."""
    df = df.copy()
    df["cost_of_goods"] = df["quantity"] * df["cost_price"]
    df["profit"] = df["net_sales"] - df["cost_of_goods"]
    df["profit_margin"] = df["profit"] / df["net_sales"]
    df["below_cost"] = (df["profit"] < 0).astype(int)
    df["discount_percentage"] = df["discount_amount"] / df["gross_sales"]   # as a 0-1 share
    df["order_month"] = df["order_date"].dt.month
    df["order_month_name"] = df["order_date"].dt.strftime("%b")
    df["order_quarter"] = "Q" + df["order_date"].dt.quarter.astype(str)
    df["order_day_of_week"] = df["order_date"].dt.day_name()
    df["is_weekend"] = df["order_date"].dt.day_of_week.ge(5).astype(int)
    df["customer_age_group"] = pd.cut(df["age"], bins=AGE_BINS, labels=AGE_LABELS)
    return df


def build_customer_features(df: pd.DataFrame, customers: pd.DataFrame, reference_date: pd.Timestamp,
                            lifespan_years: float = 3.0) -> pd.DataFrame:
    """Customer-level RFM-style features and an approximate Customer Lifetime Value (CLV).

    CLV ≈ average completed order value × completed orders per year × gross margin × expected lifespan.
    The data covers exactly one year, so completed orders in 2025 = purchase frequency per year.
    `reference_date` is the day after the data ends; recency and tenure are measured from it.
    `lifespan_years` is an assumption (3 years) and should be calibrated once churn data exists.
    """
    done = df[df["is_completed"] == 1]
    agg = done.groupby("customer_id").agg(
        completed_orders=("order_id", "count"),
        total_revenue=("net_sales", "sum"),
        total_profit=("profit", "sum"),
        avg_order_value=("net_sales", "mean"),
    )
    activity = df.groupby("customer_id").agg(
        total_orders=("order_id", "count"),
        last_order_date=("order_date", "max"),
        returns=("is_returned", "sum"),
        avg_discount_pct=("discount_pct", "mean"),
    )
    feats = customers.set_index("customer_id")[["customer_segment", "gender", "age", "state", "registration_date"]] \
        .join(activity).join(agg).fillna({"completed_orders": 0, "total_revenue": 0, "total_profit": 0,
                                          "avg_order_value": 0})
    feats["customer_age_group"] = pd.cut(feats["age"], bins=AGE_BINS, labels=AGE_LABELS)
    feats["days_since_last_purchase"] = (reference_date - feats["last_order_date"]).dt.days
    feats["tenure_days"] = (reference_date - feats["registration_date"]).dt.days
    feats["completion_rate"] = feats["completed_orders"] / feats["total_orders"]
    feats["return_rate"] = feats["returns"] / feats["total_orders"]
    margin = (feats["total_profit"] / feats["total_revenue"]).where(feats["total_revenue"] > 0, 0).clip(lower=0)
    feats["clv_estimate"] = feats["avg_order_value"] * feats["completed_orders"] * margin * lifespan_years
    return feats


def build_inventory_features(inv: pd.DataFrame, df: pd.DataFrame) -> pd.DataFrame:
    """Stock cover and Low/Medium/High status for each inventory record.

    stock_cover = stock_on_hand / reorder_level
      Low    : at or below the reorder level (0 <= cover <= 1), restock now
      Medium : up to 3x the reorder level, monitor
      High   : more than 3x the reorder level, possibly overstocked
    Days of supply uses the product's 2025 completed unit sales across all stores.
    """
    inv = inv.copy()
    inv["stock_cover"] = inv["stock_on_hand"] / inv["reorder_level"]
    # include_lowest puts an out-of-stock item (cover = 0) in Low rather than leaving it unlabelled
    inv["inventory_status"] = pd.cut(inv["stock_cover"], bins=[0, 1, 3, np.inf], labels=["Low", "Medium", "High"],
                                     include_lowest=True)
    daily_units = df[df["is_completed"] == 1].groupby("product_id")["quantity"].sum() / 365
    inv["avg_daily_units_sold"] = inv["product_id"].map(daily_units).fillna(0)
    inv["days_of_supply"] = inv["stock_on_hand"] / inv["avg_daily_units_sold"].replace(0, np.nan)
    return inv
