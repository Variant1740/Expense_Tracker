import io                             # io.BytesIO: in-memory binary stream for serving the chart
                                      # without saving it to disk
from collections import defaultdict  # defaultdict(float): auto-initializes missing keys to 0.0
                                      # so we can accumulate spending per category without KeyError
from typing import Optional           # Optional[X]: the function may return X or None

import matplotlib                     # Core matplotlib package
matplotlib.use("Agg")                 # CRITICAL: switch to non-interactive backend BEFORE importing pyplot.
                                      # Prevents crashes in server environments that have no display.
import matplotlib.pyplot as plt       # pyplot: used to build the pie chart

from sqlmodel import Session, select          # Session: database session; select: query builder
from app.models.expense_db import ExpenseDB  # Our database-backed expense model
from app.utils.logger import logger          # Loguru logger


class ExpenseTracker:
    """
    Service class that handles all expense business logic.
    Expenses are now stored in SQLite via SQLModel instead of a JSON file.
    Each method receives a session and user_id so expenses are
    fully isolated per user — one user cannot see another's expenses.
    """

    def add_expense(
        self,
        session: Session,       # DB session injected from the route
        user_id: int,           # The logged-in user's ID from the JWT
        category: str,
        amount: float,
        date: str,
        description: str
    ) -> ExpenseDB:
        """Creates and saves a new expense linked to the current user."""

        expense = ExpenseDB(
            user_id=user_id,                    # Links this expense to the logged-in user
            category=category.strip().title(),  # .strip(): removes whitespace; .title(): capitalises words
            amount=amount,
            date=date,
            description=description.strip()
        )

        session.add(expense)        # Stage the expense for insertion — no DB write yet
        session.commit()            # Write to the database and commit the transaction
        session.refresh(expense)    # Populate the auto-generated id field from the DB

        logger.success(f"User {user_id} added expense: {expense.category} ${expense.amount}")
        return expense

    def get_expenses(
        self,
        session: Session,
        user_id: int                # Only fetch expenses belonging to this user
    ) -> list[ExpenseDB]:
        """Returns all expenses for the logged-in user only."""

        expenses = session.exec(
            select(ExpenseDB).where(ExpenseDB.user_id == user_id)   # WHERE user_id = ? filters
                                                                     # out other users' expenses
        ).all()

        logger.info(f"User {user_id} fetched {len(expenses)} expenses")
        return expenses

    def get_total(
        self,
        session: Session,
        user_id: int
    ) -> float:
        """Returns the total amount spent by the logged-in user."""

        expenses = self.get_expenses(session, user_id)              # Reuse get_expenses — no duplication
        total = round(sum(exp.amount for exp in expenses), 2)       # round(x, 2): clean 2 decimal places

        logger.info(f"User {user_id} total spent: ${total}")
        return total

    def generate_pie_chart(
        self,
        session: Session,
        user_id: int
    ) -> Optional[io.BytesIO]:
        """
        Generates a pie chart of spending by category for the logged-in user.
        Returns an in-memory PNG byte stream (BytesIO) ready for StreamingResponse.
        Returns None if the user has no expenses yet.
        """

        expenses = self.get_expenses(session, user_id)  # Get only this user's expenses

        if not expenses:                                # Guard clause: nothing to chart
            logger.warning(f"User {user_id} has no expenses to chart")
            return None

        # Aggregate spending per category
        category_totals: dict[str, float] = defaultdict(float)  # Auto-initializes missing keys to 0.0
        for exp in expenses:
            category_totals[exp.category] += exp.amount          # Accumulate amount per category

        labels = list(category_totals.keys())   # Category names for pie slice labels
        values = list(category_totals.values()) # Amounts that determine slice sizes

        # Build the chart
        fig, ax = plt.subplots(figsize=(8, 8))  # Square canvas so the pie isn't distorted
        ax.pie(
            values,
            labels=labels,
            autopct="%1.1f%%",      # Shows percentage on each slice e.g. "34.5%"
            startangle=90           # First slice starts from the top (12 o'clock position)
        )
        ax.set_title(
            "Spending Distribution by Category",
            fontsize=16,
            fontweight="bold"
        )
        ax.axis("equal")            # Equal aspect ratio ensures a circle not an oval

        # Render to in-memory buffer instead of saving to disk
        buf = io.BytesIO()          # Empty in-memory binary buffer
        plt.savefig(
            buf,
            format="png",           # PNG: lossless and web-compatible
            bbox_inches="tight"     # Removes excess whitespace around the chart
        )
        plt.close(fig)              # IMPORTANT: release figure from memory to prevent memory leaks
                                    # across multiple API calls
        buf.seek(0)                 # Reset buffer cursor to start so StreamingResponse reads from byte 0

        logger.info(f"Pie chart generated for user {user_id}")
        return buf
