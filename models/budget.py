"""Budget model representing a monthly budget, planned categories, and expenses."""

from dataclasses import dataclass, field
from models.expense import Expense


HOME_AND_KITCHEN_CATEGORIES = [
    "Grocery",
    "Electricity",
    "Gas",
    "Water",
    "Internet",
    "Rent",
    "Kitchen Supplies",
    "Medical Expenses",
    "Transportation",
    "Emergency Savings",
    "Other Expenses",
]

PERSONAL_FINANCE_CATEGORIES = [
    "Cosmetics and Personal Care",
    "Fitness and Gym",
    "Health and Medical",
    "Shopping",
    "Clothing",
    "Food and Restaurants",
    "Transportation",
    "Education",
    "Entertainment",
    "Investments and Savings",
    "Other Expenses",
]


@dataclass
class Budget:
    """Stores monthly budget settings, planned category amounts, and expenses."""

    month: str
    budget_type: str
    total_available: float
    planned_categories: dict[str, float] = field(default_factory=dict)
    expenses: list[Expense] = field(default_factory=list)

    def __post_init__(self) -> None:
        """Validate budget month, budget type, total available, and planned amounts."""
        if not self.month or not self.month.strip():
            raise ValueError("Budget month cannot be empty.")
        if not self.budget_type or not self.budget_type.strip():
            raise ValueError("Budget type cannot be empty.")
        if self.total_available <= 0:
            raise ValueError("Total monthly available amount must be greater than zero.")
        for cat, amount in self.planned_categories.items():
            if amount < 0:
                raise ValueError(f"Planned amount for '{cat}' cannot be negative.")
                