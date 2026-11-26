"""PDF report generator using ReportLab for trip plans and monthly budgets."""

from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


class PDFReportGenerator:
    """Generates clean PDF reports for confirmed trips and monthly budgets."""

    def __init__(self, developer_info: dict[str, str] | None = None) -> None:
        """Initialize PDF generator with developer footer metadata."""
        info = developer_info or {}
        self.developer_info = {
            "developer_name": str(info.get("developer_name") or "Ali Abbas"),
            "github_username": str(info.get("github_username") or "aliabbas0014"),
            "email": str(info.get("email") or "aliabbas001472@gmail.com"),
        }

    def _build_styles(self) -> dict[str, ParagraphStyle]:
        """Create reusable ReportLab paragraph styles."""
        base = getSampleStyleSheet()
        return {
            "title": ParagraphStyle(
                "ReportTitle",
                parent=base["Heading1"],
                fontSize=18,
                textColor=colors.HexColor("#1B365D"),
                spaceAfter=6,
            ),
            "subtitle": ParagraphStyle(
                "ReportSubtitle",
                parent=base["Normal"],
                fontSize=10,
                textColor=colors.HexColor("#4A5568"),
                spaceAfter=14,
            ),
            "heading": ParagraphStyle(
                "SectionHeading",
                parent=base["Heading2"],
                fontSize=12,
                textColor=colors.HexColor("#1B365D"),
                spaceBefore=10,
                spaceAfter=6,
            ),
            "body": ParagraphStyle(
                "BodyTextCustom",
                parent=base["Normal"],
                fontSize=10,
                leading=14,
                textColor=colors.HexColor("#1A202C"),
            ),
            "disclaimer": ParagraphStyle(
                "DisclaimerText",
                parent=base["Normal"],
                fontSize=9,
                leading=12,
                textColor=colors.HexColor("#744210"),
                spaceBefore=10,
                spaceAfter=8,
            ),
            "footer": ParagraphStyle(
                "FooterText",
                parent=base["Normal"],
                fontSize=8.5,
                leading=11,
                textColor=colors.HexColor("#4A5568"),
            ),
        }

    def _styled_table(
        self, rows: list[list[str]], col_widths: list[float] | None = None
    ) -> Table:
        """Build a clean table with header shading and subtle grid lines."""
        table = Table(rows, colWidths=col_widths, repeatRows=1)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1B365D")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, 0), 10),
                    ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
                    ("TOPPADDING", (0, 0), (-1, 0), 8),
                    ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F7FAFC")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#EDF2F7")]),
                    ("TEXTCOLOR", (0, 1), (-1, -1), colors.HexColor("#1A202C")),
                    ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                    ("FONTSIZE", (0, 1), (-1, -1), 9.5),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E0")),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 1), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 1), (-1, -1), 6),
                ]
            )
        )
        return table

    def _developer_footer_elements(self, styles: dict[str, ParagraphStyle]) -> list[Any]:
        """Build footer elements containing developer credits."""
        dev = self.developer_info
        footer_line = (
            f"<b>Developer:</b> {dev['developer_name']} | "
            f"<b>GitHub:</b> {dev['github_username']} | "
            f"<b>Email:</b> {dev['email']}"
        )
        return [
            Spacer(1, 14),
            Paragraph(footer_line, styles["footer"]),
        ]

    def generate_trip_report(
        self,
        output_path: str | Path,
        trip_data: dict[str, Any],
    ) -> Path:
        """Render a confirmed Pakistan trip plan into a PDF file."""
        target = Path(output_path)
        target.parent.mkdir(parents=True, exist_ok=True)

        styles = self._build_styles()
        doc = SimpleDocTemplate(
            str(target),
            pagesize=A4,
            rightMargin=0.65 * inch,
            leftMargin=0.65 * inch,
            topMargin=0.65 * inch,
            bottomMargin=0.65 * inch,
        )

        story: list[Any] = [
            Paragraph("Smart Life Planner - Confirmed Trip Report", styles["title"]),
            Paragraph(
                f"Destination: <b>{trip_data.get('destination_name', 'N/A')}</b> | "
                f"Departure: <b>{trip_data.get('departure_city', 'N/A')}</b> | "
                f"Status: <b>{trip_data.get('feasibility_status', 'Confirmed')}</b>",
                styles["subtitle"],
            ),
            Paragraph("Trip Overview", styles["heading"]),
        ]

        overview_rows = [
            ["Parameter", "Details"],
            ["Destination", str(trip_data.get("destination_name", "N/A"))],
            ["Departure City", str(trip_data.get("departure_city", "N/A"))],
            ["Travellers", str(trip_data.get("travellers", 0))],
            ["Duration", f"{trip_data.get('days', 0)} Day(s) / {trip_data.get('nights', 0)} Night(s)"],
            ["Travel Category", str(trip_data.get("travel_category", "Standard"))],
            ["Transport Preference", str(trip_data.get("transport_preference", "Road"))],
            ["Accommodation Preference", str(trip_data.get("accommodation_preference", "Hotel"))],
            ["Available Budget", f"PKR {float(trip_data.get('budget', 0.0)):,.2f}"],
        ]
        story.append(self._styled_table(overview_rows, [2.4 * inch, 4.4 * inch]))

        breakdown = trip_data.get("cost_breakdown", {}) or {}
        story.append(Paragraph("Estimated Cost Breakdown (PKR)", styles["heading"]))
        cost_rows = [
            ["Cost Component", "Estimated Amount (PKR)"],
            ["Rooms Required", str(int(breakdown.get("rooms_required", 0)))],
            ["Transportation", f"PKR {float(breakdown.get('transport_cost', 0.0)):,.2f}"],
            ["Accommodation", f"PKR {float(breakdown.get('accommodation_cost', 0.0)):,.2f}"],
            ["Food", f"PKR {float(breakdown.get('food_cost', 0.0)):,.2f}"],
            ["Activities & Misc", f"PKR {float(breakdown.get('activities_misc_cost', 0.0)):,.2f}"],
            ["Emergency Allowance", f"PKR {float(breakdown.get('emergency_allowance', 0.0)):,.2f}"],
            ["Total Estimated Cost", f"PKR {float(breakdown.get('total_cost', 0.0)):,.2f}"],
            ["Cost Per Person", f"PKR {float(breakdown.get('cost_per_person', 0.0)):,.2f}"],
            ["Remaining Budget", f"PKR {float(breakdown.get('remaining_budget', 0.0)):,.2f}"],
        ]
        story.append(self._styled_table(cost_rows, [3.4 * inch, 3.4 * inch]))

        itinerary = trip_data.get("itinerary", []) or []
        story.append(Paragraph("Day-Wise Itinerary", styles["heading"]))
        if itinerary:
            for item in itinerary:
                story.append(Paragraph(f"• {item}", styles["body"]))
                story.append(Spacer(1, 3))
        else:
            story.append(Paragraph("No itinerary items available.", styles["body"]))

        disclaimer_text = str(
            trip_data.get(
                "disclaimer",
                "Note: All trip costs are planning estimates only and not guaranteed market prices.",
            )
        )
        story.append(Paragraph(f"<b>Disclaimer:</b> {disclaimer_text}", styles["disclaimer"]))
        story.extend(self._developer_footer_elements(styles))

        doc.build(story)
        return target

    def generate_budget_report(
        self,
        output_path: str | Path,
        summary_data: dict[str, Any],
        expenses: list[dict[str, Any]] | None = None,
    ) -> Path:
        """Render a monthly budget summary and expense log into a PDF file."""
        target = Path(output_path)
        target.parent.mkdir(parents=True, exist_ok=True)

        styles = self._build_styles()
        doc = SimpleDocTemplate(
            str(target),
            pagesize=A4,
            rightMargin=0.65 * inch,
            leftMargin=0.65 * inch,
            topMargin=0.65 * inch,
            bottomMargin=0.65 * inch,
        )

        story: list[Any] = [
            Paragraph("Smart Life Planner - Monthly Budget Report", styles["title"]),
            Paragraph(
                f"Month: <b>{summary_data.get('month', 'N/A')}</b> | "
                f"Type: <b>{summary_data.get('budget_type', 'N/A')}</b>",
                styles["subtitle"],
            ),
            Paragraph("Monthly Financial Summary", styles["heading"]),
        ]

        summary_rows = [
            ["Metric", "Value"],
            ["Total Monthly Available", f"PKR {float(summary_data.get('total_available', 0.0)):,.2f}"],
            ["Total Planned", f"PKR {float(summary_data.get('total_planned', 0.0)):,.2f}"],
            ["Total Actual Spent", f"PKR {float(summary_data.get('total_actual', 0.0)):,.2f}"],
            ["Remaining Balance", f"PKR {float(summary_data.get('remaining_balance', 0.0)):,.2f}"],
            ["Savings", f"PKR {float(summary_data.get('savings', 0.0)):,.2f}"],
            ["Savings Percentage", f"{float(summary_data.get('savings_percentage', 0.0)):.2f}%"],
            [
                "Overall Overspending",
                f"PKR {float(summary_data.get('overall_overspend_amount', 0.0)):,.2f}"
                if summary_data.get("overall_overspent")
                else "No Overspending",
            ],
        ]
        story.append(self._styled_table(summary_rows, [3.4 * inch, 3.4 * inch]))

        story.append(Paragraph("Category-Wise Planned vs. Actual", styles["heading"]))
        cat_rows = [["Category", "Planned", "Actual", "Status / Variance"]]
        for row in summary_data.get("category_comparison", []) or []:
            planned_val = float(row.get("planned", 0.0))
            actual_val = float(row.get("actual", 0.0))
            if row.get("is_overspent"):
                status_text = f"Overspent by PKR {float(row.get('overspend_amount', 0.0)):,.2f}"
            else:
                status_text = f"Within (Diff: PKR {float(row.get('difference', 0.0)):,.2f})"
            cat_rows.append(
                [
                    str(row.get("category", "")),
                    f"PKR {planned_val:,.2f}",
                    f"PKR {actual_val:,.2f}",
                    status_text,
                ]
            )
        story.append(self._styled_table(cat_rows, [2.1 * inch, 1.3 * inch, 1.3 * inch, 2.1 * inch]))

        story.append(Paragraph("Recorded Expenses", styles["heading"]))
        exp_list = expenses or []
        if exp_list:
            exp_rows = [["ID", "Date", "Category", "Description", "Amount"]]
            for item in exp_list:
                exp_rows.append(
                    [
                        str(item.get("expense_id", "")),
                        str(item.get("date", "")),
                        str(item.get("category", "")),
                        str(item.get("description", "")),
                        f"PKR {float(item.get('amount', 0.0)):,.2f}",
                    ]
                )
            story.append(
                self._styled_table(
                    exp_rows, [0.9 * inch, 1.0 * inch, 1.6 * inch, 2.0 * inch, 1.3 * inch]
                )
            )
        else:
            story.append(Paragraph("No expenses recorded for this month.", styles["body"]))

        story.extend(self._developer_footer_elements(styles))
        doc.build(story)
        return target