<div align="center">

<img src="./assets/assessment-05/header-banner.svg" width="100%" alt="Smart Life Planner header banner">

<br>

<img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.10+">
<img src="https://img.shields.io/badge/Pytest-8%2F8%20Passed-16A34A?style=for-the-badge&logo=pytest&logoColor=white" alt="8 of 8 tests passed">
<img src="https://img.shields.io/badge/ReportLab-PDF%20Reports-F59E0B?style=for-the-badge" alt="ReportLab PDF reports">
<img src="https://img.shields.io/badge/Assessment-05-6D5DFB?style=for-the-badge" alt="Assessment 05">

<br><br>

<a href="https://github.com/aliabbas0014/python-smart-life-planner">
  <img src="./assets/svg-buttons/source-code.svg" alt="Source Code">
</a>
<a href="#project-documentation">
  <img src="./assets/svg-buttons/explore-project.svg" alt="Explore Project">
</a>
<a href="https://aliabbas0014.github.io/python-smart-life-planner/smart_life_planner_pkr.html">
  <img src="./assets/svg-buttons/live-demo.svg" alt="Open Live Demo">
</a>

<br>

**A Python-based application for planning trips across Pakistan and managing monthly finances in PKR.**

</div>

---

## Table of Contents

- [Project Overview](#-project-overview)
- [Problem Statement](#-problem-statement)
- [Key Features](#-key-features)
- [How the Application Works](#-how-the-application-works)
  - [Pakistan Trip Planner](#1-pakistan-trip-planner)
  - [Trip Cost Calculation](#trip-cost-calculation)
  - [Budget Feasibility and Optimization](#budget-feasibility-and-optimization)
  - [Monthly Budget Manager](#2-monthly-budget-manager)
  - [PDF Reports](#3-pdf-reporting)
- [Web Interface](#-web-interface)
- [Technologies and Python Concepts](#-technologies-and-python-concepts)
- [OOP Design](#-oop-design)
- [Python Collections](#-python-collections)
- [Project Documentation](#-project-documentation)
- [Project Structure](#-project-structure)
- [Installation and Execution](#-installation-and-execution)
- [Testing](#-testing)
- [Data and Cost Assumptions](#-data-and-cost-assumptions)
- [Developer Configuration](#-developer-configuration)
- [Known Scope Notes](#-known-scope-notes)
- [Developer](#-developer)

---

## 📌 Project Overview

**Smart Life Planner (PKR)** is a modular Python application developed for Assessment 05. It combines two practical tools in one menu-driven program:

1. **Pakistan Trip Planner** – estimates trip expenses, checks whether a plan fits the available budget, creates a day-wise itinerary, and calculates alternative plans when the original plan is over budget.
2. **Monthly Budget Manager** – helps users prepare a monthly budget, organize planned categories, record actual expenses, and review savings and overspending.

The application stores destination information and user records in JSON files. It can also generate PDF reports for trip plans and monthly budgets using ReportLab.

An additional standalone HTML interface, `smart_life_planner_pkr.html`, is included in the repository. It provides a browser-based interface with its own browser storage.

## 🎯 Problem Statement

Planning a trip or controlling monthly expenses becomes difficult when costs are not calculated together and spending is not compared with a planned budget. A user may choose a destination without knowing the complete estimated cost, or may record monthly expenses without noticing category-wise overspending.

Smart Life Planner addresses these problems by calculating estimated costs, validating inputs, comparing totals with available funds, suggesting recalculated trip alternatives, organizing monthly expenses, and preparing printable PDF summaries.

## ✨ Key Features

### Pakistan Trip Planner

- Browse and filter destinations by destination type.
- Enter a budget, departure city, number of travellers, days, nights, and travel category.
- Support zero-night trips while keeping accommodation cost at zero.
- Calculate transport, accommodation, food, activities and miscellaneous expenses, emergency allowance, total cost, and cost per person.
- Check whether the estimated cost is within, exactly within, or over budget.
- Calculate the budget shortage and minimum amount required for the current plan.
- Generate recalculated alternatives by changing group size, duration, destination, or travel category.
- Generate a day-wise itinerary.
- Modify a draft plan and confirm or cancel the changes.
- Save confirmed trip records in `data/trips.json`.

### Monthly Budget Manager

- Create a budget for a selected month.
- Choose **Home & Kitchen** or **Personal Finance** presets.
- Add custom categories and set planned amounts.
- Add, update, and delete actual expense records.
- Prevent duplicate expense IDs and validate expense categories.
- View category-wise actual spending.
- Calculate planned expenses, actual expenses, remaining balance, savings, and savings percentage.
- Identify category-wise and overall overspending.
- Save monthly budget records in `data/budgets.json`.

### Reports and Data

- Generate trip and monthly budget PDFs with ReportLab.
- Include financial summaries and tables in PDF reports.
- Add developer details from `config/developer.json` to generated reports.
- Keep generated PDF files in the `reports/` directory.
- Use JSON files for destination, trip, and budget data.
- Handle missing, empty, or corrupted JSON data with safe fallback behaviour.

---

## ⚙️ How the Application Works

The Python application starts from `main.py`. It loads destination data and developer configuration, initializes the application services, and displays the main menu.

```text
                 SMART LIFE PLANNER (PKR)
                           |
             +-------------+-------------+
             |                           |
      Pakistan Trip Planner       Monthly Budget Manager
             |                           |
      Enter trip details           Create monthly budget
             |                           |
      Calculate trip cost          Manage categories
             |                           |
      Check feasibility            Record actual expenses
             |                           |
      Review alternatives          Calculate savings
             |                           |
      Confirm / Cancel             Generate budget PDF
             |
      Save trip and PDF
```

### 1. Pakistan Trip Planner

The trip planner uses destination information loaded from `data/destinations.json`. Each destination contains its name, region, type, estimated transport cost per person, accommodation cost per room per night, food cost per person per day, activities and miscellaneous cost, room capacity, and supported travel categories.

The user provides:

- Available budget in PKR
- Number of travellers
- Destination and departure city
- Number of days and nights
- Travel category: Budget, Standard, or Premium
- Transport and accommodation preferences

The planner validates the input, calculates the complete estimated trip cost, evaluates budget feasibility, and prepares an itinerary. A draft can be reviewed before it is confirmed. Cancelling a draft keeps the previously confirmed plan unchanged.

### Trip Cost Calculation

The cost calculation is performed in `utils/calculations.py`.

| Cost component | Calculation |
|---|---|
| Transportation | Cost per person × travellers × category multiplier |
| Required rooms | Ceiling of travellers ÷ room capacity |
| Accommodation | Cost per room per night × required rooms × nights × category multiplier |
| Food | Cost per person per day × travellers × days × category multiplier |
| Activities & miscellaneous | Destination activities/miscellaneous estimate × category multiplier |
| Emergency allowance | Subtotal × emergency allowance rate |
| Total estimated cost | Subtotal + emergency allowance |
| Cost per person | Total estimated cost ÷ travellers |

The current category multipliers are:

| Travel category | Multiplier |
|---|---:|
| Budget | 0.85× |
| Standard | 1.00× |
| Premium | 1.35× |

The configured emergency allowance rate is **10%** of the calculated subtotal. A zero-night trip has zero accommodation cost.

### Budget Feasibility and Optimization

`services/feasibility_checker.py` compares the estimated trip cost with the user's available budget and returns one of three statuses:

- **Within Budget** – estimated cost is lower than the available budget.
- **Exactly Within Budget** – estimated cost equals the available budget.
- **Over Budget** – estimated cost exceeds the available budget.

When a plan is over budget, `services/trip_optimizer.py` calculates alternatives, including:

1. Increase the budget to cover the current plan.
2. Reduce the number of travellers.
3. Reduce the trip duration.
4. Change the destination while retaining the other trip constraints.
5. Adjust the travel category.

Alternatives are recalculated using the trip cost calculation logic. Options other than the budget-increase option are included only when their recalculated cost fits the available budget. The options are then sorted using estimated cost, destination preference, travellers retained, and days retained.

### 2. Monthly Budget Manager

The monthly budget functionality is handled by `services/budget_manager.py`.

The user selects a month and one of two budget types:

- **Home & Kitchen:** Grocery, electricity, gas, water, internet, rent, kitchen supplies, medical expenses, transportation, emergency savings, and other expenses.
- **Personal Finance:** Cosmetics and personal care, fitness and gym, health and medical, shopping, clothing, food and restaurants, transportation, education, entertainment, investments and savings, and other expenses.

The user can set planned amounts for categories and record actual expenses with an ID, category, amount, description, and date. Existing expenses can be updated or deleted. The manager then compares planned and actual spending and calculates:

- Total planned amount
- Total actual spending
- Remaining balance
- Savings and savings percentage
- Category-wise overspending
- Overall overspending

Custom categories can also be added to a budget.

### 3. PDF Reporting

PDF generation is handled by `pdf/pdf_generator.py`, while `services/report_generator.py` coordinates report creation and report history.

The application can generate:

**Trip report**
- Destination, departure city, travellers, days, and nights
- Travel category and selected preferences
- Available budget and estimated cost breakdown
- Transportation, accommodation, food, activities, and emergency allowance
- Total cost, cost per person, and remaining budget
- Day-wise itinerary and cost disclaimer

**Monthly budget report**
- Budget month and budget type
- Total available, planned, and actual amounts
- Remaining balance, savings, and savings percentage
- Category-wise planned and actual comparison
- Recorded expense details

PDF files are saved in `reports/` with timestamp-based filenames to avoid overwriting reports created at different times.

---

## 🌐 Web Interface

The repository also contains **`smart_life_planner_pkr.html`**, a standalone browser-based interface built with HTML, CSS, Bootstrap 5, and JavaScript.

It includes trip planning, trip cost evaluation, alternative suggestions, monthly budget management, saved records, and printable report views. The interface uses the browser's `localStorage` for its own saved state.

To use it, download the HTML file from the repository and open it in a modern web browser. This HTML interface is separate from the Python command-line application; its browser storage is not the same as the Python application's JSON files.

---

## 🧰 Technologies and Python Concepts

| Technology / concept | Where it is used |
|---|---|
| Python 3.10+ | Main application and business logic |
| Object-Oriented Programming | Models and service classes |
| Functions | Reusable calculations, validation, and menu operations |
| Conditions and loops | Menus, validation, calculations, and record management |
| Lists and dictionaries | Destination records, expenses, and calculation results |
| Tuples and sets | Structured values and unique expense ID tracking |
| Comprehensions | Data transformation and filtering |
| File handling | Reading and writing JSON and PDF files |
| Exception handling | Input validation and safe file operations |
| `json` and `pathlib` | Data persistence and file paths |
| `math.ceil` | Required room calculation |
| `collections` | Expense grouping, totals, and history tracking |
| Pytest | Automated unit and integration-style tests |
| ReportLab | PDF report generation |
| HTML5, CSS3, Bootstrap 5, JavaScript | Standalone browser interface |
| `localStorage` | Browser interface state persistence |

---

## 🧱 OOP Design

The application separates data models from business services so that each class has a clear responsibility.

| Class | File | Responsibility |
|---|---|---|
| `Destination` | `models/destination.py` | Stores destination details and estimated costs. |
| `TripPlan` | `models/trip.py` | Stores trip inputs, calculated values, itinerary, and confirmation state. |
| `Expense` | `models/expense.py` | Represents an individual monthly expense. |
| `Budget` | `models/budget.py` | Stores monthly budget details, planned categories, and expenses. |
| `TripPlanner` | `services/trip_planner.py` | Validates trip inputs, evaluates plans, creates itineraries, and manages draft confirmation. |
| `TripFeasibilityChecker` | `services/feasibility_checker.py` | Classifies trip plans against the available budget. |
| `TripOptimizer` | `services/trip_optimizer.py` | Calculates and ranks feasible trip alternatives. |
| `MonthlyBudgetManager` | `services/budget_manager.py` | Manages monthly budgets, categories, expenses, and financial summaries. |
| `ReportService` | `services/report_generator.py` | Coordinates PDF creation and tracks generated reports. |
| `PDFReportGenerator` | `pdf/pdf_generator.py` | Creates trip and monthly budget PDF documents. |
| `DataManager` | `utils/data_manager.py` | Loads and saves JSON data and prepares the reports directory. |

---

## 📚 Python Collections

The project uses multiple structures from Python's `collections` module for specific tasks:

| Collection | Implementation | Purpose |
|---|---|---|
| `Counter` | `services/budget_manager.py` | Calculates actual expense totals by category. |
| `defaultdict` | `services/budget_manager.py` | Groups expense records by category without manually initializing each list. |
| `deque` | `services/trip_planner.py` | Keeps a limited recent activity history. |
| `deque` | `services/report_generator.py` | Tracks a limited history of recent generated reports. |
| `namedtuple` | `services/trip_planner.py` | Represents a confirmed trip snapshot with named fields. |

---

## 🗺️ Project Documentation

The following diagrams describe the application's structure, data relationships, workflows, and test coverage.

### Project Architecture

![Smart Life Planner Project Architecture](./assets/assessment-05/project-architecture.svg)

### Entity Relationship Diagram

![Smart Life Planner ERD](./assets/assessment-05/erd-diagram.svg)

### Use Case Diagram

![Smart Life Planner Use Case Diagram](./assets/assessment-05/use-case-diagram.svg)

### Pakistan Trip Planner Workflow

![Pakistan Trip Planner Workflow](./assets/assessment-05/trip-planner-workflow.svg)

### Monthly Budget Manager Workflow

![Monthly Budget Manager Workflow](./assets/assessment-05/budget-manager-workflow.svg)

### Test Cases Overview

![Smart Life Planner Test Cases](./assets/assessment-05/test-cases.svg)

---

## 📁 Project Structure

```text
python-smart-life-planner/
│
├── assets/
│   ├── assessment-05/
│   │   ├── header-banner.svg
│   │   ├── footer-banner.svg
│   │   ├── project-architecture.svg
│   │   ├── erd-diagram.svg
│   │   ├── use-case-diagram.svg
│   │   ├── trip-planner-workflow.svg
│   │   ├── budget-manager-workflow.svg
│   │   └── test-cases.svg
│   │
│   └── svg-buttons/
│       ├── live-demo.svg
│       ├── source-code.svg
│       └── explore-project.svg
│
├── config/
│   └── developer.json
│
├── data/
│   └── destinations.json
│
├── models/
│   ├── __init__.py
│   ├── destination.py
│   ├── trip.py
│   ├── budget.py
│   └── expense.py
│
├── pdf/
│   ├── __init__.py
│   └── pdf_generator.py
│
├── reports/
│
├── services/
│   ├── __init__.py
│   ├── trip_planner.py
│   ├── feasibility_checker.py
│   ├── trip_optimizer.py
│   ├── budget_manager.py
│   └── report_generator.py
│
├── tests/
│   ├── test_trip_planner.py
│   ├── test_budget_manager.py
│   └── test_persistence_and_pdf.py
│
├── utils/
│   ├── __init__.py
│   ├── validators.py
│   ├── calculations.py
│   └── data_manager.py
│
├── main.py
├── requirements.txt
├── smart_life_planner_pkr.html
└── README.md
```

---

## 🚀 Installation and Execution

### 1. Clone the repository

```bash
git clone https://github.com/aliabbas0014/python-smart-life-planner.git
cd python-smart-life-planner
```

### 2. Create and activate a virtual environment (recommended)

**Windows PowerShell:**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Run the application

```bash
python main.py
```

### 5. Open the browser interface

Open `smart_life_planner_pkr.html` in a modern web browser.

---

## 🧪 Testing

The project uses **Pytest**. Run the test suite from the project root directory:

```bash
python -m pytest -v
```

The current test suite contains **8 tests** across three test files:

| Test file | Coverage |
|---|---|
| `tests/test_trip_planner.py` | Required room calculation, zero-night accommodation, feasibility statuses, recalculated alternatives, invalid nights, and draft cancellation. |
| `tests/test_budget_manager.py` | Budget categories, planned and actual totals, savings, overspending, expense updates/deletions, and duplicate IDs. |
| `tests/test_persistence_and_pdf.py` | Safe handling of corrupted/empty JSON data and generation of trip and budget PDF reports. |

### Latest local test result

```text
8 passed
```

This result was obtained by running `python -m pytest -q` against the project files supplied for this README. Test coverage can be expanded further to cover additional assignment boundary cases.

---

## 💰 Data and Cost Assumptions

- Destination information and estimated cost values are stored in `data/destinations.json`.
- The destination dataset contains nine locations: Murree, Nathiagali, Swat, Kalam, Hunza, Skardu, Naran, Lahore, and Islamabad.
- All trip amounts are estimates in Pakistani Rupees (PKR), not live market prices or guaranteed quotations.
- The emergency allowance is configured as 10% in the destination data file.
- Budget, Standard, and Premium categories apply multipliers of 0.85, 1.00, and 1.35 respectively.
- A zero-night trip has no accommodation charge.
- Required rooms are calculated using ceiling division based on the destination's room capacity.

---

## 🔧 Developer Configuration

Update `config/developer.json` with your own public developer details:

```json
{
  "developer_name": "Your Name",
  "github_username": "your-github-username",
  "email": "your-public-email@example.com"
}
```

The current configuration in this repository contains the developer details used by the PDF report generator. Only include an email address that you are comfortable publishing. Never store passwords, API keys, or private credentials in this file.

---

## 📝 Known Scope Notes

- The Python command-line application and the standalone HTML interface are separate implementations. The Python application uses JSON files; the HTML interface uses browser `localStorage`.
- The HTML interface is included as a local browser file. A public hosted deployment URL has not been configured in this README.
- The current automated suite has eight tests. The assignment brief lists additional edge and boundary scenarios that can be added in future test improvements.
- Trip and destination costs are planning estimates and should be checked against current prices before making travel decisions.

---

## 👨‍💻 Developer

<div align="center">

**Ali Abbas**  
Software Engineering | Python & Web Development

[GitHub: @aliabbas0014](https://github.com/aliabbas0014) · [Email](mailto:aliabbas001472@gmail.com)

</div>

<div align="center">

<img src="./assets/assessment-05/footer-banner.svg" width="100%" alt="Smart Life Planner footer banner">

</div>
