import json
import logging
import uuid
from typing import Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.request import TravelPlannerRequest
from app.schemas.response import TravelPlannerResponse
from app.schemas.state import TravelState
from app.graphs.workflow import travel_graph
from app.cache.redis_client import cache_manager
from app.config.settings import settings
from app.db.session import get_db

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["Travel Planner"])


class UnstructuredPlanRequest(BaseModel):
    query: str = Field(
        ..., 
        description="Conversational travel details", 
        examples=["Hyderabad to Goa for 5 days with 2 friends, budget 45000, interested in beaches and seafood"]
    )


def _generate_cache_key(req: TravelPlannerRequest) -> str:
    """Generates a deterministic Redis cache key matching inputs."""
    src = req.source_location.strip().lower().replace(" ", "_")
    dst = req.destination.strip().lower().replace(" ", "_")
    return f"plan:{src}:{dst}:{req.number_of_days}:{req.number_of_travelers}:{int(req.budget)}"


def _new_run_id() -> str:
    return uuid.uuid4().hex


@router.post(
    "/plan", 
    response_model=TravelPlannerResponse,
    summary="Generate optimized multi-day travel itinerary (Structured Payload)"
)
async def generate_structured_plan(
    payload: TravelPlannerRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Accepts fully structured preferences, runs deterministic budget/stay/route algorithms,
    merges Google Places/Distance details, and formats the perfect multi-day holiday.
    """
    # 1. Evaluate cache hit
    cache_key = _generate_cache_key(payload)
    try:
        cached_val = await cache_manager.get(cache_key)
        if cached_val:
            logger.info(f"Cache HIT for key: {cache_key}")
            return json.loads(cached_val)
    except Exception as e:
        logger.warning(f"Cache lookup failed: {str(e)}")

    # 2. Initialize Graph State and Execute LangGraph Workflow
    initial_state: TravelState = {
        "user_input": payload,
        "workflow_run_id": _new_run_id(),
        "errors": []
    }

    try:
        logger.info(f"Triggering LangGraph Travel Planner for: {payload.source_location} -> {payload.destination}")
        result = await travel_graph.ainvoke(initial_state)
        
        # Check if execution yielded errors
        if result.get("errors"):
            raise HTTPException(
                status_code=400,
                detail=f"Itinerary creation failed: {', '.join(result['errors'])}"
            )
            
        final_response: TravelPlannerResponse = result.get("final_response")
        if not final_response:
            raise HTTPException(
                status_code=500,
                detail="Workflow completed but failed to yield a formatted response structure."
            )
        
        # 3. Store in Cache (1 hour expiration)
        try:
            serialized = final_response.model_dump_json()
            await cache_manager.set(cache_key, serialized, expire_seconds=settings.PLAN_CACHE_TTL_SECONDS)
            logger.info(f"Cached successfully under key: {cache_key}")
        except Exception as e:
            logger.warning(f"Failed to cache result: {str(e)}")

        # 4. Optional: Save to Database (Resilient fallback)
        try:
            # We log the metadata transaction here. If Postgres is offline, the session will catch it.
            # In a full project, we'd commit the plan model here.
            pass
        except Exception as e:
            logger.warning(f"Database persist log failed: {str(e)}")

        return final_response

    except Exception as e:
        logger.error(f"Plan generation failed with error: {str(e)}", exc_info=True)
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(
            status_code=500,
            detail=f"Internal engine failure during travel orchestration: {str(e)}"
        )


@router.post(
    "/plan/text", 
    response_model=TravelPlannerResponse,
    summary="Generate optimized travel itinerary from raw conversational query"
)
async def generate_conversational_plan(
    payload: UnstructuredPlanRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Parses conversational text (e.g., ' हैदराबाद से गोवा का ५ दिन का ट्रिप ')
    utilizing Gemini AI parsing and runs the entire planning graph.
    """
    # Create simple string representation as cache key
    query_hash = str(hash(payload.query.strip().lower()))
    cache_key = f"plan_text:{query_hash}"

    try:
        cached_val = await cache_manager.get(cache_key)
        if cached_val:
            logger.info("Cache HIT for conversational query.")
            return json.loads(cached_val)
    except Exception as e:
        logger.warning(f"Cache lookup failed: {str(e)}")

    # Initialize Graph State with conversational query (Intent node will trigger)
    initial_state: TravelState = {
        "user_input": payload.query,
        "workflow_run_id": _new_run_id(),
        "errors": []
    }

    try:
        logger.info(f"Triggering conversational intent parser for query: {payload.query[:60]}...")
        result = await travel_graph.ainvoke(initial_state)

        if result.get("errors"):
            raise HTTPException(
                status_code=400,
                detail=f"Conversational planning failed: {', '.join(result['errors'])}"
            )

        final_response: TravelPlannerResponse = result.get("final_response")
        if not final_response:
             raise HTTPException(
                status_code=500,
                detail="Workflow finished but no formatted response was generated."
            )

        # Cache outcome under textual key
        try:
            await cache_manager.set(cache_key, final_response.model_dump_json(), expire_seconds=settings.PLAN_CACHE_TTL_SECONDS)
        except Exception as e:
            logger.warning(f"Failed to cache conversational response: {str(e)}")

        return final_response

    except Exception as e:
        logger.error(f"Conversational plan failed: {str(e)}", exc_info=True)
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(
            status_code=500,
            detail=f"Conversational planning engine error: {str(e)}"
        )
