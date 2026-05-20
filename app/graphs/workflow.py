from langgraph.graph import StateGraph, END
from app.schemas.state import TravelState
from app.graphs.nodes import (
    intent_parser_node,
    validation_node,
    location_resolver_node,
    attractions_node,
    hotels_node,
    food_node,
    transport_node,
    weather_node,
    budget_engine_node,
    route_optimizer_node,
    stay_optimizer_node,
    itinerary_generator_node,
    validation_layer_node,
    json_formatter_node
)


def route_after_validation(state: TravelState) -> str:
    """Routes directly to END if validation node registers errors, otherwise to geocoder."""
    if state.get("errors"):
        return "end"
    return "continue"


def route_after_validation_layer(state: TravelState) -> str:
    """Routes to END if structural validation layer fails, otherwise to formatter."""
    if state.get("errors"):
        return "end"
    return "continue"


# 1. Initialize StateGraph with our Shared TravelState
workflow = StateGraph(TravelState)

# 2. Register all Nodes
workflow.add_node("intent_parser", intent_parser_node)
workflow.add_node("validation", validation_node)
workflow.add_node("location_resolver", location_resolver_node)

# Parallel Execution Block
workflow.add_node("attractions", attractions_node)
workflow.add_node("hotels", hotels_node)
workflow.add_node("food", food_node)
workflow.add_node("transport", transport_node)
workflow.add_node("weather", weather_node)

# Synthesis Block
workflow.add_node("budget_engine", budget_engine_node)
workflow.add_node("route_optimizer", route_optimizer_node)
workflow.add_node("stay_optimizer", stay_optimizer_node)
workflow.add_node("itinerary_generator", itinerary_generator_node)
workflow.add_node("validation_layer", validation_layer_node)
workflow.add_node("json_formatter", json_formatter_node)

# 3. Establish Edges and Workflows
workflow.set_entry_point("intent_parser")
workflow.add_edge("intent_parser", "validation")

# Check validations
workflow.add_conditional_edges(
    "validation",
    route_after_validation,
    {
        "end": END,
        "continue": "location_resolver"
    }
)

# Parallel fork from Location Resolver
workflow.add_edge("location_resolver", "attractions")
workflow.add_edge("location_resolver", "hotels")
workflow.add_edge("location_resolver", "food")
workflow.add_edge("location_resolver", "transport")
workflow.add_edge("location_resolver", "weather")

# Parallel join (fan-in) into Budget Engine
workflow.add_edge("attractions", "budget_engine")
workflow.add_edge("hotels", "budget_engine")
workflow.add_edge("food", "budget_engine")
workflow.add_edge("transport", "budget_engine")
workflow.add_edge("weather", "budget_engine")

# Linear synthesis stream
workflow.add_edge("budget_engine", "route_optimizer")
workflow.add_edge("route_optimizer", "stay_optimizer")
workflow.add_edge("stay_optimizer", "itinerary_generator")
workflow.add_edge("itinerary_generator", "validation_layer")

# Validation check before JSON serialization
workflow.add_conditional_edges(
    "validation_layer",
    route_after_validation_layer,
    {
        "end": END,
        "continue": "json_formatter"
    }
)

workflow.add_edge("json_formatter", END)

# 4. Compile the Graph
travel_graph = workflow.compile()
