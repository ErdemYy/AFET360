"use client";

import { Compass, Minus, Plus } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import type { Geometry } from "geojson";
import { numberValue, records, type Row } from "../../lib/drought";
import { collection, empty, layers, string, type Layer, type MapFeature, type Selection } from "../workspace/catalog";
import { MapView, type Bounds, type MapActions } from "../workspace/map-view";
import type { Translate } from "../workspace/strings";
import { DataState, Details, Pager } from "./data-panel";
import { useDrought } from "./read";

const turkey: Bounds = [25.6, 35.7, 45, 42.3];
const pageSize = 80;
function point(row: Row): MapFeature[] {
  const longitude = numberValue(row.centroid_lon);
  const latitude = numberValue(row.centroid_lat);
  const id = string(row.cell_id);
  return id && longitude !== null && latitude !== null && Math.abs(longitude) <= 180 && Math.abs(latitude) <= 90
    ? [{ type: "Feature", id, properties: row, geometry: { type: "Point", coordinates: [longitude, latitude] } }] : [];
}

function polygon(data: Row): MapFeature | undefined {
  if (typeof data.geojson !== "string" || typeof data.basin_id !== "string") return;
  try {
    const geometry = JSON.parse(data.geojson) as Geometry;
    if (geometry.type !== "Polygon" && geometry.type !== "MultiPolygon") return;
    if (!Array.isArray(geometry.coordinates) || !geometry.coordinates.length) return;
    return { type: "Feature", id: data.basin_id, geometry, properties: {} };
  } catch { return; }
}

export default function Atlas({ dark, reduced, vector, t }: {
  dark: boolean; reduced: boolean; vector: boolean; t: Translate;
}) {
  const [layer, change] = useState<"geography/provinces" | "geography/basins" | "grids">("geography/provinces");
  const [selected, choose] = useState("");
  const [cell, inspect] = useState("");
  const [offset, page] = useState(0);
  const [viewport, move] = useState(turkey.join(","));
  const [bbox, setBbox] = useState(viewport);
  const [mapState, setMapState] = useState("loading");
  const actions = useRef<MapActions | null>(null);
  useEffect(() => {
    if (viewport === bbox) return;
    const timer = window.setTimeout(() => { setBbox(viewport); page(0); inspect(""); }, 400);
    return () => window.clearTimeout(timer);
  }, [viewport, bbox]);
  const basin = layer === "geography/basins";
  const grid = layer === "grids";
  const list = useDrought(layer, { limit: 200, basin_source_type: basin ? "HYDROBASINS_RESEARCH" : undefined });
  const key = basin ? "basin_id" : grid ? "grid_id" : "spatial_ref_id";
  const boundary = useDrought("geography/basins/{basin_id}/geometry", {}, selected, !!selected && basin);
  const cells = useDrought("grids/{grid_id}/cells", {bbox, offset, limit:pageSize}, selected, !!selected && grid && !!bbox);
  const points = useMemo(() => collection(records(cells.remote.state === "ready" ? cells.remote.data.items : null).flatMap(point)), [cells.remote]);
  const shape = boundary.remote.state === "ready" ? polygon(boundary.remote.data) : undefined;
  const overlays = Object.fromEntries(layers.map((id) => [id, {
    data: id === "weather-live" ? points : id === "aoi" && shape ? collection([shape]) : empty,
    visible: id === "weather-live" ? grid : id === "aoi" && !!shape,
    opacity: 1,
  }])) as Record<Layer, { data: typeof empty; visible: boolean; opacity: number }>;
  const focus = points.features.find(feature => feature.id === cell);
  function select(item: Selection) {
    if (item.layer === "weather-live") inspect(item.feature.id);
  }
  return <section className="met-card met-atlas">
    <div className="met-card-head"><div><h2>{t("Türkiye araştırma haritası","Türkiye research map")}</h2>
      <p>WGS84 · {bbox || t("Kapsam dışı","Outside coverage")}</p></div></div>
    <div className="met-map">
      <MapView actions={actions} bounds={turkey} dark={dark} vector={vector} reduced={reduced}
        overlays={overlays} selected={focus ? { feature: focus, layer: "weather-live" } : null}
        onSelect={select} onCandidates={(items) => { if (items[0]) select(items[0]); }}
        onCamera={(_, __, ___, extent) => {
          const [w,s,e,n] = extent;
          const bounds = [Math.max(25,w),Math.max(35,s),Math.min(46,e),Math.min(43,n)].map(v=>Number(v.toFixed(4)));
          move(bounds[0]<bounds[2] && bounds[1]<bounds[3] ? bounds.join(",") : "");
        }}
        onStatus={setMapState} retry={0}/>
      {!shape && !points.features.length && <span className="dr-map-note">
        {grid ? t("Grid hücresi gösterilmiyor","No grid cells displayed") : basin ? t("Seçili havza sınırı yok","No basin outline selected") : t("İl sınırı sağlanmıyor","No province boundaries supplied")}
      </span>}
      <div className="met-map-tools">
        <button onClick={() => actions.current?.zoom(1)} aria-label={t("Yakınlaştır", "Zoom in")}><Plus size={17}/></button>
        <button onClick={() => actions.current?.zoom(-1)} aria-label={t("Uzaklaştır", "Zoom out")}><Minus size={17}/></button>
        <button onClick={() => actions.current?.fit()} aria-label={t("Türkiye görünümü", "Fit Türkiye")}><Compass size={17}/></button>
      </div>
      <div className="met-map-credit">{vector && mapState === "ready" ? "OpenFreeMap · © OpenStreetMap" : t("Nötr altlık", "Neutral basemap")}</div>
    </div>
    <div className="met-controls">
      <label>{t("Katman","Layer")}<select value={layer} onChange={e=>{change(e.target.value as typeof layer);choose("");page(0);inspect("");}}>
        <option value="geography/provinces">{t("İl dizini","Province directory")}</option>
        <option value="geography/basins">HydroBASINS EU L6</option>
        <option value="grids">{t("Özgün grid","Native grid")}</option>
      </select></label>
    </div>
    <p>{grid ? t("Yalnız seçilen gridin bu sayfadaki hücre merkezleri.","Only cell centres on this page of the selected grid.") :
      basin ? t("Seçili havzanın API sınırı. Renk şiddet göstermez.","API boundary of the selected basin. Colour does not denote severity.") :
      t("İl API’sinde geometri yok. Alan bilgileri listeden incelenebilir.","Province geometry is unavailable. Inspect area details in the directory.")}</p>
    <DataState read={list} t={t}>{data=>{
      const rows = records(data.items);
      const row = rows.find(r=>r[key] === selected);
      return rows.length ? <>
        <label className="met-series">{t("Alan seç","Select area")}<select value={selected} onChange={e=>{choose(e.target.value);page(0);inspect("");}}>
          <option value="">—</option>{rows.map(r=><option key={String(r[key])} value={String(r[key])}>{String(r.entity_name ?? r.basin_name ?? r[key])}</option>)}
        </select></label>
        {row && <Details data={row} t={t}/>}
      </> : null;
    }}</DataState>
    <DataState read={boundary} t={t}>{()=>shape ? null : <p>NOT_AVAILABLE</p>}</DataState>
    <DataState read={cells} t={t}>{data=><>
      <Pager data={data} offset={offset} change={n=>{page(n);inspect("");}} t={t} limit={pageSize}/>
      <label className="met-series">{t("Hücre","Cell")}<select value={cell} onChange={e=>inspect(e.target.value)}>
        <option value="">—</option>{points.features.map(f=><option key={f.id}>{f.id}</option>)}
      </select></label>
      {focus && <Details data={focus.properties} t={t}/>}
    </>}</DataState>
  </section>;
}
