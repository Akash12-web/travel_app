import logging
from typing import Any, Dict, List

from app.config.settings import settings
from app.schemas.state import AttractionPlace, HotelPlace, RestaurantPlace

logger = logging.getLogger(__name__)


def estimate_tokens(value: Any) -> int:
    """Fast prompt-size approximation: roughly four characters per token."""
    text = str(value)
    return max(1, len(text) // 4)


class TokenBudgetValidator:
    def ensure_prompt_budget(self, prompt: str, context: str) -> None:
        estimated = estimate_tokens(prompt)
        if estimated > settings.MAX_LLM_PROMPT_TOKENS:
            raise ValueError(
                f"{context} prompt is too large ({estimated} estimated tokens > "
                f"{settings.MAX_LLM_PROMPT_TOKENS})."
            )

    def trim_context(
        self,
        attractions: List[AttractionPlace],
        hotels: List[HotelPlace],
        restaurants: List[RestaurantPlace],
        optimized_routes: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        trimmed_attractions = attractions[: settings.MAX_ATTRACTIONS_FOR_LLM]
        trimmed_hotels = hotels[: settings.MAX_HOTELS_FOR_STAY]
        trimmed_restaurants = restaurants[: settings.MAX_RESTAURANTS_FOR_LLM]

        allowed_names = {place.name for place in trimmed_attractions}
        trimmed_routes = []
        for route in optimized_routes:
            route_copy = dict(route)
            route_copy["attractions"] = [
                place for place in route.get("attractions", []) if place.name in allowed_names
            ]
            trimmed_routes.append(route_copy)

        summary = {
            "attractions_before": len(attractions),
            "attractions_after": len(trimmed_attractions),
            "hotels_before": len(hotels),
            "hotels_after": len(trimmed_hotels),
            "restaurants_before": len(restaurants),
            "restaurants_after": len(trimmed_restaurants),
        }
        logger.info("token_guardrail_context_trim", extra=summary)

        return {
            "attractions": trimmed_attractions,
            "hotels": trimmed_hotels,
            "food_places": trimmed_restaurants,
            "optimized_routes": trimmed_routes,
            "token_guardrail_summary": summary,
        }


token_budget_validator = TokenBudgetValidator()
