import logging
from typing import List, Dict, Any, Type, TypeVar
from pydantic import BaseModel, Field
from app.config.settings import settings
from app.schemas.request import TravelPlannerRequest
from app.schemas.response import FoodRecommendation, DailyItinerary, RouteItem, TravelTips
from app.schemas.state import AttractionPlace, RestaurantPlace
from app.services.token_guardrails import token_budget_validator, estimate_tokens

logger = logging.getLogger(__name__)

T = TypeVar('T', bound=BaseModel)

class LLMService:
    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        self.has_key = bool(self.api_key and len(self.api_key.strip()) > 10)
        
        if self.has_key:
            # Lazy import to avoid loading issues if key is missing
            try:
                from langchain_google_genai import ChatGoogleGenerativeAI
                # Use gemini-1.5-flash as the primary fast model for travel planning tasks
                self.model = ChatGoogleGenerativeAI(
                    model="gemini-2.5-flash",
                    google_api_key=self.api_key,
                    temperature=0.3
                )
                logger.info("ChatGoogleGenerativeAI successfully initialized with Gemini.")
            except Exception as e:
                logger.error(f"Failed to initialize LangChain Google GenAI client: {str(e)}")
                self.has_key = False
        else:
            logger.warning("No valid GEMINI_API_KEY found. Operating in MOCK fallback mode.")

    async def get_structured_output(self, prompt: str, response_model: Type[T]) -> T:
        """Fetches structured outputs from Gemini using Pydantic schemas, with mock fallbacks."""
        token_budget_validator.ensure_prompt_budget(prompt, response_model.__name__)

        if not self.has_key:
            return self._generate_mock_structured(prompt, response_model)

        try:
            structured_llm = self.model.with_structured_output(response_model)
            response = await structured_llm.ainvoke(prompt)
            return response
        except Exception as e:
            logger.error(f"Error in Gemini structured generation: {str(e)}. Falling back to mock generator.")
            return self._generate_mock_structured(prompt, response_model)

    def _generate_mock_structured(self, prompt: str, response_model: Type[T]) -> T:
        """Generates realistic responses matching the requested models if LLM is offline."""
        prompt_lower = prompt.lower()
        
        # 1. Parsing Intent Request Fallback
        if response_model == TravelPlannerRequest:
            source = "Hyderabad"
            destination = "Goa"
            days = 5
            
            if "paris" in prompt_lower:
                destination = "Paris"
                source = "London"
            
            # Simple keyword parsing from query
            budget = 45000.0
            if "budget" in prompt_lower:
                # simple try extraction
                import re
                nums = re.findall(r'\d+', prompt_lower)
                if nums:
                    budget = float(nums[0])

            return TravelPlannerRequest(
                source_location=source,
                destination=destination,
                number_of_days=days,
                number_of_travelers=2,
                budget=budget,
                travel_preferences=["beach", "adventure"],
                travel_mode_preferences=["flight"],
                hotel_preferences=["3-star", "resort"],
                food_preferences=["seafood", "local"]
            )
            
        # 2. Daily Itinerary / Text generation Fallback
        elif response_model == TravelTips:
            weather_adv = "Warm and pleasant weather with ocean breezes. Pack light cotton shorts, t-shirts, sun hats, and plenty of sunscreen."
            if "paris" in prompt_lower:
                weather_adv = "Mild and cool weather with occasional light showers. Carry an umbrella, a waterproof jacket, and comfortable sneakers."
                
            return TravelTips(
                weather_advisory=weather_adv,
                general_tips=[
                    "Rent a local vehicle (scooter/car) at your destination to save up to 60% on daily local transit costs.",
                    "Always carry a small amount of physical currency as remote shacks/stalls might experience weak network reception.",
                    "Check online reservations for famous museums or historic monuments at least a week prior to travel."
                ]
            )
            
        # Default empty model instantiator
        try:
            return response_model()
        except Exception:
            # Return custom fallback depending on schema
            raise ValueError(f"Failed to generate structured mock for model: {response_model.__name__}")

    async def generate_itinerary_descriptions(
        self, 
        day_num: int, 
        day_title: str, 
        places: List[AttractionPlace], 
        restaurants: List[RestaurantPlace], 
        preferences: List[str]
    ) -> Dict[str, Any]:
        """Queries Gemini to generate short, immersive descriptions for attractions and restaurants in a day."""
        if not self.has_key:
            # Fast, high-fidelity mock generators
            route_descriptions = {}
            for i, p in enumerate(places):
                route_descriptions[p.name] = f"Explore {p.name}. Enjoy sightseeing, captures, and highly recommended local exploration."
            
            food_recommendations = []
            for r in restaurants[:2]:
                food_recommendations.append({
                    "spot_name": r.name,
                    "dish": r.famous_dish if r.famous_dish else "Famous Local Dish",
                    "type": "restaurant",
                    "description": f"Must visit dining spot {r.name} famous for authentic flavors and comfortable ambiance."
                })
            
            return {
                "route_descriptions": route_descriptions,
                "food_recommendations": food_recommendations
            }

        # Real LLM structured request for daily details
        class DailyDescriptions(BaseModel):
            attraction_descriptions: Dict[str, str] = Field(..., description="Short 2-line descriptions for each attraction name key")
            food_details: List[FoodRecommendation] = Field(..., description="Details of recommended dining spots")

        prompt = f"""
        You are a premium travel guide. For Day {day_num} titled '{day_title}', generate highly immersive, engaging, and personalized details.
        
        Attractions to visit: {[p.name for p in places]}
        Recommended dining spots nearby: {[r.name for r in restaurants]}
        Travel preferences: {preferences}
        
        Return exactly:
        1. A brief 2-sentence description for each attraction name key.
        2. Curated food recommendations for the restaurants listed, specifying their famous dishes and descriptions.
        """
        logger.info(
            "itinerary_llm_prompt_budget",
            extra={
                "day": day_num,
                "estimated_tokens": estimate_tokens(prompt),
                "attractions": len(places),
                "restaurants": len(restaurants),
            },
        )

        try:
            result = await self.get_structured_output(prompt, DailyDescriptions)
            return {
                "route_descriptions": result.attraction_descriptions,
                "food_recommendations": [item.model_dump() for item in result.food_details]
            }
        except Exception as e:
            logger.error(f"Failed to generate daily descriptions: {str(e)}")
            # Fallback
            return {
                "route_descriptions": {p.name: f"Enjoy sightseeing at {p.name}." for p in places},
                "food_recommendations": [{
                    "spot_name": r.name,
                    "dish": "Special local dish",
                    "type": "restaurant",
                    "description": "Recommended restaurant spot."
                } for r in restaurants[:2]]
            }


# Global Singleton Instance
llm_service = LLMService()
