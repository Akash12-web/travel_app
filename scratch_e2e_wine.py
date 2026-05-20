import asyncio
from app.graphs.workflow import travel_graph
from app.schemas.request import TravelPlannerRequest
from app.services import maps_service

async def main():
    # Set api_key to None to force mock usage
    original_key = maps_service.api_key
    maps_service.api_key = None
    
    try:
        request = TravelPlannerRequest(
            source_location="San Francisco",
            destination="Napa Valley",
            number_of_days=3,
            number_of_travelers=2,
            budget=200000.0,
            travel_preferences=["wine tasting", "vineyard tours", "fine dining"],
            travel_mode_preferences=["car"],
            hotel_preferences=["luxury vineyard resorts", "winery hotels"],
            food_preferences=["gourmet restaurants", "wine-pairing"]
        )
        
        initial_state = {
            "user_input": request,
            "errors": []
        }
        
        print("Invoking LangGraph for Napa Valley Wineries (Paradigm 5 E2E test)...")
        result = await travel_graph.ainvoke(initial_state)
        
        if "errors" in result and result["errors"]:
            print(f"Error occurred: {result['errors']}")
            return
            
        response = result.get("final_response")
        if not response:
            print("No final response generated!")
            return
            
        print("\n=== E2E SUCCESSFUL ===")
        print(f"Destination: {response.trip_summary.destination}")
        print(f"Days: {response.trip_summary.days}")
        print(f"Budget: {response.trip_summary.total_budget} INR")
        
        print("\n--- Daily Itinerary ---")
        for day in response.daily_itinerary:
            print(f"\nDay {day.day}: {day.title} (Stay: {day.stay_zone})")
            for item in day.route:
                print(f"  [{item.sequence}] {item.place_name} ({item.visit_duration})")
                print(f"      Description: {item.description[:100]}...")
                if item.transit_to_next:
                    print(f"      Transit: {item.transit_to_next}")
            print("  Food Recommendations:")
            for food in day.food_recommendations:
                print(f"    - {food.spot_name} (Dish: {food.dish})")
                
        print("\n--- Travel Tips & Safety Advisories ---")
        for tip in response.travel_tips.general_tips:
            print(f"  * {tip}")
                
    finally:
        maps_service.api_key = original_key
        await maps_service.close()

if __name__ == "__main__":
    asyncio.run(main())
