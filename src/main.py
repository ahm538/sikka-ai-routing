"""
FastAPI application for Sikka Routing API.
Defines endpoints, lifespan events, and dependency injection.
"""

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, HTTPException, status

from .config import API_TITLE, API_VERSION, API_DESCRIPTION
from .engine import RouteOptimizer
from .schemas import RouteRequest, RouteResponse, RouteResult, ErrorResponse

logger = logging.getLogger(__name__)

# Global engine instance — loaded once at startup
optimizer: RouteOptimizer | None = None


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan: initialize the RouteOptimizer engine once
    at startup and keep it in memory for the entire application lifetime.
    """
    global optimizer
    logger.info("Loading Sikka routing engine into memory...")
    try:
        optimizer = RouteOptimizer()
        logger.info("Routing engine loaded successfully.")
    except Exception as e:
        logger.error("Failed to load routing engine: %s", e)
        raise RuntimeError(f"Engine initialization failed: {e}") from e
    yield
    logger.info("Shutting down Sikka routing engine.")


app = FastAPI(
    title=API_TITLE,
    version=API_VERSION,
    description=API_DESCRIPTION,
    lifespan=lifespan,
)


def _get_optimizer() -> RouteOptimizer:
    """Return the global optimizer or raise 503 if not initialized."""
    if optimizer is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Routing engine is not initialized. Please try again later.",
        )
    return optimizer


@app.post(
    "/api/v1/routes/find",
    response_model=RouteResponse,
    responses={
        404: {"model": ErrorResponse, "description": "Station not found or no path exists"},
        400: {"model": ErrorResponse, "description": "Invalid request parameters"},
        503: {"model": ErrorResponse, "description": "Service unavailable"},
    },
    summary="Find best routes between two stations",
    description="Returns the top 3 recommended routes based on the specified preference.",
)
def find_routes(request: RouteRequest) -> RouteResponse:
    """
    Find the best routes between a source and destination station.

    Accepts source_id, dest_id, and a preference string
    (cheapest, fastest, balanced) and returns ranked route results.
    """
    engine = _get_optimizer()

    # Validate same-station request
    if request.source_id == request.dest_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Source and destination station IDs must be different.",
        )

    try:
        routes = engine.get_best_routes(
            source_id=request.source_id,
            dest_id=request.dest_id,
            preference=request.preference,
            top_k=3,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except RuntimeError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )

    return RouteResponse(
        source_id=request.source_id,
        dest_id=request.dest_id,
        preference=request.preference,
        routes=[RouteResult(**route) for route in routes],
    )


@app.get(
    "/api/v1/stations/{station_id}",
    summary="Get station information",
    description="Returns details about a specific station by its ID.",
    responses={404: {"model": ErrorResponse, "description": "Station not found"}},
)
def get_station(station_id: int):
    """Retrieve information about a specific station."""
    engine = _get_optimizer()
    info = engine.get_station_info(station_id)
    if info is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Station ID {station_id} not found.",
        )
    return info


@app.get(
    "/api/v1/stations",
    summary="List all stations",
    description="Returns all station IDs and their names.",
)
def list_stations():
    """List all stations in the network."""
    engine = _get_optimizer()
    return engine.get_all_station_names()


@app.get("/health", summary="Health check")
def health_check():
    """Simple health check endpoint."""
    return {"status": "healthy", "engine_loaded": optimizer is not None}
