
import pandas as pd

import plotly.express as px
import plotly.graph_objects as go

from plotly.subplots import make_subplots


# ==========================================
# CHART CONFIGURATION
# ==========================================

TEMPLATE = "plotly_white"

COLORS = [
    "#2563EB",
    "#14B8A6",
    "#F59E0B",
    "#8B5CF6",
    "#EC4899",
    "#64748B"
]


def apply_layout(fig, title):

    fig.update_layout(
        title=title,
        template=TEMPLATE,
        font=dict(
            family="Arial",
            size=13
        ),
        margin=dict(
            l=50,
            r=30,
            t=70,
            b=50
        ),
        hoverlabel=dict(
            font_size=13
        )
    )

    return fig


# ==========================================
# KPI CARDS
# ==========================================

def create_kpi_cards(summary: pd.DataFrame):

    row = summary.iloc[0]

    fig = make_subplots(
        rows=1,
        cols=3,
        specs=[[
            {"type": "indicator"},
            {"type": "indicator"},
            {"type": "indicator"}
        ]]
    )

    metrics = [
        (
            "Total Revenue",
            row["total_revenue"],
            "₹",
            ",.2f"
        ),
        (
            "Total Orders",
            row["total_orders"],
            "",
            ",.0f"
        ),
        (
            "Average Order Value",
            row["average_order_value"],
            "₹",
            ",.2f"
        )
    ]

    for index, metric in enumerate(metrics, start=1):

        title, value, prefix, value_format = metric

        if pd.isna(value):

            fig.add_trace(
                go.Indicator(
                    mode="number",
                    value=0,
                    number=dict(
                        prefix="N/A",
                        valueformat=".0f",
                        font=dict(color="rgba(0,0,0,0)")
                    ),
                    title=dict(
                        text=f"{title}<br>Not available"
                    )
                ),
                row=1,
                col=index
            )

        else:

            fig.add_trace(
                go.Indicator(
                    mode="number",
                    value=float(value),
                    number=dict(
                        prefix=prefix,
                        valueformat=value_format,
                        font=dict(
                            size=30,
                            color="#2563EB"
                        )
                    ),
                    title=dict(
                        text=title
                    )
                ),
                row=1,
                col=index
            )

    fig.update_layout(
        height=240,
        template=TEMPLATE,
        margin=dict(
            l=25,
            r=25,
            t=50,
            b=25
        )
    )

    return fig


# ==========================================
# TOP PRODUCTS BAR CHART
# ==========================================

def create_top_products_chart(df: pd.DataFrame):

    data = df.sort_values(
        "total_revenue",
        ascending=True
    )

    fig = px.bar(
        data,
        x="total_revenue",
        y="product_name",
        orientation="h",
        text="total_revenue",
        color_discrete_sequence=[
            COLORS[0]
        ],
        custom_data=[
            "revenue_contribution_pct"
        ],
        labels={
            "total_revenue": "Revenue (₹)",
            "product_name": "Product"
        }
    )

    fig.update_traces(
        texttemplate="₹%{x:,.0f}",
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "<b>%{y}</b><br>"
            "Revenue: ₹%{x:,.2f}<br>"
            "Contribution: %{customdata[0]:.2f}%"
            "<extra></extra>"
        )
    )

    fig.update_xaxes(
        tickprefix="₹",
        tickformat=",.0f"
    )

    fig.update_yaxes(
        categoryorder="total ascending"
    )

    return apply_layout(
        fig,
        "Top Products by Revenue"
    )


# ==========================================
# CATEGORY DONUT CHART
# ==========================================

def create_category_chart(df: pd.DataFrame):

    fig = px.pie(
        df,
        names="category",
        values="total_revenue",
        hole=0.55,
        color_discrete_sequence=COLORS,
        custom_data=[
            "revenue_contribution_pct"
        ]
    )

    fig.update_traces(
        textposition="inside",
        textinfo="percent+label",
        hovertemplate=(
            "<b>%{label}</b><br>"
            "Revenue: ₹%{value:,.2f}<br>"
            "Contribution: %{customdata[0]:.2f}%"
            "<extra></extra>"
        )
    )

    return apply_layout(
        fig,
        "Revenue Contribution by Category"
    )


# ==========================================
# MONTHLY REVENUE TREND
# ==========================================

def create_monthly_revenue_chart(df: pd.DataFrame):

    data = df.sort_values("sales_month")

    fig = px.line(
        data,
        x="sales_month",
        y="monthly_revenue",
        markers=True,
        color_discrete_sequence=[
            COLORS[0]
        ],
        custom_data=[
            "total_orders",
            "revenue_growth_pct",
            "period_status"
        ],
        labels={
            "sales_month": "Month",
            "monthly_revenue": "Revenue (₹)"
        }
    )

    fig.update_traces(
        line=dict(width=3),
        marker=dict(size=9),
        hovertemplate=(
            "<b>%{x}</b><br>"
            "Revenue: ₹%{y:,.2f}<br>"
            "Orders: %{customdata[0]}<br>"
            "Revenue growth: %{customdata[1]}%<br>"
            "Period: %{customdata[2]}"
            "<extra></extra>"
        )
    )

    fig.update_yaxes(
        tickprefix="₹",
        tickformat=",.0f"
    )

    fig.update_xaxes(
        type="category"
    )

    fig = apply_layout(
        fig,
        "Monthly Revenue Trend"
    )

    fig.add_annotation(
        text="Monthly data completeness is unverified.",
        xref="paper",
        yref="paper",
        x=0,
        y=-0.22,
        showarrow=False,
        font=dict(
            size=11,
            color="#64748B"
        )
    )

    fig.update_layout(
        margin=dict(b=100)
    )

    return fig


# ==========================================
# MONTHLY ORDER COUNT
# ==========================================

def create_monthly_orders_chart(df: pd.DataFrame):

    data = df.sort_values("sales_month")

    fig = px.bar(
        data,
        x="sales_month",
        y="total_orders",
        text="total_orders",
        color_discrete_sequence=[
            COLORS[1]
        ],
        labels={
            "sales_month": "Month",
            "total_orders": "Orders"
        }
    )

    fig.update_traces(
        textposition="outside",
        hovertemplate=(
            "<b>%{x}</b><br>"
            "Orders: %{y}"
            "<extra></extra>"
        )
    )

    fig.update_yaxes(
        rangemode="tozero",
        dtick=1
    )

    return apply_layout(
        fig,
        "Monthly Order Volume"
    )


# ==========================================
# MONTHLY GROWTH CHART
# ==========================================

def create_monthly_growth_chart(df: pd.DataFrame):

    data = df.sort_values("sales_month")

    fig = go.Figure()

    fig.add_trace(
        go.Bar(
            x=data["sales_month"],
            y=data["revenue_growth_pct"],
            name="Revenue Growth",
            marker_color=COLORS[0],
            hovertemplate=(
                "%{x}<br>"
                "Revenue growth: %{y:.2f}%"
                "<extra></extra>"
            )
        )
    )

    fig.add_trace(
        go.Bar(
            x=data["sales_month"],
            y=data["order_growth_pct"],
            name="Order Growth",
            marker_color=COLORS[1],
            hovertemplate=(
                "%{x}<br>"
                "Order growth: %{y:.2f}%"
                "<extra></extra>"
            )
        )
    )

    fig.update_layout(
        barmode="group",
        yaxis_title="Growth (%)",
        xaxis_title="Month"
    )

    fig.update_yaxes(
        ticksuffix="%"
    )

    fig.add_annotation(
        text=(
            "Missing growth values are undefined. "
            "Monthly data completeness is unverified."
        ),
        xref="paper",
        yref="paper",
        x=0,
        y=-0.25,
        showarrow=False,
        font=dict(size=11)
    )

    fig = apply_layout(
        fig,
        "Month-over-Month Growth"
    )

    fig.update_layout(
        margin=dict(b=110)
    )

    return fig


# ==========================================
# CUSTOMER SPENDING CHART
# ==========================================

def create_customer_spending_chart(
    df: pd.DataFrame,
    limit=5
):

    data = (
        df.nlargest(limit, "total_spent")
        .sort_values("total_spent")
    )

    fig = px.bar(
        data,
        x="total_spent",
        y="customer_name",
        orientation="h",
        text="total_spent",
        color_discrete_sequence=[
            COLORS[3]
        ],
        labels={
            "total_spent": "Total Spending (₹)",
            "customer_name": "Customer"
        }
    )

    fig.update_traces(
        texttemplate="₹%{x:,.0f}",
        textposition="outside",
        cliponaxis=False
    )

    fig.update_xaxes(
        tickprefix="₹",
        tickformat=",.0f"
    )

    return apply_layout(
        fig,
        "Top Customers by Spending"
    )


# ==========================================
# CREATE ALL DASHBOARD CHARTS
# ==========================================

def create_dashboard_charts(report: dict):

    return {
        "kpi_cards": create_kpi_cards(
            report["summary"]
        ),

        "top_products": create_top_products_chart(
            report["top_products"]
        ),

        "category_revenue": create_category_chart(
            report["categories"]
        ),

        "monthly_revenue": create_monthly_revenue_chart(
            report["monthly_sales"]
        ),

        "monthly_orders": create_monthly_orders_chart(
            report["monthly_sales"]
        ),

        "monthly_growth": create_monthly_growth_chart(
            report["monthly_sales"]
        ),

        "customer_spending": create_customer_spending_chart(
            report["customers"]
        )
    }
