import { useState } from "react";
import { object, year, type Endpoint, type Row, type Observation } from "../../lib/tsunami";
import type { Translate } from "../workspace/strings";
import { Fields, label, value } from "./fields";

function Bars({ pairs, title }: { pairs: [string, unknown][]; title: string }) {
  const scale = Math.max(...pairs.map(([, v]) => (typeof v === "number" ? Math.abs(v) : 0)));
  const signed = pairs.some(([, v]) => typeof v === "number" && v < 0);
  if (!pairs.some(([, v]) => typeof v === "number")) return null;
  return (
    <figure className="met-chart">
      <figcaption>{title}</figcaption>
      {pairs.map(([key, v], i) => (
        <div className="ts-bar" key={i}>
          <span>{key.replaceAll("_", " ")}</span>
          <span>
            {typeof v === "number" && (
              <i
                style={{
                  width: (scale ? Math.abs(v) / scale : 0) * (signed ? 50 : 100) + "%",
                  ...(signed ? { [v < 0 ? "right" : "left"]: "50%" } : { left: 0 }),
                  background: v < 0 ? "var(--magnitude)" : "var(--accent)",
                }}
              />
            )}
          </span>
          <b>{typeof v === "number" ? v.toLocaleString(undefined, { maximumSignificantDigits: 6 }) : "—"}</b>
        </div>
      ))}
    </figure>
  );
}

export function observations(rows: Observation[], key: string) {
  return rows.flatMap((r) => {
    const time = Date.parse(r.observed_at_utc),
      v = r[key];
    return !r.missing_observation && typeof v === "number" && Number.isFinite(time) ? [{ time, v }] : [];
  });
}
function Series({ rows, t }: { rows: Observation[]; t: Translate }) {
  const [key, set] = useState("raw_sea_level_m");
  const points = observations(rows, key);
  const times = points.map((p) => p.time),
    min = Math.min(...times),
    max = Math.max(...times);
  const low = Math.min(0, ...points.map((p) => p.v)),
    high = Math.max(0, ...points.map((p) => p.v));
  const y = (v: number) => 15 + (140 * (high - v)) / (high - low || 1);
  return (
    <figure className="met-chart">
      <select aria-label={t("Bileşen", "Component")} value={key} onChange={(e) => set(e.target.value)}>
        {["raw_sea_level_m", "predicted_astronomical_tide_m", "residual_sea_level_anomaly_m"].map((k) => (
          <option key={k} value={k}>
            {label(k, t)}
          </option>
        ))}
      </select>
      {points.length ? (
        <>
          <svg viewBox="0 0 420 180" role="img" aria-label={label(key, t)}>
            <path d={"M60 " + y(0) + " H410"} stroke="var(--sub)" />
            <text x="0" y="15">
              {high}
            </text>
            <text x="0" y="155">
              {low}
            </text>
            {points.map(({ time, v }, i) => (
              <circle
                key={i}
                cx={60 + (345 * (time - min)) / (max - min || 1)}
                cy={y(v)}
                r="2.6"
                fill="var(--accent)"
              >
                <title>
                  {new Date(time).toISOString()} · {v} m
                </title>
              </circle>
            ))}
          </svg>
          <figcaption>
            {new Date(min).toISOString()} — {new Date(max).toISOString()}
          </figcaption>
        </>
      ) : (
        t("Geçerli ölçüm yok", "No valid samples")
      )}
    </figure>
  );
}
const classLabels: Record<string, string> = {
  INVALID_EVENT: "Geçersiz",
  PROBABLE_CANDIDATE: "Muhtemel",
  QUESTIONABLE_EVENT: "Şüpheli",
  UNVERIFIED_SOURCE_RECORD: "Doğrulanmamış",
  VERIFIED_HISTORICAL_EVENT: "Doğrulanmış tarihsel olay",
  VERIFIED_INSTRUMENTAL_EVENT: "Aletsel doğrulama",
  FIELD_SURVEY_SUPPORTED_EVENT: "Saha çalışması destekli",
};
const validation = [
  "Yazılım doğrulaması",
  "Sayısal referans testi",
  "Tarihsel simülasyon",
  "Bağımsız gözlem",
  "Dalga tırmanması",
  "Su basması",
  "Varış zamanı",
  "Kalibrasyon hazırlığı",
  "İleriye dönük doğrulama",
];
const gates: Record<string, string> = {
  verified_vertical_datum_transformation: "Doğrulanmış dikey datum dönüşümü",
  bare_earth_coastal_lidar_dtm: "Çıplak zemin kıyı DTM’si",
  high_resolution_nearshore_harbor_bathymetry: "Yüksek çözünürlüklü liman batimetrisi",
  nonlinear_wetting_drying_solver: "Doğrusal olmayan ıslanma ve kuruma çözücüsü",
};
export function Charts({
  endpoint,
  rows,
  row,
  t,
}: {
  endpoint: Endpoint;
  rows: Row[];
  row: Row;
  t: Translate;
}) {
  switch (endpoint) {
    case "history/atlas-summary": {
      const s = row.summary_json;
      return (
        <>
          <Fields
            row={row}
            keys={[
              "total_regional_source_events",
              "verified_unique_tsunami_event_count",
              "total_regional_runup_observations",
              "turkey_runup_observations",
            ]}
            t={t}
          />
          <h3>
            {value(row.earliest_event_year, "event_year", t)} →{" "}
            {value(row.latest_event_year, "event_year", t)} ·{" "}
            {object(s) ? String(s.bce_event_count ?? "—") : "—"} BCE
          </h3>
          {object(s) && object(s.record_class_counts) && (
            <Bars
              title={t("Kaynak kayıtları · sınıfa göre", "Source records by class")}
              pairs={Object.entries(s.record_class_counts).map(([k, v]) => [t(classLabels[k] ?? k, k), v])}
            />
          )}
        </>
      );
    }
    case "history/events":
      return (
        <>
          {[...new Set(rows.map((r) => r.verification_status))].map((c) => (
            <Bars
              key={String(c)}
              title={String(c)}
              pairs={[
                ...new Set(
                  rows
                    .filter((r) => r.verification_status === c && typeof r.event_year === "number")
                    .map((r) => Number(r.event_year)),
                ),
              ]
                .sort((a, b) => a - b)
                .map((y) => [
                  year(y),
                  rows.filter((r) => r.event_year === y && r.verification_status === c).length,
                ])}
            />
          ))}
        </>
      );
    case "verification/classes":
    case "inundation/readiness":
      return (
        <div className="ts-classes">
          {rows.map((r) => {
            const id = String(r.class_id ?? r.gate_id);
            return (
              <details key={id}>
                <summary>
                  {t(
                    validation[Number(id.split("_")[0]) - 1] ?? gates[id] ?? id,
                    String(r.title ?? id.replaceAll("_", " ")),
                  )}
                  <code>{String(r.status)}</code>
                </summary>
                {String(r.evidence ?? r.detail)}
              </details>
            );
          })}
        </div>
      );
    case "national-coverage":
      return object(row.metrics_json) ? (
        <Bars
          title={String(row.unit_id) + " · %"}
          pairs={Object.entries(row.metrics_json).map(([k, v]) => [
            label(k, t),
            object(v) && typeof v.fraction === "number" && v.denominator !== 0 ? 100 * v.fraction : null,
          ])}
        />
      ) : null;
    case "bathymetry/comparisons":
      return (
        <Bars
          title={t("Uzlaştırılmamış datumlar · RMSE (m)", "Unreconciled datums · RMSE (m)")}
          pairs={rows.map((r) => [String(r.region_id), r.rmse_m])}
        />
      );
    case "source-mechanisms/deformation-runs":
      return (
        <Bars
          title="Okada · max (m)"
          pairs={rows.map((r) => [String(r.scenario_id), r.okada_max_uplift_m])}
        />
      );
    case "exposure/pilots":
      return (
        <Bars
          title={t("WorldPop 2020 · yerleşik nüfus tahmini", "WorldPop 2020 · resident population estimate")}
          pairs={rows.map((r) => [String(r.name_tr), r.population_research_overlay])}
        />
      );
    case "source-mechanisms/seismic":
      return (
        <Fields
          t={t}
          row={row}
          keys={[
            "hypocenter_depth_km",
            "centroid_depth_km",
            "moment_magnitude_mw",
            "nodal_plane_1_json",
            "nodal_plane_2_json",
            "moment_tensor_json",
          ]}
        />
      );
    case "propagation/runs":
      return (
        <Fields
          row={row}
          keys={[
            "model_version",
            "basin",
            "cfl_max",
            "duration_s",
            "dt_s",
            "n_steps",
            "termination_status",
            "vertical_datum",
            "uncertainty_note",
          ]}
          t={t}
        />
      );
    case "sea-level/observations":
      return (
        <Series
          t={t}
          rows={
            rows.filter(
              (r) => r.series_id === row.series_id && r.station_datum === row.station_datum,
            ) as Observation[]
          }
        />
      );
    default:
      return null;
  }
}
