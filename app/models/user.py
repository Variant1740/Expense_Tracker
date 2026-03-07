from typing import Optional           # Optional[X] means the value can be X or None — used for nullable fields
from sqlmodel import SQLModel, Field  # SQLModel: merges SQLAlchemy ORM and Pydantic into one class;
                                      # Field: used to add column constraints like primary_key, unique, index
                                      # Reference: https://sqlmodel.tiangolo.com/


class User(SQLModel, table=True):
    """
    SQLModel table model for the 'user' database table.

    Why SQLModel instead of plain SQLAlchemy or plain Pydantic?
    - SQLModel lets you define the DB schema AND the Pydantic validation model in one class.
    - With 'table=True', SQLModel creates an actual database table from this class.
    - FastAPI (created by the same author as SQLModel) integrates with it seamlessly.

    Reference: https://sqlmodel.tiangolo.com/tutorial/create-db-and-table/
    """

    id: Optional[int] = Field(
        default=None,       # Default is None so the DB auto-generates the ID on insert (auto-increment)
        primary_key=True    # Marks this column as the table's primary key
    )

    email: str = Field(
        unique=True,        # Enforces a UNIQUE constraint at the DB level — no duplicate emails allowed
        index=True          # Creates a DB index on this column for faster lookups by email
    )

    hashed_password: str    # Stores the bcrypt/argon2 hashed password — NEVER store plain text passwords
                            # Reference: https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html

    is_active: bool = Field(
        default=True        # New users are active by default; set to False for soft-deletes or bans
    )

    is_superuser: bool = Field(
        default=False       # New users are not admins by default — principle of least privilege
                            # Reference: https://en.wikipedia.org/wiki/Principle_of_least_privilege
    )
