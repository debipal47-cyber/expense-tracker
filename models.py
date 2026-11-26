from dataclasses import dataclass

EXPENSE_CATEGORIES = [
    "Food",
    "Transportation",
    "Shopping",
    "Bills",
    "Entertainment",
    "Education",
    "Healthcare",
    "Other",
]

INCOME_CATEGORIES = [
    "Salary",
    "Freelance",
    "Investments",
    "Gift",
    "Other",
]

ALL_CATEGORIES = sorted(set(EXPENSE_CATEGORIES + INCOME_CATEGORIES))


@dataclass
class Transaction:
    id: int | None
    kind: str  # "income" or "expense"
    amount: float
    category: str
    date: str  # YYYY-MM-DD
    description: str = ""


@dataclass
class BudgetStatus:
    category: str
    month: str  # YYYY-MM
    limit_amount: float
    spent_amount: float

    @property
    def remaining(self) -> float:
        return self.limit_amount - self.spent_amount

    @property
    def percent_used(self) -> float:
        if self.limit_amount <= 0:
            return 0.0
        return (self.spent_amount / self.limit_amount) * 100.0


def format_inr(value: float) -> str:
    """Format a number as Indian Rupees (e.g. ₹17,000.00 or ₹17,000)."""
    sign = "-" if value < 0 else ""
    num = abs(value)
    if num.is_integer():
        return f"{sign}₹{int(num):,}"
    return f"{sign}₹{num:,.2f}"
