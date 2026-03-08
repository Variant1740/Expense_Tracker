import io                             
from collections import defaultdict  
from typing import Optional           
import matplotlib                     
matplotlib.use("Agg")                
import matplotlib.pyplot as plt      

from sqlmodel import Session, select         
from app.models.expense_db import ExpenseDB  
from app.utils.logger import logger          


class ExpenseTracker:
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
            category=category.strip().title(), 
            amount=amount,
            date=date,
            description=description.strip()
        )

        session.add(expense)       
        session.commit()            
        session.refresh(expense)    

        logger.success(f"User {user_id} added expense: {expense.category} ${expense.amount}")
        return expense

    def get_expenses(
        self,
        session: Session,
        user_id: int                # Only fetch expenses belonging to this user
    ) -> list[ExpenseDB]:
        """Returns all expenses for the logged-in user only."""

        expenses = session.exec(
            select(ExpenseDB).where(ExpenseDB.user_id == user_id)  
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
        expenses = self.get_expenses(session, user_id)  # Get only this user's expenses

        if not expenses:                               
            logger.warning(f"User {user_id} has no expenses to chart")
            return None
        category_totals: dict[str, float] = defaultdict(float)  
        for exp in expenses:
            category_totals[exp.category] += exp.amount         

        labels = list(category_totals.keys())  
        values = list(category_totals.values()) 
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
        plt.close(fig)              
        buf.seek(0)                

        logger.info(f"Pie chart generated for user {user_id}")
        return buf
