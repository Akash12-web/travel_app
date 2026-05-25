import logging
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware

from app.config.settings import settings
from app.utils.logging import setup_logging
from app.api.endpoints import router as api_router
from app.cache.redis_client import cache_manager
from app.services import maps_service, weather_service

# Initialize Logging
setup_logging()
logger = logging.getLogger(__name__)

STATIC_DIR = Path(__file__).resolve().parent / "static"
INDEX_FILE = STATIC_DIR / "index.html"


async def _health_payload():
    cache_active = await cache_manager.ping()
    return {
        "status": "healthy",
        "service": "JatayuvAI Travel Planner Engine",
        "version": "1.0.0",
        "environment": settings.ENV,
        "features": {
            "caching": "Redis (Active)" if cache_active else "In-Memory (Resilient Fallback)",
            "llm": "Gemini 2.5 Flash (Active)" if settings.GEMINI_API_KEY else "Mock Engine (Fallbacks Active)",
            "maps": "Google Maps (Active)" if settings.GOOGLE_MAPS_API_KEY else "Mock Geocoder (Active)"
        }
    }


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle event handler for backend startup and shutdown hooks."""
    logger.info("Initializing AI Travel Planner services...")
    
    # Ping Redis Cache layer to establish active state
    try:
        cache_online = await cache_manager.ping()
        if cache_online:
            logger.info("Redis cache layer successfully linked and active.")
        else:
            logger.warning("Redis server is offline. Falling back to local in-memory caching.")
    except Exception as e:
        logger.error(f"Error testing cache layer: {str(e)}")

    yield

    logger.info("De-initializing and cleaning up active connections...")
    # Close Google maps httpx connection
    await maps_service.close()
    # Close Weather httpx connection
    await weather_service.close()
    # Close Redis client
    await cache_manager.close()
    logger.info("Cleanup completed. Server shutdown finalized.")


# Define the premium production FastAPI app metadata
app = FastAPI(
    title="JatayuvAI Travel Planner API",
    description=(
        "Production-grade, end-to-end intelligent AI Travel Planning backend system. "
        "Leverages LangGraph workflow charts, Google Places/Geocoding, and deterministic route/budget/stay algorithms "
        "to deliver highly personalized, type-safe multi-day itineraries."
    ),
    version="1.0.0",
    lifespan=lifespan
)

# Set up CORS for frontend integrations (React, Next.js, etc.)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict in production setting
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Route mounting
app.include_router(api_router)


@app.get("/api/health", tags=["Health Check"])
async def api_health_check():
    """Simple API status and health check metric."""
    return await _health_payload()


@app.get("/", include_in_schema=False)
async def root():
    """Serve the bundled frontend in production, or API health locally."""
    if INDEX_FILE.exists():
        return FileResponse(INDEX_FILE)
    return await _health_payload()


@app.get("/{full_path:path}", include_in_schema=False)
async def frontend_fallback(full_path: str):
    """Serve Vite assets and keep SPA refreshes working when bundled."""
    if full_path.startswith(("api/", "docs", "redoc", "openapi.json")):
        raise HTTPException(status_code=404, detail="Not found")
    if not INDEX_FILE.exists():
        raise HTTPException(status_code=404, detail="Frontend build not found")

    requested = (STATIC_DIR / full_path).resolve()
    if STATIC_DIR.resolve() in requested.parents and requested.is_file():
        return FileResponse(requested)
    return FileResponse(INDEX_FILE)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Captures unhandled exceptions globally and formats a clean JSON error response."""
    logger.error(f"Unhandled server exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "status": "error",
            "detail": f"An unexpected server error occurred: {str(exc)}"
        }
    )
