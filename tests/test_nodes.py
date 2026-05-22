import pytest
from app.schemas.request import TravelPlannerRequest
from app.schemas.state import TravelState, Coordinates
from app.graphs.nodes import (
    intent_parser_node,
    validation_node,
    location_resolver_node,
    budget_engine_node
)

# Enable asyncio in pytest
pytestmark = pytest.mark.asyncio


async def test_intent_parser_node_structured():
    """Verifies intent parsing skips structure changes if input is already formatted."""
    payload = TravelPlannerRequest(
        source_location="Hyderabad",
        destination="Goa",
        number_of_days=5,
        number_of_travelers=2,
        budget=50000.0,
        travel_preferences=["beach"],
        travel_mode_preferences=["flight"],
        hotel_preferences=["3-star"],
        food_preferences=["seafood"]
    )
    initial_state: TravelState = {
        "user_input": payload,
        "errors": []
    }
    
    result = await intent_parser_node(initial_state)
    assert result["user_input"] == payload
    assert len(result["errors"]) == 0


async def test_intent_parser_node_unstructured():
    """Verifies intent parsing structures unstructured query strings correctly (mock fallback)."""
    initial_state: TravelState = {
        "user_input": "I want to go to Paris from London on a budget of 30000",
        "errors": []
    }
    
    result = await intent_parser_node(initial_state)
    assert isinstance(result["user_input"], TravelPlannerRequest)
    assert result["user_input"].destination == "Paris"
    assert result["user_input"].source_location == "London"
    assert result["user_input"].budget == 30000.0


async def test_validation_node_valid():
    """Verifies validation node passes perfect requests without error records."""
    payload = TravelPlannerRequest(
        source_location="Hyderabad",
        destination="Goa",
        number_of_days=5,
        number_of_travelers=2,
        budget=50000.0
    )
    initial_state: TravelState = {
        "user_input": payload,
        "errors": []
    }
    
    result = await validation_node(initial_state)
    assert len(result["errors"]) == 0


from pydantic import ValidationError


async def test_validation_node_invalid():
    """Verifies validation schema prevents invalid requests, and node records errors."""
    # 1. Assert that Pydantic blocks invalid values on creation, keeping inputs clean
    with pytest.raises(ValidationError):
        TravelPlannerRequest(
            source_location=" ",
            destination="Goa",
            number_of_days=0,  # invalid
            number_of_travelers=-2,  # invalid
            budget=-10.0  # invalid
        )
    
    # 2. Test that validation node aggregates input errors when passed to the graph
    initial_state: TravelState = {
        "user_input": None,
        "errors": ["Pre-existing validation failure on API request body."]
    }
    
    result = await validation_node(initial_state)
    assert len(result["errors"]) > 0


async def test_location_resolver_node():
    """Verifies location resolver geocodes coordinates correctly."""
    payload = TravelPlannerRequest(
        source_location="Hyderabad",
        destination="Goa",
        number_of_days=5,
        number_of_travelers=2,
        budget=50000.0
    )
    initial_state: TravelState = {
        "user_input": payload,
        "errors": []
    }
    
    result = await location_resolver_node(initial_state)
    assert "source_coords" in result
    assert "destination_coords" in result
    assert isinstance(result["source_coords"], Coordinates)
    assert isinstance(result["destination_coords"], Coordinates)


async def test_budget_engine_node():
    """Verifies budget allocations run correctly within the state node."""
    payload = TravelPlannerRequest(
        source_location="Hyderabad",
        destination="Goa",
        number_of_days=5,
        number_of_travelers=2,
        budget=40000.0
    )
    initial_state: TravelState = {
        "user_input": payload,
        "errors": []
    }
    
    result = await budget_engine_node(initial_state)
    assert "budget_breakdown" in result
    breakdown = result["budget_breakdown"]
    total = (
        breakdown.travel_allocation +
        breakdown.stay_allocation +
        breakdown.food_allocation +
        breakdown.activities_allocation +
        breakdown.buffer_allocation
    )
    assert abs(total - 40000.0) < 1e-9


async def test_ranking_filter_node_caps_candidates_before_llm():
    from app.graphs.nodes import ranking_filter_node
    from app.schemas.state import AttractionPlace, HotelPlace, RestaurantPlace

    payload = TravelPlannerRequest(
        source_location="Hyderabad",
        destination="Goa",
        number_of_days=3,
        number_of_travelers=2,
        budget=50000.0,
        travel_preferences=["beach"],
        hotel_preferences=["resort"],
        food_preferences=["seafood"],
    )
    state: TravelState = {
        "user_input": payload,
        "destination_coords": Coordinates(lat=15.50, lng=73.75),
        "attractions": [
            AttractionPlace(name=f"Beach {i}", lat=15.50, lng=73.75, rating=4.0 + (i / 100))
            for i in range(14)
        ],
        "hotels": [
            HotelPlace(name=f"Resort {i}", lat=15.50, lng=73.75, rating=4.0 + (i / 100))
            for i in range(10)
        ],
        "food_places": [
            RestaurantPlace(name=f"Seafood {i}", lat=15.50, lng=73.75, rating=4.0 + (i / 100))
            for i in range(10)
        ],
        "errors": [],
    }

    result = await ranking_filter_node(state)

    assert len(result["attractions"]) == 10
    assert len(result["hotels"]) == 8
    assert len(result["food_places"]) == 8
    assert result["ranking_summary"]["attractions_before"] == 14


async def test_token_budget_validator_node_trims_context():
    from app.graphs.nodes import token_budget_validator_node
    from app.schemas.state import AttractionPlace, HotelPlace, RestaurantPlace

    attractions = [
        AttractionPlace(name=f"Attraction {i}", lat=15.0, lng=73.0, rating=4.0)
        for i in range(12)
    ]
    state: TravelState = {
        "attractions": attractions,
        "hotels": [HotelPlace(name=f"Hotel {i}", lat=15.0, lng=73.0) for i in range(9)],
        "food_places": [RestaurantPlace(name=f"Food {i}", lat=15.0, lng=73.0) for i in range(9)],
        "optimized_routes": [{"day": 1, "attractions": attractions, "centroid": (15.0, 73.0)}],
        "errors": [],
    }

    result = await token_budget_validator_node(state)

    assert len(result["attractions"]) == 10
    assert len(result["hotels"]) == 8
    assert len(result["food_places"]) == 8
    assert len(result["optimized_routes"][0]["attractions"]) == 10


async def test_itinerary_generator_node():
    """Verifies that itinerary generator populates coordinate mapping, images, costs, opening hours, and transit info."""
    from app.graphs.nodes import itinerary_generator_node
    from app.schemas.state import AttractionPlace, RestaurantPlace, HotelPlace
    from app.schemas.response import StayOptimization, StayZone, HotelRecommendation

    payload = TravelPlannerRequest(
        source_location="Hyderabad",
        destination="Goa",
        number_of_days=3,
        number_of_travelers=2,
        budget=50000.0,
        travel_preferences=["beach"],
        travel_mode_preferences=["flight"],
        hotel_preferences=["3-star"],
        food_preferences=["seafood"]
    )
    
    # Mock data inside state
    places = [
        AttractionPlace(
            name="Calangute Beach", 
            lat=15.5441, 
            lng=73.7550, 
            rating=4.4, 
            description="Famous beach",
            image_url="http://example.com/calangute.jpg",
            estimated_cost=0.0,
            opening_hours="Open 24 Hours"
        ),
        AttractionPlace(
            name="Aguada Fort", 
            lat=15.4926, 
            lng=73.7738, 
            rating=4.5, 
            description="Historic fort",
            image_url="http://example.com/aguada.jpg",
            estimated_cost=300.0,
            opening_hours="9:00 AM - 6:00 PM"
        )
    ]
    
    restaurants = [
        RestaurantPlace(
            name="Souza Lobo", 
            lat=15.5445, 
            lng=73.7548, 
            rating=4.4, 
            famous_dish="Goan Fish Curry",
            description="Legendary shack",
            image_url="http://example.com/souza.jpg",
            address="Calangute, Goa"
        )
    ]
    
    hotels = [
        HotelPlace(
            name="Zostel Goa", 
            lat=15.5450, 
            lng=73.7570, 
            rating=4.1, 
            address="Calangute, Goa", 
            image_url="http://example.com/zostel.jpg"
        )
    ]

    stay_plan = StayOptimization(
        should_shift_hotels=False,
        stay_zones=[StayZone(days=[1, 2, 3], zone_name="Central Stay Zone", reason="Single base.")],
        hotel_recommendations=[HotelRecommendation(
            name="Zostel Goa",
            zone="Central Stay Zone",
            rating=4.1,
            estimated_price_per_night=2500.0,
            description="Budget friendly Zostel.",
            lat=15.5450,
            lng=73.7570,
            image_url="http://example.com/zostel.jpg"
        )]
    )

    optimized_routes = [
        {
            "day": 1,
            "attractions": places,
            "centroid": (15.518, 73.764)
        }
    ]

    initial_state: TravelState = {
        "user_input": payload,
        "destination_coords": Coordinates(lat=15.2993, lng=74.1240),
        "attractions": places,
        "hotels": hotels,
        "food_places": restaurants,
        "stay_plan": stay_plan,
        "optimized_routes": optimized_routes,
        "errors": []
    }

    result = await itinerary_generator_node(initial_state)
    assert "daily_itinerary" in result
    itinerary = result["daily_itinerary"]
    assert len(itinerary) == 1
    day_1 = itinerary[0]
    
    # Assert route properties are mapped perfectly
    assert len(day_1.route) == 2
    item1 = day_1.route[0]
    assert item1.place_name == "Calangute Beach"
    assert item1.lat == 15.5441
    assert item1.lng == 73.7550
    assert item1.image_url == "http://example.com/calangute.jpg"
    assert item1.estimated_cost == 0.0
    assert item1.opening_hours == "Open 24 Hours"
    # Ensure transit duration check is correct (e.g. Drive X km (~Y mins))
    assert "Drive" in item1.transit_to_next
    assert "km" in item1.transit_to_next

    item2 = day_1.route[1]
    assert item2.place_name == "Aguada Fort"
    assert item2.transit_to_next == "Return to stay base"
    assert item2.estimated_cost == 300.0
    assert item2.image_url == "http://example.com/aguada.jpg"

    # Assert food recommendations details are mapped perfectly
    assert len(day_1.food_recommendations) >= 1
    food1 = day_1.food_recommendations[0]
    assert food1.spot_name == "Souza Lobo"
    assert food1.image_url == "http://example.com/souza.jpg"
    assert food1.rating == 4.4
    assert food1.address == "Calangute, Goa"


async def test_pilgrimage_mock_spelling_normalization():
    """Verifies that spelling variations like Shirdhi and Tirupathi correctly map to standard mock datasets."""
    from app.services import maps_service
    
    # Temporarily force api_key to None to verify mock behavior
    original_key = maps_service.api_key
    maps_service.api_key = None
    
    try:
        # Geocode tests
        shirdhi_coords = await maps_service.geocode("Shirdhi")
        assert shirdhi_coords.lat == 19.7645
        assert shirdhi_coords.lng == 74.4762
        
        tirupathi_coords = await maps_service.geocode("Tirupathi")
        assert tirupathi_coords.lat == 13.6288
        assert tirupathi_coords.lng == 79.4192
        
        # Attractions tests
        shirdhi_attractions = await maps_service.get_attractions("Shirdhi", shirdhi_coords, [])
        assert len(shirdhi_attractions) > 0
        assert any("Samadhi" in attr.name for attr in shirdhi_attractions)
        
        tirupathi_attractions = await maps_service.get_attractions("Tirupathi", tirupathi_coords, [])
        assert len(tirupathi_attractions) > 0
        assert any("Venkateswara" in attr.name for attr in tirupathi_attractions)
    finally:
        # Restore API key
        maps_service.api_key = original_key


async def test_safari_mock_and_visit_duration():
    """Verifies spelling variations for Corbett resolve correctly and safari zones get a 4-hour visit duration."""
    from app.services import maps_service
    from app.graphs.nodes import itinerary_generator_node
    from app.schemas.state import AttractionPlace
    from app.schemas.response import StayOptimization, StayZone
    
    # Temporarily force api_key to None to verify mock behavior
    original_key = maps_service.api_key
    maps_service.api_key = None
    
    try:
        # Geocode tests
        corbett_coords = await maps_service.geocode("Corbett")
        assert corbett_coords.lat == 29.4121
        assert corbett_coords.lng == 78.8596
        
        jim_corbett_coords = await maps_service.geocode("Jim Corbett")
        assert jim_corbett_coords.lat == 29.4121
        assert jim_corbett_coords.lng == 78.8596
        
        # Attractions tests
        corbett_attractions = await maps_service.get_attractions("Corbett", corbett_coords, [])
        assert len(corbett_attractions) > 0
        assert any("Dhikala Zone" in attr.name for attr in corbett_attractions)
        
        # Test dynamic duration mapping in itinerary_generator_node
        payload = TravelPlannerRequest(
            source_location="Delhi",
            destination="Jim Corbett",
            number_of_days=1,
            number_of_travelers=2,
            budget=20000.0
        )
        
        # Mock attractions with safari/zone/gate in name and some normal attractions
        mock_places = [
            AttractionPlace(
                name="Dhikala Zone (Safari & Forest Rest House)",
                lat=29.5218,
                lng=78.8596,
                rating=4.8,
                types=["park"],
                description="Core safari zone",
                image_url="http://example.com/dhikala.jpg",
                estimated_cost=2500.0,
                opening_hours="6:00 AM"
            ),
            AttractionPlace(
                name="Corbett Waterfall",
                lat=29.4121,
                lng=79.1350,
                rating=4.4,
                types=["nature"],
                description="Waterfall",
                image_url="http://example.com/waterfall.jpg",
                estimated_cost=50.0,
                opening_hours="9:00 AM"
            )
        ]
        
        stay_plan = StayOptimization(
            should_shift_hotels=False,
            stay_zones=[StayZone(days=[1], zone_name="Central Stay Zone", reason="Single base.")],
            hotel_recommendations=[]
        )
        
        optimized_routes = [
            {
                "day": 1,
                "attractions": mock_places,
                "centroid": (29.4121, 78.8596)
            }
        ]
        
        state: TravelState = {
            "user_input": payload,
            "destination_coords": corbett_coords,
            "attractions": mock_places,
            "hotels": [],
            "food_places": [],
            "stay_plan": stay_plan,
            "optimized_routes": optimized_routes,
            "errors": []
        }
        
        result = await itinerary_generator_node(state)
        assert "daily_itinerary" in result
        route_items = result["daily_itinerary"][0].route
        assert len(route_items) == 2
        
        # Dhikala Zone should have 4 hours (Half-Day Block)
        assert route_items[0].place_name == "Dhikala Zone (Safari & Forest Rest House)"
        assert route_items[0].visit_duration == "4 hours (Half-Day Block)"
        
        # Corbett Waterfall should have standard 2 hours (or 1 hour if it was first, but it is second, so 2 hours)
        assert route_items[1].place_name == "Corbett Waterfall"
        assert route_items[1].visit_duration == "2 hours"
        
    finally:
        # Restore API key
        maps_service.api_key = original_key


async def test_mountain_paradigm_elevation_transit_and_acclimatization():
    """Verifies geocoding, elevation fetching, transit duration scaling, and Day 1 acclimatization for Leh Ladakh."""
    from app.services import maps_service
    from app.optimizers.route import RouteOptimizer
    from app.schemas.state import AttractionPlace
    
    # Temporarily force api_key to None to verify mock behavior
    original_key = maps_service.api_key
    maps_service.api_key = None
    
    try:
        # 1. Geocode test
        coords_leh = await maps_service.geocode("Leh")
        assert coords_leh.lat == 34.1526
        assert coords_leh.lng == 77.5771
        
        coords_ladakh = await maps_service.geocode("Ladakh")
        assert coords_ladakh.lat == 34.1526
        assert coords_ladakh.lng == 77.5771
        
        coords_leh_ladakh = await maps_service.geocode("Leh Ladakh")
        assert coords_leh_ladakh.lat == 34.1526
        assert coords_leh_ladakh.lng == 77.5771
        
        # 2. Elevation test
        elevation = await maps_service.get_elevation(coords_leh_ladakh, "Leh Ladakh")
        assert elevation == 3524.0
        
        # 3. Mountain transit speed scaling (20 km/h)
        # Origin and Destination separated by some distance
        p1 = (34.1654, 77.5862)  # Leh Palace
        p2 = (33.7291, 78.4719)  # Pangong Tso
        
        dist_km, duration_hours = await maps_service.get_distance_matrix(p1, p2, "Leh Ladakh")
        # Standard speed is 45 km/h, mountain speed is 20 km/h
        # Therefore, duration_hours should be exactly dist_km / 20.0
        expected_duration = dist_km / 20.0
        assert abs(duration_hours - expected_duration) < 1e-9
        
        # 4. Rest & Acclimatization Day 1 check
        route_opt = RouteOptimizer()
        mock_places = [
            AttractionPlace(name="Khardung La Pass (High Altitude)", lat=34.2787, lng=77.6047),
            AttractionPlace(name="Pangong Tso Lake (High Altitude)", lat=33.7291, lng=78.4719),
            AttractionPlace(name="Leh Palace & Market (Acclimatization Walk)", lat=34.1654, lng=77.5862),
            AttractionPlace(name="Shanti Stupa (Leh)", lat=34.1722, lng=77.5744)
        ]
        
        # Optimize for 3 days
        day_plans = route_opt.optimize_routes(
            attractions=mock_places,
            days=3,
            is_high_altitude=True,
            elevation=3524.0
        )
        
        assert len(day_plans) == 3
        
        # Day 1 should have ONLY the acclimatization walk
        day_1_places = day_plans[0]["attractions"]
        assert len(day_1_places) == 1
        assert day_1_places[0].name == "Leh Palace & Market (Acclimatization Walk)"
        
        # Days 2 and 3 should contain the remaining attractions
        day_2_places = day_plans[1]["attractions"]
        day_3_places = day_plans[2]["attractions"]
        
        all_other_places = day_2_places + day_3_places
        assert len(all_other_places) == 3
        # Assert none of these is the Leh Palace acclimatization walk
        assert not any(p.name == "Leh Palace & Market (Acclimatization Walk)" for p in all_other_places)
        # Assert the other three exist in the subsequent days
        other_names = {p.name for p in all_other_places}
        assert "Khardung La Pass (High Altitude)" in other_names
        assert "Pangong Tso Lake (High Altitude)" in other_names
        assert "Shanti Stupa (Leh)" in other_names
        
        
    finally:
        maps_service.api_key = original_key


async def test_island_paradigm_ferry_transit_and_density_capping():
    """Verifies geocoding, ferry/coastal transit calculations, daily density capping, and dynamic transit labels for Andamans."""
    from app.services import maps_service
    from app.optimizers.route import RouteOptimizer
    from app.schemas.state import AttractionPlace, RestaurantPlace, HotelPlace
    from app.schemas.response import StayOptimization, StayZone
    from app.graphs.nodes import itinerary_generator_node
    
    # Temporarily force api_key to None to verify mock behavior
    original_key = maps_service.api_key
    maps_service.api_key = None
    
    try:
        # 1. Geocode spelling normality checks
        coords_andaman = await maps_service.geocode("Andaman Islands")
        assert coords_andaman.lat == 11.6234
        assert coords_andaman.lng == 92.7265
        
        coords_havelock = await maps_service.geocode("Havelock")
        assert coords_havelock.lat == 11.6234
        assert coords_havelock.lng == 92.7265
        
        # 2. Transit matrix calculations (Ferry vs Coastal Drive)
        # Port Blair to Havelock (Overwater > 8.0 km)
        p_blair = (11.6234, 92.7265)
        havelock = (12.0294, 92.9902)
        dist_km_ferry, duration_hours_ferry = await maps_service.get_distance_matrix(p_blair, havelock, "Andaman Islands")
        assert dist_km_ferry > 8.0
        expected_ferry_duration = (dist_km_ferry / 30.0) + 1.5
        assert abs(duration_hours_ferry - expected_ferry_duration) < 1e-9
        
        # Taj Exotica to Radhanagar Beach (Local <= 8.0 km)
        taj_exotica = (11.9870, 92.9515)
        radhanagar = (11.9862, 92.9520)
        dist_km_drive, duration_hours_drive = await maps_service.get_distance_matrix(taj_exotica, radhanagar, "Andaman Islands")
        assert dist_km_drive <= 8.0
        expected_drive_duration = dist_km_drive / 35.0
        assert abs(duration_hours_drive - expected_drive_duration) < 1e-9
        
        # 3. Density Capping (Max 2 per day, prioritizing rating)
        route_opt = RouteOptimizer()
        mock_places = [
            AttractionPlace(name="Havelock Island (Swaraj Dweep)", lat=12.0294, lng=92.9902, rating=4.8),
            AttractionPlace(name="Radhanagar Beach (Havelock)", lat=11.9862, lng=92.9520, rating=4.9),
            AttractionPlace(name="Neil Island (Shaheed Dweep)", lat=11.8322, lng=93.0510, rating=4.6),
            AttractionPlace(name="Cellular Jail National Memorial", lat=11.6738, lng=92.7479, rating=4.7),
            AttractionPlace(name="Baratang Island (Caves & Mangroves)", lat=12.2227, lng=92.7876, rating=4.5)
        ]
        
        # For a 2-day trip, should cluster and cap at 2 per day (total 4), discarding Baratang Island (4.5 rating)
        day_plans = route_opt.optimize_routes(
            attractions=mock_places,
            days=2,
            is_island=True
        )
        
        assert len(day_plans) == 2
        # Assert each day is capped at 2
        assert len(day_plans[0]["attractions"]) <= 2
        assert len(day_plans[1]["attractions"]) <= 2
        
        all_scheduled_places = day_plans[0]["attractions"] + day_plans[1]["attractions"]
        assert len(all_scheduled_places) == 4
        
        # Ensure Baratang Island (lowest rating 4.5) was discarded
        assert not any(p.name == "Baratang Island (Caves & Mangroves)" for p in all_scheduled_places)
        
        # Ensure all other 4 highest-rated ones exist
        scheduled_names = {p.name for p in all_scheduled_places}
        assert "Radhanagar Beach (Havelock)" in scheduled_names
        assert "Havelock Island (Swaraj Dweep)" in scheduled_names
        assert "Cellular Jail National Memorial" in scheduled_names
        assert "Neil Island (Shaheed Dweep)" in scheduled_names

        # 4. Dynamic Itinerary Labels (Ferry Crossing vs Coastal Drive)
        payload = TravelPlannerRequest(
            source_location="Kolkata",
            destination="Andaman Islands",
            number_of_days=1,
            number_of_travelers=2,
            budget=40000.0
        )
        
        stay_plan = StayOptimization(
            should_shift_hotels=False,
            stay_zones=[StayZone(days=[1], zone_name="Havelock Base", reason="Single hotel")],
            hotel_recommendations=[]
        )
        
        # Day 1 has two locations that are far apart (Port Blair to Havelock -> overwater Ferry)
        day_1_places = [
            AttractionPlace(name="Cellular Jail National Memorial", lat=11.6738, lng=92.7479, rating=4.7),
            AttractionPlace(name="Radhanagar Beach (Havelock)", lat=11.9862, lng=92.9520, rating=4.9)
        ]
        
        optimized_routes = [
            {
                "day": 1,
                "attractions": day_1_places,
                "centroid": (11.8300, 92.8500)
            }
        ]
        
        state: TravelState = {
            "user_input": payload,
            "destination_coords": coords_andaman,
            "attractions": day_1_places,
            "hotels": [],
            "food_places": [],
            "stay_plan": stay_plan,
            "optimized_routes": optimized_routes,
            "errors": []
        }
        
        result = await itinerary_generator_node(state)
        assert "daily_itinerary" in result
        route_items = result["daily_itinerary"][0].route
        assert len(route_items) == 2
        
        # Celluar Jail to Radhanagar Beach is overwater crossing (> 8.0 km), so transit_to_next should say "Ferry Crossing"
        assert "Ferry Crossing" in route_items[0].transit_to_next
        assert "km" in route_items[0].transit_to_next
        
    finally:
        maps_service.api_key = original_key


async def test_theme_park_paradigm_allocation_and_visit_duration():
    """Verifies geocoding spelling normality for Orlando/Disney, 1 park per day allocation, and 8-hour block scheduling."""
    from app.services import maps_service
    from app.optimizers.route import RouteOptimizer
    from app.schemas.state import AttractionPlace
    from app.schemas.response import StayOptimization, StayZone
    from app.graphs.nodes import itinerary_generator_node
    
    # Temporarily force api_key to None to verify mock behavior
    original_key = maps_service.api_key
    maps_service.api_key = None
    
    try:
        # 1. Geocode spelling normality checks
        coords_orlando = await maps_service.geocode("Orlando")
        assert coords_orlando.lat == 28.5383
        assert coords_orlando.lng == -81.3792
        
        coords_disney = await maps_service.geocode("Disneyworld")
        assert coords_disney.lat == 28.5383
        assert coords_disney.lng == -81.3792

        coords_universal = await maps_service.geocode("Universal Studios")
        assert coords_universal.lat == 28.5383
        assert coords_universal.lng == -81.3792

        coords_sentosa = await maps_service.geocode("Sentosa")
        assert coords_sentosa.lat == 28.5383
        assert coords_sentosa.lng == -81.3792
        
        # 2. Theme Park single park per day allocation check
        route_opt = RouteOptimizer()
        mock_places = [
            AttractionPlace(name="Magic Kingdom Park", lat=28.4178, lng=-81.5812, rating=4.9),
            AttractionPlace(name="Universal Studios Florida", lat=28.4754, lng=-81.4684, rating=4.8),
            AttractionPlace(name="Disney's Epcot", lat=28.3747, lng=-81.5494, rating=4.7),
            AttractionPlace(name="Disney's Hollywood Studios", lat=28.3575, lng=-81.5583, rating=4.7),
            AttractionPlace(name="Universal's Islands of Adventure", lat=28.4716, lng=-81.4707, rating=4.8)
        ]
        
        # For a 3-day trip, should allocate exactly 1 park per day (total 3), prioritizing by rating
        day_plans = route_opt.optimize_routes(
            attractions=mock_places,
            days=3,
            is_theme_park=True
        )
        
        assert len(day_plans) == 3
        # Assert each day has exactly 1 attraction
        assert len(day_plans[0]["attractions"]) == 1
        assert len(day_plans[1]["attractions"]) == 1
        assert len(day_plans[2]["attractions"]) == 1
        
        # Assert the assigned attractions are the 3 highest rated:
        # Magic Kingdom Park (4.9), Universal Studios Florida (4.8), Universal's Islands of Adventure (4.8)
        # Sort is rating descending: Magic Kingdom (4.9) -> Universal Studios Florida (4.8) -> Universal's Islands of Adventure (4.8) (or similar order for 4.8s)
        p1 = day_plans[0]["attractions"][0]
        p2 = day_plans[1]["attractions"][0]
        p3 = day_plans[2]["attractions"][0]
        
        assert p1.rating == 4.9
        assert p2.rating == 4.8
        assert p3.rating == 4.8
        
        scheduled_names = {p1.name, p2.name, p3.name}
        assert "Magic Kingdom Park" in scheduled_names
        assert "Universal Studios Florida" in scheduled_names
        assert "Universal's Islands of Adventure" in scheduled_names
        
        # 3. 8-hour block scheduling check in itinerary_generator_node
        payload = TravelPlannerRequest(
            source_location="New York",
            destination="Orlando",
            number_of_days=3,
            number_of_travelers=2,
            budget=150000.0
        )
        
        stay_plan = StayOptimization(
            should_shift_hotels=False,
            stay_zones=[StayZone(days=[1, 2, 3], zone_name="Orlando Resort Area", reason="Single base hotel")],
            hotel_recommendations=[]
        )
        
        state: TravelState = {
            "user_input": payload,
            "destination_coords": coords_orlando,
            "attractions": mock_places,
            "hotels": [],
            "food_places": [],
            "stay_plan": stay_plan,
            "optimized_routes": day_plans,
            "errors": []
        }
        
        result = await itinerary_generator_node(state)
        assert "daily_itinerary" in result
        daily_itinerary = result["daily_itinerary"]
        assert len(daily_itinerary) == 3
        
        # Check that the theme park attraction has 8 hours visit duration
        for day_itinerary in daily_itinerary:
            route_items = day_itinerary.route
            assert len(route_items) == 1
            assert route_items[0].visit_duration == "8 hours (Full-Day Block)"
            
    finally:
        # Restore API key
        maps_service.api_key = original_key


async def test_wine_region_paradigm_duration_capping_and_safety_tips():
    """Verifies geocoding spelling normality for Napa/Sonoma, 2-attraction daily capping, 3-hour visit blocks, and chauffeur safety tips injection."""
    from app.services import maps_service
    from app.optimizers.route import RouteOptimizer
    from app.schemas.state import AttractionPlace
    from app.schemas.response import StayOptimization, StayZone
    from app.graphs.nodes import itinerary_generator_node
    
    # Temporarily force api_key to None to verify mock behavior
    original_key = maps_service.api_key
    maps_service.api_key = None
    
    try:
        # 1. Geocode spelling normality checks
        coords_napa = await maps_service.geocode("Napa Valley")
        assert coords_napa.lat == 38.2976
        assert coords_napa.lng == -122.2864
        
        coords_sonoma = await maps_service.geocode("Sonoma")
        assert coords_sonoma.lat == 38.2976
        assert coords_sonoma.lng == -122.2864

        coords_tuscany = await maps_service.geocode("Tuscany")
        assert coords_tuscany.lat == 38.2976
        assert coords_tuscany.lng == -122.2864

        coords_nashik = await maps_service.geocode("Nashik")
        assert coords_nashik.lat == 38.2976
        assert coords_nashik.lng == -122.2864
        
        # 2. Wine Region capping check (Max 2 per day, prioritizing rating)
        route_opt = RouteOptimizer()
        mock_places = [
            AttractionPlace(name="Castello di Amorosa", lat=38.5582, lng=-122.5430, rating=4.8),
            AttractionPlace(name="Robert Mondavi Winery", lat=38.2600, lng=-122.3100, rating=4.7),
            AttractionPlace(name="Domaine Carneros", lat=38.2435, lng=-122.2980, rating=4.7),
            AttractionPlace(name="Opus One Winery", lat=38.4390, lng=-122.3995, rating=4.8),
            AttractionPlace(name="Inglenook Winery", lat=38.4554, lng=-122.4210, rating=4.6)
        ]
        
        # For a 2-day trip, should cluster and cap at 2 per day (total 4), discarding Inglenook Winery (4.6 rating)
        day_plans = route_opt.optimize_routes(
            attractions=mock_places,
            days=2,
            is_wine_region=True
        )
        
        assert len(day_plans) == 2
        # Assert each day has at most 2 attractions
        assert len(day_plans[0]["attractions"]) <= 2
        assert len(day_plans[1]["attractions"]) <= 2
        
        all_scheduled_places = day_plans[0]["attractions"] + day_plans[1]["attractions"]
        assert len(all_scheduled_places) == 4
        
        # Ensure Inglenook Winery (lowest rating 4.6) was discarded
        assert not any(p.name == "Inglenook Winery" for p in all_scheduled_places)
        
        # Ensure all other 4 highest-rated ones exist
        scheduled_names = {p.name for p in all_scheduled_places}
        assert "Castello di Amorosa" in scheduled_names
        assert "Robert Mondavi Winery" in scheduled_names
        assert "Domaine Carneros" in scheduled_names
        assert "Opus One Winery" in scheduled_names
        
        # 3. 3-hour block scheduling and safety tips check in itinerary_generator_node
        payload = TravelPlannerRequest(
            source_location="San Francisco",
            destination="Napa Valley",
            number_of_days=2,
            number_of_travelers=2,
            budget=80000.0
        )
        
        stay_plan = StayOptimization(
            should_shift_hotels=False,
            stay_zones=[StayZone(days=[1, 2], zone_name="Napa Resort Area", reason="Single base hotel")],
            hotel_recommendations=[]
        )
        
        state: TravelState = {
            "user_input": payload,
            "destination_coords": coords_napa,
            "attractions": mock_places,
            "hotels": [],
            "food_places": [],
            "stay_plan": stay_plan,
            "optimized_routes": day_plans,
            "errors": []
        }
        
        result = await itinerary_generator_node(state)
        assert "daily_itinerary" in result
        assert "travel_tips" in result
        
        daily_itinerary = result["daily_itinerary"]
        assert len(daily_itinerary) == 2
        
        # Check that all wine attractions have exactly 3 hours (Wine Tasting & Estate Tour) visit duration
        for day_itinerary in daily_itinerary:
            route_items = day_itinerary.route
            for item in route_items:
                if item.place_name != "Explore Central Napa Valley":
                    assert item.visit_duration == "3 hours (Wine Tasting & Estate Tour)"
                    
        # Verify the safety tip is injected as high-priority (position 0 in general_tips)
        general_tips = result["travel_tips"].general_tips
        assert len(general_tips) > 0
        expected_safety_tip = "For your safety and comfort during wine tasting tours, we strongly recommend booking a private chauffeur, vineyard shuttle service, or utilizing local rideshares rather than self-driving."
        assert expected_safety_tip in general_tips
        assert general_tips[0] == expected_safety_tip
            
    finally:
        maps_service.api_key = original_key
