"""Geospatial unit tests — all testable without a database."""

from __future__ import annotations

import math
import pytest

from nexus.geospatial.operations import (
    coordinate_validator,
    haversine_km,
    point_in_region,
    nearest_plant,
    route_length_km,
    hazard_intersection,
    compute_plant_weather_join,
    INDIA_BOUNDS,
)


class TestCoordinateValidator:
    def test_valid_india_coordinate(self) -> None:
        result = coordinate_validator(24.11, 82.67)
        assert result.is_valid is True
        assert result.message == "OK"

    def test_outside_india_rejected(self) -> None:
        result = coordinate_validator(51.5, 0.0)  # London
        assert result.is_valid is False
        assert "bounding box" in result.message

    def test_invalid_latitude(self) -> None:
        result = coordinate_validator(100.0, 80.0)
        assert result.is_valid is False
        assert "Latitude" in result.message

    def test_invalid_longitude(self) -> None:
        result = coordinate_validator(20.0, 200.0)
        assert result.is_valid is False
        assert "Longitude" in result.message

    def test_boundary_values(self) -> None:
        # Min bounds of India bbox
        result = coordinate_validator(INDIA_BOUNDS["lat_min"], INDIA_BOUNDS["lon_min"])
        assert result.is_valid is True

    def test_southern_tip_india(self) -> None:
        result = coordinate_validator(8.4, 77.5)  # Near Kanyakumari
        assert result.is_valid is True


class TestHaversineKm:
    def test_same_point(self) -> None:
        dist = haversine_km(24.0, 82.0, 24.0, 82.0)
        assert dist == pytest.approx(0.0, abs=0.001)

    def test_known_distance(self) -> None:
        """Delhi to Mumbai — approximately 1150 km."""
        dist = haversine_km(28.6, 77.2, 19.1, 72.9)
        assert 1100 < dist < 1250

    def test_short_distance(self) -> None:
        """Two nearby plants in Singrauli — should be ~few km."""
        dist = haversine_km(24.11, 82.67, 24.13, 82.69)
        assert dist < 5.0

    def test_symmetry(self) -> None:
        """Haversine distance is symmetric."""
        d1 = haversine_km(24.0, 82.0, 18.0, 79.0)
        d2 = haversine_km(18.0, 79.0, 24.0, 82.0)
        assert d1 == pytest.approx(d2, rel=1e-6)


class TestNearestPlant:
    @pytest.fixture()
    def plants(self) -> list[dict]:
        return [
            {"id": "plant-a", "latitude": 24.0, "longitude": 82.0},
            {"id": "plant-b", "latitude": 18.0, "longitude": 79.0},
            {"id": "plant-c", "latitude": 22.0, "longitude": 86.0},
        ]

    def test_finds_nearest(self, plants: list[dict]) -> None:
        result = nearest_plant(24.1, 82.1, plants, max_km=100)
        assert result == "plant-a"

    def test_max_km_limits(self, plants: list[dict]) -> None:
        # 10 km radius — should find nothing from Delhi
        result = nearest_plant(28.6, 77.2, plants, max_km=10)
        assert result is None

    def test_returns_none_for_empty(self) -> None:
        result = nearest_plant(24.0, 82.0, [], max_km=100)
        assert result is None

    def test_skips_plants_without_coordinates(self) -> None:
        plants = [
            {"id": "plant-x"},  # No lat/lon
            {"id": "plant-y", "latitude": 24.0, "longitude": 82.0},
        ]
        result = nearest_plant(24.1, 82.1, plants, max_km=100)
        assert result == "plant-y"


class TestRouteLengthKm:
    def test_empty_route(self) -> None:
        assert route_length_km([]) == 0.0

    def test_single_point(self) -> None:
        assert route_length_km([(24.0, 82.0)]) == 0.0

    def test_two_point_route(self) -> None:
        length = route_length_km([(24.0, 82.0), (24.2, 82.2)])
        assert length > 0.0
        assert length < 50.0  # Short route

    def test_multi_segment_route(self) -> None:
        waypoints = [
            (24.0, 82.0),
            (23.5, 82.5),
            (23.0, 83.0),
            (22.5, 83.5),
        ]
        length = route_length_km(waypoints)
        # Should be roughly the sum of segments
        assert length > 100.0


class TestHazardIntersection:
    @pytest.fixture()
    def assets(self) -> list[dict]:
        return [
            {"id": "a1", "latitude": 24.1, "longitude": 82.7},
            {"id": "a2", "latitude": 24.5, "longitude": 83.0},  # ~55 km away
            {"id": "a3", "latitude": 25.0, "longitude": 84.0},  # far away
        ]

    def test_finds_assets_in_zone(self, assets: list[dict]) -> None:
        # Hazard centred on 24.1, 82.7 with 10 km radius
        affected = hazard_intersection(24.1, 82.7, 10.0, assets)
        assert "a1" in affected
        assert "a2" not in affected  # ~55 km away

    def test_large_radius_finds_all(self, assets: list[dict]) -> None:
        affected = hazard_intersection(24.1, 82.7, 500.0, assets)
        assert len(affected) == 3

    def test_zero_radius(self, assets: list[dict]) -> None:
        affected = hazard_intersection(24.1, 82.7, 0.0, assets)
        # Only exact location (within 0 km)
        assert len(affected) <= 1


class TestPlantWeatherJoin:
    def test_basic_join(self) -> None:
        plants = [
            {"id": "p1", "latitude": 24.0, "longitude": 82.0},
            {"id": "p2", "latitude": 18.0, "longitude": 79.0},
        ]
        stations = [
            {"id": "ws1", "latitude": 24.1, "longitude": 82.1},  # Near p1
            {"id": "ws2", "latitude": 18.1, "longitude": 79.1},  # Near p2
        ]
        joins = compute_plant_weather_join(plants, stations, radius_km=50)
        assert len(joins) == 2

        join_by_plant = {j["plant_id"]: j for j in joins}
        assert join_by_plant["p1"]["station_id"] == "ws1"
        assert join_by_plant["p2"]["station_id"] == "ws2"

    def test_no_station_in_radius(self) -> None:
        plants = [{"id": "p1", "latitude": 24.0, "longitude": 82.0}]
        stations = [{"id": "ws1", "latitude": 10.0, "longitude": 70.0}]  # Far away
        joins = compute_plant_weather_join(plants, stations, radius_km=50)
        assert joins[0]["station_id"] is None
