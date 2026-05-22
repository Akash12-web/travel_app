from typing import TypedDict, List, Dict, Any, Optional
from pydantic import BaseModel, Field
from app.schemas.request import TravelPlannerRequest
from app.schemas.response import (
    BudgetBreakdown,
    TransportSuggestion,
    StayOptimization,
    DailyItinerary,
    TravelTips,
    TravelPlannerResponse
)


# Helper Models for API caching and data flow
class Coordinates(BaseModel):
    lat: float
    lng: float


class AttractionPlace(BaseModel):
    name: str
    lat: float
    lng: float
    rating: float = 0.0
    types: List[str] = Field(default_factory=list)
    address: str = ""
    description: str = ""
    image_url: Optional[str] = None
    estimated_cost: float = 0.0
    opening_hours: Optional[str] = None


class HotelPlace(BaseModel):
    name: str
    lat: float
    lng: float
    rating: float = 0.0
    price_level: int = 1
    address: str = ""
    description: str = ""
    image_url: Optional[str] = None


class RestaurantPlace(BaseModel):
    name: str
    lat: float
    lng: float
    rating: float = 0.0
    types: List[str] = Field(default_factory=list)
    address: str = ""
    famous_dish: str = ""
    description: str = ""
    image_url: Optional[str] = None


# Shared state inside LangGraph Workflow
class TravelState(TypedDict, total=False):
    # Inputs
    user_input: TravelPlannerRequest
    workflow_run_id: str
    
    # Resolved geographic details
    source_coords: Coordinates
    destination_coords: Coordinates
    resolved_destination_name: str
    elevation: float
    
    # Fetched API data
    attractions: List[AttractionPlace]
    hotels: List[HotelPlace]
    food_places: List[RestaurantPlace]
    weather: Dict[str, Any]
    ranking_summary: Dict[str, Any]
    token_guardrail_summary: Dict[str, Any]
    
    # Algorithmic step outcomes
    budget_breakdown: BudgetBreakdown
    transport_options: Dict[str, List[TransportSuggestion]]  # {"outbound": [...], "return": [...]}
    optimized_routes: List[Dict[str, Any]]  # Day-by-day attraction clusters and sequence
    stay_plan: StayOptimization
    
    # Final generated structure elements
    daily_itinerary: List[DailyItinerary]
    travel_tips: TravelTips
    
    # Orchestrator outputs
    final_response: TravelPlannerResponse
    errors: List[str]
