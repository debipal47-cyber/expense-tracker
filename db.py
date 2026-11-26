import csv
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

from models import BudgetStatus, Transaction


class ExpenseDB:
    def __init__(self, db_path: str | Path = "expenses.db"):
        self.db_path = str(db_path)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self._init_tables()

    def _init_tables(self) -> None:
        cur = self.conn.cursor()
        # Store dates as ISO YYYY-MM-DD text so range queries and sorting work directly in SQLite.
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kind TEXT NOT NULL CHECK(kind IN ('income', 'expense')),
                amount REAL NOT NULL CHECK(amount > 0),
                category TEXT NOT NULL,
                date TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT ''
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS budgets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                month TEXT NOT NULL,
                limit_amount REAL NOT NULL CHECK(limit_amount >= 0),
                UNIQUE(category, month)
            )
            """
        )
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    def add_transaction(self, tx: Transaction) -> int:
        cur = self.conn.execute(
            """
            INSERT INTO transactions (kind, amount, category, date, description)
            VALUES (?, ?, ?, ?, ?)
            """,
            (tx.kind, tx.amount, tx.category, tx.date, tx.description.strip()),
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def update_transaction(self, tx: Transaction) -> None:
        if tx.id is None:
            raise ValueError("Transaction id is required for update")
        self.conn.execute(
            """
            UPDATE transactions
            SET kind = ?, amount = ?, category = ?, date = ?, description = ?
            WHERE id = ?
            """,
            (tx.kind, tx.amount, tx.category, tx.date, tx.description.strip(), tx.id),
        )
        self.conn.commit()

    def delete_transaction(self, tx_id: int) -> None:
        self.conn.execute("DELETE FROM transactions WHERE id = ?", (tx_id,))
        self.conn.commit()

    def get_transaction(self, tx_id: int) -> Transaction | None:
        row = self.conn.execute(
            "SELECT * FROM transactions WHERE id = ?", (tx_id,)
        ).fetchone()
        return self._row_to_tx(row) if row else None

    def list_transactions(
        self,
        kind: str = "all",
        category: str = "All",
        query: str = "",
        start_date: str = "",
        end_date: str = "",
        min_amount: float | None = None,
        max_amount: float | None = None,
    ) -> list[Transaction]:
        clauses: list[str] = []
        params: list[object] = []

        if kind in ("income", "expense"):
            clauses.append("kind = ?")
            params.append(kind)
        if category and category != "All":
            clauses.append("category = ?")
            params.append(category)
        if query.strip():
            clauses.append("(description LIKE ? OR category LIKE ?)")
            like = f"%{query.strip()}%"
            params.extend([like, like])
        if start_date:
            clauses.append("date >= ?")
            params.append(start_date)
        if end_date:
            clauses.append("date <= ?")
            params.append(end_date)
        if min_amount is not None:
            clauses.append("amount >= ?")
            params.append(min_amount)
        if max_amount is not None:
            clauses.append("amount <= ?")
            params.append(max_amount)

        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        rows = self.conn.execute(
            f"SELECT * FROM transactions {where} ORDER BY date DESC, id DESC",
            params,
        ).fetchall()
        return [self._row_to_tx(r) for r in rows]

    def get_totals(
        self, start_date: str = "", end_date: str = ""
    ) -> tuple[float, float, float]:
        clauses: list[str] = []
        params: list[object] = []
        if start_date:
            clauses.append("date >= ?")
            params.append(start_date)
        if end_date:
            clauses.append("date <= ?")
            params.append(end_date)
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""

        row = self.conn.execute(
            f"""
            SELECT
                COALESCE(SUM(CASE WHEN kind = 'income' THEN amount ELSE 0 END), 0) AS total_income,
                COALESCE(SUM(CASE WHEN kind = 'expense' THEN amount ELSE 0 END), 0) AS total_expense
            FROM transactions
            {where}
            """,
            params,
        ).fetchone()
        income = float(row["total_income"])
        expense = float(row["total_expense"])
        return income, expense, income - expense

    def category_breakdown(
        self, kind: str = "expense", start_date: str = "", end_date: str = ""
    ) -> list[tuple[str, float]]:
        clauses = ["kind = ?"]
        params: list[object] = [kind]
        if start_date:
            clauses.append("date >= ?")
            params.append(start_date)
        if end_date:
            clauses.append("date <= ?")
            params.append(end_date)
        where = " AND ".join(clauses)

        rows = self.conn.execute(
            f"""
            SELECT category, SUM(amount) AS total
            FROM transactions
            WHERE {where}
            GROUP BY category
            ORDER BY total DESC
            """,
            params,
        ).fetchall()
        return [(r["category"], float(r["total"])) for r in rows]

    def set_budget(self, category: str, month: str, limit_amount: float) -> None:
        self.conn.execute(
            """
            INSERT INTO budgets (category, month, limit_amount)
            VALUES (?, ?, ?)
            ON CONFLICT(category, month) DO UPDATE SET limit_amount = excluded.limit_amount
            """,
            (category, month, limit_amount),
        )
        self.conn.commit()

    def delete_budget(self, category: str, month: str) -> None:
        self.conn.execute(
            "DELETE FROM budgets WHERE category = ? AND month = ?",
            (category, month),
        )
        self.conn.commit()

    def get_budget_statuses(self, month: str) -> list[BudgetStatus]:
        budget_rows = self.conn.execute(
            "SELECT category, limit_amount FROM budgets WHERE month = ? ORDER BY category",
            (month,),
        ).fetchall()

        start = f"{month}-01"
        end = f"{month}-31"
        spent_rows = self.conn.execute(
            """
            SELECT category, COALESCE(SUM(amount), 0) AS spent
            FROM transactions
            WHERE kind = 'expense' AND date >= ? AND date <= ?
            GROUP BY category
            """,
            (start, end),
        ).fetchall()
        spent_by_cat = {r["category"]: float(r["spent"]) for r in spent_rows}
        total_spent = sum(spent_by_cat.values())

        statuses: list[BudgetStatus] = []
        for row in budget_rows:
            cat = row["category"]
            spent = total_spent if cat == "Overall" else spent_by_cat.get(cat, 0.0)
            statuses.append(
                BudgetStatus(
                    category=cat,
                    month=month,
                    limit_amount=float(row["limit_amount"]),
                    spent_amount=spent,
                )
            )
        return statuses

    def period_summary(self, period: str, ref_date: date | None = None) -> dict:
        """Return income, expense, balance, date range, and category breakdown for daily/weekly/monthly."""
        today = ref_date or date.today()
        if period == "daily":
            start = end = today
        elif period == "weekly":
            start = today - timedelta(days=today.weekday())
            end = start + timedelta(days=6)
        elif period == "monthly":
            start = today.replace(day=1)
            next_month = (start.replace(day=28) + timedelta(days=4)).replace(day=1)
            end = next_month - timedelta(days=1)
        else:
            raise ValueError(f"Unknown period: {period}")

        start_s = start.isoformat()
        end_s = end.isoformat()
        income, expense, balance = self.get_totals(start_s, end_s)
        breakdown = self.category_breakdown("expense", start_s, end_s)
        return {
            "period": period,
            "start_date": start_s,
            "end_date": end_s,
            "income": income,
            "expense": expense,
            "balance": balance,
            "categories": breakdown,
        }

    def export_csv(self, file_path: str | Path) -> int:
        txs = self.list_transactions()
        with open(file_path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(["ID", "Type", "Date", "Category", "Amount", "Description"])
            for tx in txs:
                writer.writerow([tx.id, tx.kind, tx.date, tx.category, tx.amount, tx.description])
        return len(txs)

    def clear_all(self) -> None:
        self.conn.execute("DELETE FROM transactions")
        self.conn.execute("DELETE FROM budgets")
        self.conn.commit()

    @staticmethod
    def _row_to_tx(row: sqlite3.Row) -> Transaction:
        return Transaction(
            id=int(row["id"]),
            kind=str(row["kind"]),
            amount=float(row["amount"]),
            category=str(row["category"]),
            date=str(row["date"]),
            description=str(row["description"]),
        )


def is_valid_date(text: str) -> bool:
    try:
        datetime.strptime(text.strip(), "%Y-%m-%d")
        return True
    except ValueError:
        return False
