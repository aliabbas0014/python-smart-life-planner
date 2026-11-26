"""Entry point and interactive menu for Smart Life Planner."""

from pathlib import Path
from typing import Any

from models.budget import Budget
from models.trip import TripPlan, VALID_TRAVEL_CATEGORIES
from services.budget_manager import BUDGET_TYPES, MonthlyBudgetManager
from services.report_generator import ReportService
from services.trip_planner import TripPlanner
from utils.data_manager import DataManager
from utils.validators import (
    parse_positive_float,
    parse_positive_int,
    validate_days_and_nights,
    validate_non_empty_text,
)


def _prompt_text(label: str, default: str | None = None, allow_empty: bool = False) -> str:
    """Prompt user for text input with optional default value."""
    while True:
        suffix = f" [{default}]" if default is not None else ""
        raw = input(f"{label}{suffix}: ")
        if not raw.strip() and default is not None:
            return default
        if allow_empty:
            return raw.strip()
        try:
            return validate_non_empty_text(raw, label)
        except ValueError as exc:
            print(f"Error: {exc}")


def _prompt_float(label: str, allow_zero: bool = False, default: float | None = None) -> float:
    """Prompt user for a validated float value."""
    while True:
        suffix = f" [{default}]" if default is not None else ""
        raw = input(f"{label}{suffix}: ").strip()
        if not raw and default is not None:
            return float(default)
        try:
            return parse_positive_float(raw, label, allow_zero=allow_zero)
        except ValueError as exc:
            print(f"Error: {exc}")


def _prompt_int(
    label: str,
    allow_zero: bool = False,
    max_value: int | None = None,
    default: int | None = None,
) -> int:
    """Prompt user for a validated integer value."""
    while True:
        suffix = f" [{default}]" if default is not None else ""
        raw = input(f"{label}{suffix}: ").strip()
        if not raw and default is not None:
            return int(default)
        try:
            return parse_positive_int(raw, label, allow_zero=allow_zero, max_value=max_value)
        except ValueError as exc:
            print(f"Error: {exc}")


def _trip_to_dict(plan: TripPlan, disclaimer: str) -> dict[str, Any]:
    """Serialize a TripPlan object into a dictionary for JSON storage and PDF export."""
    return {
        "destination_name": plan.destination_name,
        "departure_city": plan.departure_city,
        "budget": plan.budget,
        "travellers": plan.travellers,
        "days": plan.days,
        "nights": plan.nights,
        "travel_category": plan.travel_category,
        "transport_preference": plan.transport_preference,
        "accommodation_preference": plan.accommodation_preference,
        "is_confirmed": plan.is_confirmed,
        "feasibility_status": plan.feasibility_status,
        "cost_breakdown": dict(plan.cost_breakdown),
        "itinerary": list(plan.itinerary),
        "disclaimer": disclaimer,
    }


def _display_trip_evaluation(result: dict[str, Any]) -> None:
    """Print trip cost breakdown, feasibility status, itinerary, and optimization options."""
    plan: TripPlan = result["plan"]
    breakdown: dict[str, Any] = result["breakdown"]
    feasibility = result["feasibility"]
    itinerary: list[str] = result["itinerary"]
    optimization: dict[str, Any] = result["optimization"]

    print("\n--- Trip Evaluation Summary ---")
    print(f"Destination: {plan.destination_name} | From: {plan.departure_city}")
    print(
        f"Travellers: {plan.travellers} | Duration: {plan.days} day(s), {plan.nights} night(s) | "
        f"Category: {plan.travel_category}"
    )
    print(
        f"Rooms Required: {breakdown['rooms_required']} | "
        f"Transport: PKR {breakdown['transport_cost']:,.2f} | "
        f"Accommodation: PKR {breakdown['accommodation_cost']:,.2f}"
    )
    print(
        f"Food: PKR {breakdown['food_cost']:,.2f} | "
        f"Activities & Misc: PKR {breakdown['activities_misc_cost']:,.2f} | "
        f"Emergency: PKR {breakdown['emergency_allowance']:,.2f}"
    )
    print(
        f"Total Estimated Cost: PKR {breakdown['total_cost']:,.2f} | "
        f"Per Person: PKR {breakdown['cost_per_person']:,.2f}"
    )
    print(f"Status: {feasibility.message}")
    print(f"Note: {result['disclaimer']}")

    print("\n--- Day-Wise Itinerary ---")
    for line in itinerary:
        print(f"  {line}")

    if optimization.get("is_over_budget"):
        print(
            f"\nShortage: PKR {optimization['shortage']:,.2f} "
            f"(Minimum Required Budget: PKR {optimization['minimum_required_budget']:,.2f})"
        )
        alts = optimization.get("feasible_alternatives", [])
        if alts:
            print("--- Feasible Alternatives (Recalculated) ---")
            for idx, alt in enumerate(alts, start=1):
                print(
                    f"  {idx}. [{alt.option_type}] {alt.description} "
                    f"-> Est. Cost: PKR {alt.estimated_cost:,.2f}, "
                    f"Remaining: PKR {alt.remaining_budget:,.2f}"
                )
        else:
            print("No budget-fitting alternative found within current constraints.")


def _save_confirmed_trip(
    data_manager: DataManager,
    report_service: ReportService,
    trip_planner: TripPlanner,
    plan: TripPlan,
    auto_pdf: bool = True,
) -> Path | None:
    """Persist confirmed trip to data/trips.json and optionally generate PDF report."""
    saved_trips = data_manager.load_trips()
    record = _trip_to_dict(plan, trip_planner.disclaimer)
    saved_trips.append(record)
    data_manager.save_trips(saved_trips)

    if auto_pdf:
        pdf_path = report_service.generate_trip_pdf(record)
        print(f"Confirmed trip saved to {data_manager.trips_file} and PDF generated at {pdf_path}.")
        return pdf_path
    print(f"Confirmed trip saved to {data_manager.trips_file}.")
    return None


def _run_trip_planner_menu(
    trip_planner: TripPlanner,
    data_manager: DataManager,
    report_service: ReportService,
) -> None:
    """Interactive menu for Pakistan Trip Planner (Module 1)."""
    while True:
        print("\n=== PAKISTAN TRIP PLANNER ===")
        print("1. Browse Destinations & Filter by Type")
        print("2. Create New Trip Plan")
        print("3. Modify Active Trip Plan (with Confirm / Cancel)")
        print("4. View Confirmed Trips History (from data/trips.json)")
        print("5. Generate PDF for Active Confirmed Trip")
        print("6. Back to Main Menu")

        choice = input("Select an option (1-6): ").strip()

        if choice == "1":
            dtype = _prompt_text(
                "Filter type (Any, Mountains, Historical Places, Lakes & Nature)",
                default="Any",
            )
            matches = trip_planner.filter_destinations(destination_type=dtype)
            if not matches:
                print(f"No destinations found for type '{dtype}'.")
            else:
                print(f"\nDestinations ({len(matches)}):")
                for dest in matches:
                    print(
                        f"  - {dest.name} ({dest.region} | {dest.destination_type}): "
                        f"Transport PKR {dest.transport_cost_per_person:,.0f}/person, "
                        f"Stay PKR {dest.accommodation_cost_per_room_night:,.0f}/room-night "
                        f"(cap {dest.room_capacity}), Food PKR {dest.food_cost_per_person_day:,.0f}/person-day"
                    )

        elif choice == "2":
            try:
                dest_name = _prompt_text("Destination name")
                departure = _prompt_text("Departure city")
                budget = _prompt_float("Available budget (PKR)", allow_zero=False)
                travellers = _prompt_int(
                    "Number of travellers", allow_zero=False, max_value=trip_planner.max_travellers
                )
                days = _prompt_int(
                    "Number of days", allow_zero=False, max_value=trip_planner.max_days
                )
                nights = _prompt_int(
                    "Number of nights (0 allowed)", allow_zero=True, max_value=days
                )
                days, nights = validate_days_and_nights(days, nights, max_days=trip_planner.max_days)
                category = _prompt_text(
                    f"Travel category ({', '.join(VALID_TRAVEL_CATEGORIES)})",
                    default="Standard",
                )
                transport = _prompt_text("Transport preference", default="Road")
                accommodation = _prompt_text("Accommodation preference", default="Hotel")

                evaluation = trip_planner.create_draft_plan(
                    destination_name=dest_name,
                    departure_city=departure,
                    budget=budget,
                    travellers=travellers,
                    days=days,
                    nights=nights,
                    travel_category=category,
                    transport_preference=transport,
                    accommodation_preference=accommodation,
                )
                _display_trip_evaluation(evaluation)

                action = input("\nConfirm this trip plan? (y/n): ").strip().lower()
                if action == "y":
                    confirmed = trip_planner.confirm_draft()
                    _save_confirmed_trip(
                        data_manager=data_manager,
                        report_service=report_service,
                        trip_planner=trip_planner,
                        plan=confirmed,
                        auto_pdf=True,
                    )
                else:
                    trip_planner.cancel_draft()
                    print("Draft trip cancelled. Any previous confirmed plan remains unchanged.")
            except ValueError as exc:
                print(f"Error: {exc}")

        elif choice == "3":
            if trip_planner.draft_plan is None and trip_planner.confirmed_plan is None:
                print("No active draft or confirmed trip plan to modify. Create one first.")
                continue

            print("\nWhat would you like to modify?")
            print("  b = Budget | t = Travellers | d = Days & Nights | c = Destination")
            print("  p = Travel Category / Transport / Accommodation")
            field_choice = input("Choose edit option (b/t/d/c/p): ").strip().lower()

            try:
                updates: dict[str, Any] = {}
                if field_choice == "b":
                    updates["budget"] = _prompt_float("New budget (PKR)", allow_zero=False)
                elif field_choice == "t":
                    updates["travellers"] = _prompt_int(
                        "New travellers count",
                        allow_zero=False,
                        max_value=trip_planner.max_travellers,
                    )
                elif field_choice == "d":
                    new_d = _prompt_int(
                        "New days", allow_zero=False, max_value=trip_planner.max_days
                    )
                    new_n = _prompt_int(
                        "New nights", allow_zero=True, max_value=new_d
                    )
                    updates["days"], updates["nights"] = validate_days_and_nights(
                        new_d, new_n, max_days=trip_planner.max_days
                    )
                elif field_choice == "c":
                    updates["destination_name"] = _prompt_text("New destination name")
                elif field_choice == "p":
                    updates["travel_category"] = _prompt_text(
                        f"Travel category ({', '.join(VALID_TRAVEL_CATEGORIES)})",
                        default="Standard",
                    )
                    updates["transport_preference"] = _prompt_text(
                        "Transport preference", default="Road"
                    )
                    updates["accommodation_preference"] = _prompt_text(
                        "Accommodation preference", default="Hotel"
                    )
                else:
                    print("Invalid modification option.")
                    continue

                evaluation = trip_planner.modify_draft(**updates)
                _display_trip_evaluation(evaluation)

                decision = input("\nConfirm modified plan? (y = confirm / n = cancel): ").strip().lower()
                if decision == "y":
                    confirmed = trip_planner.confirm_draft()
                    _save_confirmed_trip(
                        data_manager=data_manager,
                        report_service=report_service,
                        trip_planner=trip_planner,
                        plan=confirmed,
                        auto_pdf=True,
                    )
                else:
                    trip_planner.cancel_draft()
                    print("Modification cancelled. Confirmed plan kept intact.")
            except ValueError as exc:
                print(f"Error: {exc}")

        elif choice == "4":
            trips = data_manager.load_trips()
            if not trips:
                print("No confirmed trips saved yet.")
            else:
                print(f"\n--- Saved Confirmed Trips ({len(trips)}) ---")
                for idx, item in enumerate(trips, start=1):
                    total = item.get("cost_breakdown", {}).get("total_cost", 0.0)
                    print(
                        f"  {idx}. {item.get('destination_name')} from {item.get('departure_city')} | "
                        f"{item.get('days')}d/{item.get('nights')}n | "
                        f"Travellers: {item.get('travellers')} | "
                        f"Total: PKR {float(total):,.2f} | Status: {item.get('feasibility_status')}"
                    )

        elif choice == "5":
            if trip_planner.confirmed_plan is None:
                print("No confirmed trip plan in current session. Confirm a trip first.")
            else:
                record = _trip_to_dict(trip_planner.confirmed_plan, trip_planner.disclaimer)
                pdf_path = report_service.generate_trip_pdf(record)
                print(f"Trip PDF report generated at: {pdf_path}")

        elif choice == "6":
            break
        else:
            print("Invalid choice. Please enter a number from 1 to 6.")


def _save_budget_state(data_manager: DataManager, manager: MonthlyBudgetManager) -> None:
    """Save or update the active monthly budget inside data/budgets.json."""
    if manager.budget is None:
        return
    serialized = manager.to_dict()
    records = data_manager.load_budgets()
    updated = False
    for idx, rec in enumerate(records):
        if (
            str(rec.get("month", "")).lower() == serialized["month"].lower()
            and str(rec.get("budget_type", "")).lower() == serialized["budget_type"].lower()
        ):
            records[idx] = serialized
            updated = True
            break
    if not updated:
        records.append(serialized)
    data_manager.save_budgets(records)


def _display_budget_summary(manager: MonthlyBudgetManager) -> None:
    """Print monthly budget summary, category comparison, and overspending warnings."""
    summary = manager.get_summary()
    print("\n--- Monthly Budget Summary ---")
    print(f"Month: {summary['month']} | Type: {summary['budget_type']}")
    print(
        f"Total Available: PKR {summary['total_available']:,.2f} | "
        f"Total Planned: PKR {summary['total_planned']:,.2f} | "
        f"Total Actual: PKR {summary['total_actual']:,.2f}"
    )
    print(
        f"Remaining Balance: PKR {summary['remaining_balance']:,.2f} | "
        f"Savings: PKR {summary['savings']:,.2f} ({summary['savings_percentage']:.2f}%)"
    )
    if summary["overall_overspent"]:
        print(
            f"WARNING: Overall overspending of PKR {summary['overall_overspend_amount']:,.2f}!"
        )

    print("\n--- Category Planned vs. Actual ---")
    for row in summary["category_comparison"]:
        flag = (
            f"OVERSPENT by PKR {row['overspend_amount']:,.2f}"
            if row["is_overspent"]
            else f"Remaining PKR {row['difference']:,.2f}"
        )
        print(
            f"  - {row['category']}: Planned PKR {row['planned']:,.2f} | "
            f"Actual PKR {row['actual']:,.2f} | {flag}"
        )


def _run_budget_manager_menu(
    budget_manager: MonthlyBudgetManager,
    data_manager: DataManager,
    report_service: ReportService,
) -> None:
    """Interactive menu for Monthly Budget Manager (Module 2)."""
    while True:
        print("\n=== MONTHLY BUDGET MANAGER ===")
        print("1. Create New Monthly Budget (Home & Kitchen / Personal Finance)")
        print("2. Load Saved Monthly Budget (from data/budgets.json)")
        print("3. Add Custom Category or Set Planned Amount")
        print("4. Add Expense")
        print("5. Update or Delete Expense")
        print("6. View Budget Summary & Overspending Alerts")
        print("7. Generate Monthly Budget PDF Report")
        print("8. Back to Main Menu")

        choice = input("Select an option (1-8): ").strip()

        if choice == "1":
            try:
                month = _prompt_text("Budget month (e.g., 2026-12 or December 2026)")
                b_type = _prompt_text(
                    f"Budget type ({', '.join(BUDGET_TYPES)})", default="Home & Kitchen"
                )
                total_avail = _prompt_float(
                    "Total monthly available amount (PKR)", allow_zero=False
                )
                budget = budget_manager.create_budget(
                    month=month,
                    budget_type=b_type,
                    total_available=total_avail,
                )
                set_now = input("Set planned amounts for categories now? (y/n): ").strip().lower()
                if set_now == "y":
                    for cat in list(budget.planned_categories.keys()):
                        amt = _prompt_float(
                            f"  Planned for '{cat}' (PKR)", allow_zero=True, default=0.0
                        )
                        budget_manager.set_planned_amount(cat, amt)
                _save_budget_state(data_manager, budget_manager)
                print(f"Monthly budget for {budget.month} ({budget.budget_type}) created and saved.")
            except ValueError as exc:
                print(f"Error: {exc}")

        elif choice == "2":
            saved = data_manager.load_budgets()
            if not saved:
                print("No saved monthly budgets found in data/budgets.json.")
                continue
            print("\nSaved Budgets:")
            for idx, item in enumerate(saved, start=1):
                print(
                    f"  {idx}. {item.get('month')} | {item.get('budget_type')} | "
                    f"Available: PKR {float(item.get('total_available', 0.0)):,.2f}"
                )
            pick = _prompt_int("Select budget number", allow_zero=False, max_value=len(saved))
            try:
                loaded_mgr = MonthlyBudgetManager.from_dict(saved[pick - 1])
                budget_manager.budget = loaded_mgr.budget
                budget_manager._rebuild_expense_index()
                print(
                    f"Loaded budget for {budget_manager.budget.month} "
                    f"({budget_manager.budget.budget_type})."
                )
            except (KeyError, TypeError, ValueError) as exc:
                print(f"Error loading budget: {exc}")

        elif choice == "3":
            if budget_manager.budget is None:
                print("Create or load a monthly budget first.")
                continue
            print("\nCategories:")
            for cat, amt in budget_manager.budget.planned_categories.items():
                print(f"  - {cat}: PKR {amt:,.2f}")
            try:
                sub = input("Type 'a' to add custom category or 's' to set planned amount: ").strip().lower()
                if sub == "a":
                    cat_name = _prompt_text("New category name")
                    planned_amt = _prompt_float("Planned amount (PKR)", allow_zero=True, default=0.0)
                    budget_manager.add_category(cat_name, planned_amt)
                    _save_budget_state(data_manager, budget_manager)
                    print(f"Category '{cat_name}' added.")
                elif sub == "s":
                    cat_name = _prompt_text("Category name")
                    planned_amt = _prompt_float("Planned amount (PKR)", allow_zero=True)
                    budget_manager.set_planned_amount(cat_name, planned_amt)
                    _save_budget_state(data_manager, budget_manager)
                    print(f"Planned amount updated for '{cat_name}'.")
                else:
                    print("Invalid option.")
            except ValueError as exc:
                print(f"Error: {exc}")

        elif choice == "4":
            if budget_manager.budget is None:
                print("Create or load a monthly budget first.")
                continue
            try:
                exp_id = _prompt_text("Expense ID (e.g., EXP-001)")
                category = _prompt_text("Category name")
                amount = _prompt_float("Expense amount (PKR)", allow_zero=False)
                description = _prompt_text("Description", default="", allow_empty=True)
                date_str = _prompt_text("Date (YYYY-MM-DD)", default="2026-11-26")
                exp = budget_manager.add_expense(
                    expense_id=exp_id,
                    category=category,
                    amount=amount,
                    description=description,
                    date=date_str,
                )
                _save_budget_state(data_manager, budget_manager)
                print(f"Added expense {exp.expense_id} ({exp.category}: PKR {exp.amount:,.2f}).")
            except ValueError as exc:
                print(f"Error: {exc}")

        elif choice == "5":
            if budget_manager.budget is None:
                print("Create or load a monthly budget first.")
                continue
            if not budget_manager.budget.expenses:
                print("No expenses recorded yet.")
                continue
            print("\nRecorded Expenses:")
            for exp in budget_manager.budget.expenses:
                print(
                    f"  - ID: {exp.expense_id} | Date: {exp.date} | "
                    f"Category: {exp.category} | Amount: PKR {exp.amount:,.2f} | "
                    f"Desc: {exp.description}"
                )
            op = input("Type 'u' to update or 'd' to delete an expense: ").strip().lower()
            try:
                exp_id = _prompt_text("Enter Expense ID")
                if op == "u":
                    new_amt = _prompt_float("New amount (PKR)", allow_zero=False)
                    new_desc = _prompt_text("New description", default="", allow_empty=True)
                    budget_manager.update_expense(
                        expense_id=exp_id, amount=new_amt, description=new_desc
                    )
                    _save_budget_state(data_manager, budget_manager)
                    print(f"Expense '{exp_id}' updated.")
                elif op == "d":
                    budget_manager.delete_expense(exp_id)
                    _save_budget_state(data_manager, budget_manager)
                    print(f"Expense '{exp_id}' deleted.")
                else:
                    print("Invalid option.")
            except ValueError as exc:
                print(f"Error: {exc}")

        elif choice == "6":
            if budget_manager.budget is None:
                print("Create or load a monthly budget first.")
                continue
            _display_budget_summary(budget_manager)

        elif choice == "7":
            if budget_manager.budget is None:
                print("Create or load a monthly budget first.")
                continue
            summary = budget_manager.get_summary()
            expenses_list = [exp.to_dict() for exp in budget_manager.budget.expenses]
            pdf_path = report_service.generate_budget_pdf(
                summary_data=summary, expenses=expenses_list
            )
            print(f"Monthly budget PDF report generated at: {pdf_path}")

        elif choice == "8":
            break
        else:
            print("Invalid choice. Please enter a number from 1 to 8.")


def _view_previous_reports(report_service: ReportService) -> None:
    """Display previously generated PDF reports from reports/."""
    reports = report_service.list_previous_reports()
    if not reports:
        print("\nNo PDF reports generated yet.")
        return
    print(f"\n--- Previous Generated PDF Reports ({len(reports)}) ---")
    for idx, rep in enumerate(reports, start=1):
        print(
            f"  {idx}. [{rep['report_type']}] {rep['filename']} "
            f"(Created: {rep['created_at']}) -> {rep['path']}"
        )


def run_app(base_dir: str | Path = ".") -> None:
    """Initialize services and run the main Smart Life Planner application loop."""
    data_manager = DataManager(base_dir=base_dir)
    dest_payload = data_manager.load_destinations_payload()
    destinations = data_manager.load_destinations()
    dev_config = data_manager.load_developer_config()

    trip_planner = TripPlanner(
        destinations=destinations,
        emergency_rate=float(dest_payload.get("emergency_allowance_rate", 0.10)),
        disclaimer=str(
            dest_payload.get(
                "disclaimer",
                "All prices are estimates only and not guaranteed market prices.",
            )
        ),
    )
    budget_manager = MonthlyBudgetManager()
    report_service = ReportService(data_manager=data_manager, developer_info=dev_config)

    while True:
        print("\n==========================================")
        print("         SMART LIFE PLANNER (PKR)         ")
        print("==========================================")
        print("1. Pakistan Trip Planner (Module 1)")
        print("2. Monthly Budget Manager (Module 2)")
        print("3. View Previous Generated PDF Reports")
        print("4. Exit")

        choice = input("Select an option (1-4): ").strip()
        if choice == "1":
            _run_trip_planner_menu(trip_planner, data_manager, report_service)
        elif choice == "2":
            _run_budget_manager_menu(budget_manager, data_manager, report_service)
        elif choice == "3":
            _view_previous_reports(report_service)
        elif choice == "4":
            print("Exiting Smart Life Planner. Allah Hafiz!")
            break
        else:
            print("Invalid option. Please choose 1, 2, 3, or 4.")


if __name__ == "__main__":
    run_app()