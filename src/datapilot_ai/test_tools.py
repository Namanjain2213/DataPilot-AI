
from datapilot_ai.tools import analytics_tools


def test_tools():
    print("\nDataPilot AI - Registered Tools")
    print("=" * 40)

    for analytics_tool in analytics_tools:
        print(f"Tool Name: {analytics_tool.name}")
        print(f"Description: {analytics_tool.description}")
        print("-" * 40)


if __name__ == "__main__":
    test_tools()
