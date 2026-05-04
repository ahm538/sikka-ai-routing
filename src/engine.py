"""
Core AI routing engine for Sikka transportation system.
Implements NetworkX-based route optimization with custom scoring
and bidirectional edge support.
"""

import logging
from typing import List, Dict, Any, Tuple, Optional
import pandas as pd
import networkx as nx

from .config import (
    DATASET_PATH,
    CUTOFF_DEPTH,
    TRANSFER_PENALTY_WEIGHT,
    WEIGHT_PROFILES,
    DEFAULT_PREFERENCE,
    DEFAULT_TOP_K,
    MAX_CANDIDATE_PATHS,
)

logger = logging.getLogger(__name__)


class RouteOptimizer:
    """
    AI-powered route optimizer for public transportation using NetworkX.

    Builds a directed graph from transportation data with bidirectional
    edges and provides intelligent route recommendations based on user
    preferences using a custom scoring function.
    """

    def __init__(self) -> None:
        """Initialize the RouteOptimizer and build the transportation graph."""
        self.graph: nx.DiGraph = nx.DiGraph()
        self.station_names: Dict[int, str] = {}
        self._load_data()
        self._build_graph()
        logger.info(
            "RouteOptimizer initialized: %d stations, %d edges",
            self.graph.number_of_nodes(),
            self.graph.number_of_edges(),
        )

    def _load_data(self) -> None:
        """Load the transportation dataset from CSV."""
        try:
            try:
                self.data: pd.DataFrame = pd.read_csv(DATASET_PATH, encoding='utf-8-sig')
            except UnicodeDecodeError:
                self.data: pd.DataFrame = pd.read_csv(DATASET_PATH, encoding='windows-1256')
            logger.info("Loaded %d transportation records", len(self.data))
        except FileNotFoundError:
            raise FileNotFoundError(f"Dataset not found at {DATASET_PATH}")
        except Exception as e:
            raise RuntimeError(f"Error loading dataset: {e}")

    def _build_graph(self) -> None:
        """
        Build NetworkX DiGraph from the loaded data.

        CRITICAL: For every row in the CSV, TWO edges are added:
        1. Source_ID -> Dest_ID (forward)
        2. Dest_ID -> Source_ID (reverse)

        Both edges share the same price, distance, and time attributes,
        ensuring paths are fully reversible without modifying the dataset.
        """
        for _, row in self.data.iterrows():
            source_id = int(row["Source_ID"])
            dest_id = int(row["Dest_ID"])
            source_name = str(row["source_name"])
            dest_name = str(row["dest_name"])
            price = float(row["price"])
            time_mins = int(row["Time_mins"])
            distance_km = float(row["Distance_km"])

            # Store station names for lookup
            self.station_names[source_id] = source_name
            self.station_names[dest_id] = dest_name

            # Forward edge: Source -> Destination
            self.graph.add_edge(
                source_id,
                dest_id,
                price=price,
                time_mins=time_mins,
                distance_km=distance_km,
                source_name=source_name,
                dest_name=dest_name,
            )

            # Reverse edge: Destination -> Source (same attributes)
            self.graph.add_edge(
                dest_id,
                source_id,
                price=price,
                time_mins=time_mins,
                distance_km=distance_km,
                source_name=dest_name,
                dest_name=source_name,
            )

    def _calculate_route_metrics(
        self, path: List[int]
    ) -> Tuple[float, int, float]:
        """
        Calculate total price, time, and distance for a given path.

        Args:
            path: List of station IDs representing the route.

        Returns:
            Tuple of (total_price, total_time, total_distance).
        """
        total_price: float = 0.0
        total_time: int = 0
        total_distance: float = 0.0

        for i in range(len(path) - 1):
            source, dest = path[i], path[i + 1]
            edge_data = self.graph[source][dest]
            total_price += edge_data["price"]
            total_time += edge_data["time_mins"]
            total_distance += edge_data["distance_km"]

        return total_price, total_time, total_distance

    def _calculate_score(
        self,
        total_price: float,
        total_time: int,
        transfers: int,
        preference: str,
    ) -> float:
        """
        Calculate the AI scoring function for a route.

        Score = (w_p * Total_Price) + (w_t * Total_Time)
                + (Transfer_Penalty * max(0, transfers))

        Lower score = better route.

        Args:
            total_price: Total price of the route.
            total_time: Total time in minutes.
            transfers: Number of transfers (edges - 1).
            preference: User preference key.

        Returns:
            Calculated score (lower is better).
        """
        weights = WEIGHT_PROFILES.get(preference, WEIGHT_PROFILES[DEFAULT_PREFERENCE])

        score: float = (
            weights["price_weight"] * total_price
            + weights["time_weight"] * total_time
            + TRANSFER_PENALTY_WEIGHT * max(0, transfers)
        )
        return score

    def _format_route_details(
        self, path: List[int], rank: int, score: float
    ) -> Dict[str, Any]:
        """
        Format route information into a clean dictionary.

        Args:
            path: List of station IDs.
            rank: Route rank (1, 2, 3).
            score: Computed score for this route.

        Returns:
            Formatted route dictionary.
        """
        total_price, total_time, total_distance = self._calculate_route_metrics(path)
        transfers: int = len(path) - 2

        stations_sequence: List[str] = [
            self.station_names.get(sid, f"Station {sid}") for sid in path
        ]

        details: List[Dict[str, Any]] = []
        for i in range(len(path) - 1):
            source, dest = path[i], path[i + 1]
            edge_data = self.graph[source][dest]
            details.append(
                {
                    "from_station": edge_data["source_name"],
                    "to_station": edge_data["dest_name"],
                    "price": edge_data["price"],
                    "time_mins": edge_data["time_mins"],
                    "distance_km": edge_data["distance_km"],
                }
            )

        return {
            "rank": rank,
            "total_price": total_price,
            "total_time_min": total_time,
            "total_distance_km": round(total_distance, 2),
            "transfers": transfers,
            "score": round(score, 2),
            "stations_sequence": stations_sequence,
            "details": details,
        }

    def get_best_routes(
        self,
        source_id: int,
        dest_id: int,
        preference: str = DEFAULT_PREFERENCE,
        top_k: int = DEFAULT_TOP_K,
    ) -> List[Dict[str, Any]]:
        """
        Get the best routes between two stations using AI scoring.

        Uses nx.all_simple_paths with cutoff depth to generate candidate
        paths, then scores and ranks them by the custom scoring function.

        Args:
            source_id: Source station ID.
            dest_id: Destination station ID.
            preference: User preference ('cheapest', 'fastest', 'balanced').
            top_k: Number of top routes to return.

        Returns:
            List of formatted route dictionaries sorted by score (ascending).

        Raises:
            ValueError: If source or destination station not found.
            RuntimeError: If no routes exist between stations.
        """
        # Validate station existence
        if source_id not in self.graph:
            raise ValueError(f"Source station ID {source_id} not found in the network")
        if dest_id not in self.graph:
            raise ValueError(
                f"Destination station ID {dest_id} not found in the network"
            )

        # Validate preference
        if preference not in WEIGHT_PROFILES:
            logger.warning(
                "Unknown preference '%s', defaulting to '%s'",
                preference,
                DEFAULT_PREFERENCE,
            )
            preference = DEFAULT_PREFERENCE

        try:
            # Generate candidate paths using all_simple_paths with cutoff
            candidate_paths: List[List[int]] = []
            for path in nx.all_simple_paths(
                self.graph, source_id, dest_id, cutoff=CUTOFF_DEPTH
            ):
                candidate_paths.append(path)
                if len(candidate_paths) >= MAX_CANDIDATE_PATHS:
                    break

            if not candidate_paths:
                raise RuntimeError(
                    f"No routes found between station {source_id} and {dest_id}"
                )

            # Score all candidate paths
            scored_paths: List[Tuple[List[int], float]] = []
            for path in candidate_paths:
                total_price, total_time, _ = self._calculate_route_metrics(path)
                transfers = len(path) - 2
                score = self._calculate_score(
                    total_price, total_time, transfers, preference
                )
                scored_paths.append((path, score))

            # Sort by score ascending (lower is better)
            scored_paths.sort(key=lambda x: x[1])

            # Format top-k routes
            best_routes: List[Dict[str, Any]] = []
            for i, (path, score) in enumerate(scored_paths[:top_k]):
                route_details = self._format_route_details(path, i + 1, score)
                best_routes.append(route_details)

            logger.info(
                "Found %d routes from %d to %d (preference=%s)",
                len(best_routes),
                source_id,
                dest_id,
                preference,
            )
            return best_routes

        except nx.NodeNotFound as e:
            raise ValueError(str(e))
        except Exception as e:
            raise RuntimeError(f"Error finding routes: {e}")

    def get_station_info(self, station_id: int) -> Optional[Dict[str, Any]]:
        """
        Get information about a specific station.

        Args:
            station_id: Station ID to query.

        Returns:
            Dictionary with station information or None if not found.
        """
        if station_id not in self.graph:
            return None

        return {
            "station_id": station_id,
            "station_name": self.station_names.get(
                station_id, f"Station {station_id}"
            ),
            "outgoing_routes": self.graph.out_degree(station_id),
            "incoming_routes": self.graph.in_degree(station_id),
        }

    def get_all_station_ids(self) -> List[int]:
        """Return a list of all station IDs in the graph."""
        return list(self.graph.nodes())

    def get_all_station_names(self) -> Dict[int, str]:
        """Return the mapping of all station IDs to names."""
        return dict(self.station_names)
