import logging
import math
from typing import Dict, Any, List
from app.schemas.state import TravelState, Coordinates, AttractionPlace, HotelPlace, RestaurantPlace
from app.schemas.request import TravelPlannerRequest
from app.schemas.response import (
    TravelPlannerResponse,
    TripSummary,
    DailyItinerary,
    RouteItem,
    FoodRecommendation,
    TravelTips,
    StayZone
)
from app.services import maps_service, weather_service, transport_service, llm_service

from app.optimizers.budget import BudgetOptimizer
from app.optimizers.route import RouteOptimizer
from app.optimizers.stay import StayOptimizer
from app.optimizers.recommendation import RecommendationScoringEngine
from app.services.token_guardrails import token_budget_validator

logger = logging.getLogger(__name__)

# Initialize services & optimizers
budget_opt = BudgetOptimizer()
route_opt = RouteOptimizer()
stay_opt = StayOptimizer()
ranking_engine = RecommendationScoringEngine()


async def intent_parser_node(state: TravelState) -> Dict[str, Any]:
    """Parses raw travel query input into a structured TravelPlannerRequest using LLM."""
    logger.info("--- ENTERING INTENT PARSER NODE ---")
    user_input = state.get("user_input")
    errors = state.get("errors", [])

    # If already a valid request model, skip parsing
    if isinstance(user_input, TravelPlannerRequest):
        return {"user_input": user_input, "errors": errors}

    # If passed as a dictionary, parse to Model
    if isinstance(user_input, dict):
        try:
            parsed = TravelPlannerRequest(**user_input)
            return {"user_input": parsed, "errors": errors}
        except Exception as e:
            logger.warning(f"Failed to cast dict to TravelPlannerRequest: {str(e)}. Proceeding to LLM parse.")

    # If it is raw string text, invoke Gemini to structure it
    raw_query = str(user_input)
    prompt = f"""
    Parse the following unstructured user travel intent into a fully structured travel request:
    "{raw_query}"
    
    Extract all details correctly. If certain details like travel preferences, food preferences,
    hotel preferences, or modes are not specified, return them as empty lists.
    """
    
    try:
        parsed_request = await llm_service.get_structured_output(prompt, TravelPlannerRequest)
        return {"user_input": parsed_request, "errors": errors}
    except Exception as e:
        logger.error(f"Intent Parser failed: {str(e)}")
        return {
            "errors": errors + [f"Failed to parse user intent: {str(e)}"]
        }


async def validation_node(state: TravelState) -> Dict[str, Any]:
    """Validates the travel preferences and budget variables."""
    logger.info("--- ENTERING VALIDATION NODE ---")
    user_input: TravelPlannerRequest = state.get("user_input")
    errors = state.get("errors", [])

    if errors:
        return {"errors": errors}

    local_errors = []
    if not user_input.source_location.strip():
        local_errors.append("Source location cannot be empty.")
    if not user_input.destination.strip():
        local_errors.append("Destination location cannot be empty.")
    if user_input.number_of_days < 1:
        local_errors.append("Trip must be at least 1 day long.")
    if user_input.number_of_days > 30:
        local_errors.append("Trip length exceeds maximum supported of 30 days.")
    if user_input.budget <= 0:
        local_errors.append("Budget must be a positive value.")
    if user_input.number_of_travelers < 1:
        local_errors.append("Number of travelers must be at least 1.")

    return {
        "errors": errors + local_errors
    }


async def location_resolver_node(state: TravelState) -> Dict[str, Any]:
    """Resolves geocodes (lat/lng coordinates) for source and destination."""
    logger.info("--- ENTERING LOCATION RESOLVER NODE ---")
    user_input: TravelPlannerRequest = state.get("user_input")
    errors = state.get("errors", [])

    if errors:
        return {}

    try:
        source_coords = await maps_service.geocode(user_input.source_location)
        dest_coords = await maps_service.geocode(user_input.destination)
        
        elevation = await maps_service.get_elevation(dest_coords, user_input.destination)
        logger.info(f"Resolved Source: {source_coords}, Destination: {dest_coords}, Elevation: {elevation}m")
        return {
            "source_coords": source_coords,
            "destination_coords": dest_coords,
            "resolved_destination_name": user_input.destination,
            "elevation": elevation
        }
    except Exception as e:
        logger.error(f"Geocoding failed: {str(e)}")
        return {
            "errors": errors + [f"Failed to resolve location coordinates: {str(e)}"]
        }


async def attractions_node(state: TravelState) -> Dict[str, Any]:
    """Fetches key attraction sights at destination matching user preferences."""
    logger.info("--- ENTERING ATTRACTIONS NODE (PARALLEL) ---")
    user_input: TravelPlannerRequest = state.get("user_input")
    dest_coords: Coordinates = state.get("destination_coords")
    errors = state.get("errors", [])

    if errors:
        return {}

    try:
        attractions = await maps_service.get_attractions(
            user_input.destination, 
            dest_coords, 
            user_input.travel_preferences
        )
        logger.info(f"Retrieved {len(attractions)} attraction places.")
        return {"attractions": attractions}
    except Exception as e:
        logger.error(f"Failed fetching attractions: {str(e)}")
        return {"attractions": []}


async def hotels_node(state: TravelState) -> Dict[str, Any]:
    """Fetches high-rated lodging and hotels at destination."""
    logger.info("--- ENTERING HOTELS NODE (PARALLEL) ---")
    user_input: TravelPlannerRequest = state.get("user_input")
    dest_coords: Coordinates = state.get("destination_coords")
    errors = state.get("errors", [])

    if errors:
        return {}

    try:
        hotels = await maps_service.get_hotels(
            user_input.destination, 
            dest_coords, 
            user_input.hotel_preferences
        )
        logger.info(f"Retrieved {len(hotels)} hotels.")
        return {"hotels": hotels}
    except Exception as e:
        logger.error(f"Failed fetching hotels: {str(e)}")
        return {"hotels": []}


async def food_node(state: TravelState) -> Dict[str, Any]:
    """Fetches recommended restaurants and famous eating joints."""
    logger.info("--- ENTERING FOOD NODE (PARALLEL) ---")
    user_input: TravelPlannerRequest = state.get("user_input")
    dest_coords: Coordinates = state.get("destination_coords")
    errors = state.get("errors", [])

    if errors:
        return {}

    try:
        food_places = await maps_service.get_restaurants(
            user_input.destination, 
            dest_coords, 
            user_input.food_preferences
        )
        logger.info(f"Retrieved {len(food_places)} restaurants.")
        return {"food_places": food_places}
    except Exception as e:
        logger.error(f"Failed fetching restaurants: {str(e)}")
        return {"food_places": []}


async def transport_node(state: TravelState) -> Dict[str, Any]:
    """Suggests transit suggestions (outbound & return)."""
    logger.info("--- ENTERING TRANSPORT NODE (PARALLEL) ---")
    user_input: TravelPlannerRequest = state.get("user_input")
    src_coords: Coordinates = state.get("source_coords")
    dest_coords: Coordinates = state.get("destination_coords")
    errors = state.get("errors", [])

    if errors:
        return {}

    try:
        transport_options = transport_service.get_suggestions(
            user_input.source_location,
            user_input.destination,
            src_coords,
            dest_coords,
            user_input.number_of_travelers,
            user_input.travel_mode_preferences
        )
        logger.info("Generated transport suggestions.")
        return {"transport_options": transport_options}
    except Exception as e:
        logger.error(f"Transport estimation failed: {str(e)}")
        return {"transport_options": {"outbound": [], "return": []}}


async def weather_node(state: TravelState) -> Dict[str, Any]:
    """Fetches destination weather updates."""
    logger.info("--- ENTERING WEATHER NODE (PARALLEL) ---")
    user_input: TravelPlannerRequest = state.get("user_input")
    dest_coords: Coordinates = state.get("destination_coords")
    errors = state.get("errors", [])

    if errors:
        return {}

    try:
        weather = await weather_service.get_forecast(
            user_input.destination,
            dest_coords.lat,
            dest_coords.lng,
            user_input.number_of_days
        )
        logger.info("Fetched weather advisory.")
        return {"weather": weather}
    except Exception as e:
        logger.error(f"Weather fetching failed: {str(e)}")
        return {"weather": {}}


async def ranking_filter_node(state: TravelState) -> Dict[str, Any]:
    """Ranks/filter fetched candidates before downstream optimizers and LLM usage."""
    logger.info("--- ENTERING RANKING/FILTERING NODE ---")
    user_input: TravelPlannerRequest = state.get("user_input")
    dest_coords: Coordinates = state.get("destination_coords")
    errors = state.get("errors", [])

    if errors:
        return {}

    attractions = state.get("attractions", [])
    hotels = state.get("hotels", [])
    food_places = state.get("food_places", [])

    ranked_attractions = ranking_engine.rank_attractions(
        attractions,
        dest_coords,
        user_input.travel_preferences,
        limit=10,
    )
    ranked_hotels = ranking_engine.rank_hotels(
        hotels,
        dest_coords,
        user_input.hotel_preferences,
        limit=8,
    )
    ranked_food = ranking_engine.rank_restaurants(
        food_places,
        dest_coords,
        user_input.food_preferences,
        limit=8,
    )

    summary = {
        "attractions_before": len(attractions),
        "attractions_after": len(ranked_attractions),
        "hotels_before": len(hotels),
        "hotels_after": len(ranked_hotels),
        "restaurants_before": len(food_places),
        "restaurants_after": len(ranked_food),
    }
    logger.info("Ranking/filtering complete: %s", summary)
    return {
        "attractions": ranked_attractions,
        "hotels": ranked_hotels,
        "food_places": ranked_food,
        "ranking_summary": summary,
    }


async def budget_engine_node(state: TravelState) -> Dict[str, Any]:
    """Runs deterministic budget calculations."""
    logger.info("--- ENTERING BUDGET ENGINE NODE ---")
    user_input: TravelPlannerRequest = state.get("user_input")
    errors = state.get("errors", [])

    if errors:
        return {}

    budget_breakdown = budget_opt.allocate_budget(
        user_input.budget,
        user_input.number_of_days,
        user_input.number_of_travelers,
        user_input.hotel_preferences,
        user_input.food_preferences
    )
    logger.info(f"Budget allocated successfully: {budget_breakdown}")
    return {"budget_breakdown": budget_breakdown}


async def route_optimizer_node(state: TravelState) -> Dict[str, Any]:
    """Clusters and sequences attractions for daily routes with altitude, island, and theme park checks."""
    logger.info("--- ENTERING ROUTE OPTIMIZER NODE ---")
    user_input: TravelPlannerRequest = state.get("user_input")
    attractions: List[AttractionPlace] = state.get("attractions", [])
    errors = state.get("errors", [])
    elevation = state.get("elevation", 0.0)

    if errors:
        return {}

    is_high_altitude = maps_service._is_high_altitude(user_input.destination)
    is_island = maps_service._is_island_coastal(user_input.destination)
    is_theme_park = maps_service._is_theme_park(user_input.destination)
    is_wine_region = maps_service._is_wine_region(user_input.destination)

    optimized_routes = route_opt.optimize_routes(
        attractions=attractions, 
        days=user_input.number_of_days,
        is_high_altitude=is_high_altitude,
        elevation=elevation,
        is_island=is_island,
        is_theme_park=is_theme_park,
        is_wine_region=is_wine_region
    )
    logger.info("Geographical route optimized.")
    return {"optimized_routes": optimized_routes}


async def stay_optimizer_node(state: TravelState) -> Dict[str, Any]:
    """Calculates stay shifts and hotel selection zones."""
    logger.info("--- ENTERING STAY OPTIMIZER NODE ---")
    user_input: TravelPlannerRequest = state.get("user_input")
    optimized_routes = state.get("optimized_routes", [])
    hotels = state.get("hotels", [])
    errors = state.get("errors", [])

    if errors:
        return {}

    stay_plan = stay_opt.optimize_stay(
        optimized_routes,
        hotels,
        user_input.budget
    )
    logger.info("Stay shifting & hotels matched.")
    return {"stay_plan": stay_plan}


async def token_budget_validator_node(state: TravelState) -> Dict[str, Any]:
    """Ensures itinerary generation receives compact, bounded context."""
    logger.info("--- ENTERING TOKEN BUDGET VALIDATOR NODE ---")
    errors = state.get("errors", [])

    if errors:
        return {}

    return token_budget_validator.trim_context(
        attractions=state.get("attractions", []),
        hotels=state.get("hotels", []),
        restaurants=state.get("food_places", []),
        optimized_routes=state.get("optimized_routes", []),
    )


async def itinerary_generator_node(state: TravelState) -> Dict[str, Any]:
    """Taps Gemini to create day themes, descriptions and package culinary spots."""
    logger.info("--- ENTERING ITINERARY GENERATOR NODE ---")
    user_input: TravelPlannerRequest = state.get("user_input")
    optimized_routes = state.get("optimized_routes", [])
    food_places = state.get("food_places", [])
    stay_plan = state.get("stay_plan")
    weather = state.get("weather", {})
    errors = state.get("errors", [])

    if errors:
        return {}

    daily_itinerary: List[DailyItinerary] = []
    
    # Generate structured weather tips
    weather_desc = weather.get("advisory", "Pleasant weather expected.")
    tips_prompt = f"""
    Create structured packing and travel tips for a {user_input.number_of_days} day trip to {user_input.destination}.
    Weather context: {weather_desc}
    User Preferences: {user_input.travel_preferences}
    """
    try:
        travel_tips = await llm_service.get_structured_output(tips_prompt, TravelTips)
    except Exception:
        travel_tips = TravelTips(
            weather_advisory=weather_desc,
            general_tips=["Pack comfortable clothing.", "Keep digital maps offline."]
        )

    is_wine_region = maps_service._is_wine_region(user_input.destination)
    if is_wine_region:
        safety_tip = "For your safety and comfort during wine tasting tours, we strongly recommend booking a private chauffeur, vineyard shuttle service, or utilizing local rideshares rather than self-driving."
        if not travel_tips.general_tips:
            travel_tips.general_tips = []
        if safety_tip not in travel_tips.general_tips:
            travel_tips.general_tips.insert(0, safety_tip)

    # Process day itineraries sequentially (or inside a loop) using LLM for text descriptions
    for r in optimized_routes:
        day_num = r["day"]
        day_attractions: List[AttractionPlace] = r["attractions"]
        
        # Select restaurants close to this day's attractions
        centroid = r.get("centroid")
        day_restaurants = []
        if centroid and food_places:
            # Sort food places by proximity to centroid
            day_restaurants = sorted(
                food_places,
                key=lambda fp: math.sqrt((fp.lat - centroid[0])**2 + (fp.lng - centroid[1])**2)
            )
        else:
            day_restaurants = food_places

        day_title = f"Exploring {user_input.destination} - Day {day_num}"
        if day_num == 1:
            day_title = "Arrival & Scenic Settling In"
        elif day_num == user_input.number_of_days:
            day_title = "Local Souvenirs & Farewells"

        # Determine which stay zone covers this day
        stay_zone_name = "Central Stay Zone"
        if stay_plan and stay_plan.stay_zones:
            for zone in stay_plan.stay_zones:
                if day_num in zone.days:
                    stay_zone_name = zone.zone_name
                    break

        # Query LLM for localized descriptions of attractions and specific restaurants
        llm_details = await llm_service.generate_itinerary_descriptions(
            day_num,
            day_title,
            day_attractions,
            day_restaurants,
            user_input.travel_preferences
        )

        desc_dict = llm_details.get("route_descriptions", {})
        food_recs = llm_details.get("food_recommendations", [])

        # Formulate RouteItems
        route_items: List[RouteItem] = []
        for i, place in enumerate(day_attractions):
            desc = desc_dict.get(place.name, place.description or f"Scenic sightseeing spot at {place.name}.")
            
            # Calculate transit details to next destination in itinerary sequence
            transit_desc = None
            if i < len(day_attractions) - 1:
                next_place = day_attractions[i + 1]
                try:
                    is_island = maps_service._is_island_coastal(user_input.destination)
                    dist_km, duration_hours = await maps_service.get_distance_matrix(
                        (place.lat, place.lng),
                        (next_place.lat, next_place.lng),
                        user_input.destination
                    )
                    if is_island:
                        if dist_km > 8.0:
                            transit_desc = f"Ferry Crossing {dist_km:.1f} km (~{int(duration_hours * 60)} mins)"
                        else:
                            transit_desc = f"Coastal Drive {dist_km:.1f} km (~{int(duration_hours * 60)} mins)"
                    else:
                        transit_desc = f"Drive {dist_km:.1f} km (~{int(duration_hours * 60)} mins)"
                except Exception as e:
                    logger.warning(f"Failed to calculate transit between {place.name} and {next_place.name}: {str(e)}")
                    transit_desc = "Drive to next destination"
            else:
                transit_desc = "Return to stay base"

            # Safari gate, zone, or specific entry gets a dedicated half-day block
            # Theme park attractions realistically consume the entire day (8-hour block)
            place_name_lower = place.name.lower()
            is_destination_theme_park = maps_service._is_theme_park(user_input.destination)
            theme_park_keywords = {"theme park", "amusement park", "water park", "universal", "disney", "sentosa", "magic kingdom", "adventure", "epcot"}
            is_attraction_theme_park = any(kw in place_name_lower for kw in theme_park_keywords)
            
            is_wine_attraction = is_wine_region or any(kw in place_name_lower for kw in ["winery", "vineyard", "tasting", "cellar", "estate"])

            if is_destination_theme_park or is_attraction_theme_park:
                visit_duration = "8 hours (Full-Day Block)"
            elif is_wine_attraction:
                visit_duration = "3 hours (Wine Tasting & Estate Tour)"
            elif any(kw in place_name_lower for kw in ["safari", "zone", "gate"]):
                visit_duration = "4 hours (Half-Day Block)"
            else:
                visit_duration = "2 hours" if i > 0 else "1 hour"

            route_items.append(RouteItem(
                sequence=i + 1,
                place_name=place.name,
                type="attraction",
                lat=place.lat,
                lng=place.lng,
                visit_duration=visit_duration,
                description=desc,
                image_url=place.image_url,
                estimated_cost=place.estimated_cost,
                opening_hours=place.opening_hours,
                transit_to_next=transit_desc
            ))

        # Handle empty route safeguard (if no attractions fetched)
        if not route_items:
            route_items.append(RouteItem(
                sequence=1,
                place_name=f"Explore Central {user_input.destination}",
                type="attraction",
                lat=state.get("destination_coords").lat,
                lng=state.get("destination_coords").lng,
                visit_duration="3 hours",
                description=f"Leisurely explore local neighborhoods, scenic views and markets in beautiful {user_input.destination}.",
                image_url="https://images.unsplash.com/photo-1507525428034-b723cf961d3e?w=800",
                estimated_cost=0.0,
                opening_hours="Open 24 Hours",
                transit_to_next=None
            ))

        # Convert raw food dicts to Pydantic FoodRecommendations with rich data matching
        pydantic_food = []
        for fr in food_recs:
            spot_name = fr.get("spot_name", "Local Spot")
            
            # Find matching RestaurantPlace in day_restaurants (by name)
            matching_place = None
            for fp in day_restaurants:
                if fp.name.lower() in spot_name.lower() or spot_name.lower() in fp.name.lower():
                    matching_place = fp
                    break
            
            image_url = None
            rating = 4.0
            address = None
            if matching_place:
                image_url = matching_place.image_url
                rating = matching_place.rating
                address = matching_place.address
            else:
                # Fallback to check all food_places
                for fp in food_places:
                    if fp.name.lower() in spot_name.lower() or spot_name.lower() in fp.name.lower():
                        matching_place = fp
                        break
                if matching_place:
                    image_url = matching_place.image_url
                    rating = matching_place.rating
                    address = matching_place.address

            pydantic_food.append(FoodRecommendation(
                spot_name=spot_name,
                dish=fr.get("dish", "Special local dish"),
                type=fr.get("type", "restaurant"),
                description=fr.get("description", "Famous food spot."),
                image_url=image_url,
                rating=rating,
                address=address
            ))

        if not pydantic_food and food_places:
            pydantic_food.append(FoodRecommendation(
                spot_name=food_places[0].name,
                dish=food_places[0].famous_dish or "Authentic Cuisine",
                type="restaurant",
                description=food_places[0].description,
                image_url=food_places[0].image_url,
                rating=food_places[0].rating,
                address=food_places[0].address
            ))

        daily_itinerary.append(DailyItinerary(
            day=day_num,
            title=day_title,
            stay_zone=stay_zone_name,
            route=route_items,
            food_recommendations=pydantic_food
        ))

    return {
        "daily_itinerary": daily_itinerary,
        "travel_tips": travel_tips
    }


async def validation_layer_node(state: TravelState) -> Dict[str, Any]:
    """Ensures there are no structural omissions in the state."""
    logger.info("--- ENTERING VALIDATION LAYER NODE ---")
    errors = state.get("errors", [])
    
    if errors:
        return {}

    local_errors = []
    if not state.get("daily_itinerary"):
        local_errors.append("Daily itinerary generation resulted in empty schedules.")
    if not state.get("stay_plan"):
        local_errors.append("Hotel accommodation optimizer returned empty stay plans.")
    if not state.get("budget_breakdown"):
        local_errors.append("Budget engine breakdown calculations failed.")

    return {"errors": errors + local_errors}


async def json_formatter_node(state: TravelState) -> Dict[str, Any]:
    """Packages all intermediate variables into the final type-safe response."""
    logger.info("--- ENTERING JSON FORMATTER NODE ---")
    user_input: TravelPlannerRequest = state.get("user_input")
    errors = state.get("errors", [])

    if errors:
        # If errors were accumulated, we raise them
        raise ValueError(f"Graph execution failed with cumulative validation errors: {', '.join(errors)}")

    # Collate sub-structures
    summary = TripSummary(
        source=user_input.source_location,
        destination=user_input.destination,
        days=user_input.number_of_days,
        travelers=user_input.number_of_travelers,
        total_budget=user_input.budget,
        currency="INR"
    )

    response_obj = TravelPlannerResponse(
        trip_summary=summary,
        budget_breakdown=state.get("budget_breakdown"),
        outbound_transport=state.get("transport_options", {}).get("outbound", []),
        stay_optimization=state.get("stay_plan"),
        daily_itinerary=state.get("daily_itinerary"),
        travel_tips=state.get("travel_tips"),
        return_transport=state.get("transport_options", {}).get("return", [])
    )

    logger.info("Generated perfect TravelPlannerResponse.")
    return {"final_response": response_obj}
