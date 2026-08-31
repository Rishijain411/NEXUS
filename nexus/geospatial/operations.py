"""NEXUS Geospatial Operations.

All spatial functions used in NEXUS. Fully unit-testable without a database.
All geometries in WGS84 (EPSG:4326).

Functions:
  - coordinate_validator
  - normalize_to_wgs84
  - point_in_region
  - nearest_plant
  - route_length_km
  - hazard_intersection
  - compute_plant_weather_join
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import NamedTuple

try:
    from shapely.geometry import Point, Polygon, MultiPolygon, LineString
    from shapely.geometry.base import BaseGeometry
    import geopandas as gpd
    import pandas as pd
    HAS_SHAPELY = True
except ImportError:
    HAS_SHAPELY = False


# ─────────────────────────────────────────────────────────────────
# India bounding box (approximate)
# ─────────────────────────────────────────────────────────────────

INDIA_BOUNDS = {
    "lat_min": 6.0,
    "lat_max": 37.5,
    "lon_min": 67.0,
    "lon_max": 98.0,
}


@dataclass(frozen=True)
class ValidationResult:
    """Result of a coordinate or geometry validation."""

    is_valid: bool
    message: str
    corrected_value: object | None = None


class PlantDistance(NamedTuple):
    """A plant ID and its distance from a query point."""

    plant_id: str
    distance_km: float


# ─────────────────────────────────────────────────────────────────
# Coordinate Validation
# ─────────────────────────────────────────────────────────────────

def coordinate_validator(lat: float, lon: float) -> ValidationResult:
    """Validate a WGS84 coordinate for use in NEXUS.

    Checks:
    1. lat ∈ [-90, 90] and lon ∈ [-180, 180] (basic WGS84 range)
    2. Point is within India's approximate bounding box

    Args:
        lat: Latitude in decimal degrees (WGS84)
        lon: Longitude in decimal degrees (WGS84)

    Returns:
        ValidationResult with is_valid, message
    """
    # Basic WGS84 range check
    if not (-90.0 <= lat <= 90.0):
        return ValidationResult(
            is_valid=False,
            message=f"Latitude {lat} is outside valid range [-90, 90]",
        )
    if not (-180.0 <= lon <= 180.0):
        return ValidationResult(
            is_valid=False,
            message=f"Longitude {lon} is outside valid range [-180, 180]",
        )

    # India bounding box check
    in_india = (
        INDIA_BOUNDS["lat_min"] <= lat <= INDIA_BOUNDS["lat_max"]
        and INDIA_BOUNDS["lon_min"] <= lon <= INDIA_BOUNDS["lon_max"]
    )

    if not in_india:
        return ValidationResult(
            is_valid=False,
            message=(
                f"Coordinate ({lat}, {lon}) is outside India bounding box "
                f"[lat: {INDIA_BOUNDS['lat_min']}–{INDIA_BOUNDS['lat_max']}, "
                f"lon: {INDIA_BOUNDS['lon_min']}–{INDIA_BOUNDS['lon_max']}]. "
                "International assets are not in scope for NEXUS Phase 1."
            ),
        )

    return ValidationResult(is_valid=True, message="OK")


# ─────────────────────────────────────────────────────────────────
# Haversine Distance (no external dependency)
# ─────────────────────────────────────────────────────────────────

def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute the great-circle distance between two points in km.

    Uses the Haversine formula. Accurate to ~0.5% for distances < 1000 km.

    Args:
        lat1, lon1: First point in decimal degrees
        lat2, lon2: Second point in decimal degrees

    Returns:
        Distance in kilometers
    """
    R = 6371.0  # Earth radius in km
    lat1_r = math.radians(lat1)
    lat2_r = math.radians(lat2)
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1_r) * math.cos(lat2_r) * math.sin(dlon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


# ─────────────────────────────────────────────────────────────────
# Spatial Operations (Shapely-based, optional dependency)
# ─────────────────────────────────────────────────────────────────

def normalize_to_wgs84(
    geometry: object,
    source_crs: str = "EPSG:4326",
) -> object:
    """Normalize a geometry to WGS84 (EPSG:4326).

    Args:
        geometry: Shapely geometry object
        source_crs: PROJ CRS string of the input (default: already WGS84)

    Returns:
        Shapely geometry in WGS84

    Raises:
        ImportError: if pyproj is not available
        ValueError: if source CRS is not recognized
    """
    if source_crs.upper() in ("EPSG:4326", "WGS84", "WGS 84"):
        return geometry  # Already WGS84

    try:
        from pyproj import Transformer
        transformer = Transformer.from_crs(source_crs, "EPSG:4326", always_xy=True)
        from shapely.ops import transform as shapely_transform
        return shapely_transform(transformer.transform, geometry)  # type: ignore[no-any-return]
    except ImportError as e:
        raise ImportError("pyproj is required for CRS transformation") from e


def point_in_region(
    point_lat: float,
    point_lon: float,
    regions: list[dict[str, object]],
) -> str | None:
    """Find which region contains a point.

    Uses bounding-box pre-filter first, then precise containment.
    Works without Shapely (bounding box only) or with Shapely (precise).

    Args:
        point_lat: Latitude in decimal degrees
        point_lon: Longitude in decimal degrees
        regions: List of dicts with keys: id, bbox_lat_min, bbox_lat_max,
                 bbox_lon_min, bbox_lon_max, and optionally 'geometry' (WKT/Shapely)

    Returns:
        Region ID (str) or None if not found
    """
    for region in regions:
        lat_min = region.get("bbox_lat_min")
        lat_max = region.get("bbox_lat_max")
        lon_min = region.get("bbox_lon_min")
        lon_max = region.get("bbox_lon_max")

        if lat_min is None or lat_max is None or lon_min is None or lon_max is None:
            continue

        # Bounding box pre-filter
        if not (lat_min <= point_lat <= lat_max and lon_min <= point_lon <= lon_max):
            continue

        # If precise geometry available, use it
        if HAS_SHAPELY and "geometry" in region and region["geometry"] is not None:
            pt = Point(point_lon, point_lat)
            if region["geometry"].contains(pt):
                return str(region["id"])
        else:
            # Bounding box match is sufficient
            return str(region["id"])

    return None


def nearest_plant(
    query_lat: float,
    query_lon: float,
    plants: list[dict[str, object]],
    max_km: float = 100.0,
) -> str | None:
    """Find the nearest power plant to a query point within max_km.

    Args:
        query_lat: Query latitude in decimal degrees
        query_lon: Query longitude in decimal degrees
        plants: List of dicts with keys: id, latitude, longitude
        max_km: Maximum search radius in km

    Returns:
        Plant ID (str) or None if no plant within max_km
    """
    best_id: str | None = None
    best_dist = float("inf")

    for plant in plants:
        lat = plant.get("latitude")
        lon = plant.get("longitude")
        if lat is None or lon is None:
            continue

        dist = haversine_km(query_lat, query_lon, float(lat), float(lon))
        if dist < best_dist and dist <= max_km:
            best_dist = dist
            best_id = str(plant["id"])

    return best_id


def route_length_km(waypoints: list[tuple[float, float]]) -> float:
    """Compute the total length of a route from a list of (lat, lon) waypoints.

    Args:
        waypoints: Ordered list of (latitude, longitude) tuples

    Returns:
        Total route length in kilometers
    """
    if len(waypoints) < 2:
        return 0.0

    total = 0.0
    for i in range(len(waypoints) - 1):
        lat1, lon1 = waypoints[i]
        lat2, lon2 = waypoints[i + 1]
        total += haversine_km(lat1, lon1, lat2, lon2)

    return total


def hazard_intersection(
    hazard_lat: float,
    hazard_lon: float,
    hazard_radius_km: float,
    assets: list[dict[str, object]],
) -> list[str]:
    """Find all assets within a circular hazard zone.

    Used for: rainfall polygon intersecting plant locations,
    flood extent intersecting rail segments.

    Args:
        hazard_lat: Centre latitude of hazard zone
        hazard_lon: Centre longitude of hazard zone
        hazard_radius_km: Radius of hazard zone in km
        assets: List of dicts with keys: id, latitude, longitude

    Returns:
        List of asset IDs within the hazard zone
    """
    affected: list[str] = []
    for asset in assets:
        lat = asset.get("latitude")
        lon = asset.get("longitude")
        if lat is None or lon is None:
            continue
        dist = haversine_km(hazard_lat, hazard_lon, float(lat), float(lon))
        if dist <= hazard_radius_km:
            affected.append(str(asset["id"]))
    return affected


def compute_plant_weather_join(
    plants: list[dict[str, object]],
    weather_stations: list[dict[str, object]],
    radius_km: float = 50.0,
) -> list[dict[str, object]]:
    """For each plant, find the nearest weather station within radius_km.

    Returns a list of join records:
      {plant_id, station_id, distance_km}

    Args:
        plants: List of dicts with keys: id, latitude, longitude, name
        weather_stations: List of dicts with keys: id, latitude, longitude
        radius_km: Maximum distance to consider a station relevant

    Returns:
        List of join dicts ordered by plant_id
    """
    joins: list[dict[str, object]] = []

    for plant in plants:
        plant_lat = plant.get("latitude")
        plant_lon = plant.get("longitude")
        if plant_lat is None or plant_lon is None:
            continue

        best_station_id: str | None = None
        best_dist = float("inf")

        for station in weather_stations:
            s_lat = station.get("latitude")
            s_lon = station.get("longitude")
            if s_lat is None or s_lon is None:
                continue
            dist = haversine_km(float(plant_lat), float(plant_lon), float(s_lat), float(s_lon))
            if dist < best_dist and dist <= radius_km:
                best_dist = dist
                best_station_id = str(station["id"])

        joins.append({
            "plant_id": str(plant["id"]),
            "station_id": best_station_id,
            "distance_km": best_dist if best_station_id else None,
        })

    return joins
