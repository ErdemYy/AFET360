import { object, state, year, type Row, type Endpoint } from "../../lib/tsunami";
import type { Translate } from "../workspace/strings";

export const columns: Partial<Record<Endpoint, string>> = {
  "marine-systems": "name_tr coastline_length_km geodesic_area_km2",
  "coastal-provinces": "province_name province_code has_verified_marine_coastline marine_coastline_total_km",
  "coastal-segments": "province_name segment_class geodesic_length_km",
  "national-coverage": "unit_id unit_type",
  "history/events": "event_year temporal_precision location_name verification_status source_mechanism",
  "history/field-surveys": "location_name event_year runup_m wave_height_m",
  "history/runups": "station_or_site_id observation_type runup_elevation_m qc_status",
  "sea-level/stations": "name source_id sampling_interval_s station_datum",
  "sea-level/observations":
    "observed_at_utc raw_sea_level_m predicted_astronomical_tide_m residual_sea_level_anomaly_m missing_observation quality_flag",
  "bathymetry/catalog": "asset_id dataset_revision vertical_datum geodesic_spacing_center_m_ew",
  rasters: "asset_id vertical_datum valid_pixel_fraction",
  "dem-tiles": "tile_name acquisition_mode vertical_datum valid_pixel_fraction",
  "nearshore-adequacy": "feature_name approximate_cells_across adequacy_status",
  "bathymetry/comparisons": "region_id mean_difference_m mae_m rmse_m",
  "source-mechanisms/seismic": "place origin_time_utc moment_magnitude_mw",
  "source-mechanisms/fault-scenarios": "event_label nodal_plane strike_deg dip_deg rake_deg",
  "source-mechanisms/deformation-runs": "scenario_id okada_max_uplift_m kajiura_max_eta_m",
  "propagation/runs": "pilot_id basin cfl_max termination_status",
  "propagation/virtual-gauges": "pilot_id gauge_id min_elevation_anomaly_m max_amplitude_m",
  "propagation/travel-times": "pilot_id basin max_travel_time_min",
  "inundation/connected-screening": "pilot_coast_id threshold_m connected_low_land_area_km2",
  "exposure/pilots":
    "name_tr population_research_overlay building_count road_segment_count public_infrastructure_count",
  "verification/metrics": "metric_domain compatible_pair_count bias mae rmse iou",
  "verification/uncertainty": "axis_id status",
  "verification/ml-readiness": "dimension status value",
  "monitoring/adapters": "provider stream_category access_status",
  "data-quality": "dimension status blocking_gap",
  limitations: "category severity summary",
  sources: "official_provider product_and_version acquisition_status",
  methods: "display_name category implementation_status",
  variables: "display_name category canonical_unit",
  "cross-hazard-handoffs": "source_module target_module runtime_status",
};
const labels: Record<string, string> = {
  name_tr: "Ad",
  name: "Ad",
  source_id: "Kaynak",
  station_datum: "İstasyon datumu",
  sampling_interval_s: "Aralık (s)",
  province_name: "İl",
  province_code: "İl kodu",
  has_verified_marine_coastline: "Deniz kıyısı",
  marine_coastline_total_km: "Kıyı (km)",
  coastline_length_km: "Kıyı (km)",
  geodesic_area_km2: "Alan (km²)",
  segment_class: "Kesim sınıfı",
  geodesic_length_km: "Uzunluk (km)",
  unit_id: "Birim",
  unit_type: "Birim türü",
  location_name: "Yer",
  event_year: "Yıl",
  verification_status: "Doğrulama",
  temporal_precision: "Tarih hassasiyeti",
  sea_basin: "Havza",
  source_dataset_id: "Kaynak veri seti",
  source_mechanism: "Mekanizma",
  runup_m: "Tırmanma (m)",
  wave_height_m: "Dalga yüksekliği (m)",
  place: "Konum",
  origin_time_utc: "Olay zamanı (UTC)",
  moment_magnitude_mw: "Büyüklük (Mw)",
  hypocenter_depth_km: "Hiposantr derinliği (km)",
  centroid_depth_km: "Merkez derinliği (km)",
  nodal_plane_1_json: "NP1",
  nodal_plane_2_json: "NP2",
  moment_tensor_json: "Moment tensörü",
  pilot_id: "Pilot",
  scenario_id: "Senaryo",
  basin: "Havza",
  termination_status: "Koşu durumu",
  model_version: "Model sürümü",
  cfl_max: "En yüksek CFL",
  dt_s: "Zaman adımı (s)",
  n_steps: "Adım",
  duration_s: "Süre (s)",
  vertical_datum: "Dikey datum",
  asset_id: "Ürün",
  dataset_revision: "Sürüm",
  geodesic_spacing_center_m_ew: "D–B aralığı (m)",
  valid_pixel_fraction: "Geçerli piksel oranı",
  tile_name: "Pafta",
  acquisition_mode: "Edinim",
  region_id: "Bölge",
  mean_difference_m: "Ortalama fark (m)",
  feature_name: "Kesit",
  adequacy_status: "Yeterlilik",
  approximate_cells_across: "Hücre sayısı",
  population_research_overlay: "Yerleşik nüfus tahmini",
  building_count: "Bina",
  road_segment_count: "Yol kesimi",
  public_infrastructure_count: "Kamu altyapısı",
  metric_domain: "Metrik alanı",
  compatible_pair_count: "Uyumlu çift",
  bias: "Yanlılık",
  status: "Durum",
  evidence: "Kanıt",
  dimension: "Boyut",
  blocking_gap: "Eksik girdi",
  severity: "Önem",
  summary: "Özet",
  value: "Değer",
  axis_id: "Eksen",
  official_provider: "Sağlayıcı",
  product_and_version: "Ürün ve sürüm",
  acquisition_status: "Edinim durumu",
  category: "Kategori",
  display_name: "Ad",
  implementation_status: "Uygulama",
  canonical_unit: "Birim",
  license: "Lisans",
  scientific_limitations: "Bilimsel sınırlar",
  native_resolution: "Özgün çözünürlük",
  uncertainty_note: "Belirsizlik",
  provider: "Sağlayıcı",
  access_status: "Erişim",
  stream_category: "Akış",
  model_status: "Model",
  calibration_status: "Kalibrasyon",
  readiness_status: "Hazırlık",
  forecast_active: "Tahmin etkin",
  official_tsunami_warning: "Resmî uyarı",
  validated_inundation_prediction: "Doğrulanmış su basması tahmini",
  verified_coastal_provinces: "Kıyı illeri",
  verified_interior_provinces: "İç iller",
  admin_provinces_total: "Toplam il",
  coastal_provinces_count: "Kıyı illeri",
  interior_provinces_count: "İç iller",
  total_regional_source_events: "Bölgesel kaynak olaylar",
  verified_unique_tsunami_event_count: "Doğrulanmış tekil olaylar",
  total_regional_runup_observations: "Bölgesel kıyı gözlemleri",
  turkey_runup_observations: "Türkiye kıyı gözlemleri",
  earliest_event_year: "İlk kayıt",
  latest_event_year: "Son kayıt",
  raw_sea_level_m: "Ham seviye (m)",
  predicted_astronomical_tide_m: "Gelgit (m)",
  residual_sea_level_anomaly_m: "Artık anomali (m)",
  quality_flag: "Kalite",
  missing_observation: "Eksik gözlem",
  observed_at_utc: "Ölçüm (UTC)",
  actual_gebco_bathymetry_coverage: "GEBCO kapsamı",
  actual_emodnet_coverage: "EMODnet kapsamı",
  coastal_dem_coverage: "Kıyı DEM kapsamı",
  valid_common_support_coverage: "Geçerli ortak alan",
  scientific_simulation_readiness: "Simülasyon hazırlığı",
  national_architectural_coverage: "Ulusal altyapı kapsamı",
};
export function label(k: string, t: Translate) {
  const en = k
    .replace(/_json$/, "")
    .replaceAll("_", " ")
    .replace(/^./, (a) => a.toUpperCase());
  return t(labels[k] ?? en, en);
}
export function value(v: unknown, k: string, t: Translate): React.ReactNode {
  if (v == null)
    return (
      <span className="met-null" title={t("Değer yok", "Unavailable")}>
        — NULL
      </span>
    );
  if (object(v)) return <Fields row={v} t={t} />;
  if (Array.isArray(v))
    return (
      <ul className="met-values">
        {v.map((x, i) => (
          <li key={i}>{value(x, k, t)}</li>
        ))}
      </ul>
    );
  if (typeof v === "number")
    return /event_year$/.test(k)
      ? year(v)
      : v.toLocaleString(t("tr", "en"), { maximumSignificantDigits: 12 });
  if (typeof v === "boolean") return v ? t("Evet", "Yes") : t("Hayır", "No");
  return state(v) ? <strong className="met-null">{String(v)}</strong> : String(v);
}
export function Fields({ row, t, keys = Object.keys(row) }: { row: Row; t: Translate; keys?: string[] }) {
  return (
    <dl className="met-fields">
      {keys
        .filter((k) => k !== "geometry" && k in row)
        .map((k) => (
          <div key={k}>
            <dt title={k}>{label(k, t)}</dt>
            <dd>{value(row[k], k, t)}</dd>
          </div>
        ))}
    </dl>
  );
}
