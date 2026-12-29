
from datapilot_ai.services.analytics_service import (
    get_total_revenue,
    get_top_products,
    get_category_revenue,
    get_customer_spending,
    get_monthly_sales,
)


def test_analytics_service():
    print("\n========== DATAPILOT ANALYTICS ==========")

    print("\n1. TOTAL REVENUE")
    print(f"Total Revenue: ₹{get_total_revenue():,.2f}")

    print("\n2. TOP 5 PRODUCTS")
    print(get_top_products())

    print("\n3. REVENUE BY CATEGORY")
    print(get_category_revenue())

    print("\n4. CUSTOMER SPENDING")
    print(get_customer_spending())

    print("\n5. MONTHLY SALES")
    print(get_monthly_sales())

    print("\n========== TEST COMPLETED ==========")


if __name__ == "__main__":
    test_analytics_service()
