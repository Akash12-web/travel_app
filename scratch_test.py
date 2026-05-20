import asyncio
import os
from app.services import maps_service
from app.schemas.state import Coordinates

# Ensure env variables are loaded if needed
from dotenv import load_dotenv
load_dotenv()

async def main():
    # Geocode Goa
    coords = await maps_service.geocode("Goa")
    print(f"Coords: {coords}")
    
    queries = [
        "famous tourist attractions, landmarks, temples, shrines, top points of interest in Goa",
        "famous tourist attractions, landmarks, temples, shrines, top points of interest in Paris"
    ]
    
    url = "https://maps.googleapis.com/maps/api/place/textsearch/json"
    
    for q in queries:
        print(f"\n--- QUERY: '{q}' ---")
        params = {
            "query": q,
            "location": f"{coords.lat},{coords.lng}",
            "radius": "20000",
            "key": maps_service.api_key
        }
        response = await maps_service.client.get(url, params=params)
        data = response.json()
        for idx, result in enumerate(data.get("results", [])[:10]):
            print(f"{idx+1}. {result['name']} - Types: {result.get('types', [])}")

    # Close httpx client
    await maps_service.close()

if __name__ == "__main__":
    asyncio.run(main())
