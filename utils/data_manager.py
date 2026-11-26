"""JSON data persistence and safe file handling utilities."""

import json
from pathlib import Path
from typing import Any

from models.destination import Destination


class DataManager:
    """Loads and saves application JSON files safely with fallback defaults."""

    def __init__(self, base_dir: str | Path = ".") -> None:
        """Initialize paths for data, config, and reports directories."""
        self.base_dir = Path(base_dir)
        self.data_dir = self.base_dir / "data"
        self.config_dir = self.base_dir / "config"
        self.reports_dir = self.base_dir / "reports"

        self.destinations_file = self.data_dir / "destinations.json"
        self.trips_file = self.data_dir / "trips.json"
        self.budgets_file = self.data_dir / "budgets.json"
        self.developer_file = self.config_dir / "developer.json"

    def ensure_reports_dir(self) -> Path:
        """Create the reports directory if it does not already exist."""
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        return self.reports_dir

    def read_json_safe(self, file_path: Path, default: Any) -> Any:
        """Read JSON safely; return default if missing, empty, or corrupted."""
        try:
            if not file_path.exists():
                return default
            raw_text = file_path.read_text(encoding="utf-8").strip()
            if not raw_text:
                return default
            return json.loads(raw_text)
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            return default

    def write_json_safe(self, file_path: Path, payload: Any) -> bool:
        """Write JSON data safely, creating parent folders if needed."""
        try:
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(
                json.dumps(payload, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            return True
        except (OSError, TypeError, ValueError):
            return False

    def load_destinations_payload(self) -> dict[str, Any]:
        """Load destinations JSON payload including disclaimer and emergency rate."""
        default_payload = {
            "disclaimer": "All prices are estimates only and not guaranteed market prices.",
            "emergency_allowance_rate": 0.10,
            "destinations": [],
        }
        data = self.read_json_safe(self.destinations_file, default_payload)
        if not isinstance(data, dict):
            return default_payload
        raw_list = data.get("destinations", [])
        if not isinstance(raw_list, list):
            raw_list = []

        valid_destinations: list[dict[str, Any]] = []
        for item in raw_list:
            if isinstance(item, dict):
                try:
                    dest = Destination.from_dict(item)
                    valid_destinations.append(item)
                    _ = dest
                except (KeyError, TypeError, ValueError):
                    # Skip malformed destination entries without crashing
                    continue

        rate = data.get("emergency_allowance_rate", 0.10)
        try:
            rate_val = float(rate)
            if rate_val < 0:
                rate_val = 0.10
        except (TypeError, ValueError):
            rate_val = 0.10

        disclaimer = str(
            data.get(
                "disclaimer",
                "All prices are estimates only and not guaranteed market prices.",
            )
        )
        return {
            "disclaimer": disclaimer,
            "emergency_allowance_rate": rate_val,
            "destinations": valid_destinations,
        }

    def load_destinations(self) -> list[Destination]:
        """Return validated Destination objects from destinations.json."""
        payload = self.load_destinations_payload()
        objects: list[Destination] = []
        for item in payload["destinations"]:
            try:
                objects.append(Destination.from_dict(item))
            except (KeyError, TypeError, ValueError):
                continue
        return objects

    def load_trips(self) -> list[dict[str, Any]]:
        """Load saved trip records from trips.json."""
        data = self.read_json_safe(self.trips_file, [])
        if isinstance(data, list):
            return [item for item in data if isinstance(item, dict)]
        if isinstance(data, dict) and isinstance(data.get("trips"), list):
            return [item for item in data["trips"] if isinstance(item, dict)]
        return []

    def save_trips(self, trips: list[dict[str, Any]]) -> bool:
        """Save confirmed trip records to trips.json."""
        return self.write_json_safe(self.trips_file, trips)

    def load_budgets(self) -> list[dict[str, Any]]:
        """Load saved monthly budget records from budgets.json."""
        data = self.read_json_safe(self.budgets_file, [])
        if isinstance(data, list):
            return [item for item in data if isinstance(item, dict)]
        if isinstance(data, dict) and isinstance(data.get("budgets"), list):
            return [item for item in data["budgets"] if isinstance(item, dict)]
        return []

    def save_budgets(self, budgets: list[dict[str, Any]]) -> bool:
        """Save monthly budget records to budgets.json."""
        return self.write_json_safe(self.budgets_file, budgets)

    def load_developer_config(self) -> dict[str, str]:
        """Load developer details from config/developer.json safely."""
        default_dev = {
            "developer_name": "Unknown Developer",
            "github_username": "not-provided",
            "email": "not-provided@example.com",
        }
        data = self.read_json_safe(self.developer_file, default_dev)
        if not isinstance(data, dict):
            return default_dev
        return {
            "developer_name": str(data.get("developer_name") or default_dev["developer_name"]).strip(),
            "github_username": str(data.get("github_username") or default_dev["github_username"]).strip(),
            "email": str(data.get("email") or default_dev["email"]).strip(),
        }