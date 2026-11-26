# Expense Tracker (Tkinter + SQLite)

A simple desktop personal finance application built with Python's standard library (`tkinter`, `sqlite3`, and `csv`). It lets you record income and expenses, organize spending by category, track monthly budgets, filter transaction history, and view daily, weekly, and monthly reports with charts.

## Requirements

- Python 3.10+ (uses only built-in modules: `tkinter`, `sqlite3`, `csv`, `datetime`, `unittest`)
- No external packages required

## Running the App

```bash
python3 main.py
```

To launch with sample data pre-loaded (only if the database is empty):

```bash
python3 main.py --demo
```

You can also load the sample dataset anytime from the top-right **Load Sample Data** button inside the app.

## Project Structure

- `main.py` — Application entry point
- `models.py` — Data classes (`Transaction`, `BudgetStatus`), category lists, and ₹ formatting
- `db.py` — SQLite persistence, filtering, budget tracking, period reports, and CSV export
- `charts.py` — Bar chart and pie chart rendering on Tkinter `Canvas`
- `ui.py` — Tkinter GUI (`Transactions`, `Budgets`, and `Reports & Charts` tabs)
- `seed_demo.py` — Sample transactions and budgets for quick testing
- `tests/test_db.py` — Unit tests for core calculations and queries

## Functionalities & Examples

### 1. Recording Income & Expenses & Automatic Balance Calculation

In the **Transactions** tab, choose **Income** or **Expense**, enter the amount, pick a category, set the date (`YYYY-MM-DD`), add a description, and click **Add Transaction**.

**Example:**
Suppose you record the following for a month:
- **Income**: `Salary` — ₹40,000
- **Expenses**:
  - `Food` — ₹6,000 ("Groceries and dining")
  - `Transportation` — ₹3,000 ("Fuel and metro pass")
  - `Shopping` — ₹5,000 ("Clothes and household items")
  - `Bills` — ₹7,000 ("Electricity, internet, and rent share")
  - `Entertainment` — ₹2,000 ("Movie and weekend outing")

The summary cards at the top automatically update to:
- **Total Income**: `₹40,000`
- **Total Expenses**: `₹23,000`
- **Remaining Balance**: `₹17,000`

### 2. Editing & Deleting Transactions

- Double-click any row in the transaction table (or select it and click **Edit Selected**) to load it back into the form, modify any field, and click **Update Transaction**.
- Select a row and click **Delete Selected** to remove it after confirmation.

### 3. Searching & Filtering Transactions

Use the **Search & Filter** bar above the transaction table to narrow down your history:
- **Keyword search**: Type `metro` in *Search* to find the ₹3,000 Transportation entry.
- **Category filter**: Select `Food` to list only Food transactions.
- **Amount range**: Set `Min ₹` to `5000` to see high-value expenses (`Food`, `Shopping`, `Bills`).
- **Date range**: Enter `From` (`2026-11-01`) and `To` (`2026-11-15`) to inspect a specific window.

Click **Reset** to clear all filters.

### 4. Setting & Monitoring Monthly Budgets

Open the **Budgets** tab to set an **Overall** monthly limit or category-specific limits (e.g., `2026-11`):
- Set **Overall** = `₹30,000` -> with ₹23,000 spent, remaining budget is `₹7,000` (`76.7%` used, **On Track**).
- Set **Food** = `₹8,000` -> with ₹6,000 spent, remaining is `₹2,000` (`75.0%` used, **On Track**).
- Set **Shopping** = `₹4,500` -> with ₹5,000 spent, remaining is `-₹500` (`111.1%` used, highlighted in red as **Over Budget**).

### 5. Generating Reports & Viewing Charts

Open the **Reports & Charts** tab and pick **Daily**, **Weekly**, or **Monthly** alongside a reference date:
- Shows total income, total expenses, and net balance for that period.
- Displays a **Horizontal Bar Chart** comparing category spending and a **Pie Chart** showing each category's percentage share of total expenses.

### 6. Exporting Data to CSV

Click **Export CSV** in the header to save your full transaction history as a `.csv` file (`ID, Type, Date, Category, Amount, Description`) for spreadsheets or backups.

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```
