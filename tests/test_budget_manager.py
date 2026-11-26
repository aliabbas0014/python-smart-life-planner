"""Unit tests for Monthly Budget Manager, expenses, savings, and overspending."""

import pytest

from services.budget_manager import MonthlyBudgetManager


def test_budget_categories_expenses_savings_and_overspending() -> None:
    """Verify planned/actual totals, savings, category overspend, and overall overspend."""
    mgr = MonthlyBudgetManager()
    mgr.create_budget(
        month="2026-12",
        budget_type="Home & Kitchen",
        total_available=100000.0,
    )
    mgr.set_planned_amount("Grocery", 25000.0)
    mgr.set_planned_amount("Electricity", 15000.0)
    mgr.add_category("Solar Maintenance", 5000.0)

    mgr.add_expense("E1", "Grocery", 28000.0, "Monthly ration", "2026-12-02")
    mgr.add_expense("E2", "Electricity", 10000.0, "WAPDA bill", "2026-12-05")

    summary = mgr.get_summary()
    assert summary["total_planned"] == 45000.0
    assert summary["total_actual"] == 38000.0
    assert summary["remaining_balance"] == 62000.0
    assert summary["savings"] == 62000.0
    assert summary["savings_percentage"] == 62.0
    assert summary["overall_overspent"] is False

    overspent_names = [row["category"] for row in summary["overspent_categories"]]
    assert "Grocery" in overspent_names
    assert "Electricity" not in overspent_names

    # Add large expense to trigger overall overspending
    mgr.add_expense("E3", "Solar Maintenance", 70000.0, "Inverter repair", "2026-12-10")
    summary_after = mgr.get_summary()
    assert summary_after["overall_overspent"] is True
    assert summary_after["overall_overspend_amount"] == 8000.0
    assert summary_after["savings"] == 0.0
    assert summary_after["savings_percentage"] == 0.0


def test_expense_update_delete_and_duplicate_id_errors() -> None:
    """Verify duplicate ID rejection, updating expenses, and deleting expenses."""
    mgr = MonthlyBudgetManager()
    mgr.create_budget("2026-12", "Personal Finance", 80000.0)
    mgr.set_planned_amount("Shopping", 20000.0)

    mgr.add_expense("EXP-10", "Shopping", 5000.0, "Shoes", "2026-12-01")
    with pytest.raises(ValueError):
        mgr.add_expense("EXP-10", "Shopping", 3000.0, "Duplicate", "2026-12-02")

    mgr.update_expense("EXP-10", amount=7500.0, description="Shoes and socks")
    assert mgr.get_summary()["total_actual"] == 7500.0

    mgr.delete_expense("EXP-10")
    assert mgr.get_summary()["total_actual"] == 0.0

    with pytest.raises(ValueError):
        mgr.delete_expense("EXP-10")