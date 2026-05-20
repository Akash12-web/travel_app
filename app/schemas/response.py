from typing import List, Optional
from pydantic import BaseModel, Field


# 1. Summary details
class TripSummary(BaseModel):
    source: str = Field(..., description="Origin location")
    destination: str = Field(..., description="Target destination")
    days: int = Field(..., description="Duration of the trip")
    travelers: int = Field(..., description="Number of travelers")
    total_budget: float = Field(..., description="Total trip budget")
    currency: str = Field("INR", description="Currency of budget and expenses")


# 2. Budget Allocation
class BudgetBreakdown(BaseModel):
    travel_allocation: float = Field(..., description="Funds allocated for long-distance transport")
    stay_allocation: float = Field(..., description="Funds allocated for hotels and stays")
    food_allocation: float = Field(..., description="Funds allocated for dining and drinks")
    activities_allocation: float = Field(..., description="Funds allocated for sightseeing and events")
    buffer_allocation: float = Field(..., description="Buffer margin for safety and emergencies")


# 3. Transport Suggestion
class TransportSuggestion(BaseModel):
    mode: str = Field(..., description="Mode of transport, e.g. flight, train, bus, self-drive")
    carrier: str = Field(..., description="Name of airline or transport company (or 'N/A')")
    duration: str = Field(..., description="Duration of the journey, e.g. '1h 20m', '12h'")
    estimated_fare: float = Field(..., description="Estimated cost for the transit")
    reason: str = Field(..., description="Reasoning matching user preference constraints")


# 4. Stay Optimization
class StayZone(BaseModel):
    days: List[int] = Field(..., description="List of day numbers associated with this stay zone")
    zone_name: str = Field(..., description="Geographical stay zone, e.g., 'Calangute, North Goa'")
    reason: str = Field(..., description="Explanation of why this stay zone matches the activities of these days")


class HotelRecommendation(BaseModel):
    name: str = Field(..., description="Name of the hotel")
    zone: str = Field(..., description="The stay zone this hotel resides in")
    rating: float = Field(..., description="Google Maps or aggregate hotel rating")
    estimated_price_per_night: float = Field(..., description="Estimated price per night for the room")
    description: str = Field(..., description="Why this hotel fits preferences and budget constraints")
    lat: float = Field(0.0, description="Latitude coordinates of the hotel")
    lng: float = Field(0.0, description="Longitude coordinates of the hotel")
    image_url: Optional[str] = Field(None, description="Direct visual URL link for hotel showcase")


class StayOptimization(BaseModel):
    should_shift_hotels: bool = Field(..., description="True if shifting hotels is recommended to reduce travel fatigue")
    stay_zones: List[StayZone] = Field(..., description="Calculated stay zones optimized for daily activities")
    hotel_recommendations: List[HotelRecommendation] = Field(..., description="Curated hotel suggestions matching budget and preferences")


# 5. Itinerary & Routes
class RouteItem(BaseModel):
    sequence: int = Field(..., description="Sequence of attraction visit in the day")
    place_name: str = Field(..., description="Name of the place or attraction")
    type: str = Field(..., description="Type of entry, e.g., 'transit', 'attraction', 'rest'")
    lat: float = Field(..., description="Latitude coordinate")
    lng: float = Field(..., description="Longitude coordinate")
    visit_duration: str = Field(..., description="Recommended duration to spend, e.g. '2 hours'")
    description: str = Field(..., description="Brief history, activity detail or view highlight")
    image_url: Optional[str] = Field(None, description="Visual media URL link for the attraction")
    estimated_cost: float = Field(0.0, description="Estimated entry fee or activity cost in INR")
    opening_hours: Optional[str] = Field(None, description="Timings or best time of day to visit")
    transit_to_next: Optional[str] = Field(None, description="Calculated transit time/distance details to next point")


class FoodRecommendation(BaseModel):
    spot_name: str = Field(..., description="Name of restaurant, cafe, or food stall")
    dish: str = Field(..., description="Famous local dish to try at this place")
    type: str = Field(..., description="Dining category, e.g. restaurant, cafe, street-food")
    description: str = Field(..., description="Atmosphere description, dining context or history")
    image_url: Optional[str] = Field(None, description="Visual showcase URL of the restaurant or dish")
    rating: float = Field(4.0, description="Google Maps or local user rating")
    address: Optional[str] = Field(None, description="Physical address location details")


class DailyItinerary(BaseModel):
    day: int = Field(..., description="Day number of the trip")
    title: str = Field(..., description="Theme title for the day")
    stay_zone: str = Field(..., description="Zone where the user should stay on this night")
    route: List[RouteItem] = Field(..., description="Sequence of activities/sightseeing optimized by TSP")
    food_recommendations: List[FoodRecommendation] = Field(..., description="Local dishes and restaurant matches for the day")


# 6. Tips & Safety
class TravelTips(BaseModel):
    weather_advisory: str = Field(..., description="Weather status and packing recommendations")
    general_tips: List[str] = Field(..., description="Important local tips (e.g. transport rentals, cash advice, safety, custom hours)")


# 7. Final Response Schema
class TravelPlannerResponse(BaseModel):
    trip_summary: TripSummary = Field(..., description="Meta-data summarizing the overall trip")
    budget_breakdown: BudgetBreakdown = Field(..., description="Mathematical budget breakdown")
    outbound_transport: List[TransportSuggestion] = Field(..., description="Suggestions to travel to destination")
    stay_optimization: StayOptimization = Field(..., description="Stay shift calculations and hotel options")
    daily_itinerary: List[DailyItinerary] = Field(..., description="Detailed day-by-day plans sequenced geographically")
    travel_tips: TravelTips = Field(..., description="Tips, packing, and weather warnings")
    return_transport: List[TransportSuggestion] = Field(..., description="Suggestions to travel back home")
