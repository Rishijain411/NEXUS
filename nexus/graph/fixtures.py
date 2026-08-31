"""NEXUS Infrastructure Graph Fixtures.

Generates a realistic fixture infrastructure dependency graph for
demo/testing purposes. All fixture data is synthetic (INV-003).

Fixture graph topology:
  - 15 power plants (subset of the 30 in FIXTURE_PLANTS)
  - 5 coal mines (Singrauli, Talcher, Jharia, Korba, Godavari)
  - 6 transport hubs (rail junctions)
  - 3 grid regions (Northern NR, Eastern ER, Southern SR)
  - 3 load centers (Delhi, Kolkata, Chennai)
  - 10+ transport routes connecting mines → hubs → plants
  - Grid dependency edges (plants → regions → load centers)

All IDs are deterministic UUIDs derived from plant/mine names for
reproducibility across runs.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from nexus.graph.infrastructure import InfrastructureGraph
from nexus.graph.schema import (
    CoalMineNode,
    GridRegionNode,
    LoadCenterNode,
    NodeType,
    PowerPlantNode,
    RelationshipType,
    TransportHubNode,
)

# Deterministic UUID namespace for fixture data
_FIXTURE_NS = uuid.UUID("a1b2c3d4-e5f6-7890-abcd-ef1234567890")


def _make_id(name: str) -> uuid.UUID:
    """Generate a deterministic UUID from a name."""
    return uuid.uuid5(_FIXTURE_NS, name)


# ─────────────────────────────────────────────────────────────────
# Coal Mines
# ─────────────────────────────────────────────────────────────────

FIXTURE_MINES: list[CoalMineNode] = [
    CoalMineNode(
        id=_make_id("mine-singrauli"),
        name="Singrauli Coalfield (NCL)",
        latitude=24.20, longitude=82.60,
        capacity=80_000_000,  # 80 MT/yr
        annual_capacity_mt=80.0,
        mine_type="opencast",
        operator="NCL (CIL subsidiary)",
        daily_output_tonnes=220_000,
        data_quality_score=0.9,
    ),
    CoalMineNode(
        id=_make_id("mine-talcher"),
        name="Talcher Coalfield (MCL)",
        latitude=20.90, longitude=85.20,
        capacity=140_000_000,
        annual_capacity_mt=140.0,
        mine_type="opencast",
        operator="MCL (CIL subsidiary)",
        daily_output_tonnes=384_000,
        data_quality_score=0.9,
    ),
    CoalMineNode(
        id=_make_id("mine-jharia"),
        name="Jharia Coalfield (BCCL)",
        latitude=23.74, longitude=86.42,
        capacity=35_000_000,
        annual_capacity_mt=35.0,
        mine_type="mixed",
        operator="BCCL (CIL subsidiary)",
        daily_output_tonnes=96_000,
        data_quality_score=0.85,
    ),
    CoalMineNode(
        id=_make_id("mine-korba"),
        name="Korba Coalfield (SECL)",
        latitude=22.35, longitude=82.65,
        capacity=110_000_000,
        annual_capacity_mt=110.0,
        mine_type="opencast",
        operator="SECL (CIL subsidiary)",
        daily_output_tonnes=301_000,
        data_quality_score=0.9,
    ),
    CoalMineNode(
        id=_make_id("mine-godavari"),
        name="Singareni Godavari Valley (SCCL)",
        latitude=18.70, longitude=79.60,
        capacity=65_000_000,
        annual_capacity_mt=65.0,
        mine_type="underground",
        operator="SCCL",
        daily_output_tonnes=178_000,
        data_quality_score=0.85,
    ),
]


# ─────────────────────────────────────────────────────────────────
# Transport Hubs
# ─────────────────────────────────────────────────────────────────

FIXTURE_HUBS: list[TransportHubNode] = [
    TransportHubNode(
        id=_make_id("hub-singrauli-jn"),
        name="Singrauli Junction",
        latitude=24.10, longitude=82.65,
        hub_type="rail_junction",
        daily_throughput_tonnes=150_000,
    ),
    TransportHubNode(
        id=_make_id("hub-talcher-jn"),
        name="Talcher Junction",
        latitude=20.95, longitude=85.15,
        hub_type="rail_junction",
        daily_throughput_tonnes=200_000,
    ),
    TransportHubNode(
        id=_make_id("hub-jharia-jn"),
        name="Dhanbad Junction (Jharia)",
        latitude=23.79, longitude=86.43,
        hub_type="rail_junction",
        daily_throughput_tonnes=120_000,
    ),
    TransportHubNode(
        id=_make_id("hub-korba-jn"),
        name="Korba Junction",
        latitude=22.35, longitude=82.68,
        hub_type="rail_junction",
        daily_throughput_tonnes=180_000,
    ),
    TransportHubNode(
        id=_make_id("hub-godavari-jn"),
        name="Ramagundam Junction (Godavari)",
        latitude=18.75, longitude=79.50,
        hub_type="rail_junction",
        daily_throughput_tonnes=100_000,
    ),
    TransportHubNode(
        id=_make_id("hub-mugalsarai-jn"),
        name="Mughal Sarai Junction",
        latitude=25.28, longitude=83.12,
        hub_type="rail_junction",
        daily_throughput_tonnes=250_000,
    ),
]


# ─────────────────────────────────────────────────────────────────
# Grid Regions
# ─────────────────────────────────────────────────────────────────

FIXTURE_REGIONS: list[GridRegionNode] = [
    GridRegionNode(
        id=_make_id("region-NR"),
        name="Northern Region (NR)",
        region_code="NR",
        peak_demand_mw=65_000,
        installed_capacity_mw=105_000,
    ),
    GridRegionNode(
        id=_make_id("region-ER"),
        name="Eastern Region (ER)",
        region_code="ER",
        peak_demand_mw=25_000,
        installed_capacity_mw=42_000,
    ),
    GridRegionNode(
        id=_make_id("region-SR"),
        name="Southern Region (SR)",
        region_code="SR",
        peak_demand_mw=55_000,
        installed_capacity_mw=90_000,
    ),
]


# ─────────────────────────────────────────────────────────────────
# Load Centers
# ─────────────────────────────────────────────────────────────────

FIXTURE_LOAD_CENTERS: list[LoadCenterNode] = [
    LoadCenterNode(
        id=_make_id("load-delhi"),
        name="Delhi NCR Load Center",
        latitude=28.61, longitude=77.23,
        peak_demand_mw=8_000,
        population_millions=32.0,
    ),
    LoadCenterNode(
        id=_make_id("load-kolkata"),
        name="Kolkata Metropolitan Load Center",
        latitude=22.57, longitude=88.36,
        peak_demand_mw=4_000,
        population_millions=15.0,
    ),
    LoadCenterNode(
        id=_make_id("load-chennai"),
        name="Chennai Metropolitan Load Center",
        latitude=13.08, longitude=80.27,
        peak_demand_mw=5_500,
        population_millions=11.0,
    ),
]


# ─────────────────────────────────────────────────────────────────
# Power Plants (15 from existing fixture set)
# ─────────────────────────────────────────────────────────────────

# We use the same plant IDs from FIXTURE_PLANTS (pipelines.ingestion.fixtures.generator)
# but create PowerPlantNode wrappers for the graph layer.

_FIXTURE_PLANT_DEFS: list[dict[str, object]] = [
    # NR plants (fed by Singrauli + Jharia coalfields)
    {"fixture_id": "plant-0000", "name": "NTPC Vindhyachal STPS", "state": "Madhya Pradesh",
     "capacity_mw": 4760, "lat": 24.11, "lon": 82.67, "owner": "NTPC", "region": "NR",
     "daily_consumption": 45_000},
    {"fixture_id": "plant-0001", "name": "NTPC Rihand STPS", "state": "Uttar Pradesh",
     "capacity_mw": 3000, "lat": 24.02, "lon": 82.97, "owner": "NTPC", "region": "NR",
     "daily_consumption": 30_000},
    {"fixture_id": "plant-0028", "name": "UPRVUNL Anpara TPS", "state": "Uttar Pradesh",
     "capacity_mw": 2630, "lat": 24.22, "lon": 82.78, "owner": "UPRVUNL", "region": "NR",
     "daily_consumption": 26_000},
    {"fixture_id": "plant-0027", "name": "UPRVUNL Obra TPS", "state": "Uttar Pradesh",
     "capacity_mw": 1082, "lat": 24.43, "lon": 83.07, "owner": "UPRVUNL", "region": "NR",
     "daily_consumption": 11_000},
    {"fixture_id": "plant-0009", "name": "NTPC Barh STPS", "state": "Bihar",
     "capacity_mw": 1980, "lat": 25.48, "lon": 85.71, "owner": "NTPC", "region": "NR",
     "daily_consumption": 20_000},

    # ER plants (fed by Talcher + Jharia coalfields)
    {"fixture_id": "plant-0004", "name": "NTPC Talcher Kaniha STPS", "state": "Odisha",
     "capacity_mw": 3000, "lat": 20.83, "lon": 85.18, "owner": "NTPC", "region": "ER",
     "daily_consumption": 30_000},
    {"fixture_id": "plant-0005", "name": "NTPC Farakka STPS", "state": "West Bengal",
     "capacity_mw": 2100, "lat": 24.78, "lon": 87.92, "owner": "NTPC", "region": "ER",
     "daily_consumption": 21_000},
    {"fixture_id": "plant-0019", "name": "WBPDCL Mejia TPS", "state": "West Bengal",
     "capacity_mw": 2340, "lat": 23.53, "lon": 87.02, "owner": "WBPDCL", "region": "ER",
     "daily_consumption": 23_000},
    {"fixture_id": "plant-0020", "name": "WBPDCL Sagardighi TPS", "state": "West Bengal",
     "capacity_mw": 1200, "lat": 24.08, "lon": 88.28, "owner": "WBPDCL", "region": "ER",
     "daily_consumption": 12_000},
    {"fixture_id": "plant-0029", "name": "NTPC Talcher Thermal STPS", "state": "Odisha",
     "capacity_mw": 460, "lat": 20.93, "lon": 85.23, "owner": "NTPC", "region": "ER",
     "daily_consumption": 5_000},

    # SR plants (fed by Godavari + Korba coalfields)
    {"fixture_id": "plant-0006", "name": "NTPC Ramagundam STPS", "state": "Telangana",
     "capacity_mw": 2600, "lat": 18.78, "lon": 79.47, "owner": "NTPC", "region": "SR",
     "daily_consumption": 26_000},
    {"fixture_id": "plant-0007", "name": "NTPC Simhadri STPS", "state": "Andhra Pradesh",
     "capacity_mw": 2000, "lat": 17.75, "lon": 83.24, "owner": "NTPC", "region": "SR",
     "daily_consumption": 20_000},
    {"fixture_id": "plant-0008", "name": "NTPC Vallur STPS", "state": "Tamil Nadu",
     "capacity_mw": 3000, "lat": 13.18, "lon": 79.96, "owner": "NTPC", "region": "SR",
     "daily_consumption": 30_000},
    {"fixture_id": "plant-0023", "name": "KPCL Raichur TPS", "state": "Karnataka",
     "capacity_mw": 1720, "lat": 16.18, "lon": 77.35, "owner": "KPCL", "region": "SR",
     "daily_consumption": 17_000},
    {"fixture_id": "plant-0017", "name": "APGENCO Rayalaseema TPS", "state": "Andhra Pradesh",
     "capacity_mw": 1650, "lat": 15.38, "lon": 78.05, "owner": "APGENCO", "region": "SR",
     "daily_consumption": 16_500},
]


def _build_plant_nodes() -> list[PowerPlantNode]:
    """Build PowerPlantNode instances from fixture definitions."""
    plants: list[PowerPlantNode] = []
    for pdef in _FIXTURE_PLANT_DEFS:
        plants.append(PowerPlantNode(
            id=_make_id(str(pdef["fixture_id"])),
            name=str(pdef["name"]),
            latitude=float(str(pdef["lat"])),
            longitude=float(str(pdef["lon"])),
            capacity=float(str(pdef["capacity_mw"])),
            installed_capacity_mw=float(str(pdef["capacity_mw"])),
            plant_type="thermal_coal",
            owner=str(pdef.get("owner")),
            state=str(pdef["state"]),
            daily_consumption_tonnes=float(str(pdef["daily_consumption"])),
            metadata={
                "fixture_id": str(pdef["fixture_id"]),
                "grid_region": str(pdef["region"]),
                "is_synthetic": True,  # INV-003
            },
        ))
    return plants


# ─────────────────────────────────────────────────────────────────
# Supply Chain Topology
# ─────────────────────────────────────────────────────────────────

# Supply relationships: (mine_name, hub_name, plant_fixture_id, tonnes_per_day, distance_km)
_SUPPLY_CHAINS: list[tuple[str, str, str, float, float]] = [
    # Singrauli coalfield → NR plants
    ("mine-singrauli", "hub-singrauli-jn", "plant-0000", 45_000, 15),
    ("mine-singrauli", "hub-singrauli-jn", "plant-0001", 30_000, 45),
    ("mine-singrauli", "hub-singrauli-jn", "plant-0028", 26_000, 35),
    ("mine-singrauli", "hub-singrauli-jn", "plant-0027", 11_000, 55),

    # Jharia coalfield → NR/ER plants (via Mughal Sarai + Dhanbad)
    ("mine-jharia", "hub-jharia-jn", "plant-0009", 20_000, 280),
    ("mine-jharia", "hub-jharia-jn", "plant-0005", 21_000, 320),
    ("mine-jharia", "hub-jharia-jn", "plant-0019", 23_000, 180),

    # Talcher coalfield → ER plants
    ("mine-talcher", "hub-talcher-jn", "plant-0004", 30_000, 20),
    ("mine-talcher", "hub-talcher-jn", "plant-0029", 5_000, 25),
    ("mine-talcher", "hub-talcher-jn", "plant-0020", 12_000, 450),

    # Korba coalfield → SR plants (cross-region supply)
    ("mine-korba", "hub-korba-jn", "plant-0006", 16_000, 680),
    ("mine-korba", "hub-korba-jn", "plant-0007", 10_000, 850),

    # Godavari coalfield → SR plants
    ("mine-godavari", "hub-godavari-jn", "plant-0006", 10_000, 120),
    ("mine-godavari", "hub-godavari-jn", "plant-0008", 30_000, 520),
    ("mine-godavari", "hub-godavari-jn", "plant-0023", 17_000, 350),
    ("mine-godavari", "hub-godavari-jn", "plant-0017", 16_500, 280),
    ("mine-godavari", "hub-godavari-jn", "plant-0007", 10_000, 400),
]


# Alternative supply (secondary sources with lower capacity)
_ALTERNATIVE_SUPPLIES: list[tuple[str, str, str, float, float]] = [
    # Korba also supplies some NR plants via Mughal Sarai
    ("mine-korba", "hub-mugalsarai-jn", "plant-0000", 10_000, 450),
    # Talcher also supplies some WB plants via Jharia hub
    ("mine-talcher", "hub-jharia-jn", "plant-0019", 8_000, 520),
]


# Region assignments: (plant_fixture_id, region_code)
_REGION_MAP: dict[str, str] = {
    pdef["fixture_id"]: pdef["region"]  # type: ignore[misc]
    for pdef in _FIXTURE_PLANT_DEFS
}


def build_fixture_graph() -> InfrastructureGraph:
    """Build the complete fixture infrastructure graph.

    Returns:
        A fully populated InfrastructureGraph with 15 plants,
        5 mines, 6 hubs, 3 regions, 3 load centers, and
        all supply/transport/dependency edges.
    """
    graph = InfrastructureGraph()

    # ── Add Nodes ─────────────────────────────────────────────
    # Mines
    for mine in FIXTURE_MINES:
        graph.add_node(mine)

    # Transport hubs
    for hub in FIXTURE_HUBS:
        graph.add_node(hub)

    # Grid regions
    for region in FIXTURE_REGIONS:
        graph.add_node(region)

    # Load centers
    for lc in FIXTURE_LOAD_CENTERS:
        graph.add_node(lc)

    # Power plants
    plant_nodes = _build_plant_nodes()
    for plant in plant_nodes:
        graph.add_node(plant)

    # ── Add Edges ─────────────────────────────────────────────

    # Mine → Hub (TRANSPORTS_VIA)
    # Hub → Plant (SUPPLIES)
    for mine_name, hub_name, plant_id, tonnes_per_day, distance_km in _SUPPLY_CHAINS:
        mine_uuid = str(_make_id(mine_name))
        hub_uuid = str(_make_id(hub_name))
        plant_uuid = str(_make_id(plant_id))

        # Mine → Hub (transport leg)
        graph.add_edge(
            mine_uuid, hub_uuid,
            RelationshipType.TRANSPORTS_VIA,
            route_type="rail",
            capacity_tonnes_per_day=tonnes_per_day,
            distance_km=distance_km * 0.3,  # mine-to-hub is ~30% of total
            reliability_score=0.92,
            source="fixture",
        )

        # Hub → Plant (supply leg)
        graph.add_edge(
            hub_uuid, plant_uuid,
            RelationshipType.SUPPLIES,
            capacity_tonnes_per_day=tonnes_per_day,
            distance_km=distance_km * 0.7,  # hub-to-plant is ~70% of total
            reliability_score=0.88,
            source="fixture",
        )

    # Alternative supplies
    for mine_name, hub_name, plant_id, tonnes_per_day, distance_km in _ALTERNATIVE_SUPPLIES:
        mine_uuid = str(_make_id(mine_name))
        hub_uuid = str(_make_id(hub_name))
        plant_uuid = str(_make_id(plant_id))

        graph.add_edge(
            mine_uuid, hub_uuid,
            RelationshipType.TRANSPORTS_VIA,
            route_type="rail",
            capacity_tonnes_per_day=tonnes_per_day,
            distance_km=distance_km * 0.3,
            reliability_score=0.80,
            source="fixture",
            metadata={"is_alternative": True},
        )

        graph.add_edge(
            hub_uuid, plant_uuid,
            RelationshipType.SUPPLIES,
            capacity_tonnes_per_day=tonnes_per_day,
            distance_km=distance_km * 0.7,
            reliability_score=0.75,
            source="fixture",
            metadata={"is_alternative": True},
        )

    # Plant → Region (DEPENDS_ON)
    region_ids = {
        "NR": str(_make_id("region-NR")),
        "ER": str(_make_id("region-ER")),
        "SR": str(_make_id("region-SR")),
    }
    for pdef in _FIXTURE_PLANT_DEFS:
        plant_uuid = str(_make_id(str(pdef["fixture_id"])))
        region_code = str(pdef["region"])
        region_uuid = region_ids[region_code]
        graph.add_edge(
            plant_uuid, region_uuid,
            RelationshipType.DEPENDS_ON,
            source="fixture",
        )

    # Region → Load Center (CONNECTS_TO)
    graph.add_edge(
        region_ids["NR"], str(_make_id("load-delhi")),
        RelationshipType.CONNECTS_TO,
        capacity_mw=15_000,
        source="fixture",
    )
    graph.add_edge(
        region_ids["ER"], str(_make_id("load-kolkata")),
        RelationshipType.CONNECTS_TO,
        capacity_mw=8_000,
        source="fixture",
    )
    graph.add_edge(
        region_ids["SR"], str(_make_id("load-chennai")),
        RelationshipType.CONNECTS_TO,
        capacity_mw=12_000,
        source="fixture",
    )

    return graph


def get_fixture_plant_id_map() -> dict[str, str]:
    """Get a mapping from fixture plant IDs (e.g., 'plant-0000') to graph UUIDs.

    Returns:
        Dictionary mapping fixture_id → UUID string.
    """
    return {
        str(pdef["fixture_id"]): str(_make_id(str(pdef["fixture_id"])))
        for pdef in _FIXTURE_PLANT_DEFS
    }


def get_fixture_mine_id_map() -> dict[str, str]:
    """Get a mapping from mine names to graph UUIDs.

    Returns:
        Dictionary mapping mine_name → UUID string.
    """
    return {
        mine.name: str(mine.id)
        for mine in FIXTURE_MINES
    }
