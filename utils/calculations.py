"""Reusable trip cost calculation helpers."""

import math
from models.destination import Destination


CATEGORY_MULTIPLIERS: dict[str, float] = {
    "Budget": 0.85,
    "Standard": 1.0,
    "Premium": 1.35,
}


def calculate_required_rooms(travellers: int, room_capacity: int) -> int:
    """Calculate rooms needed using ceiling division."""
    if travellers <= 0:
        raise ValueError("Travellers must be greater than zero.")
    if room_capacity <= 0:
        raise ValueError("Room capacity must be greater than zero.")
    return math.ceil(travellers / room_capacity)


def calculate_trip_costs(
    destination: Destination,
    budget: float,
    travellers: int,
    days: int,
    nights: int,
    travel_category: str = "Standard",
    emergency_rate: float = 0.10,
) -> dict[str, float | int | str]:
    """Calculate full itemized trip costs, per-person cost, and budget difference."""
    if travel_category not in CATEGORY_MULTIPLIERS:
        raise ValueError(f"Unsupported travel category: {travel_category}")
    if emergency_rate < 0:
        raise ValueError("Emergency allowance rate cannot be negative.")

    multiplier = CATEGORY_MULTIPLIERS[travel_category]
    rooms_required = calculate_required_rooms(travellers, destination.room_capacity)

    transport_cost = round(
        destination.transport_cost_per_person * travellers * multiplier, 2
    )
    accommodation_cost = (
        0.0
        if nights == 0
        else round(
            destination.accommodation_cost_per_room_night * rooms_required * nights * multiplier,
            2,
        )
    )
    food_cost = round(
        destination.food_cost_per_person_day * travellers * days * multiplier, 2
    )
    activities_misc_cost = round(destination.activities_misc_cost * multiplier, 2)

    subtotal = round(
        transport_cost + accommodation_cost + food_cost + activities_misc_cost, 2
    )
    emergency_allowance = round(subtotal * emergency_rate, 2)
    total_cost = round(subtotal + emergency_allowance, 2)
    cost_per_person = round(total_cost / travellers, 2)
    difference = round(budget - total_cost, 2)

    return {
        "destination": destination.name,
        "travel_category": travel_category,
        "travellers": travellers,
        "days": days,
        "nights": nights,
        "rooms_required": rooms_required,
        "transport_cost": transport_cost,
        "accommodation_cost": accommodation_cost,
        "food_cost": food_cost,
        "activities_misc_cost": activities_misc_cost,
        "subtotal": subtotal,
        "emergency_allowance": emergency_allowance,
        "total_cost": total_cost,
        "cost_per_person": cost_per_person,
        "budget": round(budget, 2),
        "remaining_budget": max(0.0, difference),
        "shortage": max(0.0, round(-difference, 2)),
        "net_difference": difference,
        "disclaimer": "Estimated costs only; not guaranteed market prices.",
    }