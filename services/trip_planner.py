"""Pakistan Trip Planner service with day-wise itinerary and dynamic modification."""

from collections import deque, namedtuple
from typing import Any

from models.destination import Destination
from models.trip import TripPlan, VALID_TRAVEL_CATEGORIES
from services.feasibility_checker import TripFeasibilityChecker
from services.trip_optimizer import TripOptimizer
from utils.calculations import calculate_trip_costs
from utils.validators import (
    parse_positive_float,
    parse_positive_int,
    validate_days_and_nights,
    validate_non_empty_text,
)


TripSnapshot = namedtuple(
    "TripSnapshot",
    ["destination_name", "budget", "travellers", "days", "nights", "total_cost", "status"],
)


class TripPlanner:
    """Manages trip planning, feasibility, optimization, itinerary, and safe edits."""

    def __init__(
        self,
        destinations: list[Destination],
        emergency_rate: float = 0.10,
        disclaimer: str = "Estimated costs only; not guaranteed market prices.",
        max_travellers: int = 100,
        max_days: int = 60,
    ) -> None:
        """Initialize TripPlanner with destination catalog and planning constraints."""
        self.destinations: dict[str, Destination] = {
            dest.name.lower(): dest for dest in destinations
        }
        self.emergency_rate = emergency_rate
        self.disclaimer = disclaimer
        self.max_travellers = max_travellers
        self.max_days = max_days

        self.calculator_rate = emergency_rate
        self.feasibility_checker = TripFeasibilityChecker()
        self.optimizer = TripOptimizer(emergency_rate=emergency_rate)

        self.confirmed_plan: TripPlan | None = None
        self.draft_plan: TripPlan | None = None
        self.activity_history: deque[str] = deque(maxlen=25)

    def get_destination(self, name: str) -> Destination:
        """Look up a destination by name (case-insensitive) or raise ValueError."""
        cleaned = validate_non_empty_text(name, "Destination").lower()
        if cleaned not in self.destinations:
            available = ", ".join(sorted(d.name for d in self.destinations.values()))
            raise ValueError(
                f"Unknown destination '{name}'. Available destinations: {available}."
            )
        return self.destinations[cleaned]

    def filter_destinations(
        self,
        destination_type: str = "Any",
        travel_category: str | None = None,
    ) -> list[Destination]:
        """Filter destinations by type ('Mountains', 'Historical Places', 'Lakes & Nature', 'Any')."""
        dtype = (destination_type or "Any").strip()
        results: list[Destination] = []
        for dest in self.destinations.values():
            if dtype.lower() != "any" and dest.destination_type.lower() != dtype.lower():
                continue
            if travel_category and dest.travel_categories:
                if travel_category not in dest.travel_categories:
                    continue
            results.append(dest)
        return results

    def generate_itinerary(
        self,
        destination: Destination,
        departure_city: str,
        days: int,
        nights: int,
        travel_category: str,
        transport_preference: str,
        accommodation_preference: str,
    ) -> list[str]:
        """Build a day-wise itinerary tailored to days, nights, and destination."""
        itinerary: list[str] = []
        for day_num in range(1, days + 1):
            has_night = day_num <= nights
            if day_num == 1 and days == 1:
                entry = (
                    f"Day 1 (Same-Day Return): Depart {departure_city} via {transport_preference}, "
                    f"explore {destination.name} ({destination.destination_type}), enjoy local "
                    f"activities ({travel_category}), and return to {departure_city}."
                )
            elif day_num == 1:
                stay_note = (
                    f"Check into {accommodation_preference} in {destination.name} for the night."
                    if has_night
                    else "No overnight stay scheduled for Day 1."
                )
                entry = (
                    f"Day 1: Depart {departure_city} via {transport_preference} to "
                    f"{destination.name}, settle in, and take an introductory walk. {stay_note}"
                )
            elif day_num == days:
                entry = (
                    f"Day {day_num}: Morning wrap-up and local market/sightseeing in "
                    f"{destination.name}, then begin return journey to {departure_city} "
                    f"via {transport_preference}."
                )
            else:
                stay_note = (
                    f"Overnight stay at {accommodation_preference} in {destination.name}."
                    if has_night
                    else "Day excursion without overnight stay."
                )
                entry = (
                    f"Day {day_num}: Full-day sightseeing and planned activities in "
                    f"{destination.name} ({destination.destination_type}, {travel_category}). "
                    f"{stay_note}"
                )
            itinerary.append(entry)
        return itinerary

    def evaluate_plan(self, plan: TripPlan) -> dict[str, Any]:
        """Calculate costs, feasibility, itinerary, and optimization alternatives for a plan."""
        dest = self.get_destination(plan.destination_name)
        breakdown = calculate_trip_costs(
            destination=dest,
            budget=plan.budget,
            travellers=plan.travellers,
            days=plan.days,
            nights=plan.nights,
            travel_category=plan.travel_category,
            emergency_rate=self.emergency_rate,
        )
        feasibility = self.feasibility_checker.evaluate(
            budget=plan.budget,
            total_cost=float(breakdown["total_cost"]),
        )
        itinerary = self.generate_itinerary(
            destination=dest,
            departure_city=plan.departure_city,
            days=plan.days,
            nights=plan.nights,
            travel_category=plan.travel_category,
            transport_preference=plan.transport_preference,
            accommodation_preference=plan.accommodation_preference,
        )

        plan.cost_breakdown = {
            k: float(v)
            for k, v in breakdown.items()
            if isinstance(v, (int, float))
        }
        plan.feasibility_status = feasibility.status
        plan.itinerary = itinerary

        optimization = self.optimizer.generate_alternatives(
            destinations=list(self.destinations.values()),
            selected_destination=dest,
            budget=plan.budget,
            travellers=plan.travellers,
            days=plan.days,
            nights=plan.nights,
            travel_category=plan.travel_category,
            preferred_destination_type=dest.destination_type,
        )

        return {
            "plan": plan,
            "destination": dest,
            "breakdown": breakdown,
            "feasibility": feasibility,
            "itinerary": itinerary,
            "optimization": optimization,
            "disclaimer": self.disclaimer,
        }

    def create_draft_plan(
        self,
        destination_name: str,
        departure_city: str,
        budget: float | int | str,
        travellers: int | str,
        days: int | str,
        nights: int | str,
        travel_category: str = "Standard",
        transport_preference: str = "Road",
        accommodation_preference: str = "Hotel",
    ) -> dict[str, Any]:
        """Validate inputs, build a draft TripPlan, and evaluate feasibility."""
        dest = self.get_destination(destination_name)
        valid_city = validate_non_empty_text(departure_city, "Departure city")
        valid_budget = parse_positive_float(budget, "Budget", allow_zero=False)
        valid_travellers = parse_positive_int(
            travellers, "Travellers", allow_zero=False, max_value=self.max_travellers
        )
        valid_days, valid_nights = validate_days_and_nights(
            days=parse_positive_int(days, "Days", allow_zero=False, max_value=self.max_days),
            nights=parse_positive_int(nights, "Nights", allow_zero=True, max_value=self.max_days),
            max_days=self.max_days,
        )
        category = validate_non_empty_text(travel_category, "Travel category").title()
        if category not in VALID_TRAVEL_CATEGORIES:
            raise ValueError(
                f"Invalid travel category '{travel_category}'. "
                f"Choose from: {', '.join(VALID_TRAVEL_CATEGORIES)}."
            )
        transport = validate_non_empty_text(transport_preference, "Transport preference")
        accommodation = validate_non_empty_text(
            accommodation_preference, "Accommodation preference"
        )

        draft = TripPlan(
            destination_name=dest.name,
            departure_city=valid_city,
            budget=valid_budget,
            travellers=valid_travellers,
            days=valid_days,
            nights=valid_nights,
            travel_category=category,
            transport_preference=transport,
            accommodation_preference=accommodation,
            is_confirmed=False,
        )
        evaluation = self.evaluate_plan(draft)
        self.draft_plan = draft
        self.activity_history.append(
            f"Created draft trip to {dest.name} ({valid_days}d/{valid_nights}n, "
            f"{valid_travellers} travellers) - {draft.feasibility_status}"
        )
        return evaluation

    def modify_draft(self, **updates: Any) -> dict[str, Any]:
        """Modify one or more parameters on a working copy without mutating confirmed plan."""
        base = self.draft_plan.clone() if self.draft_plan else (
            self.confirmed_plan.clone() if self.confirmed_plan else None
        )
        if base is None:
            raise ValueError("No active trip plan available to modify.")

        working = base.clone()
        working.is_confirmed = False

        if "destination_name" in updates and updates["destination_name"] is not None:
            working.destination_name = self.get_destination(updates["destination_name"]).name

        if "departure_city" in updates and updates["departure_city"] is not None:
            working.departure_city = validate_non_empty_text(
                updates["departure_city"], "Departure city"
            )

        if "budget" in updates and updates["budget"] is not None:
            working.budget = parse_positive_float(updates["budget"], "Budget", allow_zero=False)

        if "travellers" in updates and updates["travellers"] is not None:
            working.travellers = parse_positive_int(
                updates["travellers"],
                "Travellers",
                allow_zero=False,
                max_value=self.max_travellers,
            )

        new_days = (
            parse_positive_int(updates["days"], "Days", allow_zero=False, max_value=self.max_days)
            if "days" in updates and updates["days"] is not None
            else working.days
        )
        new_nights = (
            parse_positive_int(
                updates["nights"], "Nights", allow_zero=True, max_value=self.max_days
            )
            if "nights" in updates and updates["nights"] is not None
            else working.nights
        )
        working.days, working.nights = validate_days_and_nights(
            new_days, new_nights, max_days=self.max_days
        )

        if "travel_category" in updates and updates["travel_category"] is not None:
            cat = validate_non_empty_text(updates["travel_category"], "Travel category").title()
            if cat not in VALID_TRAVEL_CATEGORIES:
                raise ValueError(
                    f"Invalid travel category '{updates['travel_category']}'. "
                    f"Choose from: {', '.join(VALID_TRAVEL_CATEGORIES)}."
                )
            working.travel_category = cat

        if "transport_preference" in updates and updates["transport_preference"] is not None:
            working.transport_preference = validate_non_empty_text(
                updates["transport_preference"], "Transport preference"
            )

        if "accommodation_preference" in updates and updates["accommodation_preference"] is not None:
            working.accommodation_preference = validate_non_empty_text(
                updates["accommodation_preference"], "Accommodation preference"
            )

        evaluation = self.evaluate_plan(working)
        self.draft_plan = working
        self.activity_history.append(
            f"Modified draft trip ({working.destination_name}, PKR {working.budget:,.2f}) "
            f"- {working.feasibility_status}"
        )
        return evaluation

    def cancel_draft(self) -> TripPlan | None:
        """Discard unconfirmed changes and keep the confirmed plan intact."""
        self.draft_plan = None
        self.activity_history.append("Cancelled unconfirmed trip changes.")
        return self.confirmed_plan

    def confirm_draft(self) -> TripPlan:
        """Confirm and lock the current draft plan."""
        if self.draft_plan is None:
            raise ValueError("No draft trip plan available to confirm.")
        confirmed = self.draft_plan.clone()
        confirmed.is_confirmed = True
        self.evaluate_plan(confirmed)
        self.confirmed_plan = confirmed
        self.draft_plan = None
        self.activity_history.append(
            f"Confirmed trip plan to {confirmed.destination_name} "
            f"(PKR {confirmed.cost_breakdown.get('total_cost', 0.0):,.2f})."
        )
        return confirmed

    def get_confirmed_snapshot(self) -> TripSnapshot | None:
        """Return a namedtuple snapshot of the confirmed trip plan if present."""
        if self.confirmed_plan is None:
            return None
        plan = self.confirmed_plan
        return TripSnapshot(
            destination_name=plan.destination_name,
            budget=plan.budget,
            travellers=plan.travellers,
            days=plan.days,
            nights=plan.nights,
            total_cost=float(plan.cost_breakdown.get("total_cost", 0.0)),
            status=plan.feasibility_status,
        )