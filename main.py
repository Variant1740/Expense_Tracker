from contextlib import asynccontextmanager          # asynccontextmanager: turns an async generator into a
                                                    # lifespan context manager for FastAPI startup/shutdown logic

from fastapi import FastAPI, HTTPException, Depends # Depends: injects dependencies like session and current_user
from fastapi.responses import StreamingResponse     # StreamingResponse: streams the pie chart PNG directly

from sqlmodel import Session                        # Session: type hint for the database session dependency

from app.db.database import create_db_and_tables, get_session   # create_db_and_tables: creates tables on startup;
                                                                 # get_session: provides a DB session per request
from app.models.expense_db import ExpenseDB         # ExpenseDB: the database expense model for response_model
from app.models.expense import Expense              # Expense: Pydantic model used to validate incoming request body
from app.models.user import User                    # User: the authenticated user object returned by get_current_user
from app.services.tracker import ExpenseTracker     # ExpenseTracker: all expense business logic lives here
from app.utils.auth import get_current_user         # JWT guard: protects all expense routes
from app.api.auth_routes import router as auth_router  # Auth routes: /auth/register and /auth/login
from app.utils.logger import logger


# ── Lifespan ──────────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up — creating database tables...")
    create_db_and_tables()  # Creates 'user' and 'expensedb' tables if they don't exist
    logger.success("Database ready.")
    yield                   # App runs here and handles all incoming requests
    logger.info("Shutting down.")


# ── App instance ──────────────────────────────────────────────────────────────
app = FastAPI(
    title="Expense Tracker API",
    version="3.0.0",        # Bumped to 3.0.0 to reflect the database upgrade
    description=(
        "A JWT-authenticated REST API for tracking personal expenses. "
        "Each user's expenses are fully isolated — one user cannot see another's data. "
        "Register, login, then use your Bearer token to manage your expenses."
    ),
    lifespan=lifespan
)

# Instantiate the service once — it's stateless now so one instance is safe to share
service = ExpenseTracker()

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(auth_router)     # Registers POST /auth/register and POST /auth/login


# ── Protected expense routes ───────────────────────────────────────────────────
# Every route below requires a valid JWT Bearer token.
# get_current_user validates the token and returns the logged-in User object.
# get_session provides a fresh database session for each request.


@app.post(
    "/expenses",
    response_model=ExpenseDB,       # Return the full saved expense including its auto-generated id
    status_code=201,
    summary="Add a new expense (requires login)"
)
def add_expense(
    expense: Expense,                               # Pydantic validates the incoming request body
    current_user: User = Depends(get_current_user), # JWT guard: rejects request if token is invalid
    session: Session = Depends(get_session)         # Injects a fresh DB session for this request
):
    """
    Adds a new expense for the currently logged-in user.
    The expense is linked to the user via user_id so it is fully isolated.
    """
    logger.info(f"User '{current_user.email}' is adding an expense")
    return service.add_expense(
        session=session,
        user_id=current_user.id,    # Pass the logged-in user's id to link the expense to them
        category=expense.category,
        amount=expense.amount,
        date=str(expense.date),     # Convert date object to string for storage
        description=expense.description
    )


@app.get(
    "/expenses",
    response_model=list[ExpenseDB], # Returns a list of the user's expenses
    summary="List all my expenses (requires login)"
)
def get_expenses(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Returns all expenses belonging to the currently logged-in user only."""
    logger.info(f"User '{current_user.email}' fetched their expenses")
    return service.get_expenses(session=session, user_id=current_user.id)


@app.get(
    "/expenses/total",
    summary="Get my total amount spent (requires login)"
)
def get_total(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Returns the sum of all expenses for the currently logged-in user."""
    total = service.get_total(session=session, user_id=current_user.id)
    return {"total_spent": total}


@app.get(
    "/expenses/chart",
    response_class=StreamingResponse,
    summary="Get my spending pie chart as PNG (requires login)"
)
def get_pie_chart(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Streams a pie chart PNG of the logged-in user's spending by category."""
    chart_buffer = service.generate_pie_chart(session=session, user_id=current_user.id)

    if chart_buffer is None:
        raise HTTPException(
            status_code=404,
            detail="No expenses found. Add some expenses before requesting a chart."
        )

    logger.info(f"User '{current_user.email}' requested their pie chart")

    return StreamingResponse(
        chart_buffer,
        media_type="image/png",
        headers={"Content-Disposition": "inline; filename=expense_chart.png"}
    )
