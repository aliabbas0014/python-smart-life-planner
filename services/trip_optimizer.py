"""Dynamic trip optimization and alternative recommendation service."""

from dataclasses import dataclass
from typing import Any

from models.destination import Destination
from services.feasibility_checker import TripFeasibilityChecker
from utils.calculations import CATEGORY_MULTIPLIERS, calculate_trip_costs


@dataclass
class AlternativeOption:
    """Represents a recalculated alternative plan and its ranking metrics."""

    option_type: str
    description: str
    destination_name: str
    travellers: int
    days: int
    nights: int
    travel_category: str
    required_budget: float
    estimated_cost: float
    remaining_budget: float
    score: tuple[float, int, int, float]

    def to_dict(self) -> dict[str, Any]:
        """Convert alternative option into a structured dictionary."""
        return {
            "option_type": self.option_type,
            "description": self.description,
            "destination_name": self.destination_name,
            "travellers": self.travellers,
            "days": self.days,
            "nights": self.nights,
            "travel_category": self.travel_category,
            "required_budget": self.required_budget,
            "estimated_cost": self.estimated_cost,
            "remaining_budget": self.remaining_budget,
        }


class TripOptimizer:
    """Calculates and ranks feasible alternatives when a trip exceeds budget."""

    def __init__(self, emergency_rate: float = 0.10) -> None:
        """Initialize optimizer with emergency allowance rate."""
        self.emergency_rate = emergency_rate
        self.checker = TripFeasibilityChecker()

    def _is_feasible(self, budget: float, total_cost: float) -> bool:
        """Return True only if total_cost fits within or equals budget."""
        status = self.checker.evaluate(budget=budget, total_cost=total_cost).status
        return status in (
            TripFeasibilityChecker.WITHIN_BUDGET,
            TripFeasibilityChecker.EXACTLY_WITHIN_BUDGET,
        )

    def _ranking_key(
        self,
        alt: AlternativeOption,
        preferred_destination: str,
        original_travellers: int,
        original_days: int,
    ) -> tuple[float, int, int, float]:
        """Rank feasible options by affordability, preference, travellers, days, and buffer."""
        dest_match = 1 if alt.destination_name.lower() == preferred_destination.lower() else 0
        travellers_kept = min(alt.travellers, original_travellers)
        days_kept = min(alt.days, original_days)
        return (
            alt.estimated_cost,
            -dest_match,
            -travellers_kept,
            -days_kept,
        )

    def generate_alternatives(
        self,
        destinations: list[Destination],
        selected_destination: Destination,
        budget: float,
        travellers: int,
        days: int,
        nights: int,
        travel_category: str,
        preferred_destination_type: str = "Any",
    ) -> dict[str, Any]:
        """Generate real recalculated alternatives when a plan is over budget."""
        current_calc = calculate_trip_costs(
            destination=selected_destination,
            budget=budget,
            travellers=travellers,
            days=days,
            nights=nights,
            travel_category=travel_category,
            emergency_rate=self.emergency_rate,
        )
        current_total = float(current_calc["total_cost"])
        feasibility = self.checker.evaluate(budget=budget, total_cost=current_total)

        if feasibility.status != TripFeasibilityChecker.OVER_BUDGET:
            return {
                "is_over_budget": False,
                "shortage": 0.0,
                "minimum_required_budget": current_total,
                "additional_budget_needed": 0.0,
                "feasible_alternatives": [],
                "summary": feasibility.message,
            }

        minimum_required_budget = current_total
        additional_budget_needed = round(current_total - budget, 2)
        feasible_options: list[AlternativeOption] = []

        # 1. Increase budget option (exact minimum needed to cover total_cost)
        budget_alt = AlternativeOption(
            option_type="Increase Budget",
            description=(
                f"Increase budget by PKR {additional_budget_needed:,.2f} to "
                f"PKR {minimum_required_budget:,.2f} to keep the current plan unchanged."
            ),
            destination_name=selected_destination.name,
            travellers=travellers,
            days=days,
            nights=nights,
            travel_category=travel_category,
            required_budget=minimum_required_budget,
            estimated_cost=current_total,
            remaining_budget=0.0,
            score=(current_total, -1, -travellers, -days),
        )
        feasible_options.append(budget_alt)

        # 2. Reduce travellers (find maximum travellers that fit current budget)
        for t in range(travellers - 1, 0, -1):
            calc_t = calculate_trip_costs(
                destination=selected_destination,
                budget=budget,
                travellers=t,
                days=days,
                nights=nights,
                travel_category=travel_category,
                emergency_rate=self.emergency_rate,
            )
            cost_t = float(calc_t["total_cost"])
            if self._is_feasible(budget=budget, total_cost=cost_t):
                feasible_options.append(
                    AlternativeOption(
                        option_type="Reduce Travellers",
                        description=(
                            f"Reduce group size from {travellers} to {t} traveller(s) "
                            f"for {selected_destination.name}."
                        ),
                        destination_name=selected_destination.name,
                        travellers=t,
                        days=days,
                        nights=nights,
                        travel_category=travel_category,
                        required_budget=budget,
                        estimated_cost=cost_t,
                        remaining_budget=round(budget - cost_t, 2),
                        score=(0.0, 0, 0, 0),
                    )
                )
                break

        # 3. Reduce duration (find longest feasible day/night combination <= current)
        best_duration_option: AlternativeOption | None = None
        for d in range(days, 0, -1):
            max_n = min(nights, d)
            for n in range(max_n, -1, -1):
                if d == days and n == nights:
                    continue
                calc_dur = calculate_trip_costs(
                    destination=selected_destination,
                    budget=budget,
                    travellers=travellers,
                    days=d,
                    nights=n,
                    travel_category=travel_category,
                    emergency_rate=self.emergency_rate,
                )
                cost_dur = float(calc_dur["total_cost"])
                if self._is_feasible(budget=budget, total_cost=cost_dur):
                    candidate = AlternativeOption(
                        option_type="Reduce Duration",
                        description=(
                            f"Adjust duration to {d} day(s) and {n} night(s) "
                            f"for {selected_destination.name}."
                        ),
                        destination_name=selected_destination.name,
                        travellers=travellers,
                        days=d,
                        nights=n,
                        travel_category=travel_category,
                        required_budget=budget,
                        estimated_cost=cost_dur,
                        remaining_budget=round(budget - cost_dur, 2),
                        score=(0.0, 0, 0, 0),
                    )
                    if best_duration_option is None or (d, n) > (
                        best_duration_option.days,
                        best_duration_option.nights,
                    ):
                        best_duration_option = candidate
            if best_duration_option is not None:
                break
        if best_duration_option is not None:
            feasible_options.append(best_duration_option)

        # 4. Change destination while retaining travellers, days, nights, and category
        for dest in destinations:
            if dest.name.lower() == selected_destination.name.lower():
                continue
            if (
                preferred_destination_type
                and preferred_destination_type.lower() != "any"
                and dest.destination_type.lower() != preferred_destination_type.lower()
            ):
                continue
            if dest.travel_categories and travel_category not in dest.travel_categories:
                continue

            calc_dest = calculate_trip_costs(
                destination=dest,
                budget=budget,
                travellers=travellers,
                days=days,
                nights=nights,
                travel_category=travel_category,
                emergency_rate=self.emergency_rate,
            )
            cost_dest = float(calc_dest["total_cost"])
            if self._is_feasible(budget=budget, total_cost=cost_dest):
                feasible_options.append(
                    AlternativeOption(
                        option_type="Change Destination",
                        description=(
                            f"Switch destination to {dest.name} ({dest.destination_type}) "
                            f"while keeping {travellers} traveller(s) and {days}d/{nights}n."
                        ),
                        destination_name=dest.name,
                        travellers=travellers,
                        days=days,
                        nights=nights,
                        travel_category=travel_category,
                        required_budget=budget,
                        estimated_cost=cost_dest,
                        remaining_budget=round(budget - cost_dest, 2),
                        score=(0.0, 0, 0, 0),
                    )
                )

        # 5. Adjust travel category preferences if another category fits budget
        for cat in CATEGORY_MULTIPLIERS:
            if cat == travel_category:
                continue
            if (
                selected_destination.travel_categories
                and cat not in selected_destination.travel_categories
            ):
                continue
            calc_cat = calculate_trip_costs(
                destination=selected_destination,
                budget=budget,
                travellers=travellers,
                days=days,
                nights=nights,
                travel_category=cat,
                emergency_rate=self.emergency_rate,
            )
            cost_cat = float(calc_cat["total_cost"])
            if self._is_feasible(budget=budget, total_cost=cost_cat):
                feasible_options.append(
                    AlternativeOption(
                        option_type="Adjust Preferences",
                        description=(
                            f"Change travel category from {travel_category} to {cat} "
                            f"for {selected_destination.name}."
                        ),
                        destination_name=selected_destination.name,
                        travellers=travellers,
                        days=days,
                        nights=nights,
                        travel_category=cat,
                        required_budget=budget,
                        estimated_cost=cost_cat,
                        remaining_budget=round(budget - cost_cat, 2),
                        score=(0.0, 0, 0, 0),
                    )
                )

        # Compute ranking keys and sort feasible options
        for opt in feasible_options:
            opt.score = self._ranking_key(
                alt=opt,
                preferred_destination=selected_destination.name,
                original_travellers=travellers,
                original_days=days,
            )

        feasible_options.sort(key=lambda item: item.score)

        return {
            "is_over_budget": True,
            "shortage": additional_budget_needed,
            "minimum_required_budget": minimum_required_budget,
            "additional_budget_needed": additional_budget_needed,
            "feasible_alternatives": feasible_options,
            "summary": (
                f"{feasibility.message} "
                f"Found {len(feasible_options)} feasible recalculated option(s)."
            ),
        }