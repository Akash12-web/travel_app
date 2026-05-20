from typing import List
from app.schemas.response import BudgetBreakdown


class BudgetOptimizer:
    def allocate_budget(
        self, 
        total_budget: float, 
        days: int, 
        travelers: int, 
        hotel_preferences: List[str],
        food_preferences: List[str]
    ) -> BudgetBreakdown:
        """Splits total budget into five categories mathematically based on user luxury and size parameters."""
        
        # Default distribution ratios
        ratios = {
            "stay": 0.35,
            "travel": 0.25,
            "food": 0.20,
            "activities": 0.10,
            "buffer": 0.10
        }

        # Check for premium accommodation preferences
        is_luxury = any(tag.lower() in ("5-star", "luxury", "resort", "premium") for tag in hotel_preferences)
        is_backpacker = any(tag.lower() in ("hostel", "dorm", "backpacking", "cheap") for tag in hotel_preferences)

        if is_luxury:
            ratios["stay"] = 0.45
            ratios["travel"] = 0.20
            ratios["food"] = 0.18
            ratios["activities"] = 0.10
            ratios["buffer"] = 0.07
        elif is_backpacker:
            ratios["stay"] = 0.18
            ratios["travel"] = 0.22
            ratios["food"] = 0.20
            ratios["activities"] = 0.25
            ratios["buffer"] = 0.15

        # Check dietary/dining styles
        is_fine_dining = any(tag.lower() in ("fine-dining", "luxury", "expensive") for tag in food_preferences)
        if is_fine_dining and not is_backpacker:
            # Borrow 5% from buffer/travel to feed into food
            ratios["food"] += 0.05
            ratios["travel"] -= 0.02
            ratios["buffer"] -= 0.03

        # Double check that ratios sum to exactly 1.0 (float safety)
        ratio_sum = sum(ratios.values())
        if not abs(ratio_sum - 1.0) < 1e-9:
            # Normalize ratios to exactly 1.0
            ratios = {k: v / ratio_sum for k, v in ratios.items()}

        # Core allocations
        stay_alloc = round(total_budget * ratios["stay"], 2)
        travel_alloc = round(total_budget * ratios["travel"], 2)
        food_alloc = round(total_budget * ratios["food"], 2)
        activities_alloc = round(total_budget * ratios["activities"], 2)
        
        # Buffer takes the exact mathematical remainder to prevent float round-off leakages
        buffer_alloc = round(total_budget - (stay_alloc + travel_alloc + food_alloc + activities_alloc), 2)

        return BudgetBreakdown(
            travel_allocation=travel_alloc,
            stay_allocation=stay_alloc,
            food_allocation=food_alloc,
            activities_allocation=activities_alloc,
            buffer_allocation=buffer_alloc
        )
