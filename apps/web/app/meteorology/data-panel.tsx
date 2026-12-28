"use client";

import { useId, useState, type ReactNode } from "react";
import { operation, records, type Endpoint, type Row } from "../../lib/meteorology";
import type { Query } from "../workspace/catalog";
import type { Translate } from "../workspace/strings";
import { Diagnostics } from "./diagnostics";
import { useMeteorology, type ReadResult } from "./read";

const labels: Record<string, [string, string]> = {
  source_dataset_id: ["Kaynak", "Source"], source_revision: ["Kaynak revizyonu", "Source revision"],
  station_uid: ["İstasyon kimliği", "Station ID"], station_name: ["İstasyon", "Station"],
  provider_station_id: ["Sağlayıcı kimliği", "Provider ID"], variable_id: ["Değişken", "Variable"],
  start: ["Başlangıç (UTC)", "Start (UTC)"], end: ["Bitiş (UTC)", "End (UTC)"],
  province_id: ["İl", "Province"], study_id: ["Çalışma kimliği", "Study ID"],
  entity_id: ["İstasyon / birim kimliği", "Station / entity ID"], definition_id: ["Yöntem", "Method"],
  quality_status: ["QC durumu", "QC status"], database_status: ["Veritabanı durumu", "Database status"],
  observation_time_utc: ["Gözlem zamanı (UTC)", "Observation time (UTC)"], value: ["Değer", "Value"],
  unit: ["Birim", "Unit"], sample_count: ["Örneklem", "Sample count"], lead_hours: ["Vade (saat)", "Lead time (hours)"],
  threshold: ["Eşik", "Threshold"], valid_time_utc: ["Geçerlilik (UTC)", "Valid time (UTC)"],
};
export const fieldLabel = (key: string, t: Translate) => labels[key] ? t(...labels[key]) : key.replaceAll("_", " ");

function Value({ value, t }: { value: unknown; t: Translate }) {
  if (value === null || value === undefined) return <span className="met-null" title={t("Ölçüm veya sonuç eksik", "Measurement or result missing")}>NULL</span>;
  if (Array.isArray(value)) return value.length
    ? <ul className="met-values">{value.map((item, index) => <li key={index}><Value value={item} t={t}/></li>)}</ul>
    : <span>{t("Kayıt yok", "No records")}</span>;
  if (typeof value === "object") return <Details data={value as Row} t={t}/>;
  return <>{typeof value === "boolean" ? String(value) : typeof value === "number" ? value.toLocaleString(t("tr-TR", "en-GB"), { maximumSignificantDigits: 10 }) : String(value)}</>;
}
export function Details({ data, t }: { data: Row; t: Translate }) {
  return <dl className="met-fields">{Object.entries(data).map(([key, value]) =>
    <div key={key}><dt>{fieldLabel(key, t)}</dt><dd><Value value={value} t={t}/></dd></div>)}</dl>;
}

const rowPriority = /(^station_name$|^name|provider|^variable_id$|^definition_id$|^valid_time_utc$|^observation_time_utc$|^start_date$|^end_date$|^source_dataset_id$|^value$|^unit$|^lead_hours$|^sample_count$|^quality_status$|^status$|^mae|^rmse|^bias|^crps|^brier)/;
export function Records({ rows, t, action }: { rows: Row[]; t: Translate; action?: (row: Row) => ReactNode }) {
  if (!rows.length) return null;
  const keys = [...new Set(rows.flatMap((row) => Object.keys(row)))];
  const columns = [...keys.filter((key) => rowPriority.test(key)), ...keys.filter((key) => !rowPriority.test(key))].slice(0, 7);
  return <div className="met-table-scroll" role="region" aria-label={t("Araştırma kayıtları", "Research records")} tabIndex={0}>
    <table><thead><tr>{columns.map((key) => <th key={key} scope="col">{fieldLabel(key, t)}</th>)}<th scope="col">{t("Ayrıntı", "Details")}</th></tr></thead>
      <tbody>{rows.map((row, index) => <tr key={index}>{columns.map((key) =>
        <td key={key}>{row[key] && typeof row[key] === "object" ? "…" : <Value value={row[key]} t={t}/>}</td>)}
        <td>{action?.(row)}<details><summary>{t("Alanlar", "Fields")}</summary><Details data={row} t={t}/></details></td></tr>)}</tbody></table>
  </div>;
}

export function DataState({ read, t, children }: { read: ReadResult; t: Translate; children: (data: Row) => ReactNode }) {
  const { remote } = read;
  if (remote.state === "loading") return <div className="met-message" role="status">{t("Araştırma verileri yükleniyor…", "Loading research data…")}</div>;
  if (remote.state === "error") return <div className="met-message" role="status">
    <strong>{remote.code === 503 ? "503 · UNAVAILABLE" : `${remote.code} · ${t("Sorgu hatası", "Query error")}`}</strong>
    <p>{remote.code === 503 ? t("Araştırma API’si veya veritabanı erişilemiyor.", "The research API or database is unavailable.") : t("İstek tamamlanamadı.", "The request could not be completed.")}</p>
    <button onClick={read.retry}>{t("Yeniden dene", "Retry")}</button>
  </div>;
  if (remote.state !== "ready") return null;
  if (remote.data.database_status === "CONNECTED_EMPTY") return <div className="met-message" role="status">
    <strong>CONNECTED_EMPTY</strong><p>{t("Bu sorgu için kayıt bulunamadı.", "No records matched this query.")}</p>
    <details><summary>{t("Kapsam alanları", "Coverage fields")}</summary><Details data={remote.data} t={t}/></details>
  </div>;
  return children(remote.data);
}
export function Pager({ data, offset, change, t, limit = 24 }: {
  data: Row; offset: number; change: (offset: number) => void; t: Translate; limit?: number;
}) {
  const next = typeof data.next_offset === "number" ? data.next_offset :
    typeof data.total_count === "number" && offset + limit < data.total_count ? offset + limit : null;
  return typeof data.total_count === "number" ? <div className="met-pager">
    <span>{t("Toplam kayıt", "Total records")} <b>{data.total_count.toLocaleString(t("tr-TR", "en-GB"))}</b></span>
    <button disabled={!offset} onClick={() => change(Math.max(0, offset - limit))}>{t("Önceki", "Previous")}</button>
    <button disabled={next === null || next > 50000} onClick={() => { if (next !== null) change(next); }}>{t("Sonraki", "Next")}</button>
  </div> : null;
}

const pageQueries = new Set(["offset", "limit", "include_synthetic", "bbox"]);
const detailPaths: Partial<Record<Endpoint, readonly [Endpoint, string]>> = {
  "temperature/heatwaves": ["temperature/episodes/{episode_id}", "episode_id"],
  "temperature/cold-waves": ["temperature/episodes/{episode_id}", "episode_id"],
  "temperature/compound-heat": ["temperature/episodes/{episode_id}", "episode_id"],
  "convection/instability": ["convection/profiles/{profile_id}", "profile_id"],
  "convection/cases": ["convection/cases/{case_id}", "case_id"],
  "verification/studies": ["verification/studies/{study_id}", "study_id"],
  "forecasts/runs": ["forecasts/runs/{run_id}", "forecast_run_id"],
  "climatology/assets": ["climatology/assets/{asset_id}", "asset_id"],
  events: ["events/{event_id}/sources", "event_id"],
};

function Contingency({ rows, t }: { rows: Row[]; t: Translate }) {
  const [index, choose] = useState(0);
  const row = rows[index] ?? rows[0];
  if (!row) return null;
  return <div className="met-chart">
    <label className="met-series">{t("Eşik ve çalışma", "Threshold and study")}
      <select value={String(index)} onChange={(event) => choose(Number(event.target.value))}>
        {rows.map((item, offset) => <option key={String(item.cat_id ?? offset)} value={offset}>
          {String(item.variable_id ?? "NULL")} ? {String(item.operator ?? "NULL")} {String(item.threshold_value ?? "NULL")} {String(item.unit ?? "")} ? {String(item.study_id ?? "NULL")}
        </option>)}
      </select>
    </label>
    <table>
      <caption>{t("2×2 eşleşme tablosu", "2×2 contingency table")} ? n = {String(row.total_pairs ?? "NULL")}</caption>
      <thead><tr><td/><th scope="col">{t("Gözlem: koşul sağlandı", "Observed event")}</th><th scope="col">{t("Gözlem: koşul dışı", "Observed non-event")}</th></tr></thead>
      <tbody>
        <tr><th scope="row">{t("Tahmin: koşul sağlandı", "Forecast event")}</th><td><Value value={row.hits} t={t}/></td><td><Value value={row.false_alarms} t={t}/></td></tr>
        <tr><th scope="row">{t("Tahmin: koşul dışı", "Forecast non-event")}</th><td><Value value={row.misses} t={t}/></td><td><Value value={row.correct_negatives} t={t}/></td></tr>
      </tbody>
    </table>
  </div>;
}

export function DataPanel({ endpoint, title, t, selection, initialQuery = {} }: {
  endpoint: Endpoint; title: string; t: Translate; selection?: string; initialQuery?: Query;
}) {
  const [query, setQuery] = useState<Query>(initialQuery);
  const [offset, setOffset] = useState(0);
  const [detail, setDetail] = useState<string>();
  const heading = useId();
  const { query: params } = operation(endpoint);
  const read = useMeteorology(endpoint, { ...query, ...(params.limit ? { limit: 24, offset } : {}) }, selection);
  const detailConfig = detailPaths[endpoint];
  const detailRead = useMeteorology(detailConfig?.[0] ?? endpoint, {}, detail, Boolean(detail && detailConfig));
  const filters = Object.entries(params).filter(([key]) => !pageQueries.has(key));
  return <section className="met-card" aria-labelledby={heading}>
    <div className="met-card-head"><div><h2 id={heading}>{title}</h2><code>/{endpoint}</code></div></div>
    {filters.length > 0 && <form className="met-controls" onSubmit={(event) => {
      event.preventDefault();
      const data = new FormData(event.currentTarget);
      const filters: Query = {};
      for (const [key, schema] of Object.entries(params)) {
        const value = data.get(key);
        const type = schema.anyOf?.[0] ?? schema;
        if (typeof value === "string" && value.trim()) filters[key] = type.format === "date-time" ? value + "Z" : value.trim();
      }
      setQuery(filters);
      setOffset(0);
      setDetail(undefined);
    }}>
      {filters.map(([key, schema]) => {
        const param = schema.anyOf?.[0] ?? schema;
        return <label key={key}>{fieldLabel(key, t)}
          {param.enum || param.type === "boolean" ? <select name={key} defaultValue={query[key]}>
            <option value="">{t("Tümü", "All")}</option>{(param.enum ?? ["true", "false"]).map((item) => <option key={item}>{item}</option>)}
          </select> : <input name={key} defaultValue={query[key]} maxLength={param.maxLength ?? 150}
            type={param.format === "date-time" ? "datetime-local" : param.format === "date" ? "date" : param.type === "integer" || param.type === "number" ? "number" : "text"}
            min={param.minimum} max={param.maximum} step={param.type === "number" ? "any" : undefined}/>}
        </label>;
      })}
      <button type="submit">{t("Filtrele", "Apply filters")}</button>
    </form>}
    {detailConfig && detail && <div className="met-detail">
      <div className="met-pager"><b>{t("Kayıt ayrıntısı", "Record details")}</b><button onClick={() => setDetail(undefined)}>{t("Kapat", "Close")}</button></div>
      <DataState read={detailRead} t={t}>{(data) => <><Diagnostics endpoint={detailConfig[0]} rows={records(data.items)} t={t}/>{Array.isArray(data.items) ? <Records rows={records(data.items)} t={t}/> : <Details data={data} t={t}/>}</>}</DataState>
    </div>}
    <DataState read={read} t={t}>{(data) => {
      if (!Array.isArray(data.items)) {
        if (endpoint === "geography/overview") return <>
          <div className="met-kpis">
            <div><span>{t("İl referans coğrafyası", "Province reference geography")}</span><strong><Value value={data.province_count} t={t}/></strong></div>
            <div><span>{t("Ülke", "Country")}</span><strong><Value value={data.country_iso3} t={t}/></strong></div>
          </div>
          <details open><summary>{t("Coğrafi kapsam ve grid adayları", "Geographic extent and candidate grids")}</summary><Details data={data} t={t}/></details>
        </>;
        return <Details data={data} t={t}/>;
      }
      const rows = records(data.items);
      return <>
        <Diagnostics endpoint={endpoint} rows={rows} t={t}/>
        {endpoint === "verification/categorical" && <Contingency rows={rows} t={t}/>}
        <Pager data={data} offset={offset} change={(next) => { setOffset(next); setDetail(undefined); }} t={t}/>
        {rows.length === 0 ? <div className="met-message">{t("Bu sayfada kayıt yok.", "This page has no records.")}</div> :
          <Records rows={rows} t={t} action={detailConfig ? (row) => {
            const id = row[detailConfig[1]];
            return typeof id === "string" ? <button onClick={() => setDetail(id)}>{t("İncele", "Inspect")}</button> : null;
          } : undefined}/>}
        {Object.keys(data).some((key) => !["items", "total_count", "limit", "offset", "next_offset", "database_status"].includes(key)) &&
          <details className="met-detail"><summary>{t("Kapsam ve yöntem metadata’sı", "Coverage and method metadata")}</summary>
            <Details data={Object.fromEntries(Object.entries(data).filter(([key]) => key !== "items"))} t={t}/></details>}
      </>;
    }}</DataState>
  </section>;
}
