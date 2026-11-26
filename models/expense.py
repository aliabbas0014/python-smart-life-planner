"""Expense model representing a single actual expense entry."""

from dataclasses import dataclass


@dataclass
class Expense:
    """Stores an individual expense record for a monthly budget."""

    expense_id: str
    category: str
    amount: float
    description: str
    date: str

    def __post_init__(self) -> None:
        """Validate expense fields and positive amount."""
        if not self.expense_id or not self.expense_id.strip():
            raise ValueError("Expense ID cannot be empty.")
        if not self.category or not self.category.strip():
            raise ValueError("Expense category cannot be empty.")
        if self.amount < 0:
            raise ValueError("Expense amount cannot be negative.")
        if not self.date or not self.date.strip():
            raise ValueError("Expense date cannot be empty.")

    def to_dict(self) -> dict:
        """Convert expense to a JSON-serializable dictionary."""
        return {
            "expense_id": self.expense_id,
            "category": self.category,
            "amount": self.amount,
            "description": self.description,
            "date": self.date,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Expense":
        """Create an Expense instance from a dictionary."""
        return cls(
            expense_id=str(data["expense_id"]),
            category=str(data["category"]),
            amount=float(data["amount"]),
            description=str(data.get("description", "")),
            date=str(data["date"]),
        )