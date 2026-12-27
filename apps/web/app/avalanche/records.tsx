import { Fragment } from "react";
import type { Translate } from "../workspace/strings";
import { object, records, type Row } from "./read";

const labels: Record<string, string> = {
  along_track_distance_m: "Güzergâh boyunca (m)",
  horizontal_start_to_endpoint_distance_m: "Yatay uzaklık (m)",
  vertical_drop_m: "Kot kaybı (m)",
  elevation_m: "Kot (m)",
  local_slope_deg: "Yerel eğim (°)",
  beta_step: "β adımı",
  sample_count: "Örnek sayısı",
  profile_samples_json: "Profil örnekleri",
  event_date: "Tarih",
  location_uncertainty_band: "Konum belirsizliği",
  valid_pixel_fraction: "Geçerli piksel oranı",
  min_elevation_m: "En düşük kot (m)",
  max_elevation_m: "En yüksek kot (m)",
  sensor: "Sensör",
  snow_density_kg_m3: "Yoğunluk (kg/m³)",
  sf_we_24h_mm: "24 saatlik su eşdeğeri (mm)",
  hn_24h_cm: "Yeni kar (cm)",
  window_end_utc: "Pencere sonu (UTC)",
  completeness_status: "Tamlık",
  compound_status: "Bileşik durum",
  candidate_id: "Aday",
  planimetric_area_m2: "İzdüşüm alanı (m²)",
  surface_area_m2: "Yüzey alanı (m²)",
  touches_pilot_aoi_boundary: "Pilot sınırında",
  track_id: "Güzergâh",
  exposure_status: "Maruziyet durumu",
  exposed_road_surface_length_m: "Yüzey yolu (m)",
  exposed_road_tunnel_length_m: "Tünel (m)",
  unique_exposed_infrastructure: "Altyapı",
  unique_exposed_settlements: "Yerleşim",
  scenario_area_km2: "Alan (km²)",
  exposed_unique_buildings_24deg: "Bina (24°)",
  exposed_road_length_m_24deg: "Yol (m, 24°)",
  validation_status: "Doğrulama",
  verified_release_polygon_count: "Doğrulanmış poligon",
  swe_mm: "SWE (mm)",
  province_name: "İl",
  province_code: "İl kodu",
  province_id: "İl",
  geodesic_area_km2: "Alan (km²)",
  region_tr: "Bölge",
  event_year: "Yıl",
  event_month: "Ay",
  event_time_utc: "Olay tarihi (UTC)",
  event_time_precision: "Tarih hassasiyeti",
  geometry_type: "Konum türü",
  location_uncertainty_m: "Konum belirsizliği (m)",
  evidence_status: "Kanıt durumu",
  source_id: "Kaynak",
  reported_date_text: "Bildirilen tarih",
  locality_name: "Yerleşim",
  impact_scope: "Etki kapsamı",
  event_id: "Olay",
  fatalities_count: "Belgelenen can kaybı",
  injuries_count: "Yaralı",
  impact_verified: "Doğrulanmış etki",
  assessment_status: "Değerlendirme",
  mean_slope_deg: "Eğim (°)",
  mean_elevation_m: "Yükselti (m)",
  valid_dem_area_km2: "Geçerli DEM (km²)",
  unassessed_area_km2: "Değerlendirilmemiş (km²)",
  total_area_km2: "Toplam alan (km²)",
  missing_tile_count: "Eksik pafta",
  coverage_fraction: "Kapsam oranı",
  acquired_tile_count: "Edinilen pafta",
  reused_tile_count: "Yeniden kullanılan pafta",
  tile_id: "Pafta",
  source_revision: "Kaynak sürümü",
  source_revision_id: "Kaynak sürümü",
  method_version: "Yöntem sürümü",
  slope_mean_deg: "Ortalama eğim (°)",
  flat_aspect_null_pixels: "Bakısı tanımsız piksel",
  valid_interior_pixels: "Geçerli iç piksel",
  scenario_id: "Senaryo",
  alpha_angle_deg: "Ulaşım açısı (°)",
  deposition_slope_threshold_deg: "Birikim eşiği (°)",
  calibration_status: "Kalibrasyon",
  starting_zone_group: "Başlangıç grubu",
  boundary_censored: "Sınır sansürü",
  pilot_id: "Pilot",
  touches_tile_boundary: "Pafta sınırında",
  track_length_m: "Güzergâh (m)",

  beta_angle_deg: "β açısı (°)",
  unique_exposed_buildings: "Benzersiz bina",
  estimated_resident_population: "Tahmini yerleşik nüfus",
  product_name: "Ürün",
  category: "Kategori",
  official_provider: "Sağlayıcı",
  license_status: "Lisans",
  acquisition_status: "Edinim",
  access_terms: "Erişim koşulları",
  temporal_coverage: "Zamansal kapsam",
  spatial_resolution: "Çözünürlük",
  redistribution_permission: "Dağıtım izni",
  month_number: "Ay",
  ref_1991_2020_swe_mm_mean: "1991–2020 SWE (mm)",
  eval_2021_2025_swe_mm_mean: "2021–2025 SWE (mm)",
  swe_anomaly_pct: "SWE farkı (%)",
  ref_1991_2020_sde_m_mean: "1991–2020 derinlik (m)",
  eval_2021_2025_sde_m_mean: "2021–2025 derinlik (m)",
  observation_date: "Gözlem tarihi",
  snow_covered_area_km2: "Karlı alan (km²)",
  valid_observation_area_km2: "Geçerli alan (km²)",
  cloud_obscured_area_km2: "Bulutlu alan (km²)",
  valid_time_utc: "Geçerlilik (UTC)",
  sf_we_hourly_mm: "Saatlik kar suyu (mm)",
  t2m_c: "Sıcaklık (°C)",
  snow_depth_cm: "Kar derinliği (cm)",
  episode_id: "Dönem",
  count: "Olay sayısı",
  product_id: "Ürün",
  cadence: "Sıklık",
  access_permission: "Erişim",
  spatial_validation_eligible: "Mekânsal uygunluk",
  temporal_validation_eligible: "Zamansal uygunluk",
  runout_validation_eligible: "Yayılım için uygun",
  verified_negative_label_status: "Negatif etiketler",
  status: "Durum",
  source_accessibility: "Kaynak erişimi",
  real_data_acquisition: "Gerçek veri edinimi",
  geographic_support: "Coğrafi destek",
  temporal_support: "Zamansal destek",
  label_readiness: "Etiketler",
  verified_negative_readiness: "Negatif etiketler",
  feature_readiness: "Öznitelikler",
  leakage_readiness: "Veri sızıntısı",
  fit_readiness: "Eğitim",
  validation_readiness: "Doğrulama",
  calibration_readiness: "Kalibrasyon",
  operational_readiness: "Operasyon",
};
function label(key: string, t: Translate) {
  const en = key.replaceAll("_", " ").replace(/^./, (s) => s.toUpperCase());
  return t(labels[key] ?? en, en);
}
const columns: Record<string, string> = {
  profile:
    "along_track_distance_m horizontal_start_to_endpoint_distance_m elevation_m vertical_drop_m local_slope_deg",
  events: "event_date province_code event_time_precision geometry_type location_uncertainty_m source_id",
  "terrain/tiles": "tile_id min_elevation_m max_elevation_m mean_elevation_m valid_pixel_fraction",
  "triggers/snowfall": "pilot_id window_end_utc sf_we_24h_mm hn_24h_cm completeness_status",
  "triggers/snow-storage": "pilot_id valid_time_utc swe_mm snow_depth_cm snow_density_kg_m3",
  "triggers/compound":
    "pilot_id episode_id compound_status compound_research_score_0_1 missing_components_json",
  "susceptibility/validation": "validation_status verified_release_polygon_count roc_auc accuracy f1_score",
  "exposure/scenario-comparison":
    "scenario_id scenario_area_km2 unique_exposed_buildings exposed_road_surface_length_m exposed_road_tunnel_length_m unique_exposed_infrastructure estimated_resident_population",
  "events/sources": "province_name locality_name reported_date_text source_id evidence_status",
  "events/impacts": "event_id impact_scope fatalities_count injuries_count impact_verified",
  "geography/provinces": "province_name province_code geodesic_area_km2 source_revision",
  "geography/coverage": "total_area_km2 valid_dem_area_km2 unassessed_area_km2 missing_tile_count",
  "terrain/province-summaries":
    "province_id assessment_status mean_elevation_m mean_slope_deg unassessed_area_km2",
  "terrain/derivatives": "tile_id slope_mean_deg valid_interior_pixels flat_aspect_null_pixels",
  "snow/climatology":
    "month_number ref_1991_2020_swe_mm_mean eval_2021_2025_swe_mm_mean ref_1991_2020_sde_m_mean eval_2021_2025_sde_m_mean",
  "snow/cover":
    "pilot_id observation_date sensor snow_covered_area_km2 valid_observation_area_km2 cloud_obscured_area_km2",
  "triggers/observations": "valid_time_utc pilot_id sf_we_hourly_mm swe_mm snow_depth_cm t2m_c",
  "susceptibility/release-candidates":
    "candidate_id scenario_id tile_id touches_tile_boundary mean_slope_deg mean_elevation_m planimetric_area_m2",
  "runout/terrain-profiles": "track_id pilot_id sample_count beta_step",
  "runout/tracks":
    "pilot_id track_id starting_zone_group boundary_censored track_length_m vertical_drop_m beta_angle_deg",
  "runout/scenarios": "scenario_id alpha_angle_deg deposition_slope_threshold_deg calibration_status",
  "verification/label-readiness":
    "event_year province_code geometry_type spatial_validation_eligible temporal_validation_eligible runout_validation_eligible",
  "verification/prospective-capture-readiness": "category cadence access_permission status",
  sources: "product_name category license_status acquisition_status",
  "exposure/province-summaries":
    "province_name exposure_status exposed_unique_buildings_24deg exposed_road_length_m_24deg",
};
export function value(v: unknown, t: Translate): React.ReactNode {
  if (v == null || v === "")
    return <span title={t("Veri eksik veya hesaplanmadı", "Missing or not computed")}>—</span>;
  if (typeof v === "boolean") return v ? t("Evet", "Yes") : t("Hayır", "No");
  if (typeof v === "number") return v.toLocaleString(t("tr", "en"), { maximumSignificantDigits: 8 });
  if (object(v)) return <Fields row={v} t={t} />;
  if (Array.isArray(v))
    return v.length ? (
      <ul className="met-values">
        {v.map((x, i) => (
          <li key={i}>{value(x, t)}</li>
        ))}
      </ul>
    ) : (
      "—"
    );
  if (v === "DATA_INSUFFICIENT_UNASSESSED")
    return t("Değerlendirilmedi · Yetersiz destek", "Unassessed · Insufficient support");
  if (v === "QUERY_SUCCESS_NO_MAPPED_ASSETS")
    return t("OSM kaydı yok. Yapı yokluğu kanıtlanmadı.", "No OSM records. Assets may still exist.");
  if (v === "BOUNDARY_CENSORED")
    return t("Sınır sansürlü · Duyarlılık analizi", "Boundary censored · Sensitivity analysis");
  return String(v);
}
export function Fields({ row, t }: { row: Row; t: Translate }) {
  return (
    <dl className="met-fields">
      {Object.entries(row).map(([k, v]) => (
        <div key={k}>
          <dt>{label(k, t)}</dt>
          <dd>{k === "event_year" && typeof v === "number" ? String(v) : value(v, t)}</dd>
        </div>
      ))}
    </dl>
  );
}
type Props = { endpoint: string; rows: Row[]; t: Translate };
function Table({ endpoint, rows, t }: Props) {
  const keys =
    columns[endpoint]?.split(" ") ??
    Object.keys(rows[0] ?? {})
      .filter(
        (k) =>
          !k.endsWith("_json") &&
          !k.endsWith("_sha256") &&
          !["source_revision_id", "method_version"].includes(k),
      )
      .slice(0, 6);
  return (
    <div className="met-table-scroll" tabIndex={0}>
      <table>
        <thead>
          <tr>
            <th>{t("Ayrıntı", "Details")}</th>
            {keys.map((k) => (
              <th scope="col" key={k}>
                {label(k, t)}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <Fragment key={i}>
              <tr>
                <td>
                  <details name={endpoint}>
                    <summary>{t("İncele", "Inspect")}</summary>
                    <Fields row={row} t={t} />
                  </details>
                </td>
                {keys.map((k) => (
                  <td key={k}>
                    {k === "event_year" && typeof row[k] === "number" ? String(row[k]) : value(row[k], t)}
                  </td>
                ))}
              </tr>
            </Fragment>
          ))}
        </tbody>
      </table>
    </div>
  );
}
export function Records(props: Props) {
  const { endpoint, rows, t } = props;
  if (endpoint === "runout/terrain-profiles")
    return (
      <>
        {rows.map((profile, i) => {
          const samples = records(profile.profile_samples_json);
          return (
            <details key={i}>
              <summary>
                {String(profile.track_id)} · {String(profile.pilot_id)} · {label("beta_step", t)}{" "}
                {value(profile.beta_step, t)}
              </summary>
              {samples.length ? (
                <Table rows={samples} t={t} endpoint="profile" />
              ) : (
                <Fields row={profile} t={t} />
              )}
            </details>
          );
        })}
      </>
    );
  if (endpoint === "verification/overview") {
    const names: Record<string, string> = {
      POTENTIAL_RELEASE_AREA_MODEL: "PRA",
      METEOROLOGICAL_TRIGGER_RESEARCH_ENGINE: t("Tetikleyici", "Trigger"),
      SNOWPACK_AND_SNOW_COVER_INDICATORS: t("Kar", "Snow"),
      GEOMETRIC_RUNOUT_RESEARCH_MODEL: t("Yayılım", "Runout"),
      SPATIAL_EXPOSURE_ENGINE: t("Maruziyet", "Exposure"),
      FUTURE_PROBABILISTIC_AVALANCHE_FORECAST_MODEL: t("Olasılıksal tahmin", "Probabilistic forecast"),
    };
    const dims = object(rows[0]?.dimensions) ? Object.keys(rows[0].dimensions) : [];
    return (
      <>
        <div className="met-table-scroll" tabIndex={0}>
          <table>
            <thead>
              <tr>
                <th>{t("Boyut", "Dimension")}</th>
                {rows.map((r) => (
                  <th key={String(r.product_id)}>{names[String(r.product_id)] ?? String(r.product_id)}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {dims.map((k) => (
                <tr key={k}>
                  <th scope="row">{label(k, t)}</th>
                  {rows.map((r) => (
                    <td key={String(r.product_id)}>
                      {value(
                        object(r.dimensions) && typeof r.dimensions[k] === "string"
                          ? String(r.dimensions[k]).replaceAll("_", " ").toLowerCase()
                          : null,
                        t,
                      )}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {rows.map((r) => (
          <details key={String(r.product_id)}>
            <summary>{String(r.product_id)}</summary>
            <Fields row={r} t={t} />
          </details>
        ))}
      </>
    );
  }
  const group =
    endpoint === "events"
      ? "evidence_status"
      : rows.some((r) => "starting_zone_group" in r)
        ? "starting_zone_group"
        : rows.some((r) => "touches_pilot_aoi_boundary" in r)
          ? "touches_pilot_aoi_boundary"
          : rows.some((r) => "touches_tile_boundary" in r)
            ? "touches_tile_boundary"
            : "";
  if (group)
    return (
      <>
        {Array.from(new Set(rows.map((r) => r[group]))).map((v) => (
          <section key={String(v)}>
            <h3>
              {label(group, t)} · {value(v, t)}
            </h3>
            <Table {...props} rows={rows.filter((r) => r[group] === v)} />
          </section>
        ))}
      </>
    );
  return <Table {...props} />;
}
export function getRows(data: Row, endpoint: string): Row[] {
  if (endpoint === "verification/data-quality" || endpoint === "events/data-quality") {
    return [
      Object.fromEntries(
        Object.entries(data).filter(
          ([k]) => !["database_status", "persisted_record_count", "immutable_statuses"].includes(k),
        ),
      ),
    ];
  }
  const list =
    data.items ??
    data.by_year ??
    data.streams ??
    data.model_readiness_matrix ??
    data.baselines ??
    data.methods ??
    data.scenarios;
  const rows = records(list);
  if (endpoint === "events")
    return rows.map((r) => ({
      ...r,
      event_date:
        r.event_time_utc ??
        (r.event_year == null
          ? r.event_season_label
          : [r.event_year, r.event_month].filter((x) => x != null).join(" / ")),
    }));
  if (endpoint === "verification/prospective-capture-readiness")
    return rows.map((r) => ({ ...r, status: "CONTRACT_ONLY_NOT_ACTIVE" }));
  if (endpoint === "exposure/infrastructure")
    return rows.map(({ infra_category, scenario_id, pilot_id, intersection_type }) => ({
      infra_category,
      scenario_id,
      pilot_id,
      intersection_type,
    }));
  return rows;
}
export function Chart({ endpoint, rows, t }: Props) {
  const series: Record<string, string[]> = {
    "events/temporal-distribution": ["event_year", "count"],
    "snow/climatology": ["month_number", "ref_1991_2020_swe_mm_mean", "eval_2021_2025_swe_mm_mean"],
    "triggers/observations": ["valid_time_utc", "swe_mm"],
    "terrain/derivatives": ["tile_id", "slope_mean_deg"],
    "snow/cover": ["observation_date", "snow_covered_area_km2"],
  };
  const spec = series[endpoint];
  if (
    !spec ||
    rows.length < 2 ||
    new Set(rows.map((r) => r.pilot_id)).size > 1 ||
    new Set(rows.map((r) => r.grid_cell_id)).size > 1
  )
    return null;
  const [x, ...fields] = spec;
  const vals = rows.flatMap((r) => fields.map((f) => r[f])).filter((v): v is number => typeof v === "number");
  if (!vals.length || Math.min(...vals) < 0) return null;
  const max = Math.max(...vals);
  return (
    <figure className="met-chart" aria-hidden="true">
      <figcaption>
        {fields.map((f, i) => (
          <span key={f} style={{ color: i ? "var(--limited)" : "var(--accent)" }}>
            ● {label(f, t)}{" "}
          </span>
        ))}{" "}
        · {label(x, t)} · n={rows.length}
      </figcaption>
      <svg viewBox="0 0 560 188">
        <path className="met-chart-axis" d="M48 15V158H550" />
        <text x="2" y="158">
          0
        </text>
        <text x="2" y="18">
          {max.toFixed(1)}
        </text>
        {rows.map((row, i) => {
          const width = 496 / rows.length;
          return (
            <g key={i} transform={"translate(" + (50 + i * width) + ",0)"}>
              {fields.map((f, j) => {
                const v = row[f];
                if (typeof v !== "number") return null;
                const h = max ? (v / max) * 138 : 0;
                return (
                  <rect
                    key={f}
                    x={width * (0.1 + j * 0.4)}
                    y={158 - h}
                    width={width * 0.38}
                    height={h}
                    fill={j ? "var(--limited)" : "var(--accent)"}
                  />
                );
              })}
              {((rows.length <= 12 && String(row[x]).length < 6) || i % 5 === 0) && (
                <text x={width / 2} y="177" textAnchor="middle">
                  {String(row[x] ?? "—").replace(/^.*T(\d\d:\d\d).*$/, "$1")}
                </text>
              )}
            </g>
          );
        })}
      </svg>
    </figure>
  );
}
