"""Monthly Budget Manager service for categories, expenses, savings, and overspending."""

from collections import Counter, defaultdict
from typing import Any

from models.budget import (
    Budget,
    HOME_AND_KITCHEN_CATEGORIES,
    PERSONAL_FINANCE_CATEGORIES,
)
from models.expense import Expense
from utils.validators import (
    parse_positive_float,
    validate_non_empty_text,
)


BUDGET_TYPES = ("Home & Kitchen", "Personal Finance")


class MonthlyBudgetManager:
    """Manages a monthly budget, planned allocations, actual expenses, and analytics."""

    def __init__(self, budget: Budget | None = None) -> None:
        """Initialize with an optional Budget instance."""
        self.budget: Budget | None = budget
        self._expense_index: dict[str, Expense] = {}
        if self.budget is not None:
            self._rebuild_expense_index()

    def _rebuild_expense_index(self) -> None:
        """Rebuild lookup dictionary mapping expense_id to Expense."""
        self._expense_index = {}
        if self.budget is None:
            return
        seen_ids: set[str] = set()
        unique_expenses: list[Expense] = []
        for exp in self.budget.expenses:
            if exp.expense_id in seen_ids:
                raise ValueError(f"Duplicate expense ID '{exp.expense_id}' found.")
            seen_ids.add(exp.expense_id)
            self._expense_index[exp.expense_id] = exp
            unique_expenses.append(exp)
        self.budget.expenses = unique_expenses

    def _require_budget(self) -> Budget:
        """Ensure an active budget exists before performing budget operations."""
        if self.budget is None:
            raise ValueError("No active monthly budget. Please create or load a budget first.")
        return self.budget

    @staticmethod
    def get_preset_categories(budget_type: str) -> list[str]:
        """Return preset categories for the chosen budget type."""
        cleaned_type = validate_non_empty_text(budget_type, "Budget type")
        normalized = cleaned_type.lower()
        if normalized in ("home & kitchen", "home and kitchen"):
            return list(HOME_AND_KITCHEN_CATEGORIES)
        if normalized in ("personal finance", "personal"):
            return list(PERSONAL_FINANCE_CATEGORIES)
        raise ValueError(
            f"Invalid budget type '{budget_type}'. "
            "Choose 'Home & Kitchen' or 'Personal Finance'."
        )

    def create_budget(
        self,
        month: str,
        budget_type: str,
        total_available: float | int | str,
        planned_categories: dict[str, float | int | str] | None = None,
    ) -> Budget:
        """Create a new monthly budget with preset and optional planned amounts."""
        valid_month = validate_non_empty_text(month, "Budget month")
        cleaned_type = validate_non_empty_text(budget_type, "Budget type")
        normalized_type = cleaned_type.lower()
        if normalized_type in ("home & kitchen", "home and kitchen"):
            canonical_type = "Home & Kitchen"
            presets = HOME_AND_KITCHEN_CATEGORIES
        elif normalized_type in ("personal finance", "personal"):
            canonical_type = "Personal Finance"
            presets = PERSONAL_FINANCE_CATEGORIES
        else:
            raise ValueError(
                f"Invalid budget type '{budget_type}'. "
                "Choose 'Home & Kitchen' or 'Personal Finance'."
            )

        valid_total = parse_positive_float(
            total_available, "Total monthly available amount", allow_zero=False
        )

        categories_map: dict[str, float] = {cat: 0.0 for cat in presets}
        if planned_categories:
            for cat_name, raw_amount in planned_categories.items():
                clean_cat = validate_non_empty_text(cat_name, "Category name")
                amount = parse_positive_float(
                    raw_amount, f"Planned amount for '{clean_cat}'", allow_zero=True
                )
                categories_map[clean_cat] = round(amount, 2)

        self.budget = Budget(
            month=valid_month,
            budget_type=canonical_type,
            total_available=round(valid_total, 2),
            planned_categories=categories_map,
            expenses=[],
        )
        self._expense_index = {}
        return self.budget

    def add_category(
        self, category_name: str, planned_amount: float | int | str = 0.0
    ) -> dict[str, float]:
        """Add a new (custom or standard) category with a non-negative planned amount."""
        budget = self._require_budget()
        clean_name = validate_non_empty_text(category_name, "Category name")
        existing_lower = {k.lower(): k for k in budget.planned_categories}
        if clean_name.lower() in existing_lower:
            raise ValueError(
                f"Category '{existing_lower[clean_name.lower()]}' already exists."
            )
        amount = parse_positive_float(
            planned_amount, f"Planned amount for '{clean_name}'", allow_zero=True
        )
        budget.planned_categories[clean_name] = round(amount, 2)
        return dict(budget.planned_categories)

    def set_planned_amount(
        self, category_name: str, planned_amount: float | int | str
    ) -> float:
        """Set or update the planned amount for an existing or new category."""
        budget = self._require_budget()
        clean_name = validate_non_empty_text(category_name, "Category name")
        amount = parse_positive_float(
            planned_amount, f"Planned amount for '{clean_name}'", allow_zero=True
        )
        matched_key = next(
            (k for k in budget.planned_categories if k.lower() == clean_name.lower()),
            clean_name,
        )
        budget.planned_categories[matched_key] = round(amount, 2)
        return budget.planned_categories[matched_key]

    def remove_category(self, category_name: str) -> bool:
        """Remove a category if it exists and has no recorded expenses."""
        budget = self._require_budget()
        clean_name = validate_non_empty_text(category_name, "Category name")
        matched_key = next(
            (k for k in budget.planned_categories if k.lower() == clean_name.lower()),
            None,
        )
        if matched_key is None:
            raise ValueError(f"Category '{category_name}' does not exist.")
        has_expenses = any(
            exp.category.lower() == matched_key.lower() for exp in budget.expenses
        )
        if has_expenses:
            raise ValueError(
                f"Cannot remove category '{matched_key}' because expenses are recorded under it."
            )
        del budget.planned_categories[matched_key]
        return True

    def add_expense(
        self,
        expense_id: str,
        category: str,
        amount: float | int | str,
        description: str,
        date: str,
    ) -> Expense:
        """Record a new actual expense after validating ID uniqueness and fields."""
        budget = self._require_budget()
        clean_id = validate_non_empty_text(expense_id, "Expense ID")
        if clean_id in self._expense_index:
            raise ValueError(f"Expense ID '{clean_id}' already exists.")

        clean_cat = validate_non_empty_text(category, "Expense category")
        matched_cat = next(
            (k for k in budget.planned_categories if k.lower() == clean_cat.lower()),
            None,
        )
        if matched_cat is None:
            raise ValueError(
                f"Unknown category '{category}'. Add it as a category first."
            )

        valid_amount = parse_positive_float(amount, "Expense amount", allow_zero=False)
        clean_date = validate_non_empty_text(date, "Expense date")
        clean_desc = description.strip() if isinstance(description, str) else ""

        expense = Expense(
            expense_id=clean_id,
            category=matched_cat,
            amount=round(valid_amount, 2),
            description=clean_desc,
            date=clean_date,
        )
        budget.expenses.append(expense)
        self._expense_index[clean_id] = expense
        return expense

    def update_expense(
        self,
        expense_id: str,
        category: str | None = None,
        amount: float | int | str | None = None,
        description: str | None = None,
        date: str | None = None,
    ) -> Expense:
        """Update an existing expense by ID."""
        budget = self._require_budget()
        clean_id = validate_non_empty_text(expense_id, "Expense ID")
        if clean_id not in self._expense_index:
            raise ValueError(f"Expense with ID '{clean_id}' not found.")

        expense = self._expense_index[clean_id]

        if category is not None:
            clean_cat = validate_non_empty_text(category, "Expense category")
            matched_cat = next(
                (k for k in budget.planned_categories if k.lower() == clean_cat.lower()),
                None,
            )
            if matched_cat is None:
                raise ValueError(f"Unknown category '{category}'.")
            expense.category = matched_cat

        if amount is not None:
            valid_amount = parse_positive_float(amount, "Expense amount", allow_zero=False)
            expense.amount = round(valid_amount, 2)

        if description is not None:
            expense.description = description.strip()

        if date is not None:
            expense.date = validate_non_empty_text(date, "Expense date")

        return expense

    def delete_expense(self, expense_id: str) -> Expense:
        """Delete an existing expense by ID and return the removed record."""
        budget = self._require_budget()
        clean_id = validate_non_empty_text(expense_id, "Expense ID")
        if clean_id not in self._expense_index:
            raise ValueError(f"Expense with ID '{clean_id}' not found.")

        removed = self._expense_index.pop(clean_id)
        budget.expenses = [e for e in budget.expenses if e.expense_id != clean_id]
        return removed

    def get_expenses_by_category(self) -> dict[str, list[Expense]]:
        """Group actual expenses by category using defaultdict."""
        budget = self._require_budget()
        grouped: defaultdict[str, list[Expense]] = defaultdict(list)
        for cat in budget.planned_categories:
            _ = grouped[cat]
        for exp in budget.expenses:
            grouped[exp.category].append(exp)
        return dict(grouped)

    def get_category_actual_totals(self) -> dict[str, float]:
        """Calculate total actual spending per category using Counter."""
        budget = self._require_budget()
        totals: Counter[str] = Counter()
        for cat in budget.planned_categories:
            totals[cat] = 0.0
        for exp in budget.expenses:
            totals[exp.category] = round(totals[exp.category] + exp.amount, 2)
        return dict(totals)

    def get_summary(self) -> dict[str, Any]:
        """Compute planned totals, actual totals, remaining balance, savings, and overspending."""
        budget = self._require_budget()
        actual_by_cat = self.get_category_actual_totals()

        total_planned = round(sum(budget.planned_categories.values()), 2)
        total_actual = round(sum(exp.amount for exp in budget.expenses), 2)
        remaining_balance = round(budget.total_available - total_actual, 2)
        unallocated_planned = round(budget.total_available - total_planned, 2)

        category_comparison: list[dict[str, Any]] = []
        overspent_categories: list[dict[str, Any]] = []

        all_categories = list(budget.planned_categories.keys())
        for cat in actual_by_cat:
            if cat not in budget.planned_categories:
                all_categories.append(cat)

        for cat in all_categories:
            planned = round(float(budget.planned_categories.get(cat, 0.0)), 2)
            actual = round(float(actual_by_cat.get(cat, 0.0)), 2)
            diff = round(planned - actual, 2)
            is_overspent = actual > planned
            overspend_amount = round(actual - planned, 2) if is_overspent else 0.0
            row = {
                "category": cat,
                "planned": planned,
                "actual": actual,
                "difference": diff,
                "is_overspent": is_overspent,
                "overspend_amount": overspend_amount,
            }
            category_comparison.append(row)
            if is_overspent:
                overspent_categories.append(row)

        overall_overspent = total_actual > budget.total_available
        overall_overspend_amount = (
            round(total_actual - budget.total_available, 2) if overall_overspent else 0.0
        )

        savings = max(0.0, remaining_balance)
        savings_percentage = (
            round((savings / budget.total_available) * 100.0, 2)
            if budget.total_available > 0
            else 0.0
        )

        return {
            "month": budget.month,
            "budget_type": budget.budget_type,
            "total_available": round(budget.total_available, 2),
            "total_planned": total_planned,
            "total_actual": total_actual,
            "unallocated_planned": unallocated_planned,
            "remaining_balance": remaining_balance,
            "savings": savings,
            "savings_percentage": savings_percentage,
            "overall_overspent": overall_overspent,
            "overall_overspend_amount": overall_overspend_amount,
            "overspent_categories": overspent_categories,
            "category_comparison": category_comparison,
            "expense_count": len(budget.expenses),
        }

    def to_dict(self) -> dict[str, Any]:
        """Serialize current budget and expenses for JSON persistence."""
        budget = self._require_budget()
        return {
            "month": budget.month,
            "budget_type": budget.budget_type,
            "total_available": budget.total_available,
            "planned_categories": dict(budget.planned_categories),
            "expenses": [exp.to_dict() for exp in budget.expenses],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "MonthlyBudgetManager":
        """Deserialize a saved budget dictionary safely into a MonthlyBudgetManager."""
        expenses_raw = data.get("expenses", [])
        expenses: list[Expense] = []
        if isinstance(expenses_raw, list):
            for item in expenses_raw:
                if isinstance(item, dict):
                    expenses.append(Expense.from_dict(item))

        planned_raw = data.get("planned_categories", {})
        planned: dict[str, float] = {}
        if isinstance(planned_raw, dict):
            for k, v in planned_raw.items():
                planned[str(k)] = float(v)

        budget = Budget(
            month=str(data["month"]),
            budget_type=str(data["budget_type"]),
            total_available=float(data["total_available"]),
            planned_categories=planned,
            expenses=expenses,
        )
        return cls(budget=budget)