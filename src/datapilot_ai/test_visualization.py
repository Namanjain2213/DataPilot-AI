
import webbrowser

from pathlib import Path

from html import escape

import plotly.graph_objects as go

from datapilot_ai.services.analytics_service import (
    get_sales_report
)

from datapilot_ai.services.visualization_service import (
    create_dashboard_charts
)


def main():

    print("\n========== VISUALIZATION TEST ==========")

    print("\nRetrieving sales report...")

    report = get_sales_report(limit=5)

    print("Sales report retrieved successfully.")

    charts = create_dashboard_charts(report)

    print("\n========== CHART VALIDATION ==========")

    for name, figure in charts.items():

        assert isinstance(
            figure,
            go.Figure
        ), f"{name} is not a Plotly figure."

        assert len(
            figure.data
        ) > 0, f"{name} has no chart traces."

        print(f"[PASS] {name}")

    output_directory = Path("outputs")

    output_directory.mkdir(
        parents=True,
        exist_ok=True
    )

    output_file = (
        output_directory /
        "datapilot_dashboard.html"
    )

    html_parts = [
        """
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport"
                  content="width=device-width,
                           initial-scale=1.0">

            <title>DataPilot AI Dashboard</title>

            <style>

                body {
                    font-family: Arial, sans-serif;
                    background: #f1f5f9;
                    color: #0f172a;
                    margin: 0;
                    padding: 24px;
                }

                .container {
                    max-width: 1400px;
                    margin: auto;
                }

                .header {
                    margin-bottom: 24px;
                }

                .header h1 {
                    margin-bottom: 8px;
                }

                .header p {
                    color: #64748b;
                }

                .grid {
                    display: grid;
                    grid-template-columns:
                        repeat(2, minmax(0, 1fr));
                    gap: 20px;
                }

                .chart {
                    background: white;
                    padding: 16px;
                    border-radius: 12px;
                    box-shadow:
                        0 2px 8px rgba(0,0,0,0.05);
                    min-width: 0;
                }

                .full-width {
                    grid-column: 1 / -1;
                }

                .footer {
                    margin-top: 24px;
                    color: #64748b;
                    font-size: 13px;
                    line-height: 1.6;
                }

                @media (max-width: 850px) {
                    .grid {
                        grid-template-columns: 1fr;
                    }
                }

            </style>
        </head>

        <body>

        <div class="container">

            <div class="header">
                <h1>DataPilot AI</h1>
                <p>
                    Agentic Business Analytics Dashboard
                </p>
            </div>

            <div class="grid">
        """
    ]

    for index, (name, figure) in enumerate(
        charts.items()
    ):

        css_class = "chart"

        if name == "kpi_cards":
            css_class += " full-width"

        chart_html = figure.to_html(
            full_html=False,

            # Embed Plotly once for offline usage.
            include_plotlyjs=(index == 0),

            config={
                "responsive": True,
                "displaylogo": False
            }
        )

        html_parts.append(
            f'<div class="{css_class}">'
            f'{chart_html}'
            f'</div>'
        )

    reporting_note = escape(
        report["reporting_note"]
    )

    html_parts.append(
        f"""
            </div>

            <div class="footer">
                {reporting_note}
                <br>
                Source: DataPilot PostgreSQL database.
            </div>

        </div>
        </body>
        </html>
        """
    )

    output_file.write_text(
        "\n".join(html_parts),
        encoding="utf-8"
    )

    print("\n========== TEST SUMMARY ==========")

    print(f"Charts generated: {len(charts)}")

    print(
        f"Dashboard saved to: "
        f"{output_file.resolve()}"
    )

    print("\nALL VISUALIZATION TESTS PASSED!")

    webbrowser.open(
        output_file.resolve().as_uri()
    )


if __name__ == "__main__":

    main()
