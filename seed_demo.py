from datetime import date, timedelta

from db import ExpenseDB
from models import Transaction


def load_sample_data(db: ExpenseDB, ref_date: date | None = None) -> None:
    """Populate the database with sample transactions and budgets."""
    today = ref_date or date.today()
    month_str = today.strftime("%Y-%m")
    d0 = today.isoformat()
    d1 = (today - timedelta(days=1)).isoformat()
    d2 = (today - timedelta(days=2)).isoformat()
    d3 = (today - timedelta(days=4)).isoformat()
    first_day = today.replace(day=1).isoformat()

    samples = [
        Transaction(None, "income", 40000, "Salary", first_day, "Monthly salary"),
        Transaction(None, "expense", 6000, "Food", d0, "Groceries and dining"),
        Transaction(None, "expense", 3000, "Transportation", d1, "Fuel and metro pass"),
        Transaction(None, "expense", 5000, "Shopping", d2, "Clothes and household items"),
        Transaction(None, "expense", 7000, "Bills", d3, "Electricity, internet, and rent share"),
        Transaction(None, "expense", 2000, "Entertainment", d0, "Movie and weekend outing"),
    ]
    for tx in samples:
        db.add_transaction(tx)

    db.set_budget("Overall", month_str, 30000)
    db.set_budget("Food", month_str, 8000)
    db.set_budget("Transportation", month_str, 4000)
    db.set_budget("Shopping", month_str, 4500)
    db.set_budget("Bills", month_str, 8000)
    db.set_budget("Entertainment", month_str, 3000)
