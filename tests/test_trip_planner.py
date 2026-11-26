"""Unit tests for Pakistan Trip Planner, cost calculations, feasibility, and optimizer."""

import math
import pytest

from models.destination import Destination
from services.feasibility_checker import TripFeasibilityChecker
from services.trip_optimizer import TripOptimizer
from services.trip_planner import TripPlanner
from utils.calculations import calculate_required_rooms, calculate_trip_costs


@pytest.fixture
def sample_destinations() -> list[Destination]:
    """Create sample Pakistan destinations for deterministic testing."""
    return [
        Destination(
            name="Murree",
            region="Punjab",
            destination_type="Mountains",
            transport_cost_per_person=3500.0,
            accommodation_cost_per_room_night=8000.0,
            food_cost_per_person_day=2500.0,
            activities_misc_cost=4000.0,
            room_capacity=2,
            travel_categories=["Budget", "Standard", "Premium"],
            accommodation_types=["Hotel", "Guest House"],
        ),
        Destination(
            name="Hunza",
            region="Gilgit-Baltistan",
            destination_type="Mountains",
            transport_cost_per_person=18000.0,
            accommodation_cost_per_room_night=12000.0,
            food_cost_per_person_day=3200.0,
            activities_misc_cost=10000.0,
            room_capacity=2,
            travel_categories=["Standard", "Premium"],
            accommodation_types=["Hotel"],
        ),
        Destination(
            name="Lahore",
            region="Punjab",
            destination_type="Historical Places",
            transport_cost_per_person=4000.0,
            accommodation_cost_per_room_night=9000.0,
            food_cost_per_person_day=3000.0,
            activities_misc_cost=5000.0,
            room_capacity=2,
            travel_categories=["Budget", "Standard", "Premium"],
            accommodation_types=["Hotel"],
        ),
    ]


def test_required_rooms_ceiling_division() -> None:
    """Room count uses ceiling division based on travellers and room capacity."""
    assert calculate_required_rooms(1, 2) == 1
    assert calculate_required_rooms(2, 2) == 1
    assert calculate_required_rooms(3, 2) == 2
    assert calculate_required_rooms(5, 3) == math.ceil(5 / 3)


def test_zero_nights_gives_zero_accommodation(sample_destinations: list[Destination]) -> None:
    """When nights is 0, accommodation cost must be 0.0."""
    murree = sample_destinations[0]
    result = calculate_trip_costs(
        destination=murree,
        budget=50000.0,
        travellers=3,
        days=1,
        nights=0,
        travel_category="Standard",
        emergency_rate=0.10,
    )
    assert result["rooms_required"] == 2
    assert result["accommodation_cost"] == 0.0
    assert result["transport_cost"] == 10500.0
    assert result["food_cost"] == 7500.0
    assert result["activities_misc_cost"] == 4000.0
    assert result["subtotal"] == 22000.0
    assert result["emergency_allowance"] == 2200.0
    assert result["total_cost"] == 24200.0
    assert result["cost_per_person"] == round(24200.0 / 3, 2)


def test_feasibility_statuses() -> None:
    """Feasibility checker classifies within, exact, and over budget plans accurately."""
    checker = TripFeasibilityChecker()
    assert checker.evaluate(100000, 80000).status == TripFeasibilityChecker.WITHIN_BUDGET
    assert checker.evaluate(80000, 80000).status == TripFeasibilityChecker.EXACTLY_WITHIN_BUDGET

    over = checker.evaluate(50000, 62500)
    assert over.status == TripFeasibilityChecker.OVER_BUDGET
    assert over.shortage == 12500.0


def test_optimizer_generates_feasible_recalculated_alternatives(
    sample_destinations: list[Destination],
) -> None:
    """Over-budget plan produces recalculated alternatives that actually fit budget."""
    optimizer = TripOptimizer(emergency_rate=0.10)
    hunza = sample_destinations[1]
    result = optimizer.generate_alternatives(
        destinations=sample_destinations,
        selected_destination=hunza,
        budget=95000.0,
        travellers=4,
        days=4,
        nights=3,
        travel_category="Standard",
    )
    assert result["is_over_budget"] is True
    assert result["shortage"] > 0
    assert result["minimum_required_budget"] > 95000.0

    alts = result["feasible_alternatives"]
    assert len(alts) > 0
    for alt in alts:
        assert alt.estimated_cost <= alt.required_budget


def test_trip_planner_invalid_nights_and_cancel_edit(
    sample_destinations: list[Destination],
) -> None:
    """Nights > days raises ValueError; cancelling a draft keeps confirmed plan untouched."""
    planner = TripPlanner(destinations=sample_destinations, emergency_rate=0.10)

    with pytest.raises(ValueError):
        planner.create_draft_plan(
            destination_name="Murree",
            departure_city="Lahore",
            budget=80000,
            travellers=2,
            days=2,
            nights=3,
        )

    planner.create_draft_plan(
        destination_name="Murree",
        departure_city="Lahore",
        budget=120000,
        travellers=2,
        days=3,
        nights=2,
    )
    confirmed = planner.confirm_draft()
    assert confirmed.budget == 120000.0

    planner.modify_draft(budget=30000, travellers=6)
    planner.cancel_draft()
    assert planner.draft_plan is None
    assert planner.confirmed_plan is not None
    assert planner.confirmed_plan.budget == 120000.0
    assert planner.confirmed_plan.travellers == 2