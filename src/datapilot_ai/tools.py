
from langchain.tools import tool

from datapilot_ai.services.analytics_service import (
    get_total_revenue,
    get_top_products,
    get_category_revenue,
    get_customer_spending,
    get_monthly_sales,
)


@tool
def total_revenue_tool() -> str:
    """Get the total revenue generated from all order items."""
    revenue = get_total_revenue()
    return f"Total revenue is ₹{revenue:,.2f}"


@tool
def top_products_tool(limit: int = 5) -> str:
    """Get the top products ranked by revenue. Accepts the number of products to return."""
    df = get_top_products(limit)
    return df.to_string(index=False)


@tool
def category_revenue_tool() -> str:
    """Get total revenue grouped by product category."""
    df = get_category_revenue()
    return df.to_string(index=False)


@tool
def customer_spending_tool() -> str:
    """Get customer spending, excluding cancelled orders."""
    df = get_customer_spending()
    return df.to_string(index=False)


@tool
def monthly_sales_tool() -> str:
    """Get monthly sales revenue and total order counts, excluding cancelled orders."""
    df = get_monthly_sales()
    return df.to_string(index=False)


analytics_tools = [
    total_revenue_tool,
    top_products_tool,
    category_revenue_tool,
    customer_spending_tool,
    monthly_sales_tool,
]
