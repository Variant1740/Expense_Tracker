from contextlib import asynccontextmanager         
from fastapi import FastAPI, HTTPException, Depends 
from fastapi.responses import StreamingResponse     

from sqlmodel import Session                   

from app.db.database import create_db_and_tables, get_session  
from app.models.expense_db import ExpenseDB        
from app.models.expense import Expense             
from app.models.user import User                   
from app.services.tracker import ExpenseTracker   
from app.utils.auth import get_current_user       
from app.api.auth_routes import router as auth_router  
from app.utils.logger import logger

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up — creating database tables...")
    create_db_and_tables()  # Creates 'user' and 'expensedb' tables if they don't exist
    logger.success("Database ready.")
    yield                   
    logger.info("Shutting down.")

app = FastAPI(
    title="Expense Tracker API",
    version="3.0.0",        
    description=(
        "A JWT-authenticated REST API for tracking personal expenses. "
        "Each user's expenses are fully isolated — one user cannot see another's data. "
        "Register, login, then use your Bearer token to manage your expenses."
    ),
    lifespan=lifespan
)

service = ExpenseTracker()

app.include_router(auth_router) 

@app.post(
    "/expenses",
    response_model=ExpenseDB,       
    status_code=201,
    summary="Add a new expense (requires login)"
)
def add_expense(
    expense: Expense,                               
    current_user: User = Depends(get_current_user), # JWT guard: rejects request if token is invalid
    session: Session = Depends(get_session)         
):
    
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
    response_model=list[ExpenseDB], 
    summary="List all my expenses (requires login)"
)
def get_expenses(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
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
