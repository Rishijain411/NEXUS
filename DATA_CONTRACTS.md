# NEXUS — DATA_CONTRACTS.md
## Every External Source: Schema, Cadence, Units

All external data is **untrusted until validated** against these contracts at the Silver layer.
Fixture data must be schema-identical to live data. Violations block ingestion.

---

## Contract Version: 1.0.0
Last updated: 2026-08-31

---

## Source 1: Weather (IMD / OpenMeteo / ERA5-Land)

**Source IDs**: `IMD_OBS`, `OPENMETEO_FCST`, `ERA5_REANALYSIS`
**Cadence**: Hourly (observations), 3-hourly (forecasts)
**Coverage**: India, station and grid-based

### Bronze Schema (raw, as received)
```json
{
  "station_id": "string | null",
  "latitude": "number (decimal degrees, WGS84)",
  "longitude": "number (decimal degrees, WGS84)",
  "observation_timestamp": "string (ISO 8601 with timezone)",
  "rainfall_mm_hr": "number | null",
  "temperature_c": "number | null",
  "wind_speed_ms": "number | null",
  "wind_direction_deg": "number (0–360) | null",
  "humidity_pct": "number (0–100) | null",
  "source_id": "string",
  "ingestion_timestamp": "string (UTC ISO 8601)"
}
```

### Silver Schema (normalized)
All fields same as bronze plus:
- `observation_timestamp_utc`: UTC datetime (required, non-null)
- `source_timezone`: IANA timezone string (e.g., "Asia/Kolkata")
- `data_quality_flag`: enum ["OK", "MISSING", "OUTLIER", "STALE"]
- `freshness_hours`: float (hours since observation_timestamp_utc)

### Validation Rules
- `observation_timestamp_utc` must not be timezone-naive
- `rainfall_mm_hr` ∈ [0, 500] — values > 500 flagged as OUTLIER
- `temperature_c` ∈ [-10, 55] for India
- `freshness_hours` > 48 → flag as STALE

---

## Source 2: Coal Stock (COALJOCN / CEA)

**Source IDs**: `CEA_COAL_DAILY`, `COALJOCN_RECEIPTS`
**Cadence**: Daily (by 10:00 IST)
**Coverage**: All NTPC and state utility thermal plants

### Bronze Schema
```json
{
  "plant_id": "string (CEA plant code)",
  "plant_name": "string",
  "report_date": "string (YYYY-MM-DD, IST)",
  "coal_stock_mt": "number (metric tons)",
  "days_of_stock": "number",
  "coal_receipt_mt_day": "number",
  "normative_stock_days": "number",
  "stock_status": "string (CRITICAL|LOW|ADEQUATE|COMFORTABLE)",
  "source_id": "string",
  "ingestion_timestamp": "string (UTC ISO 8601)"
}
```

### Silver Schema
- `report_date_utc`: UTC midnight of report_date (IST → UTC = -05:30)
- `source_timezone`: "Asia/Kolkata"
- `days_of_stock` validated: ∈ [0, 90] — > 90 flagged OUTLIER
- `plant_id` must exist in PostgreSQL plant registry

### Validation Rules
- `days_of_stock < 7` → CRITICAL status expected; mismatch is a data quality flag
- Duplicate (plant_id, report_date) rows → deduplicated, first retained, count logged

---

## Source 3: Transport Disruptions (FOIS / MoRTH)

**Source IDs**: `FOIS_RAIL`, `MORTH_ROAD`
**Cadence**: Daily batch (rail), event-driven (road alerts)
**Coverage**: Freight rail corridors, National Highways

### Bronze Schema (Rail)
```json
{
  "disruption_id": "string (UUID)",
  "segment_id": "string (FOIS segment code)",
  "disruption_type": "string (FLOOD|LANDSLIDE|TRACK_DAMAGE|BLOCKAGE|OTHER)",
  "severity": "number (0.0–1.0)",
  "start_timestamp": "string (ISO 8601 with timezone)",
  "end_timestamp": "string (ISO 8601 with timezone) | null",
  "affected_rake_ids": "array<string> | null",
  "lat_start": "number",
  "lon_start": "number",
  "lat_end": "number",
  "lon_end": "number",
  "source_id": "string",
  "ingestion_timestamp": "string (UTC ISO 8601)"
}
```

### Validation Rules
- `severity` ∈ [0.0, 1.0]
- `end_timestamp` >= `start_timestamp` if non-null
- `segment_id` must exist in geospatial rail segment registry

---

## Source 4: Satellite (ISRO Bhuvan / Sentinel / MODIS)

**Source IDs**: `ISRO_BHUVAN`, `SENTINEL1_SAR`, `MODIS_FIRE`
**Cadence**: Daily (MODIS), 6-day revisit (Sentinel-1)
**Coverage**: India, 10m–500m resolution depending on source

### Bronze Schema (Flood Extent)
```json
{
  "product_id": "string",
  "acquisition_date": "string (YYYY-MM-DD UTC)",
  "geometry_geojson": "GeoJSON Polygon (WGS84)",
  "flood_area_km2": "number",
  "confidence": "number (0.0–1.0)",
  "source_id": "string",
  "content_hash": "string (SHA-256 of raw file)",
  "ingestion_timestamp": "string (UTC ISO 8601)"
}
```

### Validation Rules
- `geometry_geojson` must be valid GeoJSON, within India bounding box
- `content_hash` checked against re-download to detect silent corruption

---

## Source 5: Power Generation (CEA / POSOCO)

**Source IDs**: `CEA_GENERATION_DAILY`, `POSOCO_REALTIME`
**Cadence**: Daily (CEA), 15-minute (POSOCO real-time)
**Coverage**: All plants > 100 MW

### Bronze Schema
```json
{
  "plant_id": "string (CEA plant code)",
  "report_date": "string (YYYY-MM-DD, IST)",
  "installed_capacity_mw": "number",
  "actual_generation_mu": "number (million units = MWh × 10^-3)",
  "availability_factor_pct": "number (0–100)",
  "plant_load_factor_pct": "number (0–100)",
  "forced_outage_mw": "number",
  "source_id": "string",
  "ingestion_timestamp": "string (UTC ISO 8601)"
}
```

### Validation Rules
- `actual_generation_mu` <= `installed_capacity_mw` × 24 / 1000 (physical ceiling)
- `availability_factor_pct` ∈ [0, 100]
- Duplicate (plant_id, report_date) → flag, keep highest availability_factor record

---

## Source 6: Grid Demand Forecasts (NLDC / POSOCO)

**Source IDs**: `NLDC_DEMAND_FCST`
**Cadence**: Daily (D+1 to D+7 forecast horizon)
**Coverage**: All 5 regional grids + state-level

### Bronze Schema
```json
{
  "region": "string (NR|SR|ER|WR|NER|STATE_CODE)",
  "forecast_date": "string (YYYY-MM-DD, IST)",
  "forecast_horizon_days": "integer (1–7)",
  "peak_demand_mw": "number",
  "energy_demand_mu": "number",
  "issue_timestamp": "string (ISO 8601 with timezone)",
  "source_id": "string",
  "ingestion_timestamp": "string (UTC ISO 8601)"
}
```

### Validation Rules
- `forecast_horizon_days` ∈ [1, 7]
- `peak_demand_mw` > 0
- `issue_timestamp` < `forecast_date` (forecast must be issued before the day it covers)

---

## API Response Contract: ScenarioResponse

Used by the Scenario Engine API (`/api/v1/scenarios`):

```json
{
  "scenario_id": "string (UUID)",
  "seed_disruption": {
    "node_id": "string",
    "disruption_type": "string",
    "severity": "number (0.0–1.0)",
    "start_date": "string (YYYY-MM-DD UTC)"
  },
  "impact_timeline": [
    {
      "node_id": "string",
      "impact_date": "string (YYYY-MM-DD UTC)",
      "impact_severity": "number (0.0–1.0)",
      "propagation_path": ["string"]
    }
  ],
  "data_mode": "string (fixture|live)",
  "as_of": "string (UTC ISO 8601)",
  "schema_version": "string"
}
```

---

## Fixture Data Requirements

Fixture data files in `data/fixtures/` must:
1. Be schema-identical to the Bronze schemas above
2. Cover: 12 months weather (10 stations), 6 months coal stock (15 plants), 30 days transport events, 6 months generation telemetry
3. Include `"data_mode": "fixture"` in all API responses derived from them (INV-003)
4. Use realistic India-specific values (not random noise)
