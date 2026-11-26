"""Trip budget feasibility checking and shortage explanation service."""

from dataclasses import dataclass


@dataclass
class FeasibilityResult:
    """Represents budget feasibility status, financial gap, and human-readable summary."""

    status: str
    budget: float
    total_cost: float
    remaining_budget: float
    shortage: float
    message: str


class TripFeasibilityChecker:
    """Evaluates whether a trip plan fits within the available PKR budget."""

    WITHIN_BUDGET = "Within Budget"
    EXACTLY_WITHIN_BUDGET = "Exactly Within Budget"
    OVER_BUDGET = "Over Budget"

    def evaluate(self, budget: float, total_cost: float) -> FeasibilityResult:
        """Classify a trip plan against the available budget."""
        if budget < 0:
            raise ValueError("Budget cannot be negative.")
        if total_cost < 0:
            raise ValueError("Total cost cannot be negative.")

        rounded_budget = round(float(budget), 2)
        rounded_cost = round(float(total_cost), 2)
        diff = round(rounded_budget - rounded_cost, 2)

        if diff > 0:
            return FeasibilityResult(
                status=self.WITHIN_BUDGET,
                budget=rounded_budget,
                total_cost=rounded_cost,
                remaining_budget=diff,
                shortage=0.0,
                message=(
                    f"Plan is within budget. Estimated cost is PKR {rounded_cost:,.2f} "
                    f"against a budget of PKR {rounded_budget:,.2f} "
                    f"(PKR {diff:,.2f} remaining)."
                ),
            )
        if diff == 0:
            return FeasibilityResult(
                status=self.EXACTLY_WITHIN_BUDGET,
                budget=rounded_budget,
                total_cost=rounded_cost,
                remaining_budget=0.0,
                shortage=0.0,
                message=(
                    f"Plan is exactly within budget. Estimated cost matches the "
                    f"available budget of PKR {rounded_budget:,.2f}."
                ),
            )

        shortage = round(abs(diff), 2)
        return FeasibilityResult(
            status=self.OVER_BUDGET,
            budget=rounded_budget,
            total_cost=rounded_cost,
            remaining_budget=0.0,
            shortage=shortage,
            message=(
                f"Plan is over budget by PKR {shortage:,.2f}. Estimated cost is "
                f"PKR {rounded_cost:,.2f}, while available budget is PKR {rounded_budget:,.2f}."
            ),
        )