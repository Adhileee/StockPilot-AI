import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import date, timedelta
from database import init_db, add_product, get_products, record_sale, get_sales, restock_product, get_product
from ai_engine import forecast_demand, inventory_insights, detect_sales_anomalies, abc_analysis

st.set_page_config(page_title="StockPilot AI", page_icon="📦", layout="wide")
init_db()

st.markdown("""
<style>
.block-container {padding-top: 1.7rem; max-width: 1500px;}
[data-testid="stMetric"] {background: #f5f7fb; padding: 14px; border-radius: 12px;}
.small-muted {color: #64748b; font-size: 0.9rem;}
</style>
""", unsafe_allow_html=True)

st.title("📦 StockPilot AI")
st.caption("Intelligent inventory management • Demand forecasting • Smart replenishment")

products = get_products()
sales = get_sales()
product_df = pd.DataFrame(products)
sales_df = pd.DataFrame(sales)

with st.sidebar:
    st.header("Navigation")
    page = st.radio("Open workspace", ["Overview", "Products", "Record a sale", "Restock", "AI Insights", "Reports"])
    st.divider()
    st.caption("StockPilot AI · Local-first demo")
    st.caption("Data is stored in a local SQLite database.")

if page == "Overview":
    st.subheader("Inventory overview")
    if product_df.empty:
        st.info("Your inventory is empty. Open Products to add your first items.")
    else:
        stock_value = (product_df["quantity"] * product_df["unit_cost"]).sum()
        low_stock = int((product_df["quantity"] <= product_df["reorder_level"]).sum())
        total_units = int(product_df["quantity"].sum())
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Products", len(product_df))
        c2.metric("Units in stock", f"{total_units:,}")
        c3.metric("Stock value", f"₹{stock_value:,.2f}")
        c4.metric("Low-stock items", low_stock)

        left, right = st.columns([1.3, 1])
        with left:
            st.markdown("#### Stock by product")
            chart = product_df.sort_values("quantity", ascending=False).head(12)
            st.plotly_chart(px.bar(chart, x="name", y="quantity", color="category", title="Current units"), use_container_width=True)
        with right:
            st.markdown("#### Reorder watchlist")
            watch = product_df[product_df["quantity"] <= product_df["reorder_level"]]
            if watch.empty:
                st.success("No products are currently below their reorder level.")
            else:
                st.dataframe(watch[["sku", "name", "quantity", "reorder_level", "supplier"]], hide_index=True, use_container_width=True)

    st.markdown("#### Recent sales")
    if sales_df.empty:
        st.caption("No sales recorded yet.")
    else:
        st.dataframe(sales_df.head(8), hide_index=True, use_container_width=True)

elif page == "Products":
    st.subheader("Product catalogue")
    with st.expander("➕ Add a product", expanded=not bool(products)):
        with st.form("add_product_form", clear_on_submit=True):
            a, b, c = st.columns(3)
            sku = a.text_input("SKU", placeholder="e.g. TOY-001")
            name = b.text_input("Product name")
            category = c.text_input("Category", placeholder="e.g. Toys")
            d, e, f = st.columns(3)
            quantity = d.number_input("Opening quantity", min_value=0, step=1)
            reorder = e.number_input("Reorder level", min_value=0, step=1, value=5)
            cost = f.number_input("Unit cost (₹)", min_value=0.0, step=10.0)
            supplier = st.text_input("Supplier")
            submitted = st.form_submit_button("Save product", type="primary")
            if submitted:
                if not sku.strip() or not name.strip():
                    st.error("SKU and product name are required.")
                else:
                    try:
                        add_product(sku.strip(), name.strip(), category.strip(), int(quantity), int(reorder), float(cost), supplier.strip())
                        st.success("Product added.")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Could not add product: {exc}")
    if products:
        st.dataframe(product_df, hide_index=True, use_container_width=True)
        csv = product_df.to_csv(index=False).encode("utf-8")
        st.download_button("⬇️ Download product catalogue CSV", csv, "products.csv", "text/csv")

elif page == "Record a sale":
    st.subheader("Record a sale")
    if not products:
        st.warning("Add a product before recording a sale.")
    else:
        names = {f'{p["sku"]} — {p["name"]} (stock: {p["quantity"]})': p for p in products}
        with st.form("sale_form"):
            selected = st.selectbox("Product", list(names))
            qty = st.number_input("Quantity sold", min_value=1, step=1)
            unit_price = st.number_input("Selling price per unit (₹)", min_value=0.0, step=10.0)
            sold_on = st.date_input("Sale date", value=date.today())
            submit = st.form_submit_button("Record sale", type="primary")
            if submit:
                p = names[selected]
                if qty > p["quantity"]:
                    st.error("Not enough stock available.")
                else:
                    try:
                        record_sale(p["id"], int(qty), float(unit_price), sold_on.isoformat())
                        st.success("Sale recorded and stock updated.")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))

elif page == "Restock":
    st.subheader("Receive new stock")
    if not products:
        st.info("Add products first.")
    else:
        names = {f'{p["sku"]} — {p["name"]} (stock: {p["quantity"]})': p for p in products}
        with st.form("restock_form"):
            selected = st.selectbox("Product", list(names))
            qty = st.number_input("Quantity received", min_value=1, step=1)
            note = st.text_input("Reference / note", placeholder="Invoice number or supplier note")
            submit = st.form_submit_button("Update stock", type="primary")
            if submit:
                restock_product(names[selected]["id"], int(qty))
                st.success(f"Stock updated. {note}")
                st.rerun()

elif page == "AI Insights":
    st.subheader("🧠 AI-powered inventory intelligence")
    st.caption("These explainable models run locally using your sales history. Forecast quality improves as you record more sales.")
    if not products:
        st.info("Add products and record sales to generate insights.")
    else:
        insights = inventory_insights(products, sales)
        for item in insights:
            if item["level"] == "critical":
                st.error(item["message"])
            elif item["level"] == "warning":
                st.warning(item["message"])
            else:
                st.info(item["message"])

        st.markdown("#### Demand forecast and smart reorder")
        forecast_rows = []
        for p in products:
            result = forecast_demand(p["id"], sales, p["quantity"], p["reorder_level"])
            forecast_rows.append({
                "SKU": p["sku"], "Product": p["name"],
                "Avg. daily demand": result["daily_demand"],
                "Forecast (next 30 days)": result["forecast_30d"],
                "Suggested reorder": result["suggested_reorder"],
                "Forecast confidence": result["confidence"]
            })
        st.dataframe(pd.DataFrame(forecast_rows), hide_index=True, use_container_width=True)

        st.markdown("#### Unusual sales activity")
        anomalies = detect_sales_anomalies(sales)
        if anomalies.empty:
            st.success("No unusual sales spikes detected in the available history.")
        else:
            st.dataframe(anomalies, hide_index=True, use_container_width=True)

        st.markdown("#### ABC product classification")
        abc = abc_analysis(products, sales)
        if abc.empty:
            st.caption("Record sales to calculate ABC classes.")
        else:
            st.dataframe(abc, hide_index=True, use_container_width=True)

elif page == "Reports":
    st.subheader("Sales reports")
    if sales_df.empty:
        st.info("No sales data yet. Record sales to build reports.")
    else:
        sales_df["date"] = pd.to_datetime(sales_df["date"])
        daily = sales_df.groupby("date", as_index=False).agg(revenue=("revenue", "sum"), units=("quantity", "sum"))
        a, b = st.columns(2)
        a.metric("Total revenue", f'₹{sales_df["revenue"].sum():,.2f}')
        b.metric("Units sold", f'{int(sales_df["quantity"].sum()):,}')
        st.plotly_chart(px.line(daily, x="date", y="revenue", markers=True, title="Daily revenue"), use_container_width=True)
        st.plotly_chart(px.bar(daily, x="date", y="units", title="Daily units sold"), use_container_width=True)
        st.download_button("⬇️ Download sales CSV", sales_df.to_csv(index=False).encode("utf-8"), "sales.csv", "text/csv")
