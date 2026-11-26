import sys
from pathlib import Path

from db import ExpenseDB
from seed_demo import load_sample_data
from ui import ExpenseTrackerApp


def main() -> None:
    db_path = Path(__file__).resolve().parent / "expenses.db"
    db = ExpenseDB(db_path)

    if "--demo" in sys.argv and not db.list_transactions():
        load_sample_data(db)

    try:
        app = ExpenseTrackerApp(db)
        app.mainloop()
    finally:
        db.close()


if __name__ == "__main__":
    main()
