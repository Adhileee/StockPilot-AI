"""Explainable, local-first inventory intelligence (no API key required)."""

from collections import defaultdict
from datetime import date, timedelta
import math
import pandas as pd


def _sales_by_product(sales):
    grouped = defaultdict(list)
    for sale in sales:
        grouped[sale["product_id"]].append(sale)
    return grouped


def forecast_demand(product_id, sales, current_stock, reorder_level):
    """Estimate next-30-day demand using recency-weighted daily sales.

    This is a lightweight baseline forecast, not a trained deep-learning model.
    """
    rows = _sales_by_product(sales).get(product_id, [])
    if not rows:
        return {"daily_demand": 0.0, "forecast_30d": 0, "suggested_reorder": 0, "confidence": "Low — no sales history"}

    by_day = defaultdict(int)
    for row in rows:
        by_day[row["date"]] += int(row["quantity"])

    end = max(date.fromisoformat(d) for d in by_day)
    start = end - timedelta(days=29)
    recent = []
    for offset in range(30):
        day = (start + timedelta(days=offset)).isoformat()
        recent.append(by_day.get(day, 0))

    # Recent 30 days receive more weight than older observations.
    recent_demand = sum(recent[-14:]) / 14
    older_demand = sum(recent[:14]) / 14
    daily = (recent_demand * 0.65) + (older_demand * 0.35)
    forecast = max(0, math.ceil(daily * 30))
    safety_stock = max(reorder_level, math.ceil(daily * 7))
    target_stock = forecast + safety_stock
    suggested = max(0, target_stock - int(current_stock))

    active_days = sum(1 for value in recent if value > 0)
    confidence = "Medium" if len(rows) >= 10 and active_days >= 5 else "Low — collect more sales"
    return {
        "daily_demand": round(daily, 2),
        "forecast_30d": forecast,
        "suggested_reorder": suggested,
        "confidence": confidence,
    }


def inventory_insights(products, sales):
    insights = []
    for p in products:
        if p["quantity"] <= p["reorder_level"]:
            insights.append({
                "level": "critical",
                "message": f'{p["name"]} ({p["sku"]}) has {p["quantity"]} units left; reorder level is {p["reorder_level"]}.'
            })
        elif p["quantity"] <= max(p["reorder_level"] * 1.5, p["reorder_level"] + 2):
            insights.append({
                "level": "warning",
                "message": f'{p["name"]} is approaching its reorder level ({p["quantity"]} units remaining).'
            })

    if not insights:
        insights.append({"level": "info", "message": "Stock levels look healthy against the reorder thresholds currently configured."})

    if not sales:
        insights.append({"level": "info", "message": "Record sales over time to unlock demand forecasting and sales anomaly analysis."})
    return insights


def detect_sales_anomalies(sales):
    """Flag unusually large single transactions using an IQR rule."""
    if len(sales) < 5:
        return pd.DataFrame()
    df = pd.DataFrame(sales)
    q1 = df["quantity"].quantile(0.25)
    q3 = df["quantity"].quantile(0.75)
    iqr = q3 - q1
    threshold = q3 + 1.5 * iqr
    flagged = df[df["quantity"] > threshold].copy()
    if flagged.empty:
        return flagged
    flagged["reason"] = f"Quantity exceeds the IQR outlier threshold ({threshold:.1f})"
    return flagged[["date", "sku", "product", "quantity", "revenue", "reason"]]


def abc_analysis(products, sales):
    """Classify products A/B/C by cumulative recorded sales revenue."""
    if not sales:
        return pd.DataFrame()
    sales_df = pd.DataFrame(sales)
    revenue = sales_df.groupby(["sku", "product"], as_index=False)["revenue"].sum()
    revenue = revenue.sort_values("revenue", ascending=False)
    total = revenue["revenue"].sum()
    if total <= 0:
        return pd.DataFrame()
    revenue["cumulative_share"] = revenue["revenue"].cumsum() / total
    revenue["class"] = revenue["cumulative_share"].apply(lambda x: "A" if x <= 0.80 else ("B" if x <= 0.95 else "C"))
    revenue["cumulative_share"] = (revenue["cumulative_share"] * 100).round(1).astype(str) + "%"
    return revenue
