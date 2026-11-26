import tkinter as tk
from datetime import date, datetime
from tkinter import filedialog, messagebox, ttk

from charts import draw_bar_chart, draw_pie_chart
from db import ExpenseDB, is_valid_date
from models import (
    ALL_CATEGORIES,
    EXPENSE_CATEGORIES,
    INCOME_CATEGORIES,
    Transaction,
    format_inr,
)
from seed_demo import load_sample_data


class ExpenseTrackerApp(tk.Tk):
    def __init__(self, db: ExpenseDB):
        super().__init__()
        self.db = db
        self.title("Expense Tracker")
        self.geometry("1040x700")
        self.minsize(900, 600)

        self.editing_tx_id: int | None = None
        self.current_report_categories: list[tuple[str, float]] = []
        self.current_report_title = ""

        self._build_style()
        self._build_header()
        self._build_tabs()
        self.refresh_all()

    def _build_style(self) -> None:
        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("Card.TFrame", background="#f8fafc", relief="solid", borderwidth=1)
        style.configure("CardTitle.TLabel", background="#f8fafc", foreground="#475569", font=("TkDefaultFont", 9))
        style.configure("IncomeVal.TLabel", background="#f8fafc", foreground="#059669", font=("TkDefaultFont", 14, "bold"))
        style.configure("ExpenseVal.TLabel", background="#f8fafc", foreground="#dc2626", font=("TkDefaultFont", 14, "bold"))
        style.configure("BalanceVal.TLabel", background="#f8fafc", foreground="#1d4ed8", font=("TkDefaultFont", 14, "bold"))

    def _build_header(self) -> None:
        top = ttk.Frame(self, padding=(14, 12, 14, 6))
        top.pack(fill="x")

        title_row = ttk.Frame(top)
        title_row.pack(fill="x", pady=(0, 10))
        ttk.Label(title_row, text="Personal Expense Tracker", font=("TkDefaultFont", 15, "bold")).pack(side="left")

        btn_box = ttk.Frame(title_row)
        btn_box.pack(side="right")
        ttk.Button(btn_box, text="Load Sample Data", command=self._on_load_sample).pack(side="left", padx=4)
        ttk.Button(btn_box, text="Export CSV", command=self._on_export_csv).pack(side="left", padx=4)

        cards = ttk.Frame(top)
        cards.pack(fill="x")
        for i in range(3):
            cards.columnconfigure(i, weight=1)

        self.lbl_income = self._make_summary_card(cards, 0, "Total Income", "IncomeVal.TLabel")
        self.lbl_expense = self._make_summary_card(cards, 1, "Total Expenses", "ExpenseVal.TLabel")
        self.lbl_balance = self._make_summary_card(cards, 2, "Remaining Balance", "BalanceVal.TLabel")

    @staticmethod
    def _make_summary_card(parent: ttk.Frame, col: int, title: str, val_style: str) -> ttk.Label:
        frame = ttk.Frame(parent, style="Card.TFrame", padding=(12, 8))
        frame.grid(row=0, column=col, sticky="ew", padx=4)
        ttk.Label(frame, text=title, style="CardTitle.TLabel").pack(anchor="w")
        val_lbl = ttk.Label(frame, text="₹0", style=val_style)
        val_lbl.pack(anchor="w", pady=(2, 0))
        return val_lbl

    def _build_tabs(self) -> None:
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=14, pady=(4, 12))

        self.tab_tx = ttk.Frame(self.notebook, padding=10)
        self.tab_budgets = ttk.Frame(self.notebook, padding=10)
        self.tab_reports = ttk.Frame(self.notebook, padding=10)

        self.notebook.add(self.tab_tx, text="Transactions")
        self.notebook.add(self.tab_budgets, text="Budgets")
        self.notebook.add(self.tab_reports, text="Reports & Charts")

        self._build_transactions_tab()
        self._build_budgets_tab()
        self._build_reports_tab()

    # --- Transactions Tab ---

    def _build_transactions_tab(self) -> None:
        form_frame = ttk.LabelFrame(self.tab_tx, text="Add / Edit Transaction", padding=10)
        form_frame.pack(fill="x", pady=(0, 8))

        self.var_kind = tk.StringVar(value="expense")
        self.var_amount = tk.StringVar()
        self.var_category = tk.StringVar(value=EXPENSE_CATEGORIES[0])
        self.var_date = tk.StringVar(value=date.today().isoformat())
        self.var_desc = tk.StringVar()

        row1 = ttk.Frame(form_frame)
        row1.pack(fill="x", pady=2)

        ttk.Label(row1, text="Type:").pack(side="left", padx=(0, 4))
        ttk.Radiobutton(
            row1, text="Expense", variable=self.var_kind, value="expense", command=self._sync_category_choices
        ).pack(side="left", padx=2)
        ttk.Radiobutton(
            row1, text="Income", variable=self.var_kind, value="income", command=self._sync_category_choices
        ).pack(side="left", padx=(2, 12))

        ttk.Label(row1, text="Amount (₹):").pack(side="left", padx=(0, 4))
        ttk.Entry(row1, textvariable=self.var_amount, width=12).pack(side="left", padx=(0, 12))

        ttk.Label(row1, text="Category:").pack(side="left", padx=(0, 4))
        self.cmb_category = ttk.Combobox(
            row1, textvariable=self.var_category, values=EXPENSE_CATEGORIES, state="readonly", width=16
        )
        self.cmb_category.pack(side="left", padx=(0, 12))

        ttk.Label(row1, text="Date (YYYY-MM-DD):").pack(side="left", padx=(0, 4))
        ttk.Entry(row1, textvariable=self.var_date, width=12).pack(side="left")

        row2 = ttk.Frame(form_frame)
        row2.pack(fill="x", pady=(6, 0))
        ttk.Label(row2, text="Description:").pack(side="left", padx=(0, 4))
        ttk.Entry(row2, textvariable=self.var_desc).pack(side="left", fill="x", expand=True, padx=(0, 10))

        self.btn_save_tx = ttk.Button(row2, text="Add Transaction", command=self._on_save_tx)
        self.btn_save_tx.pack(side="left", padx=2)
        self.btn_cancel_edit = ttk.Button(row2, text="Cancel Edit", command=self._reset_tx_form)
        self.btn_cancel_edit.pack(side="left", padx=2)
        self.btn_cancel_edit.state(["disabled"])

        # Search & filter bar
        filter_frame = ttk.LabelFrame(self.tab_tx, text="Search & Filter", padding=8)
        filter_frame.pack(fill="x", pady=(0, 8))

        self.var_search = tk.StringVar()
        self.var_filter_kind = tk.StringVar(value="all")
        self.var_filter_cat = tk.StringVar(value="All")
        self.var_filter_from = tk.StringVar()
        self.var_filter_to = tk.StringVar()
        self.var_filter_min = tk.StringVar()
        self.var_filter_max = tk.StringVar()

        f1 = ttk.Frame(filter_frame)
        f1.pack(fill="x", pady=2)
        ttk.Label(f1, text="Search:").pack(side="left", padx=(0, 4))
        ttk.Entry(f1, textvariable=self.var_search, width=18).pack(side="left", padx=(0, 10))

        ttk.Label(f1, text="Type:").pack(side="left", padx=(0, 4))
        ttk.Combobox(
            f1, textvariable=self.var_filter_kind, values=["all", "income", "expense"], state="readonly", width=9
        ).pack(side="left", padx=(0, 10))

        ttk.Label(f1, text="Category:").pack(side="left", padx=(0, 4))
        ttk.Combobox(
            f1, textvariable=self.var_filter_cat, values=["All"] + ALL_CATEGORIES, state="readonly", width=15
        ).pack(side="left", padx=(0, 10))

        ttk.Label(f1, text="From:").pack(side="left", padx=(0, 4))
        ttk.Entry(f1, textvariable=self.var_filter_from, width=10).pack(side="left", padx=(0, 8))
        ttk.Label(f1, text="To:").pack(side="left", padx=(0, 4))
        ttk.Entry(f1, textvariable=self.var_filter_to, width=10).pack(side="left", padx=(0, 10))

        ttk.Label(f1, text="Min ₹:").pack(side="left", padx=(0, 2))
        ttk.Entry(f1, textvariable=self.var_filter_min, width=7).pack(side="left", padx=(0, 6))
        ttk.Label(f1, text="Max ₹:").pack(side="left", padx=(0, 2))
        ttk.Entry(f1, textvariable=self.var_filter_max, width=7).pack(side="left", padx=(0, 8))

        ttk.Button(f1, text="Apply", command=self.refresh_transactions).pack(side="left", padx=2)
        ttk.Button(f1, text="Reset", command=self._reset_filters).pack(side="left", padx=2)

        # History table
        table_frame = ttk.Frame(self.tab_tx)
        table_frame.pack(fill="both", expand=True)

        cols = ("id", "date", "kind", "category", "amount", "description")
        self.tree_tx = ttk.Treeview(table_frame, columns=cols, show="headings", selectmode="browse")
        self.tree_tx.heading("id", text="ID")
        self.tree_tx.heading("date", text="Date")
        self.tree_tx.heading("kind", text="Type")
        self.tree_tx.heading("category", text="Category")
        self.tree_tx.heading("amount", text="Amount")
        self.tree_tx.heading("description", text="Description")

        self.tree_tx.column("id", width=45, anchor="center")
        self.tree_tx.column("date", width=95, anchor="center")
        self.tree_tx.column("kind", width=80, anchor="center")
        self.tree_tx.column("category", width=130, anchor="w")
        self.tree_tx.column("amount", width=110, anchor="e")
        self.tree_tx.column("description", width=360, anchor="w")

        scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree_tx.yview)
        self.tree_tx.configure(yscrollcommand=scroll.set)
        self.tree_tx.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        self.tree_tx.bind("<Double-1>", lambda _e: self._on_edit_selected())

        actions = ttk.Frame(self.tab_tx, padding=(0, 6, 0, 0))
        actions.pack(fill="x")
        ttk.Button(actions, text="Edit Selected", command=self._on_edit_selected).pack(side="left", padx=(0, 6))
        ttk.Button(actions, text="Delete Selected", command=self._on_delete_selected).pack(side="left")
        self.lbl_tx_count = ttk.Label(actions, text="0 transactions")
        self.lbl_tx_count.pack(side="right")

    # --- Budgets Tab ---

    def _build_budgets_tab(self) -> None:
        ctrl = ttk.LabelFrame(self.tab_budgets, text="Set Monthly Budget", padding=10)
        ctrl.pack(fill="x", pady=(0, 10))

        self.var_budget_month = tk.StringVar(value=date.today().strftime("%Y-%m"))
        self.var_budget_cat = tk.StringVar(value="Overall")
        self.var_budget_limit = tk.StringVar()

        ttk.Label(ctrl, text="Month (YYYY-MM):").pack(side="left", padx=(0, 4))
        ttk.Entry(ctrl, textvariable=self.var_budget_month, width=10).pack(side="left", padx=(0, 10))
        ttk.Button(ctrl, text="View Month", command=self.refresh_budgets).pack(side="left", padx=(0, 16))

        ttk.Label(ctrl, text="Category:").pack(side="left", padx=(0, 4))
        ttk.Combobox(
            ctrl,
            textvariable=self.var_budget_cat,
            values=["Overall"] + EXPENSE_CATEGORIES,
            state="readonly",
            width=16,
        ).pack(side="left", padx=(0, 10))

        ttk.Label(ctrl, text="Limit (₹):").pack(side="left", padx=(0, 4))
        ttk.Entry(ctrl, textvariable=self.var_budget_limit, width=12).pack(side="left", padx=(0, 10))

        ttk.Button(ctrl, text="Save Budget", command=self._on_save_budget).pack(side="left", padx=2)
        ttk.Button(ctrl, text="Remove Selected", command=self._on_delete_budget).pack(side="left", padx=4)

        cols = ("category", "limit", "spent", "remaining", "used", "status")
        self.tree_budgets = ttk.Treeview(self.tab_budgets, columns=cols, show="headings", selectmode="browse")
        self.tree_budgets.heading("category", text="Category")
        self.tree_budgets.heading("limit", text="Monthly Limit")
        self.tree_budgets.heading("spent", text="Spent")
        self.tree_budgets.heading("remaining", text="Remaining")
        self.tree_budgets.heading("used", text="% Used")
        self.tree_budgets.heading("status", text="Status")

        self.tree_budgets.column("category", width=150, anchor="w")
        self.tree_budgets.column("limit", width=130, anchor="e")
        self.tree_budgets.column("spent", width=130, anchor="e")
        self.tree_budgets.column("remaining", width=130, anchor="e")
        self.tree_budgets.column("used", width=90, anchor="e")
        self.tree_budgets.column("status", width=140, anchor="center")

        self.tree_budgets.tag_configure("over", foreground="#dc2626")
        self.tree_budgets.tag_configure("warn", foreground="#d97706")
        self.tree_budgets.tag_configure("ok", foreground="#059669")
        self.tree_budgets.pack(fill="both", expand=True)

    # --- Reports & Charts Tab ---

    def _build_reports_tab(self) -> None:
        top = ttk.Frame(self.tab_reports)
        top.pack(fill="x", pady=(0, 10))

        self.var_report_period = tk.StringVar(value="monthly")
        self.var_report_date = tk.StringVar(value=date.today().isoformat())

        ttk.Label(top, text="Period:").pack(side="left", padx=(0, 6))
        for label, val in [("Daily", "daily"), ("Weekly", "weekly"), ("Monthly", "monthly")]:
            ttk.Radiobutton(
                top,
                text=label,
                variable=self.var_report_period,
                value=val,
                command=self.refresh_reports,
            ).pack(side="left", padx=4)

        ttk.Label(top, text="Reference Date (YYYY-MM-DD):").pack(side="left", padx=(16, 4))
        ttk.Entry(top, textvariable=self.var_report_date, width=12).pack(side="left", padx=(0, 6))
        ttk.Button(top, text="Generate Report", command=self.refresh_reports).pack(side="left")

        self.lbl_report_summary = ttk.Label(
            self.tab_reports, text="", font=("TkDefaultFont", 10, "bold")
        )
        self.lbl_report_summary.pack(anchor="w", pady=(0, 8))

        charts_box = ttk.Frame(self.tab_reports)
        charts_box.pack(fill="both", expand=True)
        charts_box.columnconfigure(0, weight=1)
        charts_box.columnconfigure(1, weight=1)
        charts_box.rowconfigure(0, weight=1)

        self.canvas_bar = tk.Canvas(charts_box, bg="#ffffff", highlightthickness=1, highlightbackground="#e2e8f0")
        self.canvas_bar.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        self.canvas_pie = tk.Canvas(charts_box, bg="#ffffff", highlightthickness=1, highlightbackground="#e2e8f0")
        self.canvas_pie.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        self.canvas_bar.bind("<Configure>", lambda _e: self._redraw_charts())
        self.canvas_pie.bind("<Configure>", lambda _e: self._redraw_charts())

    # --- Actions & Refresh ---

    def _sync_category_choices(self) -> None:
        cats = EXPENSE_CATEGORIES if self.var_kind.get() == "expense" else INCOME_CATEGORIES
        self.cmb_category.configure(values=cats)
        if self.var_category.get() not in cats:
            self.var_category.set(cats[0])

    def _on_save_tx(self) -> None:
        kind = self.var_kind.get()
        raw_amount = self.var_amount.get().strip()
        category = self.var_category.get().strip()
        tx_date = self.var_date.get().strip()
        desc = self.var_desc.get().strip()

        try:
            amount = float(raw_amount)
            if amount <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Amount", "Please enter a positive number for amount.")
            return

        if not category:
            messagebox.showerror("Missing Category", "Please select a category.")
            return

        if not is_valid_date(tx_date):
            messagebox.showerror("Invalid Date", "Please enter a valid date in YYYY-MM-DD format.")
            return

        tx = Transaction(
            id=self.editing_tx_id,
            kind=kind,
            amount=amount,
            category=category,
            date=tx_date,
            description=desc,
        )
        if self.editing_tx_id is None:
            self.db.add_transaction(tx)
        else:
            self.db.update_transaction(tx)

        self._reset_tx_form()
        self.refresh_all()

    def _on_edit_selected(self) -> None:
        sel = self.tree_tx.selection()
        if not sel:
            messagebox.showinfo("No Selection", "Select a transaction from the table to edit.")
            return
        tx_id = int(self.tree_tx.item(sel[0], "values")[0])
        tx = self.db.get_transaction(tx_id)
        if not tx:
            return

        self.editing_tx_id = tx.id
        self.var_kind.set(tx.kind)
        self._sync_category_choices()
        self.var_amount.set(f"{tx.amount:g}")
        self.var_category.set(tx.category)
        self.var_date.set(tx.date)
        self.var_desc.set(tx.description)
        self.btn_save_tx.configure(text="Update Transaction")
        self.btn_cancel_edit.state(["!disabled"])

    def _on_delete_selected(self) -> None:
        sel = self.tree_tx.selection()
        if not sel:
            messagebox.showinfo("No Selection", "Select a transaction to delete.")
            return
        tx_id = int(self.tree_tx.item(sel[0], "values")[0])
        if messagebox.askyesno("Confirm Delete", "Delete the selected transaction?"):
            self.db.delete_transaction(tx_id)
            if self.editing_tx_id == tx_id:
                self._reset_tx_form()
            self.refresh_all()

    def _reset_tx_form(self) -> None:
        self.editing_tx_id = None
        self.var_amount.set("")
        self.var_desc.set("")
        self.var_date.set(date.today().isoformat())
        self.btn_save_tx.configure(text="Add Transaction")
        self.btn_cancel_edit.state(["disabled"])

    def _reset_filters(self) -> None:
        self.var_search.set("")
        self.var_filter_kind.set("all")
        self.var_filter_cat.set("All")
        self.var_filter_from.set("")
        self.var_filter_to.set("")
        self.var_filter_min.set("")
        self.var_filter_max.set("")
        self.refresh_transactions()

    def _on_save_budget(self) -> None:
        month = self.var_budget_month.get().strip()
        try:
            datetime.strptime(month, "%Y-%m")
        except ValueError:
            messagebox.showerror("Invalid Month", "Enter month in YYYY-MM format (e.g. 2026-11).")
            return

        try:
            limit_val = float(self.var_budget_limit.get().strip())
            if limit_val < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Limit", "Enter a non-negative number for the budget limit.")
            return

        self.db.set_budget(self.var_budget_cat.get(), month, limit_val)
        self.var_budget_limit.set("")
        self.refresh_budgets()

    def _on_delete_budget(self) -> None:
        sel = self.tree_budgets.selection()
        if not sel:
            messagebox.showinfo("No Selection", "Select a budget row to remove.")
            return
        cat = self.tree_budgets.item(sel[0], "values")[0]
        month = self.var_budget_month.get().strip()
        self.db.delete_budget(cat, month)
        self.refresh_budgets()

    def _on_load_sample(self) -> None:
        if self.db.list_transactions():
            if not messagebox.askyesno(
                "Load Sample Data",
                "This will clear existing transactions and budgets and load the sample dataset. Continue?",
            ):
                return
        self.db.clear_all()
        load_sample_data(self.db)
        self.refresh_all()

    def _on_export_csv(self) -> None:
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile="expenses_export.csv",
        )
        if not path:
            return
        count = self.db.export_csv(path)
        messagebox.showinfo("Export Complete", f"Exported {count} transactions to {path}.")

    def refresh_all(self) -> None:
        self.refresh_summary()
        self.refresh_transactions()
        self.refresh_budgets()
        self.refresh_reports()

    def refresh_summary(self) -> None:
        income, expense, balance = self.db.get_totals()
        self.lbl_income.configure(text=format_inr(income))
        self.lbl_expense.configure(text=format_inr(expense))
        self.lbl_balance.configure(text=format_inr(balance))

    def refresh_transactions(self) -> None:
        min_amt = max_amt = None
        if self.var_filter_min.get().strip():
            try:
                min_amt = float(self.var_filter_min.get().strip())
            except ValueError:
                messagebox.showerror("Invalid Filter", "Min amount must be a number.")
                return
        if self.var_filter_max.get().strip():
            try:
                max_amt = float(self.var_filter_max.get().strip())
            except ValueError:
                messagebox.showerror("Invalid Filter", "Max amount must be a number.")
                return

        start = self.var_filter_from.get().strip()
        end = self.var_filter_to.get().strip()
        if start and not is_valid_date(start):
            messagebox.showerror("Invalid Filter", "From date must be YYYY-MM-DD.")
            return
        if end and not is_valid_date(end):
            messagebox.showerror("Invalid Filter", "To date must be YYYY-MM-DD.")
            return

        txs = self.db.list_transactions(
            kind=self.var_filter_kind.get(),
            category=self.var_filter_cat.get(),
            query=self.var_search.get(),
            start_date=start,
            end_date=end,
            min_amount=min_amt,
            max_amount=max_amt,
        )

        for item in self.tree_tx.get_children():
            self.tree_tx.delete(item)
        for tx in txs:
            self.tree_tx.insert(
                "",
                "end",
                values=(
                    tx.id,
                    tx.date,
                    tx.kind.capitalize(),
                    tx.category,
                    format_inr(tx.amount),
                    tx.description,
                ),
            )
        self.lbl_tx_count.configure(text=f"{len(txs)} transaction(s)")

    def refresh_budgets(self) -> None:
        month = self.var_budget_month.get().strip()
        try:
            datetime.strptime(month, "%Y-%m")
        except ValueError:
            return

        for item in self.tree_budgets.get_children():
            self.tree_budgets.delete(item)

        for b in self.db.get_budget_statuses(month):
            if b.spent_amount > b.limit_amount:
                tag, status = "over", "Over Budget"
            elif b.percent_used >= 80:
                tag, status = "warn", "Near Limit"
            else:
                tag, status = "ok", "On Track"

            self.tree_budgets.insert(
                "",
                "end",
                values=(
                    b.category,
                    format_inr(b.limit_amount),
                    format_inr(b.spent_amount),
                    format_inr(b.remaining),
                    f"{b.percent_used:.1f}%",
                    status,
                ),
                tags=(tag,),
            )

    def refresh_reports(self) -> None:
        ref_str = self.var_report_date.get().strip()
        try:
            ref = datetime.strptime(ref_str, "%Y-%m-%d").date()
        except ValueError:
            messagebox.showerror("Invalid Date", "Reference date must be YYYY-MM-DD.")
            return

        period = self.var_report_period.get()
        summary = self.db.period_summary(period, ref)
        self.lbl_report_summary.configure(
            text=(
                f"{period.capitalize()} Report ({summary['start_date']} to {summary['end_date']})  |  "
                f"Income: {format_inr(summary['income'])}  |  "
                f"Expenses: {format_inr(summary['expense'])}  |  "
                f"Net Balance: {format_inr(summary['balance'])}"
            )
        )
        self.current_report_categories = summary["categories"]
        self.current_report_title = f"{period.capitalize()} Expenses by Category"
        self._redraw_charts()

    def _redraw_charts(self) -> None:
        draw_bar_chart(self.canvas_bar, self.current_report_categories, self.current_report_title)
        draw_pie_chart(self.canvas_pie, self.current_report_categories, "Spending Share")
