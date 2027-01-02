
import pandas as pd

from sqlalchemy import text

from datapilot_ai.database import engine


# ==========================================
# COMMON SQL
# ==========================================

SALES_CTE = """
WITH sales AS (
    SELECT
        o.order_id,
        o.customer_id,
        o.order_date,
        p.product_id,
        p.product_name,
        p.category,
        (
            oi.quantity * oi.unit_price *
            (1 - oi.discount_pct / 100.0)
        )::numeric AS revenue
    FROM order_items oi
    JOIN orders o
        ON oi.order_id = o.order_id
    JOIN products p
        ON oi.product_id = p.product_id
    WHERE o.status != 'Cancelled'
)
"""


def execute_query(query, params=None, connection=None):

    if connection is not None:
        return pd.read_sql(
            text(query),
            connection,
            params=params
        )

    with engine.connect() as conn:
        return pd.read_sql(
            text(query),
            conn,
            params=params
        )


def validate_limit(limit):

    if type(limit) is not int or not 1 <= limit <= 50:
        raise ValueError(
            "Limit must be an integer between 1 and 50."
        )


# ==========================================
# TOTAL REVENUE
# ==========================================

def get_total_revenue(connection=None):
    """Calculate total revenue excluding cancelled orders."""

    query = SALES_CTE + """
        SELECT
            COALESCE(SUM(revenue), 0) AS total_revenue
        FROM sales;
    """

    df = execute_query(
        query,
        connection=connection
    )

    return float(df.iloc[0]["total_revenue"])


# ==========================================
# BUSINESS SUMMARY
# ==========================================

def get_business_summary(top_n=2, connection=None):
    """
    Calculate revenue, order count, AOV and
    combined top-N product revenue contribution.
    """

    validate_limit(top_n)

    query = SALES_CTE + """
        , product_revenue AS (
            SELECT
                product_id,
                product_name,
                SUM(revenue) AS total_revenue
            FROM sales
            GROUP BY product_id, product_name
        ),
        ranked_products AS (
            SELECT
                product_id,
                product_name,
                total_revenue
            FROM product_revenue
            ORDER BY total_revenue DESC, product_id
            LIMIT :top_n
        ),
        business_totals AS (
            SELECT
                COALESCE(SUM(revenue), 0) AS total_revenue,
                COUNT(DISTINCT order_id) AS total_orders,
                COUNT(DISTINCT customer_id) AS total_customers,
                COUNT(DISTINCT product_id) AS products_sold
            FROM sales
        ),
        top_product_totals AS (
            SELECT
                COALESCE(SUM(total_revenue), 0)
                    AS top_products_revenue,
                COUNT(*) AS top_products_count
            FROM ranked_products
        )
        SELECT
            ROUND(b.total_revenue, 2) AS total_revenue,

            b.total_orders,

            b.total_customers,

            b.products_sold,

            ROUND(
                b.total_revenue /
                NULLIF(b.total_orders, 0),
                2
            ) AS average_order_value,

            t.top_products_count,

            ROUND(
                t.top_products_revenue,
                2
            ) AS top_products_revenue,

            ROUND(
                t.top_products_revenue * 100.0 /
                NULLIF(b.total_revenue, 0),
                2
            ) AS top_products_contribution_pct

        FROM business_totals b
        CROSS JOIN top_product_totals t;
    """

    return execute_query(
        query,
        params={"top_n": top_n},
        connection=connection
    )


# ==========================================
# TOP PRODUCTS
# ==========================================

def get_top_products(limit=5, connection=None):
    """Get top products with overall revenue contribution."""

    validate_limit(limit)

    query = SALES_CTE + """
        , product_revenue AS (
            SELECT
                product_id,
                product_name,
                SUM(revenue) AS total_revenue
            FROM sales
            GROUP BY product_id, product_name
        )
        SELECT
            product_name,

            ROUND(total_revenue, 2) AS total_revenue,

            ROUND(
                total_revenue * 100.0 /
                NULLIF(
                    SUM(total_revenue) OVER (),
                    0
                ),
                2
            ) AS revenue_contribution_pct

        FROM product_revenue
        ORDER BY total_revenue DESC, product_id
        LIMIT :limit;
    """

    return execute_query(
        query,
        params={"limit": limit},
        connection=connection
    )


# ==========================================
# CATEGORY REVENUE
# ==========================================

def get_category_revenue(connection=None):
    """Calculate category revenue and contribution."""

    query = SALES_CTE + """
        , category_revenue AS (
            SELECT
                category,
                SUM(revenue) AS total_revenue
            FROM sales
            GROUP BY category
        )
        SELECT
            category,

            ROUND(total_revenue, 2) AS total_revenue,

            ROUND(
                total_revenue * 100.0 /
                NULLIF(
                    SUM(total_revenue) OVER (),
                    0
                ),
                2
            ) AS revenue_contribution_pct

        FROM category_revenue
        ORDER BY total_revenue DESC, category;
    """

    return execute_query(
        query,
        connection=connection
    )


# ==========================================
# CUSTOMER SPENDING
# ==========================================

def get_customer_spending(connection=None):
    """Get customer spending and average order value."""

    query = SALES_CTE + """
        SELECT
            c.customer_name,

            COUNT(DISTINCT s.order_id) AS total_orders,

            ROUND(
                SUM(s.revenue),
                2
            ) AS total_spent,

            ROUND(
                SUM(s.revenue) /
                NULLIF(COUNT(DISTINCT s.order_id), 0),
                2
            ) AS average_order_value

        FROM sales s
        JOIN customers c
            ON s.customer_id = c.customer_id

        GROUP BY c.customer_id, c.customer_name
        ORDER BY total_spent DESC, c.customer_id;
    """

    return execute_query(
        query,
        connection=connection
    )


# ==========================================
# MONTHLY SALES AND GROWTH
# ==========================================

def get_monthly_sales(connection=None):
    """
    Calculate monthly revenue, orders, AOV,
    month-over-month revenue and order growth.
    """

    query = SALES_CTE + """
        , monthly_sales AS (
            SELECT
                DATE_TRUNC(
                    'month',
                    order_date
                )::date AS month_start,

                COUNT(DISTINCT order_id) AS total_orders,

                SUM(revenue) AS monthly_revenue

            FROM sales
            GROUP BY DATE_TRUNC('month', order_date)
        ),
        month_bounds AS (
            SELECT
                MIN(month_start) AS first_month,
                MAX(month_start) AS last_month
            FROM monthly_sales
        ),
        calendar_months AS (
            SELECT
                GENERATE_SERIES(
                    first_month::timestamp,
                    last_month::timestamp,
                    INTERVAL '1 month'
                )::date AS month_start
            FROM month_bounds
        ),
        complete_series AS (
            SELECT
                c.month_start,

                COALESCE(
                    m.total_orders, 0
                ) AS total_orders,

                COALESCE(
                    m.monthly_revenue, 0
                ) AS monthly_revenue

            FROM calendar_months c
            LEFT JOIN monthly_sales m
                ON c.month_start = m.month_start
        ),
        monthly_comparison AS (
            SELECT
                month_start,
                total_orders,
                monthly_revenue,

                LAG(monthly_revenue) OVER (
                    ORDER BY month_start
                ) AS previous_month_revenue,

                LAG(total_orders) OVER (
                    ORDER BY month_start
                ) AS previous_month_orders

            FROM complete_series
        )
        SELECT
            TO_CHAR(
                month_start,
                'YYYY-MM'
            ) AS sales_month,

            total_orders,

            ROUND(
                monthly_revenue,
                2
            ) AS monthly_revenue,

            ROUND(
                monthly_revenue /
                NULLIF(total_orders, 0),
                2
            ) AS average_order_value,

            ROUND(
                previous_month_revenue,
                2
            ) AS previous_month_revenue,

            previous_month_orders,

            ROUND(
                (
                    monthly_revenue -
                    previous_month_revenue
                ) * 100.0 /
                NULLIF(previous_month_revenue, 0),
                2
            ) AS revenue_growth_pct,

            ROUND(
                (
                    total_orders -
                    previous_month_orders
                ) * 100.0 /
                NULLIF(previous_month_orders, 0),
                2
            ) AS order_growth_pct,

            CASE
                WHEN month_start =
                    DATE_TRUNC(
                        'month',
                        CURRENT_DATE
                    )::date
                THEN 'In progress'

                WHEN month_start >
                    DATE_TRUNC(
                        'month',
                        CURRENT_DATE
                    )::date
                THEN 'Future period'

                ELSE 'Ended - data completeness unverified'
            END AS period_status

        FROM monthly_comparison
        ORDER BY month_start;
    """

    return execute_query(
        query,
        connection=connection
    )


# ==========================================
# COMPREHENSIVE SALES REPORT
# ==========================================

def get_sales_report(limit=5):
    """
    Retrieve all business analytics using
    one consistent database snapshot.
    """

    validate_limit(limit)

    with engine.connect() as connection:

        connection = connection.execution_options(
            isolation_level="REPEATABLE READ"
        )

        with connection.begin():

            summary = get_business_summary(
                top_n=limit,
                connection=connection
            )

            top_products = get_top_products(
                limit=limit,
                connection=connection
            )

            categories = get_category_revenue(
                connection=connection
            )

            monthly_sales = get_monthly_sales(
                connection=connection
            )

            customers = get_customer_spending(
                connection=connection
            )

    return {
        "summary": summary,
        "top_products": top_products,
        "categories": categories,
        "monthly_sales": monthly_sales,
        "customers": customers,
        "currency": "INR",
        "requested_product_limit": limit,
        "reporting_note": (
            "Cancelled orders are excluded. "
            "Revenue includes all other order statuses. "
            "Monthly data completeness has not been verified. "
            "Missing months within the observed range "
            "are represented as zero recorded sales."
        )
    }
