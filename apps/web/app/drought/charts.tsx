import { useState } from "react";
import { numberValue, type Row, type Endpoint } from "../../lib/drought";
import type { Translate } from "../workspace/strings";

const fields = ["spi_value","spei_value","ssmi_value","sri_value","ndvi_mean","evi_mean","vci_bounded",
  "tci_day_bounded","vhi_day_bounded","et_mm_month","ro_mm","yield_kg_per_hectare","exploratory_domain_balanced_stress_score"];
const keys = ["entity_type","entity_id","region_id","crop_id","window_months","layer_id","baseline_id","ssmi_baseline_id",
  "spei_baseline_id","aggregation_approach","method_id","method_version","product_id","revision_tag","source_id"];
function period(row: Row) {
  if (typeof row.ym === "string") return row.ym;
  if (typeof row.observation_year === "number") return String(row.observation_year);
  return String(row.obs_year)+"-"+String(row.obs_month).padStart(2,"0");
}
export function series(rows: Row[], field: string) {
  const groups = new Map<string, Map<string, number | null>>();
  for (const row of rows) {
    const date = period(row);
    if (!/^\d{4}(-(0[1-9]|1[0-2]))?$/.test(date)) continue;
    const id = keys.filter(k => row[k] != null).map(k => String(row[k])).join(" · ");
    const group = groups.get(id) ?? new Map<string, number | null>();
    group.set(date, group.has(date) ? null : numberValue(row[field]));
    groups.set(id, group);
  }
  return groups;
}

function Bars({rows, fields, t}: {rows: Row[]; fields: string[]; t: Translate}) {
  const [selected, set] = useState("");
  const options = fields.filter(key => rows.some(row => numberValue(row[key]) !== null));
  const field = options.includes(selected) ? selected : options[0];
  if (!field) return null;
  const max = Math.max(0,...rows.map(r=>numberValue(r[field]) ?? -Infinity));
  return <div className="met-chart"><label className="met-series">{t("Bu sayfadaki kayıtlar","Records on this page")}
    <select value={field} onChange={e=>set(e.target.value)}>{options.map(key=><option key={key}>{key}</option>)}</select></label>
    {rows.map((row,i)=>{
      const value = numberValue(row[field]);
      const label = ["baseline_or_model_id","baseline_id","split_role","indicator_id","entity_id","window_months","lead_month","threshold","ym","severity_class"]
        .filter(k=>row[k]!=null).map(k=>String(row[k])).join(" · ");
      return <div className="dr-bar" key={i}><span className="dr-severity" data-level={String(row.severity_class ?? "")}>{label}</span><b>{value ?? "—"}</b>
        {value !== null && value >= 0 && <meter min={0} max={field.startsWith("pct_") ? 100 : max || 1} value={value} aria-label={label}/>}</div>;
    })}
  </div>;
}

export function Charts({rows, endpoint, t}: {rows: Row[]; endpoint: Endpoint; t: Translate}) {
  const [selected, set] = useState("");
  const [metric, choose] = useState("");
  if (!rows.length) return null;
  if (endpoint.startsWith("forecasts/verification/")) {
    const experiments = [...new Set(rows.map(row=>row.baseline_or_model_id))];
    return <>{experiments.map((id,index)=><Bars key={String(id)+index} rows={rows.filter(row=>row.baseline_or_model_id===id)}
      fields={["rmse","mae","brier_score","empirical_crps","fair_crps"]} t={t}/>)}</>;
  }
  if (endpoint === "meteorological/severity") return <Bars rows={rows} fields={["pct_of_valid_data_area","pct_of_total_target_area"]} t={t}/>;
  const options = fields.filter(key=>rows.some(row=>key in row));
  const field = options.includes(metric) ? metric : options[0];
  if (!field) return null;
  const groups = series(rows,field);
  const id = groups.has(selected) ? selected : groups.keys().next().value;
  if (id === undefined) return null;
  const points = [...groups.get(id)!].sort(([a],[b])=>a.localeCompare(b));
  const values = points.flatMap(([,v])=>v===null ? [] : [v]);
  const min = Math.min(0,...values), max = Math.max(0,...values);
  const y = (v:number)=> 158 - (v-min)/(max-min || 1)*135;
  const stamp = (s:string)=>Number(s.slice(0,4))*(s.length===4 ? 1 : 12)+Number(s.slice(5));
  const from = stamp(points[0][0]), to = stamp(points.at(-1)![0]);
  const x = (s:string)=>from===to ? 300 : 66+510*(stamp(s)-from)/(to-from);
  const standard = /^(spi|spei|ssmi|sri)_value$/.test(field);
  return <div className="met-chart">
    <label className="met-series">{t("Seri · bu sayfa","Series · current page")}
      <select value={id} onChange={e=>set(e.target.value)}>{[...groups.keys()].map(key=><option value={key} key={key}>{key || field}</option>)}</select>
    </label>
    <select value={field} aria-label={t("Gösterge","Indicator")} onChange={e=>choose(e.target.value)}>{options.map(k=><option key={k}>{k}</option>)}</select>
    {values.length > 0 && <svg viewBox="0 0 610 192" role="img" aria-label={field+" · "+id}>
      <line x1="60" x2="585" y1={y(0)} y2={y(0)} stroke="var(--sub)" opacity=".6"/>
      {[...new Set([max,min])].map(v=><text key={v} x="56" textAnchor="end" y={y(v)+4}>{Number(v.toPrecision(3))}</text>)}
      {points.map(([date,v])=>v===null ? null : <rect key={date} x={x(date)-Math.min(8,200/(to-from+1))} width={Math.min(16,400/(to-from+1))}
        y={Math.min(y(0),y(v))} height={Math.max(1,Math.abs(y(v)-y(0)))} rx="1"
        fill={standard && date < "2021" ? "var(--sub)" : "var(--accent)"}><title>{date} · {v}</title></rect>)}
      <text x="60" y="184">{points[0][0]}</text>{to!==from && <text x="585" textAnchor="end" y="184">{points.at(-1)![0]}</text>}
    </svg>}
    <p>{standard && t("Gri 1991–2020 referans · Turkuaz 2021–2025 değerlendirme. ","Grey 1991–2020 reference · Teal 2021–2025 evaluation. ")}
    {t("Eksik veya yinelenen dönemler boş bırakılır.","Missing or duplicate periods remain blank.")}</p>
  </div>;
}
