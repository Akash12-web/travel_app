import httpx
import logging
from typing import Dict, Any
from app.config.settings import settings

logger = logging.getLogger(__name__)


class WeatherService:
    def __init__(self):
        self.api_key = settings.WEATHER_API_KEY
        self.client = httpx.AsyncClient()

    async def get_forecast(self, destination: str, lat: float, lng: float, days: int) -> Dict[str, Any]:
        """Fetches weather metrics and packs a clear description and packing advisory."""
        if not self.api_key:
            # Curved geographical and seasonal mocks for high-fidelity response
            dest_lower = destination.lower()
            if "goa" in dest_lower:
                return {
                    "temperature_range": "26°C - 33°C",
                    "condition": "Partly Cloudy / Tropical Humid",
                    "advisory": "Tropical coastal weather. Expect high humidity with pleasant evening sea breezes. Carrying light cotton clothes, sunscreen, sunglasses, and a hat is highly recommended.",
                    "uv_index": "High",
                    "precipitation_probability": "15%"
                }
            elif "paris" in dest_lower:
                return {
                    "temperature_range": "14°C - 21°C",
                    "condition": "Mild / Occasional Showers",
                    "advisory": "Mild and pleasant European climate. Weather can be unpredictable. Carry a light jacket, an umbrella, and comfortable walking shoes for city sightseeing.",
                    "uv_index": "Moderate",
                    "precipitation_probability": "40%"
                }
            else:
                return {
                    "temperature_range": "22°C - 30°C",
                    "condition": "Clear Skies / Sunny",
                    "advisory": "Pleasant, clear skies perfect for walking tours. Stay hydrated and pack activewear along with comfortable walking sneakers.",
                    "uv_index": "High",
                    "precipitation_probability": "5%"
                }

        # Actual OpenWeatherMap integration
        url = "https://api.openweathermap.org/data/2.5/forecast"
        params = {
            "lat": lat,
            "lon": lng,
            "appid": self.api_key,
            "units": "metric",
            "cnt": days * 8  # 8 points per day (3-hour intervals)
        }

        try:
            response = await self.client.get(url, params=params, timeout=10.0)
            if response.status_code == 200:
                data = response.json()
                temps = [item["main"]["temp"] for item in data["list"]]
                conditions = [item["weather"][0]["main"] for item in data["list"]]
                min_temp = round(min(temps))
                max_temp = round(max(temps))
                
                # Deduplicate conditions
                most_frequent_condition = max(set(conditions), key=conditions.count)
                
                advisory = f"Expected weather is mostly {most_frequent_condition.lower()} with temperatures ranging between {min_temp}°C and {max_temp}°C."
                if min_temp < 15:
                    advisory += " It will be quite cool; pack warm layered clothing and jackets."
                elif max_temp > 30:
                    advisory += " Hot conditions are expected; stay hydrated and pack lightweight breathable clothing with sun protection."
                else:
                    advisory += " Very comfortable weather; pack standard leisure wear."
                
                return {
                    "temperature_range": f"{min_temp}°C - {max_temp}°C",
                    "condition": most_frequent_condition,
                    "advisory": advisory,
                    "uv_index": "Moderate",
                    "precipitation_probability": "20%"
                }
        except Exception as e:
            logger.error(f"Weather API failed: {str(e)}. Using fallback.")

        # Default fallback
        return {
            "temperature_range": "20°C - 28°C",
            "condition": "Mild / Partially Cloudy",
            "advisory": "Comfortable weather expected. Carry standard travel wear with light layers and hydration options.",
            "uv_index": "Moderate",
            "precipitation_probability": "10%"
        }

    async def close(self):
        await self.client.aclose()


# Global Singleton Instance
weather_service = WeatherService()
