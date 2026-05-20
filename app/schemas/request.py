from typing import List, Optional
from pydantic import BaseModel, Field, field_validator


class TravelPlannerRequest(BaseModel):
    source_location: str = Field(
        ..., 
        description="The starting point of the journey", 
        examples=["Hyderabad"]
    )
    destination: str = Field(
        ..., 
        description="The holiday destination", 
        examples=["Goa"]
    )
    number_of_days: int = Field(
        ..., 
        ge=1, 
        le=30, 
        description="Duration of the trip in days", 
        examples=[5]
    )
    number_of_travelers: int = Field(
        ..., 
        ge=1, 
        description="Number of people traveling", 
        examples=[2]
    )
    budget: float = Field(
        ..., 
        ge=0, 
        description="Total budget allocated for the trip in local currency (e.g., INR, USD)", 
        examples=[50000.0]
    )
    travel_preferences: List[str] = Field(
        default_factory=list, 
        description="Interests like cultural, adventure, beach, historic",
        examples=[["beach", "adventure"]]
    )
    travel_mode_preferences: List[str] = Field(
        default_factory=list, 
        description="Preferred modes of transport (e.g., flight, train, bus, self-drive)",
        examples=[["flight", "train"]]
    )
    hotel_preferences: List[str] = Field(
        default_factory=list, 
        description="Hotel tags like 3-star, 5-star, homestay, boutique, pool",
        examples=[["3-star", "pool"]]
    )
    food_preferences: List[str] = Field(
        default_factory=list, 
        description="Food details like veg, non-veg, seafood, local-street-food",
        examples=[["seafood", "local-street-food"]]
    )

    @field_validator('source_location', 'destination')
    @classmethod
    def check_non_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Location fields cannot be empty strings")
        return v.strip()
