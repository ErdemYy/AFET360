// Query allowlist from the TS9 FastAPI OpenAPI document.
export const queries = {
  overview: [],
  capabilities: [],
  sources: ["category", "limit", "offset"],
  methods: ["category", "limit", "offset"],
  variables: ["category", "limit", "offset"],
  geography: [],
  "events/readiness": [],
  "model-readiness": [],
  "data-quality": [],
  limitations: [],
  "cross-hazard-handoffs": [],
  "coastal-provinces": ["province_code", "coastal_only", "limit", "offset"],
  "coastal-segments": [
    "province_code",
    "segment_class",
    "bbox",
    "simplify",
    "include_geometry",
    "limit",
    "offset",
  ],
  "marine-systems": ["system_id", "bbox", "simplify", "include_geometry"],
  "coastline-summary": [],
  "national-coverage": ["unit_type", "limit", "offset"],
  "bathymetry/catalog": ["limit", "offset"],
  rasters: ["source_id", "limit", "offset"],
  "dem-tiles": ["acquisition_mode", "limit", "offset"],
  "grid-supports": [],
  "coastal-profiles": ["province_code", "limit", "offset"],
  "bathymetry/comparisons": [],
  "vertical-datums": [],
  "nearshore-adequacy": [],
  "scientific-readiness": [],
  "history/events": ["limit", "offset"],
  "history/runups": ["limit", "offset"],
  "history/reconciliation": ["limit", "offset"],
  "history/field-surveys": ["limit", "offset"],
  "history/atlas-summary": [],
  "sea-level/stations": ["source_id", "limit", "offset"],
  "sea-level/observations": ["series_id", "limit", "offset"],
  "source-mechanisms/seismic": ["limit", "offset"],
  "source-mechanisms/fault-scenarios": ["limit", "offset"],
  "source-mechanisms/deformation-runs": ["limit", "offset"],
  "source-mechanisms/sensitivity": ["limit", "offset"],
  "source-mechanisms/nonseismic-gaps": [],
  "source-mechanisms/benchmarks": [],
  "propagation/solvers": [],
  "propagation/benchmarks": [],
  "propagation/travel-times": ["limit", "offset"],
  "propagation/runs": ["limit", "offset"],
  "propagation/virtual-gauges": ["pilot_id", "limit", "offset"],
  "propagation/domain-coverage": [],
  "inundation/readiness": [],
  "inundation/pilot-blocks": [],
  "inundation/connected-screening": ["pilot_coast_id", "limit", "offset"],
  "inundation/sensitivity-design": [],
  "exposure/pilots": [],
  "exposure/coastal-buffers": ["limit", "offset"],
  "exposure/infrastructure": [],
  "exposure/disclosures": [],
  "monitoring/adapters": [],
  "monitoring/signal-replay": [],
  "monitoring/bulletins": [],
  "monitoring/readiness": [],
  "verification/classes": [],
  "verification/metrics": [],
  "verification/uncertainty": [],
  "verification/ml-readiness": [],
} as const;
export type Endpoint = keyof typeof queries;

export const researchStates = [
  "MODEL_NOT_TRAINED",
  "NOT_CALIBRATED",
  "official_tsunami_warning=false",
  "INUNDATION_MODEL_BLOCKED_INPUTS",
  "CONTRACT_ONLY_NOT_ACTIVE",
  "NOT_MODEL_READY",
  "forecast_active=false",
  "validated_inundation_prediction=false",
  "NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL",
  "casualty_prediction_active=false",
  "building_damage_prediction_active=false",
  "economic_loss_prediction_active=false",
];

export type Row = Record<string, unknown>;
export interface Observation extends Row {
  series_id: string;
  observed_at_utc: string;
  raw_sea_level_m: number | null;
  predicted_astronomical_tide_m: number | null;
  residual_sea_level_anomaly_m: number | null;
  missing_observation: boolean;
  quality_flag: string | null;
  station_datum: string | null;
}
export interface ResponseData extends Row {
  database_status: "CONNECTED_EMPTY" | "CONNECTED_POPULATED";
  model_status: string;
  calibration_status: string;
  forecast_active: false;
  official_tsunami_warning: false;
  validated_inundation_prediction: false;
  limit?: number;
  offset?: number;
  total_count?: number;
  payload_truncated?: boolean;
  items?: Row[];
  classes?: Row[];
  gates?: Row[];
  dimensions?: Row[];
  adapters?: Row[];
  axes?: Row[];
  solvers?: Row[];
  benchmarks?: Row[];
  product_separation?: Row[];
  summary?: { verified_coastal_provinces: number; verified_interior_provinces: number };
  persisted_marine_systems?: number;
}
export const object = (x: unknown): x is Row => !!x && typeof x === "object" && !Array.isArray(x);
export const listKeys = [
  "items",
  "classes",
  "gates",
  "dimensions",
  "adapters",
  "axes",
  "solvers",
  "benchmarks",
  "product_separation",
] as const;
export function parseResponse(value: unknown): ResponseData {
  if (
    !object(value) ||
    !["CONNECTED_EMPTY", "CONNECTED_POPULATED"].includes(String(value.database_status)) ||
    value.official_tsunami_warning !== false ||
    value.forecast_active !== false ||
    value.validated_inundation_prediction !== false ||
    listKeys.some((k) => k in value && (!Array.isArray(value[k]) || !value[k].every(object)))
  )
    throw new Error("Invalid research response");
  return value as ResponseData;
}
export function year(value: number) {
  return value === 0 ? "—" : Math.abs(value) + (value < 0 ? " BCE" : " CE");
}
export function records(data: ResponseData) {
  return listKeys.map((k) => data[k]).find((v) => v !== undefined);
}
export function state(value: unknown) {
  if (value == null) return "NULL";
  if (typeof value !== "string") return;
  return (
    [
      "INUNDATION_MODEL_BLOCKED_INPUTS",
      "BLOCKED_PERMISSION_REQUIRED",
      "METADATA_ONLY",
      "NOT_AVAILABLE",
      "INSUFFICIENT_INPUTS",
      "PARTIAL_COVERAGE",
      "MODEL_NOT_TRAINED",
      "NOT_CALIBRATED",
      "CONTRACT_ONLY_NOT_ACTIVE",
    ].find((k) => value.includes(k)) ??
    (value.includes("METADATA_REFERENCE_ONLY") ? "METADATA_ONLY" : undefined)
  );
}
