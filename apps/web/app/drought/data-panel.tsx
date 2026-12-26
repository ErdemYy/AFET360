"use client";

import { useId, useState, type ReactNode } from "react";
import { operation, records, type Endpoint, type Row } from "../../lib/drought";
import type { Query } from "../workspace/catalog";
import type { Translate } from "../workspace/strings";
import { Charts } from "./charts";
import { useDrought, type ReadResult } from "./read";

const labels: Record<string, [string, string]> = {
  window_months: ["Pencere (ay)", "Window (months)"], ym: ["Ay", "Month"],
  start_ym: ["İlk ay", "First month"], end_ym: ["Son ay", "Last month"],
  entity_id: ["Alan kimliği", "Entity ID"], entity_type: ["Alan türü", "Entity type"],
  entity_name: ["Alan adı", "Entity name"], region_id: ["Bölge", "Region"],
  layer_id: ["Katman", "Layer"], baseline_id: ["Referans kimliği", "Baseline ID"],
  aggregation_approach: ["Toplulaştırma", "Aggregation"], source_id: ["Kaynak", "Source"],
  obs_year: ["Yıl", "Year"], obs_month: ["Ay", "Month"], period_role: ["Dönem", "Period"],
  valid_data_area_km2: ["Geçerli alan (km²)", "Valid area (km²)"],
  total_target_area_km2: ["Hedef alan (km²)", "Target area (km²)"],
  database_status: ["Veritabanı", "Database"], persisted_basin_geometries: ["Kayıtlı havza geometrisi", "Stored basin geometries"],
  persisted_spatial_references: ["Kayıtlı mekânsal referans", "Stored spatial references"],
  severity_class: ["Şiddet", "Severity"], method_id: ["Yöntem", "Method"],
  official_provider: ["Sağlayıcı", "Provider"], category: ["Kategori", "Category"],
  data_class: ["Veri sınıfı", "Data class"], crop_id: ["Ürün", "Crop"],
  revision_tag: ["Sürüm", "Revision"], impact_domain: ["Etki alanı", "Impact domain"],
  official_sygm_geometries_publicly_available: ["Resmî SYGM sınırlarına açık erişim","Public SYGM boundaries"],
  synthetic_basin_polygons_fabricated: ["Sentetik havza üretildi","Synthetic basins generated"],
  persisted_products: ["Kayıtlı ürünler","Stored products"], products: ["Ürünler","Products"],
  layers: ["Katmanlar","Layers"], methods: ["Yöntemler","Methods"], persisted_methods: ["Kayıtlı yöntemler","Stored methods"],
  persisted_layers: ["Kayıtlı katmanlar","Stored layers"], pilot_regions: ["Pilot bölgeler","Pilot regions"],
  source_catalog: ["Kaynak kataloğu","Source catalogue"], registry_catalog: ["Gösterge kataloğu","Indicator catalogue"],
  product_id: ["Ürün kimliği","Product ID"], provider: ["Sağlayıcı","Provider"], spatial_resolution: ["Mekânsal çözünürlük","Spatial resolution"],
  temporal_cadence: ["Zaman adımı","Time step"], name: ["Ad","Name"], status: ["Durum","Status"],
  method_version: ["Yöntem sürümü","Method version"], schema_revision: ["Şema sürümü","Schema revision"],
  source_revision: ["Kaynak sürümü","Source revision"], quality_status: ["Kalite","Quality"],
  indicator_id: ["Gösterge","Indicator"], unit: ["Birim", "Unit"], sample_count: ["Örneklem", "Sample count"], lead_hours: ["Vade (saat)", "Lead time (hours)"],
  threshold: ["Eşik", "Threshold"], valid_time_utc: ["Geçerlilik (UTC)", "Valid time (UTC)"],
};
export const fieldLabel = (key: string, t: Translate) => labels[key] ? t(...labels[key]) : key.replaceAll("_", " ");

function Value({ value, t }: { value: unknown; t: Translate }) {
  if (value === null || value === undefined) return <span className="met-null" title={t("Ölçüm veya sonuç eksik", "Measurement or result missing")}>NULL</span>;
  if (Array.isArray(value)) return value.length
    ? <ul className="met-values">{value.map((item, index) => <li key={index}><Value value={item} t={t}/></li>)}</ul>
    : <span>{t("Kayıt yok", "No records")}</span>;
  if (typeof value === "object") return <Details data={value as Row} t={t}/>;
  if (typeof value === "string" && /_(DRY|WET)$/.test(value)) return <span className="dr-severity" data-level={value}>{value}</span>;
  if (typeof value === "string" && /^(?:[A-Z0-9_]+_)?(CONFIRMED|LEFT_CENSORED|RIGHT_CENSORED|INTERRUPTED_BY_MISSING_DATA|PARTIAL|NOT_AVAILABLE|INSUFFICIENT_INPUTS|AUTH_REQUIRED|REQUEST_NOT_SUBMITTED|(?:PENDING_)?PROVIDER_QUEUE|STALE_DATA|SUPERSEDED.*|MODEL_NOT_TRAINED|NOT_CALIBRATED)$/.test(value))
    return <code className="dr-status">{value}</code>;
  return <>{typeof value === "boolean" ? (value ? t("Evet","Yes") : t("Hayır","No")) : typeof value === "number" ? value.toLocaleString(t("tr-TR", "en-GB"), { maximumSignificantDigits: 10 }) : String(value)}</>;
}
export function Details({ data, t }: { data: Row; t: Translate }) {
  return <dl className="met-fields">{Object.entries(data).map(([key, value]) =>
    <div key={key}><dt>{fieldLabel(key, t)}</dt><dd><Value value={value} t={t}/></dd></div>)}</dl>;
}

const rowPriority = /^(entity_id|entity_name|source_id|region_id|ym|obs_year|obs_month|window_months|severity_class|.*_value|.*_bounded|.*_mean|baseline_or_model_id|split_role|mae|rmse|brier_score|empirical_crps|record_status|quality_status|official_provider|category)$/;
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
    <strong>{remote.code === 503 ? "503 · DB_UNAVAILABLE" : remote.code === 401 || remote.code === 403 ? "AUTH_REQUIRED" : `${remote.code} · ${t("Sorgu hatası", "Query error")}`}</strong>
    <p>{remote.code === 503 ? t("Araştırma API’si veya veritabanı erişilemiyor.", "The research API or database is unavailable.") : t("İstek tamamlanamadı.", "The request could not be completed.")}</p>
    <button onClick={read.retry}>{t("Yeniden dene", "Retry")}</button>
  </div>;
  if (remote.state !== "ready") return null;
  const data = remote.data;
  const empty = data.database_status === "CONNECTED_EMPTY";
  const metadata = empty && (records(data.items).length > 0 || !Array.isArray(data.items) || data.source_catalog || data.registry_catalog);
  return <>
    <div className="dr-source" role="status">
      <code>{data.database_status === "CONNECTED_POPULATED" ? "CONNECTED_WITH_DATA" : String(data.database_status ?? "METADATA_ONLY")}</code>
      {metadata ? <code>METADATA_ONLY</code> : null}
      {data.is_superseded_revision === true && <code>SUPERSEDED_REVISION</code>}
      {empty && <span>{t("Bu sorguda kalıcı ölçüm yok.", "No persisted observations for this query.")}</span>}
    </div>
    {children(data)}
  </>;
}
export function Pager({ data, offset, change, t, limit = 24 }: {
  data: Row; offset: number; change: (offset: number) => void; t: Translate; limit?: number;
}) {
  const next = typeof data.next_offset === "number" ? data.next_offset :
    typeof data.total_count === "number" && offset + limit < data.total_count ? offset + limit : null;
  return typeof data.total_count === "number" ? <div className="met-pager">
    <span>{t("Toplam kayıt", "Total records")} <b>{data.total_count.toLocaleString(t("tr-TR", "en-GB"))}</b></span>
    <button disabled={!offset} onClick={() => change(Math.max(0, offset - limit))}>{t("Önceki", "Previous")}</button>
    <button disabled={next === null || next > Number.MAX_SAFE_INTEGER} onClick={() => { if (next !== null) change(next); }}>{t("Sonraki", "Next")}</button>
  </div> : null;
}

const pageQueries = new Set(["offset", "limit", "include_synthetic", "bbox"]);
const detailPaths: Partial<Record<Endpoint, readonly [Endpoint, string]>> = {
  "meteorological/episodes": ["meteorological/episodes/{episode_id}", "episode_id"],
  "forecasts/runs": ["forecasts/runs/{run_id}", "run_id"],
  "impacts/events": ["impacts/events/{event_id}", "event_id"],
  "geography/basins": ["geography/basins/{basin_id}", "basin_id"],
  assets: ["assets/{asset_id}", "asset_id"],
  indicators: ["indicators/{indicator_id}", "indicator_id"],
};

export function DataPanel({ endpoint, title, t, selection, initialQuery = {} }: {
  endpoint: Endpoint; title: string; t: Translate; selection?: string; initialQuery?: Query;
}) {
  const [query, setQuery] = useState<Query>(initialQuery);
  const [offset, setOffset] = useState(0);
  const [detail, setDetail] = useState<string>();
  const heading = useId();
  const { query: params } = operation(endpoint);
  const read = useDrought(endpoint, { ...query, ...(params.limit ? { limit: 24, offset } : {}) }, selection);
  const detailConfig = detailPaths[endpoint];
  const detailRead = useDrought(detailConfig?.[0] ?? endpoint, {}, detail, Boolean(detail && detailConfig));
  const filters = Object.entries(params).filter(([key]) => !pageQueries.has(key) && !(endpoint.startsWith("meteorological/") && key === "baseline_id"));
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
            type={["start_ym","end_ym","ym"].includes(key) ? "month" : param.format === "date-time" ? "datetime-local" : param.format === "date" ? "date" : param.type === "integer" || param.type === "number" ? "number" : "text"}
            min={param.minimum} max={param.maximum} step={param.type === "number" ? "any" : undefined}/>}
        </label>;
      })}
      <button type="submit">{t("Filtrele", "Apply filters")}</button>
    </form>}
    {detailConfig && detail && <div className="met-detail">
      <div className="met-pager"><b>{t("Kayıt ayrıntısı", "Record details")}</b><button onClick={() => setDetail(undefined)}>{t("Kapat", "Close")}</button></div>
      <DataState read={detailRead} t={t}>{(data) => <><Charts endpoint={detailConfig[0]} rows={records(data.items)} t={t}/>{Array.isArray(data.items) ? <Records rows={records(data.items)} t={t}/> : <Details data={data} t={t}/>}</>}</DataState>
    </div>}
    <DataState read={read} t={t}>{(data) => {
      if (!Array.isArray(data.items)) {
        return <Details data={Object.fromEntries(Object.entries(data).filter(([key]) => key !== "database_status"))} t={t}/>;
      }
      const rows = records(data.items);
      return <>
        {typeof data.effective_baseline_id === "string" && <code>{data.effective_baseline_id}</code>}
        <Charts endpoint={endpoint} rows={rows} t={t}/>
        {["source_catalog","registry_catalog"].map(key => data[key] ? <Details key={key} data={{[key]: data[key]}} t={t}/> : null)}
        <Pager data={data} offset={offset} change={(next) => { setOffset(next); setDetail(undefined); }} t={t}/>
        {rows.length === 0 ? <div className="met-message">{t("Bu sayfada kayıt yok.", "This page has no records.")}</div> :
          <Records rows={rows} t={t} action={detailConfig ? (row) => {
            const id = row[detailConfig[1]];
            return typeof id === "string" ? <button onClick={() => setDetail(id)}>{t("İncele", "Inspect")}</button> : null;
          } : undefined}/>}
        {Object.keys(data).some((key) => !["items", "total_count", "limit", "offset", "next_offset", "database_status"].includes(key)) &&
          <details className="met-detail"><summary>{t("Kapsam ve yöntem metadata’sı", "Coverage and method metadata")}</summary>
            <Details data={Object.fromEntries(Object.entries(data).filter(([key]) => !["items","source_catalog","registry_catalog"].includes(key)))} t={t}/></details>}
      </>;
    }}</DataState>
  </section>;
}
