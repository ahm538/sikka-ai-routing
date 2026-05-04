"""
Pydantic schemas for Sikka Routing API.
Defines request and response models for strict type validation.
"""

from typing import List, Optional
from pydantic import BaseModel, Field


class RouteRequest(BaseModel):
    """Request schema for route finding endpoint."""
    source_id: int = Field(..., description="Source station ID", examples=[1])
    dest_id: int = Field(..., description="Destination station ID", examples=[20])
    preference: str = Field(
        default="balanced",
        description="Routing preference: cheapest, fastest, or balanced",
        examples=["cheapest", "fastest", "balanced"]
    )


class LegDetail(BaseModel):
    """Detailed information for a single leg of the trip."""
    from_station: str = Field(..., description="Source station name")
    to_station: str = Field(..., description="Destination station name")
    price: float = Field(..., description="Price for this leg (EGP)")
    time_mins: int = Field(..., description="Travel time in minutes")
    distance_km: float = Field(..., description="Distance in kilometers")


class RouteResult(BaseModel):
    """A single recommended route with full details."""
    rank: int = Field(..., description="Route rank (1, 2, or 3)")
    total_price: float = Field(..., description="Total route price (EGP)")
    total_time_min: int = Field(..., description="Total estimated travel time in minutes")
    total_distance_km: float = Field(..., description="Total distance in kilometers")
    transfers: int = Field(..., description="Number of transfers")
    score: float = Field(..., description="Computed route score (lower is better)")
    stations_sequence: List[str] = Field(..., description="Ordered list of station names in the route")
    details: List[LegDetail] = Field(..., description="Detailed breakdown of each trip leg")


class RouteResponse(BaseModel):
    """Response schema containing the top recommended routes."""
    source_id: int = Field(..., description="Source station ID")
    dest_id: int = Field(..., description="Destination station ID")
    preference: str = Field(..., description="Preference used for scoring")
    routes: List[RouteResult] = Field(..., description="Top recommended routes")


class ErrorResponse(BaseModel):
    """Error response schema."""
    detail: str = Field(..., description="Error message")
