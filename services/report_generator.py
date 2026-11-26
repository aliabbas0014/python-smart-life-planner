"""Report service managing PDF export and previous report history."""

from collections import deque
from datetime import datetime
from pathlib import Path
from typing import Any

from pdf.pdf_generator import PDFReportGenerator
from utils.data_manager import DataManager


class ReportService:
    """Coordinates PDF creation in reports/ and tracks previously generated reports."""

    def __init__(
        self,
        data_manager: DataManager,
        developer_info: dict[str, str] | None = None,
    ) -> None:
        """Initialize ReportService with DataManager and developer metadata."""
        self.data_manager = data_manager
        self.reports_dir = self.data_manager.ensure_reports_dir()
        dev_meta = developer_info or self.data_manager.load_developer_config()
        self.pdf_generator = PDFReportGenerator(developer_info=dev_meta)
        self.recent_reports: deque[dict[str, str]] = deque(maxlen=50)
        self._load_existing_reports()

    def _load_existing_reports(self) -> None:
        """Scan reports/ directory so previously generated PDFs remain accessible."""
        if not self.reports_dir.exists():
            return
        pdf_files = sorted(
            self.reports_dir.glob("*.pdf"),
            key=lambda p: p.stat().st_mtime,
        )
        for path in pdf_files:
            self.recent_reports.append(
                {
                    "filename": path.name,
                    "path": str(path),
                    "report_type": "Trip" if "trip_" in path.name.lower() else "Budget",
                    "created_at": datetime.fromtimestamp(path.stat().st_mtime).strftime(
                        "%Y-%m-%d %H:%M:%S"
                    ),
                }
            )

    def _build_report_path(self, prefix: str, label: str) -> Path:
        """Create a unique timestamped PDF file path inside reports/."""
        self.data_manager.ensure_reports_dir()
        safe_label = "".join(
            ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in label.strip()
        ).strip("_") or "report"
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        return self.reports_dir / f"{prefix}_{safe_label}_{timestamp}.pdf"

    def generate_trip_pdf(self, trip_data: dict[str, Any]) -> Path:
        """Generate a trip PDF report and record it in report history."""
        dest_name = str(trip_data.get("destination_name", "trip"))
        file_path = self._build_report_path("trip", dest_name)
        saved_path = self.pdf_generator.generate_trip_report(
            output_path=file_path,
            trip_data=trip_data,
        )
        self.recent_reports.append(
            {
                "filename": saved_path.name,
                "path": str(saved_path),
                "report_type": "Trip",
                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
        )
        return saved_path

    def generate_budget_pdf(
        self,
        summary_data: dict[str, Any],
        expenses: list[dict[str, Any]] | None = None,
    ) -> Path:
        """Generate a monthly budget PDF report and record it in report history."""
        month_label = str(summary_data.get("month", "budget"))
        file_path = self._build_report_path("budget", month_label)
        saved_path = self.pdf_generator.generate_budget_report(
            output_path=file_path,
            summary_data=summary_data,
            expenses=expenses,
        )
        self.recent_reports.append(
            {
                "filename": saved_path.name,
                "path": str(saved_path),
                "report_type": "Budget",
                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
        )
        return saved_path

    def list_previous_reports(self) -> list[dict[str, str]]:
        """Return list of previously generated reports (newest first)."""
        existing: list[dict[str, str]] = []
        for entry in reversed(self.recent_reports):
            path_obj = Path(entry["path"])
            if path_obj.exists():
                existing.append(dict(entry))
        return existing