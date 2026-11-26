"""Unit tests for JSON persistence, corrupted file safety, and PDF report generation."""

import json
from pathlib import Path

from services.budget_manager import MonthlyBudgetManager
from services.report_generator import ReportService
from services.trip_planner import TripPlanner
from utils.data_manager import DataManager


def test_corrupted_json_and_pdf_generation(tmp_path: Path) -> None:
    """Corrupted JSON files fall back safely and PDF reports are generated in reports/."""
    data_dir = tmp_path / "data"
    config_dir = tmp_path / "config"
    data_dir.mkdir()
    config_dir.mkdir()

    # Write corrupted trips.json and budgets.json
    (data_dir / "trips.json").write_text("{invalid json !!!", encoding="utf-8")
    (data_dir / "budgets.json").write_text("", encoding="utf-8")

    # Write valid developer.json
    (config_dir / "developer.json").write_text(
        json.dumps(
            {
                "developer_name": "Ali Abbas",
                "github_username": "aliabbas0014",
                "email": "aliabbas001472@gmail.com",
            }
        ),
        encoding="utf-8",
    )

    # Write sample destinations.json
    (data_dir / "destinations.json").write_text(
        json.dumps(
            {
                "disclaimer": "Estimates only.",
                "emergency_allowance_rate": 0.10,
                "destinations": [
                    {
                        "name": "Murree",
                        "region": "Punjab",
                        "destination_type": "Mountains",
                        "transport_cost_per_person": 3500,
                        "accommodation_cost_per_room_night": 8000,
                        "food_cost_per_person_day": 2500,
                        "activities_misc_cost": 4000,
                        "room_capacity": 2,
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    dm = DataManager(base_dir=tmp_path)
    assert dm.load_trips() == []
    assert dm.load_budgets() == []

    destinations = dm.load_destinations()
    assert len(destinations) == 1

    planner = TripPlanner(destinations=destinations, emergency_rate=0.10)
    eval_res = planner.create_draft_plan(
        destination_name="Murree",
        departure_city="Islamabad",
        budget=100000,
        travellers=2,
        days=2,
        nights=1,
    )
    confirmed = planner.confirm_draft()
    trip_payload = {
        "destination_name": confirmed.destination_name,
        "departure_city": confirmed.departure_city,
        "budget": confirmed.budget,
        "travellers": confirmed.travellers,
        "days": confirmed.days,
        "nights": confirmed.nights,
        "travel_category": confirmed.travel_category,
        "transport_preference": confirmed.transport_preference,
        "accommodation_preference": confirmed.accommodation_preference,
        "feasibility_status": confirmed.feasibility_status,
        "cost_breakdown": confirmed.cost_breakdown,
        "itinerary": confirmed.itinerary,
        "disclaimer": eval_res["disclaimer"],
    }

    report_service = ReportService(data_manager=dm)
    trip_pdf = report_service.generate_trip_pdf(trip_payload)
    assert trip_pdf.exists()
    assert trip_pdf.stat().st_size > 0

    budget_mgr = MonthlyBudgetManager()
    budget_mgr.create_budget("2026-12", "Home & Kitchen", 50000)
    budget_mgr.add_expense("E1", "Grocery", 5000, "Groceries", "2026-12-01")
    budget_pdf = report_service.generate_budget_pdf(
        summary_data=budget_mgr.get_summary(),
        expenses=[e.to_dict() for e in budget_mgr.budget.expenses],
    )
    assert budget_pdf.exists()
    assert budget_pdf.stat().st_size > 0

    previous = report_service.list_previous_reports()
    assert len(previous) == 2