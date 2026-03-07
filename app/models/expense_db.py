from typing import Optional
from sqlmodel import SQLModel, Field

class ExpenseDB(SQLModel, table=True):
    id: Optional[int]=Field(default=None, primary_key=True)
    user_id: int=Field(foreign_key="user.id")
    category: str
    amount:float
    date:str
    description:str