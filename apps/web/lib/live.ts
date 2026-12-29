import type { Translate } from "../app/workspace/strings";

export interface SchedulerRuntimeSummary {
  scheduler_software_present: boolean;
  scheduler_config_enabled: boolean;
  jobs_configured_count: number;
  jobs_enabled_count: number;
  jobs_scheduled_count: number;
  active_worker_lease: boolean;
  active_worker_owner_id: string | null;
  latest_heartbeat_utc: string | null;
  heartbeat_age_seconds: number | null;
  heartbeat_fresh: boolean;
  last_successful_acquisition_utc: string | null;
  runtime_state:
    | "RUNNING_WITH_FRESH_HEARTBEAT"
    | "RUNNING_STALE_HEARTBEAT"
    | "STOPPED_CONFIG_DISABLED"
    | "STOPPED_NO_ACTIVE_LEASE"
    | "UNKNOWN_DB_UNAVAILABLE"
    | string;
  continuous_operation_active: boolean;
  evaluated_at_utc: string;
}

export interface LiveStatusResponse {
  phase: string;
  live_engine_version: string;
  storage_mode: string;
  status: string;
  live_scheduler_active: boolean;
  scheduler_runtime?: SchedulerRuntimeSummary;
  forecast_active: boolean;
  official_warning: boolean;
  model_status: string;
  model_readiness: string;
  calibration_status: string;
  registered_sources: number;
  permitted_open_sources: number;
  fail_closed_restricted_sources: number;
  sources_with_pilot_retrieval: number;
  total_pilot_transfer_bytes: number;
  wildfire_historical_pipeline_isolated: boolean;
}

export interface LiveSourceHealthItem {
  source_id: string;
  hazard_module: string;
  provider_name: string;
  display_name?: string;
  access_status: string;
  license_name: string;
  ingestion_permitted: boolean;
  health_status: string;
  source_availability_status: string;
  data_freshness_status: string;
  data_coverage_status: string;
  last_successful_retrieval_utc: string | null;
  last_accepted_observation_utc?: string | null;
  last_provider_publication_utc?: string | null;
  last_data_revision_utc?: string | null;
  freshness_status: string;
  freshness_seconds: number | null;
  circuit_state?: string;
  consecutive_failures?: number;
  total_transfer_bytes?: number;
  turkey_coverage?: string;
  limitation_note?: string;
}

export interface LiveSourcesHealthResponse {
  data_status: string;
  evaluated_at_utc: string;
  live_scheduler_active: boolean;
  count: number;
  items: LiveSourceHealthItem[];
}

export interface LiveFreshnessItem {
  source_id: string;
  hazard_module: string;
  freshness_class?: string;
  source_availability_status: string;
  data_freshness_status: string;
  data_coverage_status: string;
  last_successful_http_retrieval_utc: string | null;
  last_accepted_observation_utc: string | null;
  last_provider_publication_utc: string | null;
  last_data_revision_utc: string | null;
  current_observation_age_seconds: number | null;
  forecast_valid_time_utc: string | null;
  provider_latency_seconds: number | null;
  scheduler_heartbeat_utc: string | null;
  expected_latency_minutes?: number;
  last_run_was_not_modified?: boolean;
  freshness_status: string;
  freshness_seconds: number | null;
}

export interface LiveFreshnessResponse {
  data_status: string;
  evaluated_at_utc: string;
  count: number;
  items: LiveFreshnessItem[];
}

export interface LiveCoverageResponse {
  data_status: string;
  live_scheduler_active: boolean;
  hazards_covered: number;
  by_hazard: Record<
    string,
    {
      total: number;
      permitted_open: number;
      fail_closed_restricted: number;
      acquired: number;
    }
  >;
  sources: Array<{
    source_id: string;
    hazard_module: string;
    declared_turkey_coverage: string;
    observed_coverage_status: string;
    has_real_measurements: boolean;
  }>;
}

export interface LiveEarthquakeItem {
  id: number;
  source_id: string;
  provider_event_id: string;
  current_revision_id: string | null;
  revision_count: number;
  place: string | null;
  latitude: number | null;
  longitude: number | null;
  depth_km: number | null;
  magnitude: number | null;
  mag_type: string | null;
  event_time_utc: string | null;
  publication_time_utc: string | null;
  revision_available_at_utc: string | null;
  retrieval_time_utc: string | null;
  as_of_eligible: boolean;
  qc_status: string;
  is_late_arriving: boolean;
}

export interface LiveEarthquakesResponse {
  data_status: string;
  data_role: string;
  earthquake_prediction_active: boolean;
  forecast_active: boolean;
  official_warning: boolean;
  total: number;
  limit: number;
  offset: number;
  count: number;
  items: LiveEarthquakeItem[];
}

export interface LiveObservationRevisionItem {
  id: number;
  observation_id: number;
  source_id: string;
  provider_event_id: string;
  revision_id: string;
  revision_seq: number;
  record_type: string;
  observation_time_utc: string | null;
  publication_time_utc: string | null;
  revision_available_at_utc: string | null;
  retrieval_time_utc: string | null;
  unit: string | null;
  value: number | null;
  qc_status: string;
  is_out_of_order: boolean;
  is_late_arriving: boolean;
  run_id: string | null;
  ingested_at_utc: string | null;
}

export interface LiveObservationRevisionsResponse {
  data_status: string;
  observation_id: number;
  source_id: string;
  provider_event_id: string;
  count: number;
  items: LiveObservationRevisionItem[];
}

export interface LiveMeteorologyForecastItem {
  id: number;
  source_id: string;
  provider_event_id: string;
  revision_id: string | null;
  location_key: string;
  latitude: number | null;
  longitude: number | null;
  forecast_reference_time_utc: string | null;
  valid_time_utc: string;
  publication_time_utc: string | null;
  retrieval_time_utc: string | null;
  provider_model_version: string | null;
  strict_as_of_eligible: boolean;
  provider_forecast_not_afet360_model: boolean;
  temperature_2m_degc: number | null;
  relative_humidity_2m_pct: number | null;
  wind_speed_10m_kmh: number | null;
  wind_direction_10m_deg: number | null;
  precipitation_mm: number | null;
}

export interface LiveMeteorologyForecastsResponse {
  data_status: string;
  provider_forecast_not_afet360_model: boolean;
  pilot_scope: string;
  model_status: string;
  model_readiness: string;
  calibration_status: string;
  forecast_active: boolean;
  official_warning: boolean;
  total: number;
  limit: number;
  offset: number;
  count: number;
  items: LiveMeteorologyForecastItem[];
}

export interface LiveSeaLevelMeasurementStation {
  station_code: string;
  observation_count: number;
  first_observation_utc: string | null;
  last_observation_utc: string | null;
  min_value: number | null;
  max_value: number | null;
  unit: string | null;
  vertical_datum_status: string;
}

export interface LiveSeaLevelStationCatalogItem {
  station_code: string;
  latitude: number | null;
  longitude: number | null;
  location: string | null;
  country: string | null;
  catalog_retrieved_at_utc: string | null;
}

export interface LiveSeaLevelAvailabilityResponse {
  source_id: string;
  evaluated_at_utc: string;
  station_catalog_status: string;
  station_catalog_count: number;
  sea_level_measurements_status: string;
  sea_level_measurement_count: number;
  source_availability_status: string;
  data_freshness_status: string;
  data_coverage_status: string;
  last_successful_http_retrieval_utc?: string | null;
  last_accepted_observation_utc?: string | null;
  catalog_metadata_is_not_rapid_measurement: boolean;
  official_warning: boolean;
  measurement_stations?: LiveSeaLevelMeasurementStation[];
  stations: LiveSeaLevelStationCatalogItem[];
}

export interface LiveObservationItem {
  id: number;
  source_id: string;
  provider_event_id: string;
  current_revision_id: string | null;
  revision_count: number;
  record_type: string;
  hazard_module: string;
  data_role: string;
  location_key: string | null;
  latitude: number | null;
  longitude: number | null;
  observation_time_utc: string | null;
  publication_time_utc: string | null;
  available_at_time_utc: string | null;
  revision_available_at_utc: string | null;
  retrieval_time_utc: string | null;
  as_of_eligible: boolean;
  unit: string | null;
  value: number | null;
  qc_status: string;
  is_late_arriving: boolean;
  payload_json?: Record<string, unknown> | null;
}

export interface LiveObservationsResponse {
  data_status: string;
  forecast_active: boolean;
  official_warning: boolean;
  total: number;
  limit: number;
  offset: number;
  count: number;
  items: LiveObservationItem[];
}

export interface LiveAcquisitionRunItem {
  run_id: string;
  source_id: string;
  hazard_module: string;
  dataset_revision: string | null;
  http_status: number | null;
  not_modified: boolean;
  wire_transfer_bytes: number;
  failed_or_retried_bytes: number;
  payload_sha256: string | null;
  records_read: number;
  records_inserted: number;
  records_revised: number;
  records_duplicate_skipped: number;
  records_out_of_order: number;
  records_late_arriving: number;
  records_quarantined: number;
  outcome_status: string;
  error_code: string | null;
  started_at_utc: string | null;
  finished_at_utc: string | null;
  elapsed_seconds: number | null;
  manifest_sha256?: string | null;
}

export interface LiveAcquisitionsHistoryResponse {
  data_status: string;
  total: number;
  limit: number;
  offset: number;
  count: number;
  items: LiveAcquisitionRunItem[];
}

export interface LiveSchedulerJobItem {
  source_id: string;
  hazard_module: string;
  scheduler_enabled: boolean;
  interval_minutes: number;
  next_run_at_utc: string | null;
  last_run_started_utc: string | null;
  last_run_finished_utc: string | null;
  last_run_id: string | null;
  last_outcome: string | null;
  consecutive_failures: number;
  circuit_state: string;
  backoff_until_utc: string | null;
  heartbeat_utc: string | null;
  worker_owner_id: string | null;
}

export interface LiveWorkerLeaseItem {
  lease_key: string;
  owner_id: string;
  is_active: boolean;
  acquired_at_utc: string | null;
  heartbeat_utc: string | null;
  expires_at_utc: string | null;
  released_at_utc: string | null;
  stale_recovery_count: number;
}

export interface LiveSchedulerJobsResponse {
  data_status: string;
  live_scheduler_default_active: boolean;
  scheduler_runtime?: SchedulerRuntimeSummary;
  jobs_count: number;
  jobs: LiveSchedulerJobItem[];
  leases: LiveWorkerLeaseItem[];
}

export interface LiveAdapterReadinessItem {
  source_id: string;
  hazard_module: string;
  provider_name: string;
  adapter_status: string;
  ingestion_permitted: boolean;
  access_status: string;
  requires_credentials?: boolean;
  limitation_note?: string;
}

export interface LiveAdaptersReadinessResponse {
  data_status: string;
  registered_sources: number;
  count: number;
  firms_map_key_requires_user_approval: boolean;
  large_archive_download_disabled: boolean;
  items: LiveAdapterReadinessItem[];
}

export interface LiveRetrievalLatestItem {
  source_id: string;
  hazard_module: string;
  last_successful_retrieval_utc: string | null;
  last_accepted_observation_utc?: string | null;
  last_provider_publication_utc?: string | null;
  last_data_revision_utc?: string | null;
  watermark?: string | null;
  etag?: string | null;
  last_http_status?: number | null;
  last_run_was_not_modified?: boolean;
  total_transfer_bytes?: number;
}

export interface LiveRetrievalsLatestResponse {
  data_status: string;
  count: number;
  items: LiveRetrievalLatestItem[];
}

export class LiveApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

interface CacheEntry {
  expiresAt: number;
  data: unknown;
}

const memoryCache = new Map<string, CacheEntry>();
const inflightRequests = new Map<string, Promise<unknown>>();

export function clearLiveCache(): void {
  memoryCache.clear();
}

export function buildLiveUrl(
  path: string,
  params?: Record<string, string | number | boolean | null | undefined>,
): string {
  const clean = path.replace(/^\/+/, "");
  const search = new URLSearchParams();
  if (params) {
    for (const [k, v] of Object.entries(params)) {
      if (v !== undefined && v !== null && v !== "") {
        search.set(k, String(v));
      }
    }
  }
  const qs = search.toString();
  return qs ? `/api/live/${clean}?${qs}` : `/api/live/${clean}`;
}

export async function fetchLive<T>(
  path: string,
  options?: {
    params?: Record<string, string | number | boolean | null | undefined>;
    signal?: AbortSignal;
    ttlMs?: number;
    bypassCache?: boolean;
  },
): Promise<T> {
  const url = buildLiveUrl(path, options?.params);
  const ttlMs = options?.ttlMs ?? 15_000;
  const now = Date.now();

  if (!options?.bypassCache) {
    const cached = memoryCache.get(url);
    if (cached && cached.expiresAt > now) {
      return cached.data as T;
    }
    const existing = inflightRequests.get(url);
    if (existing) {
      return existing as Promise<T>;
    }
  }

  const req = (async () => {
    const response = await fetch(url, {
      cache: "no-store",
      signal: options?.signal,
      headers: { Accept: "application/json" },
    });
    if (!response.ok) {
      let detail = `HTTP ${response.status}`;
      try {
        const body = (await response.json()) as { detail?: string };
        if (body?.detail) detail = body.detail;
      } catch {
        /* ignore */
      }
      throw new LiveApiError(response.status, detail);
    }
    const data = (await response.json()) as T;
    if (ttlMs > 0) {
      memoryCache.set(url, { expiresAt: Date.now() + ttlMs, data });
    }
    return data;
  })();

  if (!options?.bypassCache) {
    inflightRequests.set(url, req);
  }
  try {
    return await req;
  } finally {
    if (inflightRequests.get(url) === req) {
      inflightRequests.delete(url);
    }
  }
}

/**
 * Min/max-preserving bucket downsampler for large time series.
 * Guarantees exact global & per-bucket minimum and maximum values are never lost.
 */
export interface SeriesPoint {
  ts: number;
  iso: string;
  value: number;
}

export function downsampleMinMax(
  points: readonly SeriesPoint[],
  maxPoints: number,
): SeriesPoint[] {
  if (points.length <= maxPoints || maxPoints < 4) {
    return [...points];
  }
  const bucketCount = Math.max(1, Math.floor((maxPoints - 2) / 2));
  const result: SeriesPoint[] = [points[0]];
  const inner = points.slice(1, -1);
  const bucketSize = inner.length / bucketCount;

  for (let b = 0; b < bucketCount; b++) {
    const start = Math.floor(b * bucketSize);
    const end = Math.min(inner.length, Math.floor((b + 1) * bucketSize));
    if (start >= end) continue;
    let minPt = inner[start];
    let maxPt = inner[start];
    for (let i = start + 1; i < end; i++) {
      if (inner[i].value < minPt.value) minPt = inner[i];
      if (inner[i].value > maxPt.value) maxPt = inner[i];
    }
    if (minPt === maxPt) {
      result.push(minPt);
    } else if (minPt.ts <= maxPt.ts) {
      result.push(minPt, maxPt);
    } else {
      result.push(maxPt, minPt);
    }
  }
  result.push(points[points.length - 1]);
  return result;
}

export const PILOT_CITIES: Record<
  string,
  { tr: string; en: string; lat: number; lon: number }
> = {
  TR_ISTANBUL_PILOT: { tr: "İstanbul", en: "Istanbul", lat: 41.0082, lon: 28.9784 },
  TR_ANKARA_PILOT: { tr: "Ankara", en: "Ankara", lat: 39.9334, lon: 32.8597 },
  TR_IZMIR_PILOT: { tr: "İzmir", en: "Izmir", lat: 38.4237, lon: 27.1428 },
  TR_MUGLA_PILOT: { tr: "Muğla", en: "Muğla", lat: 37.2153, lon: 28.3636 },
  TR_ERZURUM_PILOT: { tr: "Erzurum", en: "Erzurum", lat: 39.9043, lon: 41.2679 },
};

export function hazardLabel(t: Translate, hazard: string): string {
  switch (hazard) {
    case "earthquake":
      return t("Deprem", "Earthquake");
    case "meteorology":
      return t("Meteoroloji", "Meteorology");
    case "tsunami":
      return t("Tsunami / Deniz Seviyesi", "Tsunami / Sea Level");
    case "flood":
      return t("Sel ve Taşkın", "Flood");
    case "landslide":
      return t("Heyelan", "Landslide");
    case "drought":
      return t("Kuraklık", "Drought");
    case "avalanche":
      return t("Çığ", "Avalanche");
    case "wildfire":
      return t("Orman Yangını", "Wildfire");
    default:
      return hazard;
  }
}

export function liveStatusLabel(t: Translate, code: string | null | undefined): string {
  if (!code) return t("Bilinmiyor", "Unknown");
  const map: Record<string, [string, string]> = {
    AVAILABLE: ["Erişilebilir", "Available"],
    DEGRADED: ["Kısıtlı / Gecikmeli", "Degraded"],
    UNAVAILABLE: ["Erişilemiyor", "Unavailable"],
    BLOCKED_FAIL_CLOSED: ["Yetki / Lisans Kilitli", "Blocked (Fail-Closed)"],
    NEVER_POLLED: ["Henüz Sorgulanmadı", "Never Polled"],
    FRESH: ["Güncel", "Fresh"],
    STALE: ["Eski Veri", "Stale"],
    EXPIRED: ["Süresi Dolmuş", "Expired"],
    NOT_AVAILABLE: ["Mevcut Değil", "Not Available"],
    NEVER_ACQUIRED: ["Henüz Edinilmedi", "Never Acquired"],
    STATIC_REFERENCE: ["Statik Referans", "Static Reference"],
    CONNECTED_POPULATED: ["Bağlı · Veri Mevcut", "Connected · Populated"],
    CONNECTED_EMPTY: ["Bağlı · Kayıt Yok", "Connected · Empty"],
    METADATA_ONLY: ["Yalnız Metadata", "Metadata Only"],
    CATALOG_ONLY_NO_MEASUREMENTS: ["Yalnız İstasyon Kataloğu", "Catalog Only (No Measurements)"],
    MEASUREMENT_SERIES_VERIFIED: ["Gerçek Ölçüm Serisi", "Verified Measurement Series"],
    LIMITED_PILOT_5_POINTS_NOT_NATIONAL_GRID: ["5 Pilot Nokta (Ulusal Grid Değil)", "5 Pilot Points (Not National Grid)"],
    TURKIYE_SURROUNDING_BBOX_M2P0_PLUS: ["Türkiye Çevresi M≥2.0", "Türkiye Surrounding BBox M≥2.0"],
    STOPPED_CONFIG_DISABLED: ["Durdurulmuş (Varsayılan Kapalı)", "Stopped (Config Disabled)"],
    STOPPED_NO_ACTIVE_LEASE: ["Durdurulmuş (Aktif Worker Yok)", "Stopped (No Active Lease)"],
    RUNNING_WITH_FRESH_HEARTBEAT: ["Çalışıyor (Güncel Heartbeat)", "Running (Fresh Heartbeat)"],
    RUNNING_STALE_HEARTBEAT: ["Çalışıyor (Eski Heartbeat)", "Running (Stale Heartbeat)"],
    UNKNOWN_DB_UNAVAILABLE: ["Bilinmiyor (DB Erişilemiyor)", "Unknown (DB Unavailable)"],
    NOT_ACQUIRED: ["Edinilmedi", "Not Acquired"],
    OPEN_ACCESS_NO_KEY: ["Açık Erişim", "Open Access"],
    AUTH_REQUIRED: ["Kimlik Bilgisi Gerekli", "Credentials Required"],
    BLOCKED_PERMISSION_REQUIRED: ["Kurumsal İzin Gerekli", "Institutional Permission Required"],
    CLOSED: ["Kapalı (Normal)", "Closed (Normal)"],
    OPEN: ["Açık (Devre Kesici)", "Open (Circuit Open)"],
    HALF_OPEN: ["Yarı Açık (Test)", "Half-Open (Testing)"],
  };
  const pair = map[code];
  return pair ? t(pair[0], pair[1]) : code;
}

export function statusTone(
  code: string | null | undefined,
): "good" | "limited" | "danger" | "research" {
  if (!code) return "research";
  if (
    code === "AVAILABLE" ||
    code === "FRESH" ||
    code === "CONNECTED_POPULATED" ||
    code === "MEASUREMENT_SERIES_VERIFIED" ||
    code === "RUNNING_WITH_FRESH_HEARTBEAT" ||
    code === "CLOSED"
  ) {
    return "good";
  }
  if (
    code === "UNAVAILABLE" ||
    code === "EXPIRED" ||
    code === "OPEN" ||
    code === "UNKNOWN_DB_UNAVAILABLE" ||
    code === "FAILED"
  ) {
    return "danger";
  }
  if (
    code === "STALE" ||
    code === "DEGRADED" ||
    code === "BLOCKED_FAIL_CLOSED" ||
    code === "AUTH_REQUIRED" ||
    code === "BLOCKED_PERMISSION_REQUIRED" ||
    code === "CATALOG_ONLY_NO_MEASUREMENTS" ||
    code === "STOPPED_CONFIG_DISABLED" ||
    code === "NOT_AVAILABLE" ||
    code === "CONNECTED_EMPTY"
  ) {
    return "limited";
  }
  return "research";
}

export function formatBytes(bytes: number | null | undefined): string {
  if (bytes == null || !Number.isFinite(bytes)) return "—";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KiB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MiB`;
}

export function formatDurationSeconds(
  seconds: number | null | undefined,
  t: Translate,
): string {
  if (seconds == null || !Number.isFinite(seconds)) return "—";
  if (seconds < 60) return `${Math.round(seconds)} ${t("sn", "s")}`;
  if (seconds < 3600) return `${Math.round(seconds / 60)} ${t("dk", "min")}`;
  if (seconds < 86400) return `${(seconds / 3600).toFixed(1)} ${t("sa", "h")}`;
  return `${(seconds / 86400).toFixed(1)} ${t("gün", "d")}`;
}

export function liveErrorMessage(t: Translate, error: unknown): string {
  if (error instanceof LiveApiError) {
    if (error.status === 404)
      return t("Kayıt veya uç nokta bulunamadı (HTTP 404).", "Record or endpoint not found (HTTP 404).");
    if (error.status === 422)
      return t("Sorgu parametreleri sunucu tarafından reddedildi (HTTP 422).", "Query parameters rejected by server (HTTP 422).");
    if (error.status === 503)
      return t("Canlı veri API’si veya veritabanı şu anda erişilemiyor (HTTP 503).", "Live data API or database is currently unavailable (HTTP 503).");
    return `${t("Sunucu hatası", "Server error")} (HTTP ${error.status}): ${error.message}`;
  }
  if (typeof navigator !== "undefined" && !navigator.onLine) {
    return t("Ağ bağlantısı kesildi.", "Network connection offline.");
  }
  return t("Canlı veri servisine ulaşılamadı.", "Unable to reach live data service.");
}
