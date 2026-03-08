from pydantic import BaseModel, Field, field_validator  
from datetime import date as date_type                  


class Expense(BaseModel):

    category: str = Field(
        ...,                        
        min_length=1,               
        max_length=50,             
        examples=["Food", "Transport"]  
    )

    amount: float = Field(
        ...,                        
        gt=0,                       
        description="Amount spent in NGN" 
    )

    date: str = Field(
        ...,                       
        description="Date of the expense in YYYY-MM-DD format"
    )

    description: str = Field(
        ...,                      
        min_length=1,             
        max_length=200           
    )

    @field_validator("date")        
    @classmethod                   
    def validate_date_format(cls, value: str) -> str:
       
        try:
            date_type.fromisoformat(value)  
        except ValueError:
            raise ValueError("Date must be a valid date in YYYY-MM-DD format (e.g. 2025-01-15)")
        return value                        
