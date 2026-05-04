"""
Configuration module for Sikka Routing API.
Contains environment variables, constants, and scoring weights.
"""

from pathlib import Path
from typing import Dict

# Dataset Configuration
DATA_DIR = Path(__file__).parent.parent / "data"
DATASET_PATH = DATA_DIR / "sikka_final_routing_data.csv"

# Algorithm Parameters
CUTOFF_DEPTH: int = 3  # Maximum edges in a path (limits transfers)
TRANSFER_PENALTY_WEIGHT: float = 10.0  # Penalty per transfer in scoring
MAX_CANDIDATE_PATHS: int = 50  # Limit candidate paths for performance

# Scoring Function Weight Profiles
WEIGHT_PROFILES: Dict[str, Dict[str, float]] = {
    "cheapest": {
        "price_weight": 0.7,
        "time_weight": 0.3,
    },
    "fastest": {
        "price_weight": 0.3,
        "time_weight": 0.7,
    },
    "balanced": {
        "price_weight": 0.5,
        "time_weight": 0.5,
    },
}

# Defaults
DEFAULT_PREFERENCE: str = "balanced"
DEFAULT_TOP_K: int = 3

# API Configuration
API_TITLE: str = "Sikka Routing API"
API_VERSION: str = "1.0.0"
API_DESCRIPTION: str = "AI-powered public transportation routing engine for Egypt"
