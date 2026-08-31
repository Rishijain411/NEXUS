export interface FactorContribution {
  feature: string;
  value: number;
  direction: 'increases_risk' | 'decreases_risk';
  importance: number;
}

export interface PlantRiskPrediction {
  plant_id: string;
  plant_name: string;
  state: string;
  latitude: number;
  longitude: number;
  installed_capacity_mw: number;
  prediction_timestamp: string;
  risk_probability: number;
  prediction_interval_lower: number;
  prediction_interval_upper: number;
  risk_class: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  horizon_days: number;
  model_version: string;
  feature_version: string;
  data_quality_score: number;
  data_freshness_hours: number;
  top_factors: FactorContribution[];
  data_mode: string;
  features?: Record<string, number | null>;
}

export interface DataQualitySource {
  source_name: string;
  validated_at: string;
  total_records: number;
  valid_records: number;
  invalid_records: number;
  pass_rate: number;
  field_error_count: number;
  data_mode: string;
}

export interface DataQualityReport {
  generated_at: string;
  schema_version: string;
  data_mode: string;
  sources: DataQualitySource[];
  summary: {
    total_sources: number;
    total_records: number;
    total_valid: number;
    total_invalid: number;
    overall_pass_rate: number;
  };
}

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export async function fetchTopRisk(n: number = 30): Promise<{ plants: PlantRiskPrediction[]; data_mode: string }> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/risk/top?n=${n}`, { cache: 'no-store' });
    if (!res.ok) throw new Error(`HTTP error ${res.status}`);
    return await res.json();
  } catch (err) {
    console.warn("API unavailable, falling back to mock dataset:", err);
    return getFallbackTopRisk();
  }
}

export async function fetchPlantDetail(plantId: string): Promise<any> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/plants/${plantId}/risk`, { cache: 'no-store' });
    if (!res.ok) throw new Error(`HTTP error ${res.status}`);
    return await res.json();
  } catch (err) {
    console.warn("API unavailable, generating fallback detail for:", plantId);
    const top = getFallbackTopRisk().plants;
    const match = top.find(p => p.plant_id === plantId) || top[0];
    return {
      ...match,
      features: {
        coal_stock_days: match.risk_class === 'CRITICAL' ? 4.2 : 21.5,
        days_since_last_delivery: match.risk_class === 'CRITICAL' ? 6.0 : 2.0,
        coal_arrival_7d_avg: 18500.0,
        rainfall_7d_mm: 112.5,
        rainfall_anomaly_7d: 1.45,
        transport_disruptions_7d: match.risk_class === 'CRITICAL' ? 1 : 0,
        historical_disruption_freq: 0.5,
        capacity_mw: match.installed_capacity_mw,
        season_quarter: 3
      }
    };
  }
}

export async function fetchDataQuality(): Promise<DataQualityReport> {
  try {
    const res = await fetch(`${API_BASE}/api/v1/data-quality`, { cache: 'no-store' });
    if (!res.ok) throw new Error(`HTTP error ${res.status}`);
    return await res.json();
  } catch (err) {
    return {
      generated_at: new Date().toISOString(),
      schema_version: "1.0.0",
      data_mode: "fixture",
      sources: [
        {
          source_name: "plant_registry",
          validated_at: new Date().toISOString(),
          total_records: 30,
          valid_records: 30,
          invalid_records: 0,
          pass_rate: 1.0,
          field_error_count: 0,
          data_mode: "fixture"
        },
        {
          source_name: "cea_plant_coal",
          validated_at: new Date().toISOString(),
          total_records: 21900,
          valid_records: 21900,
          invalid_records: 0,
          pass_rate: 1.0,
          field_error_count: 0,
          data_mode: "fixture"
        },
        {
          source_name: "weather_historical",
          validated_at: new Date().toISOString(),
          total_records: 21900,
          valid_records: 21900,
          invalid_records: 0,
          pass_rate: 1.0,
          field_error_count: 0,
          data_mode: "fixture"
        },
        {
          source_name: "disruptions",
          validated_at: new Date().toISOString(),
          total_records: 5,
          valid_records: 5,
          invalid_records: 0,
          pass_rate: 1.0,
          field_error_count: 0,
          data_mode: "fixture"
        }
      ],
      summary: {
        total_sources: 4,
        total_records: 43835,
        total_valid: 43835,
        total_invalid: 0,
        overall_pass_rate: 1.0
      }
    };
  }
}

function getFallbackTopRisk(): { plants: PlantRiskPrediction[]; data_mode: string } {
  return {
    data_mode: "fixture",
    plants: [
      {
        plant_id: "plant-0004",
        plant_name: "NTPC Talcher Kaniha STPS",
        state: "Odisha",
        latitude: 20.83,
        longitude: 85.18,
        installed_capacity_mw: 3000,
        prediction_timestamp: new Date().toISOString(),
        risk_probability: 0.885,
        prediction_interval_lower: 0.785,
        prediction_interval_upper: 0.985,
        risk_class: "CRITICAL",
        horizon_days: 7,
        model_version: "champ-v0.1",
        feature_version: "features-v0.1.0",
        data_quality_score: 1.0,
        data_freshness_hours: 6.0,
        data_mode: "fixture",
        top_factors: [
          { feature: "coal_stock_days", value: 3.8, direction: "increases_risk", importance: 0.42 },
          { feature: "rainfall_7d_mm", value: 165.2, direction: "increases_risk", importance: 0.28 },
          { feature: "transport_disruptions_7d", value: 1, direction: "increases_risk", importance: 0.18 }
        ]
      },
      {
        plant_id: "plant-0007",
        plant_name: "NTPC Simhadri STPS",
        state: "Andhra Pradesh",
        latitude: 17.75,
        longitude: 83.24,
        installed_capacity_mw: 2000,
        prediction_timestamp: new Date().toISOString(),
        risk_probability: 0.692,
        prediction_interval_lower: 0.592,
        prediction_interval_upper: 0.792,
        risk_class: "HIGH",
        horizon_days: 7,
        model_version: "champ-v0.1",
        feature_version: "features-v0.1.0",
        data_quality_score: 1.0,
        data_freshness_hours: 6.0,
        data_mode: "fixture",
        top_factors: [
          { feature: "coal_stock_days", value: 6.4, direction: "increases_risk", importance: 0.35 },
          { feature: "days_since_last_delivery", value: 5.0, direction: "increases_risk", importance: 0.22 }
        ]
      },
      {
        plant_id: "plant-0000",
        plant_name: "NTPC Vindhyachal STPS",
        state: "Madhya Pradesh",
        latitude: 24.11,
        longitude: 82.67,
        installed_capacity_mw: 4760,
        prediction_timestamp: new Date().toISOString(),
        risk_probability: 0.210,
        prediction_interval_lower: 0.150,
        prediction_interval_upper: 0.270,
        risk_class: "LOW",
        horizon_days: 7,
        model_version: "champ-v0.1",
        feature_version: "features-v0.1.0",
        data_quality_score: 1.0,
        data_freshness_hours: 6.0,
        data_mode: "fixture",
        top_factors: [
          { feature: "coal_stock_days", value: 21.8, direction: "decreases_risk", importance: 0.40 },
          { feature: "coal_arrival_7d_avg", value: 31200.0, direction: "decreases_risk", importance: 0.25 }
        ]
      }
    ]
  };
}
