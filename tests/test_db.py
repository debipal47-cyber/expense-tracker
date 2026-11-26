import tempfile
import unittest
from datetime import date
from pathlib import Path

from db import ExpenseDB
from models import Transaction
from seed_demo import load_sample_data


class ExpenseDBTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db = ExpenseDB(Path(self.tmp_dir.name) / "test.db")

    def tearDown(self) -> None:
        self.db.close()
        self.tmp_dir.cleanup()

    def test_sample_balance_calculation(self) -> None:
        load_sample_data(self.db, ref_date=date(2026, 11, 20))
        income, expense, balance = self.db.get_totals()
        self.assertEqual(income, 40000)
        self.assertEqual(expense, 23000)
        self.assertEqual(balance, 17000)

    def test_crud_transactions(self) -> None:
        tx_id = self.db.add_transaction(
            Transaction(None, "expense", 450, "Food", "2026-11-26", "Lunch")
        )
        tx = self.db.get_transaction(tx_id)
        self.assertIsNotNone(tx)
        self.assertEqual(tx.amount, 450)

        tx.amount = 500
        tx.description = "Team lunch"
        self.db.update_transaction(tx)
        updated = self.db.get_transaction(tx_id)
        self.assertEqual(updated.amount, 500)
        self.assertEqual(updated.description, "Team lunch")

        self.db.delete_transaction(tx_id)
        self.assertIsNone(self.db.get_transaction(tx_id))

    def test_search_and_filter(self) -> None:
        load_sample_data(self.db, ref_date=date(2026, 11, 20))
        food = self.db.list_transactions(kind="expense", category="Food")
        self.assertEqual(len(food), 1)
        self.assertEqual(food[0].amount, 6000)

        big = self.db.list_transactions(kind="expense", min_amount=5000)
        self.assertEqual({t.category for t in big}, {"Food", "Shopping", "Bills"})

        matched = self.db.list_transactions(query="metro")
        self.assertEqual(len(matched), 1)
        self.assertEqual(matched[0].category, "Transportation")

    def test_budgets_and_remaining(self) -> None:
        load_sample_data(self.db, ref_date=date(2026, 11, 20))
        statuses = {b.category: b for b in self.db.get_budget_statuses("2026-11")}

        self.assertEqual(statuses["Overall"].limit_amount, 30000)
        self.assertEqual(statuses["Overall"].spent_amount, 23000)
        self.assertEqual(statuses["Overall"].remaining, 7000)

        # Shopping spent 5000 against 4500 limit -> -500 remaining
        self.assertEqual(statuses["Shopping"].remaining, -500)

    def test_period_reports(self) -> None:
        ref = date(2026, 11, 20)
        load_sample_data(self.db, ref_date=ref)

        daily = self.db.period_summary("daily", ref)
        self.assertEqual(daily["expense"], 8000)  # Food 6000 + Entertainment 2000

        monthly = self.db.period_summary("monthly", ref)
        self.assertEqual(monthly["income"], 40000)
        self.assertEqual(monthly["expense"], 23000)
        self.assertEqual(monthly["balance"], 17000)


if __name__ == "__main__":
    unittest.main()
