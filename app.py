
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

# ---------------- PAGE CONFIG ----------------
st.set_page_config(
    page_title="Executive Sales Dashboard",
    page_icon="📊",
    layout="wide"
)

# ---------------- THEME ----------------
st.markdown("""
<style>
    .main {background-color: #F7F8FA;}
    [data-testid="stMetric"] {
        background: white;
        padding: 18px;
        border-radius: 12px;
        border: 1px solid #E5E7EB;
    }
    h1, h2, h3 {color: #172B4D;}
</style>
""", unsafe_allow_html=True)

# ---------------- DATA ----------------
DATA_PATH = Path(__file__).parent / "data" / "cleaned_sales_data.csv"

@st.cache_data
def load_data():
    data = pd.read_csv(DATA_PATH)
    data["OrderDate"] = pd.to_datetime(data["OrderDate"])
    data["Order Month"] = pd.to_datetime(data["Order Month"])
    return data

df = load_data()

# ---------------- TITLE ----------------
st.title("📊 Executive Sales Dashboard")
st.caption("Interactive Business Intelligence | Sales Performance & Profitability")

# ---------------- SIDEBAR FILTERS ----------------
st.sidebar.header("Dashboard Filters")

min_date = df["OrderDate"].min().date()
max_date = df["OrderDate"].max().date()

date_range = st.sidebar.date_input(
    "Order Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

regions = sorted(df["Region"].dropna().unique())
selected_regions = st.sidebar.multiselect(
    "Region",
    regions,
    default=regions
)

channels = sorted(df["Sales Channel"].dropna().unique())
selected_channels = st.sidebar.multiselect(
    "Sales Channel",
    channels,
    default=channels
)

products = sorted(df["Product Name"].dropna().unique())
selected_products = st.sidebar.multiselect(
    "Product",
    products,
    default=products
)

# ---------------- FILTER DATA ----------------
if len(date_range) == 2:
    start_date, end_date = date_range
    filtered = df[
        (df["OrderDate"].dt.date >= start_date) &
        (df["OrderDate"].dt.date <= end_date)
    ]
else:
    filtered = df.copy()

filtered = filtered[
    filtered["Region"].isin(selected_regions) &
    filtered["Sales Channel"].isin(selected_channels) &
    filtered["Product Name"].isin(selected_products)
]

# ---------------- EMPTY STATE ----------------
if filtered.empty:
    st.warning("No data matches your selected filters. Please adjust your filters.")
    st.stop()

# ---------------- KPIs ----------------
total_sales = filtered["Net Sales"].sum()
total_profit = filtered["Gross Profit"].sum()
total_cost = filtered["Total Cost"].sum()
total_orders = filtered["OrderNumber"].nunique()
profit_margin = (total_profit / total_sales * 100) if total_sales else 0
loss_orders = (filtered["Gross Profit"] < 0).sum()

st.subheader("Key Performance Indicators")

c1, c2, c3, c4, c5 = st.columns(5)

c1.metric("Net Sales", f"${total_sales:,.0f}")
c2.metric("Gross Profit", f"${total_profit:,.0f}")
c3.metric("Profit Margin", f"{profit_margin:.2f}%")
c4.metric("Total Orders", f"{total_orders:,}")
c5.metric("Loss-Making Orders", f"{loss_orders:,}")

st.divider()

# ---------------- SALES TREND ----------------
st.subheader("Sales & Profit Trend")

monthly = (
    filtered.groupby("Order Month", as_index=False)
    .agg(
        Net_Sales=("Net Sales", "sum"),
        Gross_Profit=("Gross Profit", "sum")
    )
    .sort_values("Order Month")
)

fig_trend = go.Figure()
fig_trend.add_trace(go.Scatter(
    x=monthly["Order Month"],
    y=monthly["Net_Sales"],
    name="Net Sales",
    mode="lines+markers"
))
fig_trend.add_trace(go.Scatter(
    x=monthly["Order Month"],
    y=monthly["Gross_Profit"],
    name="Gross Profit",
    mode="lines+markers"
))
fig_trend.update_layout(
    template="plotly_white",
    xaxis_title="Month",
    yaxis_title="Amount ($)",
    hovermode="x unified"
)
st.plotly_chart(fig_trend, use_container_width=True)

# ---------------- REGION AND PRODUCT ----------------
col1, col2 = st.columns(2)

with col1:
    st.subheader("Sales by Region")
    region_sales = (
        filtered.groupby("Region", as_index=False)["Net Sales"]
        .sum()
        .sort_values("Net Sales", ascending=True)
    )
    fig_region = px.bar(
        region_sales,
        x="Net Sales",
        y="Region",
        orientation="h",
        template="plotly_white",
        color="Net Sales",
        color_continuous_scale="Blues"
    )
    st.plotly_chart(fig_region, use_container_width=True)

with col2:
    st.subheader("Sales by Product")
    product_sales = (
        filtered.groupby("Product Name", as_index=False)["Net Sales"]
        .sum()
        .sort_values("Net Sales", ascending=False)
    )
    fig_product = px.bar(
        product_sales.head(10),
        x="Net Sales",
        y="Product Name",
        orientation="h",
        template="plotly_white",
        color="Net Sales",
        color_continuous_scale="Teal"
    )
    fig_product.update_layout(yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(fig_product, use_container_width=True)

# ---------------- CHANNEL COMPARISON ----------------
st.subheader("Sales Channel Performance")

channel_data = (
    filtered.groupby("Sales Channel", as_index=False)
    .agg(
        Net_Sales=("Net Sales", "sum"),
        Gross_Profit=("Gross Profit", "sum"),
        Orders=("OrderNumber", "nunique")
    )
)

fig_channel = px.bar(
    channel_data,
    x="Sales Channel",
    y=["Net_Sales", "Gross_Profit"],
    barmode="group",
    template="plotly_white",
    title="Net Sales vs Gross Profit by Channel"
)
st.plotly_chart(fig_channel, use_container_width=True)

# ---------------- DISCOUNT ANALYSIS ----------------
st.subheader("Discount & Profitability Analysis")

discount_data = (
    filtered.groupby("Discount Applied", as_index=False)
    .agg(
        Orders=("OrderNumber", "count"),
        Loss_Orders=("Gross Profit", lambda x: (x < 0).sum()),
        Average_Profit=("Gross Profit", "mean")
    )
)

discount_data["Loss Rate (%)"] = (
    discount_data["Loss_Orders"] /
    discount_data["Orders"] * 100
)

fig_discount = px.bar(
    discount_data,
    x="Discount Applied",
    y="Loss Rate (%)",
    text="Loss Rate (%)",
    template="plotly_white",
    title="Loss-Making Order Rate by Discount Level"
)
fig_discount.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
st.plotly_chart(fig_discount, use_container_width=True)

# ---------------- AUTOMATED INSIGHT ----------------
st.subheader("Business Insights")

high_discount = discount_data[discount_data["Discount Applied"] >= 0.30]

if not high_discount.empty:
    high_discount_rate = (
        high_discount["Loss_Orders"].sum() /
        high_discount["Orders"].sum() * 100
    )
    st.warning(
        f"High discounts (30% or more) have a "
        f"{high_discount_rate:.2f}% loss-making order rate. "
        "Review discount policies to protect profitability."
    )
else:
    st.info("No high-discount orders are present in the selected data.")

st.write(
    f"The selected data contains {total_orders:,} orders, "
    f"with {loss_orders:,} loss-making orders."
)

# ---------------- DATA DOWNLOAD ----------------
st.subheader("Download Filtered Data")

csv = filtered.to_csv(index=False).encode("utf-8")

st.download_button(
    label="⬇️ Download Filtered Data as CSV",
    data=csv,
    file_name="filtered_sales_data.csv",
    mime="text/csv"
)

st.caption("Executive Sales Dashboard | Built with Streamlit and Plotly")
