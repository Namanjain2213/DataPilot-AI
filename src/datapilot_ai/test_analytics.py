
import asyncio
import json
import math

from datapilot_ai.services.analytics_service import (
    get_total_revenue,
    get_business_summary,
    get_top_products,
    get_category_revenue,
    get_monthly_sales,
    get_customer_spending,
    get_sales_report
)

from datapilot_ai.mcp_adapter import (
    get_mcp_client,
    get_mcp_tools
)


def assert_close(actual, expected):

    assert math.isclose(
        float(actual),
        float(expected),
        rel_tol=0,
        abs_tol=0.02
    ), f"Expected {expected}, received {actual}"


def run_test(name, function):

    try:
        function()
        print(f"[PASS] {name}")
        return True

    except Exception as error:
        print(f"[FAIL] {name}")
        print(f"       {error}")
        return False


# ==========================================
# SQL TESTS
# ==========================================

def test_total_revenue():

    assert_close(
        get_total_revenue(),
        311150
    )


def test_business_summary():

    summary = get_business_summary(
        top_n=2
    ).iloc[0]

    assert_close(
        summary["total_revenue"],
        311150
    )

    assert summary["total_orders"] == 9

    assert_close(
        summary["average_order_value"],
        34572.22
    )

    assert_close(
        summary["top_products_revenue"],
        205550
    )

    assert_close(
        summary["top_products_contribution_pct"],
        66.06
    )


def test_top_products():

    products = get_top_products(3)

    assert len(products) == 3

    assert products.iloc[0]["product_name"] == "Laptop"

    assert_close(
        products.iloc[0]["total_revenue"],
        121550
    )

    assert_close(
        products.iloc[0]["revenue_contribution_pct"],
        39.06
    )


def test_category_revenue():

    categories = get_category_revenue()

    electronics = categories[
        categories["category"] == "Electronics"
    ].iloc[0]

    assert_close(
        electronics["total_revenue"],
        240350
    )

    assert_close(
        electronics["revenue_contribution_pct"],
        77.25
    )

    assert_close(
        categories["total_revenue"].sum(),
        311150
    )

    assert math.isclose(
        categories["revenue_contribution_pct"].sum(),
        100,
        abs_tol=0.05
    )


def test_monthly_sales():

    monthly = get_monthly_sales()

    december = monthly[
        monthly["sales_month"] == "2026-12"
    ].iloc[0]

    assert_close(
        december["monthly_revenue"],
        218300
    )

    assert december["total_orders"] == 7

    assert_close(
        december["revenue_growth_pct"],
        135.11
    )

    assert_close(
        december["order_growth_pct"],
        250
    )

    assert_close(
        monthly["monthly_revenue"].sum(),
        311150
    )


def test_customer_spending():

    customers = get_customer_spending()

    assert customers.iloc[0]["customer_name"] == (
        "Arjun Mehta"
    )

    assert_close(
        customers.iloc[0]["total_spent"],
        65300
    )

    assert_close(
        customers["total_spent"].sum(),
        311150
    )


def test_sales_report():

    report = get_sales_report(limit=3)

    expected_keys = {
        "summary",
        "top_products",
        "categories",
        "monthly_sales",
        "customers",
        "currency",
        "requested_product_limit",
        "reporting_note"
    }

    assert expected_keys.issubset(report.keys())

    assert len(report["top_products"]) == 3

    assert_close(
        report["summary"].iloc[0]["total_revenue"],
        311150
    )


def test_invalid_limit():

    try:
        get_top_products(100)

    except ValueError:
        return

    raise AssertionError(
        "Invalid limit was not rejected."
    )


# ==========================================
# MCP TESTS
# ==========================================

async def test_mcp_integration():

    print("\n========== MCP INTEGRATION ==========")

    async with get_mcp_client() as client:

        tools = await get_mcp_tools(client)

        tool_map = {
            tool.name: tool
            for tool in tools
        }

        assert len(tools) == 8

        print("[PASS] All 8 MCP tools discovered")

        summary_result = await tool_map[
            "get_business_summary_tool"
        ].ainvoke({"top_n": 2})

        summary = json.loads(summary_result)

        assert_close(
            summary["summary"][
                "top_products_contribution_pct"
            ],
            66.06
        )

        print("[PASS] Business summary MCP tool")

        report_result = await tool_map[
            "get_sales_report_tool"
        ].ainvoke({"limit": 3})

        report = json.loads(report_result)

        assert len(report["top_products"]) == 3

        assert_close(
            report["summary"]["total_revenue"],
            311150
        )

        print("[PASS] Comprehensive sales report MCP tool")

        print("\nMCP integration tests passed.")


# ==========================================
# MAIN
# ==========================================

async def main():

    print("\n========== SQL ANALYTICS TESTS ==========")

    tests = [
        ("Total revenue", test_total_revenue),
        ("Business summary", test_business_summary),
        ("Top products", test_top_products),
        ("Category revenue", test_category_revenue),
        ("Monthly sales and growth", test_monthly_sales),
        ("Customer spending", test_customer_spending),
        ("Comprehensive sales report", test_sales_report),
        ("Invalid product limit", test_invalid_limit)
    ]

    passed = 0

    for name, function in tests:

        if run_test(name, function):
            passed += 1

    print("\n========== SQL TEST SUMMARY ==========")
    print(f"Total tests: {len(tests)}")
    print(f"Passed: {passed}")
    print(f"Failed: {len(tests) - passed}")

    if passed != len(tests):

        raise SystemExit(
            "SQL tests failed. Review the results."
        )

    await test_mcp_integration()

    print("\nALL ANALYTICS TESTS PASSED!")


if __name__ == "__main__":

    asyncio.run(main())
