"use client";

import { useState } from "react";
import { numberValue, type Endpoint, type Row } from "../../lib/meteorology";
import type { Translate } from "../workspace/strings";

interface Plot {
  x: string; y: string; tr: string; en: string; group: string[];
  mode?: "bars" | "fraction" | "time" | "fan"; unit?: string;
}
const plots: Partial<Record<Endpoint, Plot>> = {
  "stations/{station_id}/observations": { x: "observation_time_utc", y: "value", tr: "Gözlem zaman serisi", en: "Observation time series", group: ["station_uid", "variable_id", "unit", "source_dataset_id"], mode: "time" },
  "verification/pairs": { x: "observation_value", y: "forecast_value", tr: "Tahmin–gözlem saçılımı", en: "Forecast–observation scatter", group: ["study_id", "model_id", "variable_id", "unit", "forecast_lead_hours", "observation_source_id"], },
  "verification/reliability": { x: "mean_forecast_prob", y: "observed_frequency", tr: "Güvenilirlik diyagramı", en: "Reliability diagram", group: ["study_id", "brier_id"], mode: "fraction", unit: "0–1" },
  "verification/rank-histogram": { x: "rank", y: "count", tr: "Talagrand sıra histogramı", en: "Talagrand rank histogram", group: ["rank_hist_id", "study_id", "variable_id", "lead_hours", "sample_count", "member_count", "tie_handling_method"], mode: "bars" },
  "verification/spread-skill": { x: "rms_ensemble_spread", y: "rmse_of_ensemble_mean", tr: "Yayılım ve beceri", en: "Spread and skill", group: ["study_id", "variable_id", "member_count"] },
  "forecasts/ensemble/statistics": { x: "lead_hours", y: "p50", tr: "Ensemble quantile bantları", en: "Ensemble quantile bands", group: ["forecast_run_id", "variable_id", "units", "completeness_status", "quantile_estimator", "valid_member_count"], mode: "fan" },
  "convection/profiles/{profile_id}": { x: "u_wind_ms", y: "v_wind_ms", tr: "Hodograf · U/V noktaları", en: "Hodograph · U/V points", group: ["profile_id", "valid_time_utc"], unit: "m/s" },
};

function axis(value: unknown, time: boolean) {
  if (time && typeof value === "string") {
    const parsed = Date.parse(value);
    return Number.isFinite(parsed) ? parsed : null;
  }
  return numberValue(value);
}

export function Diagnostics({ endpoint, rows, t }: { endpoint: Endpoint; rows: Row[]; t: Translate }) {
  const [selected, choose] = useState<string>();
  const plot = plots[endpoint];
  if (!plot || !rows.length) return null;
  const groups = new Map<string, Row[]>();
  for (const row of rows) {
    if (row.is_synthetic === true || (endpoint === "verification/pairs" && row.match_eligible !== true) || row.below_ground_excluded === true) continue;
    const key = plot.group.map((field) => String(row[field] ?? "NULL")).join(" · ");
    const group = groups.get(key) ?? [];
    group.push(row);
    groups.set(key, group);
  }
  const key = selected && groups.has(selected) ? selected : groups.keys().next().value;
  if (key === undefined) return null;
  const group = groups.get(key)!;
  const input: Row[] = plot.mode === "bars" ? group.flatMap((row) =>
    Array.isArray(row.bin_counts_json) ? row.bin_counts_json.map((count: unknown, rank: number) => ({ ...row, rank, count })) : []) : group;
  const time = plot.mode === "time";
  const points = input.flatMap((row) => {
    const x = axis(row[plot.x], time);
    const y = numberValue(row[plot.y]);
    return x === null || y === null ? [] : [{ x, y, row }];
  }).sort((a, b) => a.x - b.x);
  const fans = plot.mode === "fan" ? points.flatMap((point) => {
    const lo = numberValue(point.row.p10), hi = numberValue(point.row.p90);
    return lo !== null && hi !== null && lo <= point.y && point.y <= hi ? [{ ...point, lo, hi }] : [];
  }) : [];
  const title = t(plot.tr, plot.en);
  const coordinates = endpoint === "verification/pairs"
    ? t("X: Gözlem · Y: Tahmin", "X: Observation · Y: Forecast")
    : "X: " + fieldName(plot.x) + " · Y: " + fieldName(plot.y);
  const unit = plot.unit ?? group[0].unit ?? group[0].units ?? t("Birim bildirilmedi", "Unit unspecified");
  const samples = group.flatMap((row) => numberValue(row.sample_count) ?? []);
  const intervals = group.flatMap((row) => typeof row.valid_time_utc === "string" ? [row.valid_time_utc] : []).sort();
  const xText = (x: number) => time ? new Date(x).toISOString() : x.toLocaleString(t("tr-TR", "en-GB"), { maximumFractionDigits: 4 });
  const yText = (y: number) => y.toLocaleString(t("tr-TR", "en-GB"), { maximumFractionDigits: 4 });
  const seriesInterval = points.map((point) => numberValue(point.row.interval_hours));
  const consecutive = (index: number) => {
    const prior = points[index - 1], current = points[index];
    const interval = seriesInterval[index];
    return time && prior && interval !== null && interval === seriesInterval[index - 1] && current.x - prior.x === interval * 3600000;
  };
  const xMin = plot.mode === "fraction" ? 0 : Math.min(...points.map((p) => p.x));
  const xMax = plot.mode === "fraction" ? 1 : Math.max(...points.map((p) => p.x));
  const yMin = plot.mode === "fraction" || plot.mode === "bars" ? 0 : Math.min(...points.map((p) => p.y), ...fans.map((p) => p.lo));
  const yMax = plot.mode === "fraction" ? 1 : Math.max(...points.map((p) => p.y), ...fans.map((p) => p.hi));
  const sx = (value: number) => xMin === xMax ? 320 : 55 + 530 * (value - xMin) / (xMax - xMin);
  const sy = (value: number) => yMin === yMax ? 121 : 218 - 194 * (value - yMin) / (yMax - yMin);
  return <figure className="met-chart">
    <figcaption><strong>{title}</strong><p>{coordinates} · {String(unit)}</p><p>{key}</p>
      <p>{t("Çizilen nokta", "Plotted points")} {points.length} / {input.length}
        {samples.length > 0 && ` · ${t("API örneklemi", "API sample")} ${Math.min(...samples)}–${Math.max(...samples)}`}
        {intervals.length > 0 && ` · ${intervals[0]} → ${intervals.at(-1)}`}</p>
    </figcaption>
    {groups.size > 1 && <label className="met-series">{t("Seri", "Series")}<select value={key} onChange={(event) => choose(event.target.value)}>
      {[...groups.keys()].map((value) => <option key={value}>{value}</option>)}</select></label>}
    {points.length ? <>
      <svg viewBox="0 0 640 246" role="img" aria-label={title + " · " + fieldName(plot.x) + " / " + fieldName(plot.y)}>
        <path className="met-chart-axis" d="M55 24V218H585"/>
        {plot.mode === "fraction" && <path className="met-chart-axis" strokeDasharray="5 4" d="M55 218L585 24"/>}
        <text x="49" y="29" textAnchor="end">{yText(yMax)}</text><text x="49" y="218" textAnchor="end">{yText(yMin)}</text>
        <text x="55" y="239">{xText(xMin)}</text><text x="585" y="239" textAnchor="end">{xText(xMax)}</text>
        {fans.map((p, index) => <path key={index} className="met-quantile" d={`M${sx(p.x)} ${sy(p.lo)}V${sy(p.hi)}`}/>)}
        {points.map((p, index) => plot.mode === "bars"
          ? <rect key={index} className="met-dot" x={sx(p.x) - 4} y={sy(p.y)} width="8" height={218 - sy(p.y)}/>
          : <g key={index}>{consecutive(index) && <line className="met-chart-line" x1={sx(points[index - 1].x)} y1={sy(points[index - 1].y)} x2={sx(p.x)} y2={sy(p.y)}/>}
            <circle className="met-dot" cx={sx(p.x)} cy={sy(p.y)} r="4"><title>{xText(p.x)} · {yText(p.y)}</title></circle></g>)}
      </svg>
      <details><summary>{t("Grafik değerleri", "Chart values")}</summary>
        <div className="met-table-scroll" role="region" aria-label={title} tabIndex={0}><table>
          <thead><tr><th scope="col">{fieldName(plot.x)}</th><th scope="col">{fieldName(plot.y)}</th></tr></thead>
          <tbody>{input.map((row, index) => {
            const x = axis(row[plot.x], time), y = numberValue(row[plot.y]);
            return <tr key={index}><td>{x === null ? "NULL" : xText(x)}</td><td>{y === null ? "NULL" : yText(y)}</td></tr>;
          })}</tbody>
        </table></div>
      </details>
    </> : <p>{t("Bu seri için çizilebilir değer yok.", "This series has no plottable values.")}</p>}
  </figure>;
}
const fieldName = (name: string) => name.replaceAll("_", " ");
