import pytest
from app.optimizers.budget import BudgetOptimizer
from app.optimizers.recommendation import RecommendationScoringEngine
from app.optimizers.route import RouteOptimizer
from app.optimizers.stay import StayOptimizer
from app.schemas.state import AttractionPlace, Coordinates, HotelPlace


def test_budget_optimizer():
    optimizer = BudgetOptimizer()
    total_budget = 50000.0

    # 1. Test Standard Backpacker Budget
    bp_breakdown = optimizer.allocate_budget(
        total_budget=total_budget,
        days=5,
        travelers=2,
        hotel_preferences=["hostel", "backpacking"],
        food_preferences=["local"]
    )
    
    # Assert that all splits sum up mathematically to EXACTLY the total budget
    bp_sum = (
        bp_breakdown.travel_allocation +
        bp_breakdown.stay_allocation +
        bp_breakdown.food_allocation +
        bp_breakdown.activities_allocation +
        bp_breakdown.buffer_allocation
    )
    assert abs(bp_sum - total_budget) < 1e-9
    assert bp_breakdown.stay_allocation == round(total_budget * 0.18, 2)

    # 2. Test Premium Luxury Budget
    lux_breakdown = optimizer.allocate_budget(
        total_budget=total_budget,
        days=5,
        travelers=2,
        hotel_preferences=["5-star", "luxury"],
        food_preferences=["fine-dining"]
    )
    
    lux_sum = (
        lux_breakdown.travel_allocation +
        lux_breakdown.stay_allocation +
        lux_breakdown.food_allocation +
        lux_breakdown.activities_allocation +
        lux_breakdown.buffer_allocation
    )
    assert abs(lux_sum - total_budget) < 1e-9
    assert lux_breakdown.stay_allocation == round(total_budget * 0.45, 2)


def test_route_optimizer():
    optimizer = RouteOptimizer()
    
    # Setup coordinates: 4 items (2 grouped in North, 2 in South)
    places = [
        AttractionPlace(name="North 1", lat=15.5441, lng=73.7550),
        AttractionPlace(name="North 2", lat=15.5553, lng=73.7517),
        AttractionPlace(name="South 1", lat=15.0100, lng=74.0232),
        AttractionPlace(name="South 2", lat=15.0200, lng=74.0300)
    ]
    
    # We want exactly 2 days (2 clusters)
    day_plans = optimizer.optimize_routes(places, days=2)
    
    assert len(day_plans) == 2
    # Ensure that K-Means correctly separated northern places from southern places
    day_1_names = [p.name for p in day_plans[0]["attractions"]]
    day_2_names = [p.name for p in day_plans[1]["attractions"]]
    
    # Each cluster should contain exactly 2 elements
    assert len(day_1_names) == 2
    assert len(day_2_names) == 2
    
    # Check that they didn't mix North and South within the same day cluster
    assert ("North 1" in day_1_names and "North 2" in day_1_names) or \
           ("North 1" in day_2_names and "North 2" in day_2_names)


def test_stay_optimizer():
    optimizer = StayOptimizer()
    
    # 1. Setup a single stay cluster setup (all coordinates near 15.5)
    near_routes = [
        {"day": 1, "attractions": [], "centroid": (15.500, 73.700)},
        {"day": 2, "attractions": [], "centroid": (15.520, 73.720)},
        {"day": 3, "attractions": [], "centroid": (15.510, 73.710)}
    ]
    hotels = [
        HotelPlace(name="Near Hotel", lat=15.515, lng=73.715, rating=4.5)
    ]
    
    stay_plan_single = optimizer.optimize_stay(near_routes, hotels, budget_limit=50000.0)
    assert stay_plan_single.should_shift_hotels is False
    assert len(stay_plan_single.stay_zones) == 1
    rec = stay_plan_single.hotel_recommendations[0]
    assert rec.name == "Near Hotel"
    assert rec.lat == 15.515
    assert rec.lng == 73.715
    assert rec.image_url is None

    # 2. Setup far apart cluster setup (>40km distance north vs south)
    far_routes = [
        {"day": 1, "attractions": [], "centroid": (15.600, 73.700)},
        {"day": 2, "attractions": [], "centroid": (15.590, 73.710)},
        {"day": 3, "attractions": [], "centroid": (15.010, 74.020)}
    ]
    hotels = [
        HotelPlace(name="North Resort", lat=15.595, lng=73.705, rating=4.7, price_level=3, image_url="http://example.com/north.jpg"),
        HotelPlace(name="South Resort", lat=15.015, lng=74.025, rating=4.8, price_level=4, image_url="http://example.com/south.jpg")
    ]
    
    stay_plan_shift = optimizer.optimize_stay(far_routes, hotels, budget_limit=50000.0)
    assert stay_plan_shift.should_shift_hotels is True
    assert len(stay_plan_shift.stay_zones) == 2
    assert len(stay_plan_shift.hotel_recommendations) == 2
    assert stay_plan_shift.hotel_recommendations[0].image_url == "http://example.com/north.jpg"
    assert stay_plan_shift.hotel_recommendations[1].image_url == "http://example.com/south.jpg"


def test_recommendation_scoring_engine_prefers_rating_proximity_and_preferences():
    engine = RecommendationScoringEngine()
    destination = Coordinates(lat=15.50, lng=73.75)
    places = [
        AttractionPlace(
            name="Generic Far Landmark",
            lat=16.5,
            lng=74.5,
            rating=4.9,
            types=["landmark"],
        ),
        AttractionPlace(
            name="Calangute Beach Adventure Hub",
            lat=15.51,
            lng=73.75,
            rating=4.4,
            types=["beach", "adventure"],
        ),
        AttractionPlace(
            name="Nearby Low Rated Stop",
            lat=15.50,
            lng=73.76,
            rating=3.2,
            types=["shopping"],
        ),
    ]

    ranked = engine.rank_attractions(places, destination, ["beach adventure"], limit=2)

    assert [place.name for place in ranked] == [
        "Calangute Beach Adventure Hub",
        "Nearby Low Rated Stop",
    ]
