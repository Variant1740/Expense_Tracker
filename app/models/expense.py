from pydantic import BaseModel, Field, field_validator  # BaseModel: Pydantic's base class for data validation and serialization;
                                                        # Field: allows adding metadata/constraints to model fields;
                                                        # field_validator: decorator for custom field-level validation logic
from datetime import date as date_type                  # Importing Python's built-in date type under an alias to avoid
                                                        # name collision with our field named 'date'


class Expense(BaseModel):
    """
    Pydantic model representing a single expense entry.

    Why Pydantic instead of dataclass?
    - FastAPI natively uses Pydantic for request body parsing and response serialization.
    - Pydantic provides automatic type coercion, validation, and clear error messages.
    - It also generates an OpenAPI/Swagger schema automatically — no extra work needed.

    Reference: https://docs.pydantic.dev/latest/concepts/models/
    """

    category: str = Field(
        ...,                        # '...' means this field is REQUIRED (no default value)
        min_length=1,               # Ensures the category string is not empty
        max_length=50,              # Caps category length for clean storage and display
        examples=["Food", "Transport"]  # Shown in the Swagger UI docs at /docs
    )

    amount: float = Field(
        ...,                        # Required field
        gt=0,                       # 'gt' = greater than 0; expenses must be positive values
        description="Amount spent in USD"  # Shown in Swagger docs for clarity
    )

    date: str = Field(
        ...,                        # Required field
        description="Date of the expense in YYYY-MM-DD format"
    )

    description: str = Field(
        ...,                        # Required field
        min_length=1,               # Description must not be blank
        max_length=200              # Prevents overly long descriptions
    )

    @field_validator("date")        # Pydantic v2 decorator: runs this method to validate the 'date' field
    @classmethod                    # Must be a classmethod when used with field_validator in Pydantic v2
    def validate_date_format(cls, value: str) -> str:
        """
        Ensures the date string is a valid calendar date in YYYY-MM-DD format.
        Without this, someone could pass '9999-99-99' and it would slip through as a plain string.

        Reference: https://docs.pydantic.dev/latest/concepts/validators/#field-validators
        """
        try:
            date_type.fromisoformat(value)  # Python's built-in ISO date parser; raises ValueError if invalid
        except ValueError:
            raise ValueError("Date must be a valid date in YYYY-MM-DD format (e.g. 2025-01-15)")
        return value                        # Return the validated value so Pydantic can store it
