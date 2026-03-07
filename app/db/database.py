from sqlmodel import SQLModel, create_engine, Session   
from typing import Generator     
from app.models.expense_db import ExpenseDB                       

DATABASE_URL = "sqlite:///data/expense_tracker.db"


engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},  
    echo=False      
                  
)


def create_db_and_tables():
    SQLModel.metadata.create_all(engine)


def get_session() -> Generator[Session, None, None]:
    with Session(engine) as session:    # 'with' block: automatically calls session.close() on exit
        yield session                   # Hand the open session to the route handler
                                        # Session is closed when the request completes (success or error)
