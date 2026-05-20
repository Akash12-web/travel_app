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
            source_location="Delhi",
            destination="Leh Ladakh",
            number_of_days=3,
            number_of_travelers=2,
            budget=60000.0,
            travel_preferences=["monastery", "mountain pass"],
            travel_mode_preferences=["flight"],
            hotel_preferences=["3-star"],
            food_preferences=["local"]
        )
        
        initial_state = {
            "user_input": request,
            "errors": []
        }
        
        print("Invoking LangGraph for Leh Ladakh...")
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
        print(f"Elevation: {result.get('elevation')} meters")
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
                
    finally:
        maps_service.api_key = original_key
        await maps_service.close()

if __name__ == "__main__":
    asyncio.run(main())
