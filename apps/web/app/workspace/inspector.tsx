import { useMemo, useState } from "react";
import { Activity, CloudSun, Copy, Flame, Grid3X3, X } from "lucide-react";
import { get, object, string, type Grid, type Hourly, type Locale, type MapFeature, type Properties, type Selection } from "./catalog";
import { items, type Filters, type Range } from "./data";
import { useRemote } from "./remote";
import { count, layerName, sourceName, stateName, time, type Translate } from "./strings";
import { CellTerrainPanel } from "./terrain";
import { Fields, IconButton, Lineage, Note, Status, coords } from "./ui";

interface Props { t: Translate; locale: Locale; grid?: Grid; selected: Selection; clear: () => void; filters: Filters; range?: Range; weatherStatus?: Properties }
const numeric = (locale: Locale, value: unknown, unit = "", precision = 0) =>
  typeof value === "number" ? `${count(locale, value, precision)}${unit ? " " + unit : ""}` : "—";
const variables: Record<string, [string, string]> = {
  temperature_2m: ["Sıcaklık", "Temperature"], relative_humidity_2m: ["Bağıl nem", "Relative humidity"],
  precipitation: ["Yağış", "Precipitation"], wind_speed_10m: ["Rüzgâr hızı", "Wind speed"],
  wind_direction_10m: ["Rüzgâr yönü", "Wind direction"], wind_gusts_10m: ["Rüzgâr hamlesi", "Wind gusts"],
};

export function HourlyChart({ rows, t, locale, variable }: { rows: Hourly[]; t: Translate; locale: Locale; variable: string }) {
  const keys = [...new Set(rows.map((item) => item.variable))];
  const [choice, setChoice] = useState("");
  const [cursor, setCursor] = useState<number | null>(null);
  const key = variable || (keys.includes(choice) ? choice : keys.includes("temperature_2m") ? "temperature_2m" : keys[0]);
  const series = rows.filter((item) => item.variable === key).sort((a,b) => Date.parse(a.valid_at) - Date.parse(b.valid_at));
  const values = series.flatMap((row) => row.value === null ? [] : [row.value]);
  if (!values.length) return <Note>{t("Bu seçimde saatlik değer yok.", "No hourly values for this selection.")}</Note>;
  const min = Math.min(...values), max = Math.max(...values);
  const ymin = min === max ? min - 1 : min, ymax = min === max ? max + 1 : max;
  const first = Date.parse(series[0].valid_at), last = Date.parse(series.at(-1)!.valid_at);
  const left = 47, top = 12, width = 295, height = 114, viewWidth = 354;
  const project = (row: Hourly) => left + (Date.parse(row.valid_at) - first) / Math.max(last - first, 1) * width;
  const valueY = (value: number) => top + (ymax - value) / (ymax - ymin) * height;
  const path = series.map((row, index) => row.value === null ? "" :
    `${index === 0 || series[index-1].value === null || Date.parse(row.valid_at) - Date.parse(series[index-1].valid_at) > 3600000 ? "M" : "L"}${project(row)},${valueY(row.value)}`).join(" ");
  const label = (id: string) => variables[id] ? t(...variables[id]) : id;
  const index = Math.min(cursor ?? 0, series.length - 1);
  const active = series[index];
  const value = active.value === null ? t("Değer yok", "No value") : numeric(locale,active.value,active.unit,4);
  const utc = new Intl.DateTimeFormat(locale === "tr" ? "tr-TR" : "en-GB", {month:"short",day:"numeric",hour:"2-digit",minute:"2-digit",timeZone:"UTC"});
  const tooltip = `${time(locale,active.valid_at)} UTC · ${value}`;
  return <section className="detail-block chart">
    <div className="section-heading"><h3>{t("Saatlik zaman serisi", "Hourly time series")}</h3>
      {!variable && <select aria-label={t("Değişken", "Variable")} value={key} onChange={(e) => { setChoice(e.target.value); setCursor(null); }}>{keys.map((id) => <option key={id} value={id}>{label(id)}</option>)}</select>}</div>
    <div className="chart-caption"><strong>{label(key)} · {active.unit}</strong><span>{t("Min / maks", "Min / max")} {numeric(locale,min,"",2)} / {numeric(locale,max,"",2)}</span></div>
    <div className="chart-plot">
      <svg viewBox={`0 0 ${viewWidth} 150`} role="img" aria-label={`${label(key)} · ${active.unit} · UTC`} onPointerMove={(event) => {
        const rect = event.currentTarget.getBoundingClientRect();
        const target = (event.clientX - rect.left) / rect.width * viewWidth;
        const closest = series.reduce((best,row,i) => Math.abs(project(row)-target) < Math.abs(project(series[best])-target) ? i : best,0);
        setCursor(closest);
      }}>
        {[0,.25,.5,.75,1].map((part) => <g key={part}>
          <line x1={left} y1={top + part*height} x2={left+width} y2={top + part*height} className="chart-grid"/>
          <text x={left-6} y={top + part*height + 4} textAnchor="end">{numeric(locale,ymax-part*(ymax-ymin),"",2)}</text>
        </g>)}
        {(first === last ? [0] : [0,.5,1]).map((part) => <text key={part} x={left+part*width} y="145"
          textAnchor={part === 0 ? "start" : part === 1 ? "end" : "middle"}>{utc.format(new Date(first+(last-first)*part))}</text>)}
        <path d={path} fill="none" stroke="var(--weather)" strokeWidth="2.2" strokeLinecap="round" vectorEffect="non-scaling-stroke"/>
        <line x1={project(active)} x2={project(active)} y1={top} y2={top+height} className="chart-cursor"/>
        {active.value !== null && <circle cx={project(active)} cy={valueY(active.value)} r="3.5" fill="var(--weather)"/>}
      </svg>
      <div className="chart-reading"><label>{t("Saat seç", "Select hour")}
        <input type="range" min="0" max={series.length - 1} value={index} aria-valuetext={tooltip} onChange={(e) => setCursor(Number(e.target.value))}/>
      </label><output>{tooltip}</output></div>
    </div>
    <details><summary>{t("Saatlik değer tablosu", "Hourly values table")}</summary><div className="series-table"><table><thead><tr><th>UTC</th><th>{label(key)} · {active.unit}</th></tr></thead><tbody>
      {series.map((row) => <tr key={row.valid_at}><td>{time(locale,row.valid_at)}</td><td>{numeric(locale,row.value,"",4)}</td></tr>)}
    </tbody></table></div></details>
  </section>;
}

function CellInspector({ t, locale, grid, selected }: Props) {
  const [tab, setTab] = useState(0);
  const id = selected.feature.id;
  const path = `geospatial/grids/${grid?.details.grid_id}/cells/${id}`;
  const detail = useRemote(path, (signal) => get<MapFeature>(path, {}, signal), !!grid);
  const summary = useRemote(path + "/summary", (signal) => get<Properties>(path + "/summary", {}, signal), !!grid);
  const s = summary.data ?? {};
  const d = detail.data?.properties ?? {};
  const tabs = [t("Özet", "Overview"), t("Topografya", "Terrain"), t("Meteoroloji", "Weather"), t("Termal", "Thermal"), t("Deprem", "Earthquake"), t("Kalite", "Quality"), t("Kaynak", "Source")];
  const metrics: [string, unknown, typeof CloudSun][] = [
    [t("Örnek konum", "Sample locations"), s.sampled_locations, CloudSun],
    [t("Termal tespit", "Thermal detections"), s.firms_detections, Flame],
    [t("Deprem olayı", "Earthquake events"), s.earthquakes, Activity],
  ];
  const available = metrics.filter(([, value]) => typeof value === "number" && value > 0).length;
  return <>
    <div className="inspector-tabs">{tabs.map((name, index) => <button key={name} aria-pressed={tab === index} onClick={() => setTab(index)}>{name}</button>)}</div>
    <Status remote={detail} t={t}/><Status remote={summary} t={t}/>
    {tab === 0 && <>
      <section className="availability-summary">
        <div className="availability-ring" style={{ background: `conic-gradient(var(--accent) ${available / 3 * 360}deg, var(--edge) 0)` }}><span>{summary.data ? `${available}/3` : "—"}</span></div>
        <div><h3>{t("Veri mevcudiyeti", "Data availability")}</h3><p>{t("Bu hücrede kaydı bulunan veri türü", "Data types with records in this cell")}</p></div>
      </section>
      <div className="metric-row">{metrics.map(([name, value, Icon]) => <div key={name}><Icon size={16}/><strong>{numeric(locale, value)}</strong><small>{name}</small></div>)}</div>
      <section className="detail-block"><h3>{t("Hücre geometrisi", "Cell geometry")}</h3><Fields rows={[
        [t("AOI kesişimi", "AOI intersection"), typeof d.aoi_fraction === "number" ? numeric(locale, d.aoi_fraction * 100, "%", 2) : "—"],
        [t("Tam kare", "Full square"), typeof d.full_area_m2 === "number" ? numeric(locale, d.full_area_m2 / 1e6, "km²", 2) : "—"],
        [t("Kesilmiş alan", "Clipped area"), typeof d.clipped_area_m2 === "number" ? numeric(locale, d.clipped_area_m2 / 1e6, "km²", 2) : "—"],
        [t("Satır / sütun", "Row / column"), `${numeric(locale,d.row)} / ${numeric(locale,d.column)}`],
        [t("Merkez · WGS84", "Centroid · WGS84"), coords(locale, object(d.centroid).coordinates)],
        [t("Temsil noktası · WGS84", "Representative point · WGS84"), coords(locale, object(d.representative_point).coordinates)],
        [t("Analiz koordinat sistemi", "Analysis CRS"), grid ? `EPSG:${grid.details.srid}` : "—"],
      ]}/></section>
    </>}
    {tab === 1 && <CellTerrainPanel t={t} locale={locale} grid={grid} cellId={id} />}
    {tab === 2 && <Fields rows={[[t("Tahmin çalıştırması", "Forecast runs"), numeric(locale, s.forecast_runs)], [t("Arşiv edinimi", "Archive acquisitions"), numeric(locale, s.weather_archive_acquisitions)], [t("Tahmin örnekleme", "Forecast sampling"), stateName(t, string(s.weather_sampling))], [t("Arşiv örnekleme", "Archive sampling"), stateName(t, string(s.weather_archive_sampling))]]}/>}
    {tab === 3 && <Fields rows={[[t("Tarihsel", "Historical"), numeric(locale, s.historical_detections)], [t("Canlı ürün", "Live product"), numeric(locale, s.live_detections)], [t("Gözlem kapsamı", "Observation coverage"), stateName(t, string(s.observation_coverage))]]}/>}
    {tab === 4 && <Fields rows={[[t("Olay sayısı", "Events"), numeric(locale, s.earthquakes)], [t("Revizyon sayısı", "Revisions"), numeric(locale, s.earthquake_revisions)]]}/>}
    {(tab === 0 || tab === 5) && <section className="detail-block"><h3>{t("Veri kapsamı ve kalite", "Coverage and quality")}</h3><Fields rows={[
      [t("Uydu kapsamı", "Satellite coverage"), <span key="coverage" className="warning-text">UNKNOWN · {stateName(t, "UNKNOWN")}</span>],
      [t("Meteoroloji", "Weather"), stateName(t, string(s.weather_sampling))],
      [t("İlişkilendirme · UTC", "Association · UTC"), time(locale,s.latest_association_at)],
      [t("Geçerlilik · UTC", "Validity · UTC"), `${time(locale,s.valid_from)} → ${time(locale,s.valid_to)}`],
      [t("As-of uygunluğu", "As-of eligibility"), t("Uygun değil", "Ineligible")],
    ]}/></section>}
    {tab === 6 && <Fields rows={[
      [t("Grid sürümü", "Grid version"), grid?.details.version], [t("Üretim · UTC", "Generated · UTC"), time(locale, grid?.created_at)],
      [t("Algoritma", "Algorithm"), grid?.details.algorithm], [t("Manifest özeti", "Manifest checksum"), grid?.checksum],
      [t("Üst hücre", "Parent cell"), string(d.parent_cell_id) || "—"], [t("Atıf", "Attribution"), grid?.details.attribution],
      [t("Lisans", "License"), grid && <a key="grid-license" href={grid.details.license_url} target="_blank" rel="noreferrer">ODbL 1.0</a>],
    ]}/>}
  </>;
}

function PointInspector({ t, locale, selected, filters, range, weatherStatus }: Props) {
  const { layer, feature } = selected;
  const p = feature.properties;
  const details = object(p.details);
  const id = feature.id;
  const firms = layer.startsWith("firms");
  const weather = layer === "weather-live";
  const earthquake = layer === "usgs";
  const location = string(details.location_id);
  const eventId = string(details.event_id);
  const path = firms ? `wildfire/observations/${id}` : weather ? `weather/forecasts/${id}/hourly` : earthquake ? `earthquakes/events/${eventId}` : `data/manifests/${id}`;
  const remote = useRemote(path, async (signal) => {
    if (weather) {
      const query = { location };
      const [info, hourly] = await Promise.all([get<{ forecast: Properties }>(path, { ...query, limit: 1 }, signal), items<Hourly>(path, query, signal)]);
      return { ...info.forecast, hourly };
    }
    if (earthquake) {
      const [detail, revisions] = await Promise.all([get<Properties>(path, {}, signal), get<Properties>(path + "/revisions", {}, signal)]);
      return { ...detail, revisions };
    }
    return get<Properties>(path, {}, signal);
  });
  const d = firms ? object(object(remote.data).observation) : layer === "weather-historical" ? object(object(remote.data).manifest) : object(remote.data);
  const series = useMemo(() => {
    const rows = object(remote.data).hourly;
    if (!Array.isArray(rows)) return [];
    return (rows as Hourly[]).filter((row) => !range || (Date.parse(row.valid_at) >= Date.parse(range.start) && Date.parse(row.valid_at) < Date.parse(range.end)));
  }, [remote.data, range]);
  const points = feature.geometry.type === "Point" ? feature.geometry.coordinates : [];
  const revisions = object(d.revisions).items;
  const pointsStatus = weatherStatus?.points;
  const latest = Array.isArray(pointsStatus) ? pointsStatus.map((item) => object(object(item).latest))
    .find((item) => object(item.forecast).forecast_run_id === id) : undefined;
  const horizon = (Date.parse(string(d.last_valid_at)) - Date.parse(string(d.first_valid_at))) / 3600000;
  return <>
    <Status remote={remote} t={t}/>
    {weather && remote.data && <>
      <div className="weather-summary">
        <div><small>{t("Saklanan tahmin ufku","Stored forecast span")}</small><strong>{Number.isFinite(horizon) ? numeric(locale,horizon,t("saat","h"),1) : "—"}</strong></div>
        <div><small>{t("Edinim güncelliği","Retrieval freshness")}</small><strong>{stateName(t,string(latest?.freshness) || "UNKNOWN")}</strong></div>
        <p>{t("Geçerlilik","Validity")} · {time(locale,d.first_valid_at)} → {time(locale,d.last_valid_at)} UTC</p>
      </div>
      <HourlyChart rows={series} t={t} locale={locale} variable={filters.variable}/>
    </>}
    <section className="detail-block">
      <h3>{t("Kayıt özeti", "Record overview")}</h3>
      <Fields rows={[
        [t("Sağlayıcı", "Provider"), sourceName(string(p.provider))],
        [t("Kayıt türü", "Record type"), stateName(t, string(p.mode))],
        [t("Geçerlilik · UTC", "Validity · UTC"), `${time(locale,p.valid_from)}${p.valid_to !== p.valid_from ? " → " + time(locale,p.valid_to) : ""}`],
        [t("Dönen konum · WGS84", "Returned location · WGS84"), coords(locale, points)],
        ...(p.requested_location ? [
          [t("İstenen konum · WGS84", "Requested location · WGS84"), coords(locale,object(p.requested_location).coordinates)],
          [t("Konum farkı", "Location offset"), numeric(locale,p.requested_to_returned_m,"m",1)],
        ] as [string,string][] : []),
        [t("AOI eşleştirme", "AOI assignment"), stateName(t,string(p.status))],
        [t("Grid hücresi", "Grid cell"), string(p.cell_id) || "—"],
      ]}/>
    </section>
    {firms && <section className="detail-block"><h3>VIIRS</h3><Fields rows={[
      [t("Uydu / sensör", "Satellite / sensor"), `${string(d.satellite || details.satellite)} / ${string(d.instrument) || "VIIRS"}`],
      [t("Ürün", "Product"), `${string(d.source_id || details.source_id)} · ${string(d.product_family || details.product)}`],
      [t("Güven sınıfı", "Confidence class"), stateName(t,string(d.confidence_class))],
      ["FRP", numeric(locale,d.frp_mw,"MW",2)], [t("Parlaklık sıcaklığı", "Brightness temperature"), numeric(locale,d.bright_ti4_k,"K",2)],
      [t("Gündüz / gece", "Day / night"), d.daynight === "D" ? t("Gündüz","Day") : d.daynight === "N" ? t("Gece","Night") : "—"],
      [t("Gözlem kapsamı", "Observation coverage"), <span key="coverage" className="warning-text">UNKNOWN · {stateName(t,"UNKNOWN")}</span>],
    ]}/><Note>{t("VIIRS uydu termal anomalisi bildirir. Güven sınıfı algılama kalitesini, FRP radyatif gücü, Kelvin değeri sensör parlaklık sıcaklığını ifade eder.", "VIIRS reports satellite thermal anomalies. Confidence describes detection quality, FRP describes radiative power, and Kelvin values describe sensor brightness temperature.")}</Note></section>}
    {earthquake && <section className="detail-block"><h3>{string(d.place) || "USGS"}</h3><Fields rows={[
      [t("Sağlayıcı olay kimliği", "Provider event ID"), string(d.external_id) || "—"],
      [t("Olay kimliği", "Event ID"), eventId],
      [t("Büyüklük", "Magnitude"), `${numeric(locale,d.magnitude,"",2)} ${string(d.magnitude_type)}`],
      [t("Derinlik", "Depth"), numeric(locale,d.depth_km,"km",2)],
      [t("Olay durumu", "Event status"), string(d.status) || "—"],
      [t("Katalog revizyonu", "Catalogue revision"), numeric(locale,d.revision)],
      [t("Revizyon geçmişi", "Revision history"), Array.isArray(revisions) ? revisions.map((item) => time(locale,object(item).updated_at)).join(" · ") : "—"],
    ]}/><Note>{t("Tarihsel katalog episantrı ve kaynak revizyonu.", "Historical catalogue epicentre and source revision.")}</Note></section>}
    {(weather || layer === "weather-historical") && <section className="detail-block"><h3>{t("Meteorolojik ürün", "Weather product")}</h3><Fields rows={[
      [t("Örnekleme noktası", "Sample location"), location || string(object(d.spatial_scope).id) || "—"],
      [t("Ürün / köken", "Product / origin"), `${string(d.product ?? details.product)} · ${stateName(t,string(d.origin))}`],
      [t("İstenen model", "Requested model"), string(d.requested_model ?? d.requested_product_version) || "—"],
      [t("Bildirilen model", "Reported model"), string(d.reported_model) || "—"],
      [t("Tahmin çalıştırması", "Forecast run"), string(d.forecast_run_id) || "—"],
      [t("Başlatma · UTC", "Initialization · UTC"), time(locale,d.forecast_initialized_at)],
      [t("Saklanan değer", "Stored values"), numeric(locale,d.record_count ?? d.accepted_count)],
    ]}/></section>}
    {layer === "weather-historical" && <Note>{t("Arşiv kataloğu manifest ve örnek konumunu sunuyor. Saatlik seri uç noktası saklanan canlı tahmin çalıştırmalarını kapsıyor.", "The archive catalogue provides a manifest and sampling location. The hourly endpoint covers stored live forecast runs.")}</Note>}
    <Lineage t={t} locale={locale} properties={{ ...p, ...d }}/>
  </>;
}

export function Inspector(props: Props) {
  const { selected, t, grid, clear } = props;
  const [copied, setCopied] = useState(false);
  const isGrid = selected.layer === "grid";
  const Icon = isGrid ? Grid3X3 : selected.layer === "usgs" ? Activity : selected.layer.startsWith("firms") ? Flame : CloudSun;
  return <>
    <div className="inspector-identity"><div className="feature-icon"><Icon size={24}/></div><div><h2>{isGrid ? t("Grid hücresi", "Grid cell") : layerName(t, selected.layer)}</h2>
      <p className="mono" title={selected.feature.id}>{selected.feature.id.slice(0,8)}…{selected.feature.id.slice(-4)}</p></div>
      <IconButton label={copied ? t("Kopyalandı", "Copied") : t("Kimliği kopyala", "Copy ID")} onClick={() => { void navigator.clipboard?.writeText(selected.feature.id).then(() => setCopied(true)).catch(() => undefined); }}><Copy size={16}/></IconButton>
      <IconButton label={t("Seçimi temizle", "Clear selection")} onClick={clear}><X size={17}/></IconButton>
    </div>
    {isGrid && <div className="identity-meta">{grid ? `${grid.details.resolution_m / 1000} km · v${grid.details.version} · EPSG:${grid.details.srid}` : "—"}</div>}
    {isGrid ? <CellInspector {...props}/> : <PointInspector {...props}/>}
  </>;
}
