
import pandas as pd
from sqlalchemy import text

from datapilot_ai.database import engine


def get_total_revenue():
    """Calculate total revenue excluding cancelled orders."""

    query = text("""
        SELECT
            SUM(
                oi.quantity * oi.unit_price *
                (1 - oi.discount_pct / 100)
            ) AS total_revenue
        FROM order_items oi
        JOIN orders o
            ON oi.order_id = o.order_id
        WHERE o.status != 'Cancelled';
    """)

    with engine.connect() as connection:
        result = connection.execute(query)
        return float(result.scalar() or 0)


def get_top_products(limit=5):
    """Get top products ranked by revenue, excluding cancelled orders."""

    query = text("""
        SELECT
            p.product_name,
            SUM(
                oi.quantity * oi.unit_price *
                (1 - oi.discount_pct / 100)
            ) AS total_revenue
        FROM products p
        JOIN order_items oi
            ON p.product_id = oi.product_id
        JOIN orders o
            ON oi.order_id = o.order_id
        WHERE o.status != 'Cancelled'
        GROUP BY p.product_id, p.product_name
        ORDER BY total_revenue DESC
        LIMIT :limit;
    """)

    with engine.connect() as connection:
        return pd.read_sql(
            query,
            connection,
            params={"limit": limit}
        )


def get_category_revenue():
    """Calculate revenue by product category, excluding cancelled orders."""

    query = text("""
        SELECT
            p.category,
            SUM(
                oi.quantity * oi.unit_price *
                (1 - oi.discount_pct / 100)
            ) AS total_revenue
        FROM products p
        JOIN order_items oi
            ON p.product_id = oi.product_id
        JOIN orders o
            ON oi.order_id = o.order_id
        WHERE o.status != 'Cancelled'
        GROUP BY p.category
        ORDER BY total_revenue DESC;
    """)

    with engine.connect() as connection:
        return pd.read_sql(query, connection)


def get_customer_spending():
    """Get customer spending, excluding cancelled orders."""

    query = text("""
        SELECT
            c.customer_name,
            COUNT(DISTINCT o.order_id) AS total_orders,
            SUM(
                oi.quantity * oi.unit_price *
                (1 - oi.discount_pct / 100)
            ) AS total_spent
        FROM customers c
        JOIN orders o
            ON c.customer_id = o.customer_id
        JOIN order_items oi
            ON o.order_id = oi.order_id
        WHERE o.status != 'Cancelled'
        GROUP BY c.customer_id, c.customer_name
        ORDER BY total_spent DESC;
    """)

    with engine.connect() as connection:
        return pd.read_sql(query, connection)


def get_monthly_sales():
    """Get monthly sales, excluding cancelled orders."""

    query = text("""
        SELECT
            TO_CHAR(
                DATE_TRUNC('month', o.order_date),
                'YYYY-MM'
            ) AS sales_month,
            COUNT(DISTINCT o.order_id) AS total_orders,
            SUM(
                oi.quantity * oi.unit_price *
                (1 - oi.discount_pct / 100)
            ) AS monthly_revenue
        FROM orders o
        JOIN order_items oi
            ON o.order_id = oi.order_id
        WHERE o.status != 'Cancelled'
        GROUP BY DATE_TRUNC('month', o.order_date)
        ORDER BY DATE_TRUNC('month', o.order_date);
    """)

    with engine.connect() as connection:
        return pd.read_sql(query, connection)
