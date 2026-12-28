"use client";

import { Compass, Minus, Plus } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import type { Geometry } from "geojson";
import { numberValue, records, type Row } from "../../lib/meteorology";
import { collection, empty, layers, string, type Layer, type MapFeature, type Selection } from "../workspace/catalog";
import { MapView, type Bounds, type MapActions } from "../workspace/map-view";
import type { Translate } from "../workspace/strings";
import { DataPanel, DataState, Details, Pager, Records } from "./data-panel";
import { useMeteorology } from "./read";

const turkey: Bounds = [25.6, 35.7, 45, 42.3];
const pageSize = 80;
function point(row: Row, station: boolean): MapFeature[] {
  const longitude = numberValue(row[station ? "longitude" : "representative_lon"]);
  const latitude = numberValue(row[station ? "latitude" : "representative_lat"]);
  const id = string(row[station ? "station_uid" : "province_id"]);
  return id && longitude !== null && latitude !== null && Math.abs(longitude) <= 180 && Math.abs(latitude) <= 90
    ? [{ type: "Feature", id, properties: row, geometry: { type: "Point", coordinates: [longitude, latitude] } }] : [];
}

function polygon(data: Row): MapFeature | undefined {
  const geometry = data.geometry as Geometry | undefined;
  const id = string(data.id);
  if (data.type !== "Feature" || !id || (geometry?.type !== "Polygon" && geometry?.type !== "MultiPolygon")) return;
  if (!Array.isArray(geometry.coordinates) || !geometry.coordinates.length) return;
  return { type: "Feature", id, geometry, properties: {} };
}

export default function Atlas({ station, dark, reduced, vector, t }: {
  station: boolean; dark: boolean; reduced: boolean; vector: boolean; t: Translate;
}) {
  const [province, setProvince] = useState("");
  const [source, setSource] = useState("");
  const [selected, setSelected] = useState("");
  const [offset, setOffset] = useState(0);
  const [showProvinces, setShowProvinces] = useState(true);
  const [showStations, setShowStations] = useState(true);
  const [viewport, setViewport] = useState(turkey.join(","));
  const [bbox, setBbox] = useState(viewport);
  const [mapState, setMapState] = useState("loading");
  const actions = useRef<MapActions | null>(null);
  useEffect(() => {
    if (viewport === bbox) return;
    const timer = window.setTimeout(() => { setBbox(viewport); setOffset(0); }, 400);
    return () => window.clearTimeout(timer);
  }, [viewport, bbox]);
  const provinceRead = useMeteorology("geography/provinces", { limit: 100 });
  const geometryRead = useMeteorology("geography/provinces/{province_id}/geometry", {}, province, Boolean(province && showProvinces));
  const stations = useMeteorology("stations", { limit: pageSize, offset, bbox, province_id: province, source_dataset_id: source }, undefined, station && showStations);
  const stationRead = useMeteorology("stations/{station_id}", {}, selected, Boolean(selected));
  const coverage = useMeteorology("stations/{station_id}/coverage", {}, selected, Boolean(selected));
  const provinces = useMemo(() => records(provinceRead.remote.state === "ready" ? provinceRead.remote.data.items : null), [provinceRead.remote]);
  const stationRows = useMemo(() => records(stations.remote.state === "ready" ? stations.remote.data.items : null), [stations.remote]);
  const provinceFeatures = useMemo(() => collection(provinces.flatMap((row) => point(row, false))), [provinces]);
  const stationFeatures = useMemo(() => collection(stationRows.flatMap((row) => point(row, true))), [stationRows]);
  const shape = geometryRead.remote.state === "ready" ? polygon(geometryRead.remote.data) : undefined;
  const overlays = Object.fromEntries(layers.map((layer) => [layer, {
    data: layer === "weather-historical" ? provinceFeatures : layer === "weather-live" ? stationFeatures : layer === "aoi" && shape ? collection([shape]) : empty,
    visible: layer === "weather-historical" || layer === "aoi" ? showProvinces : layer === "weather-live" && station && showStations,
    opacity: 1,
  }])) as Record<Layer, { data: typeof empty; visible: boolean; opacity: number }>;
  const focus = stationFeatures.features.find((feature) => feature.id === selected);
  const countryLabel = t("Türkiye referans coğrafyası", "Türkiye reference geography");
  const chooseProvince = (id: string) => { setProvince(id); setOffset(0); setSelected(""); };

  function select(item: Selection) {
    if (item.layer === "weather-historical") chooseProvince(item.feature.id);
    if (item.layer === "weather-live") setSelected(item.feature.id);
  }
  return <section className="met-card met-atlas">
    <div className="met-card-head"><div><h2>{station ? t("İstasyon haritası", "Station map") : t("Türkiye araştırma haritası", "Türkiye research map")}</h2><p>WGS84 · {countryLabel}</p></div></div>
    <div className="met-map">
      <MapView actions={actions} bounds={turkey} dark={dark} vector={vector} reduced={reduced}
        overlays={overlays} selected={focus ? { feature: focus, layer: "weather-live" } : null}
        onSelect={select} onCandidates={(items) => { if (items[0]) select(items[0]); }}
        onCamera={(_, __, ___, extent) => {
          if (!station) return;
          const [w, s, e, n] = extent;
          if (w >= -180 && s >= -90 && e <= 180 && n <= 90) setViewport(extent.map((value) => value.toFixed(3)).join(","));
        }}
        onStatus={setMapState} retry={0}/>
      <div className="met-map-tools">
        <button onClick={() => actions.current?.zoom(1)} aria-label={t("Yakınlaştır", "Zoom in")}><Plus size={17}/></button>
        <button onClick={() => actions.current?.zoom(-1)} aria-label={t("Uzaklaştır", "Zoom out")}><Minus size={17}/></button>
        <button onClick={() => actions.current?.fit()} aria-label={t("Türkiye görünümü", "Fit Türkiye")}><Compass size={17}/></button>
      </div>
      <div className="met-map-credit">{vector && mapState === "ready" ? "OpenFreeMap · © OpenStreetMap" : t("Nötr altlık", "Neutral basemap")}</div>
    </div>
    <div className="met-controls met-map-options">
      <label className="met-check"><input type="checkbox" checked={showProvinces} onChange={(event) => setShowProvinces(event.target.checked)}/><i className="met-swatch"/>{t("İl referans noktası ve seçili sınır", "Province reference point and selected boundary")}</label>
      {station && <label className="met-check"><input type="checkbox" checked={showStations} onChange={(event) => setShowStations(event.target.checked)}/><i className="met-swatch station"/>{t("İstasyon metadata’sı", "Station metadata")}</label>}
      <label>{t("İl", "Province")}<select value={province} onChange={(event) => chooseProvince(event.target.value)}>
        <option value="">{t("Tüm iller", "All provinces")}</option>
        {provinces.map((row) => <option key={String(row.province_id)} value={String(row.province_id)}>{String(row[t("name_tr", "name_en")] ?? row.name_tr)}</option>)}
      </select></label>
      {station && <label>{t("Kaynak", "Source")}<select value={source} onChange={(event) => { setSource(event.target.value); setSelected(""); setOffset(0); }}>
        <option value="">{t("Tüm kaynaklar", "All sources")}</option>
        <option value="noaa_ghcn_daily">NOAA GHCN-Daily</option><option value="noaa_isd_global_hourly">NOAA ISD Global Hourly</option>
      </select></label>}
    </div>
    <DataState read={provinceRead} t={t}>{() => null}</DataState>
    <DataState read={geometryRead} t={t}>{(data) => shape ? <div className="met-caption">{t("Seçili il kaynak revizyonu", "Selected province source revision")} · {String((data.properties as Row | undefined)?.source_revision ?? "NULL")}</div> : <p className="met-message">NOT_AVAILABLE</p>}</DataState>
    <DataState read={stations} t={t}>{(data) => <>
      <div className="met-caption">{t("Görünür harita sınırı", "Visible map extent")} · {bbox}</div>
      <Pager data={data} offset={offset} change={setOffset} t={t} limit={pageSize}/>
      <div className="met-controls"><label>{t("İstasyon seç", "Select station")}<select value={focus?.id ?? ""} onChange={(event) => setSelected(event.target.value)}>
        <option value="">{t("İstasyon seçilmedi", "No station selected")}</option>
        {stationRows.map((row) => <option key={String(row.station_uid)} value={String(row.station_uid)}>{String(row.station_name ?? row.station_uid)} · {String(row.provider_station_id ?? row.station_uid)}</option>)}
      </select></label></div>
    </>}</DataState>
    {selected && <div className="met-station-detail">
      <div className="met-card-head"><h2>{t("İstasyon ayrıntısı", "Station details")}</h2><button onClick={() => setSelected("")}>{t("Kapat", "Close")}</button></div>
      <DataState read={stationRead} t={t}>{(data) => <Details data={data} t={t}/>}</DataState>
      <DataState read={coverage} t={t}>{(data) => <><h3>{t("Ölçüm tamlığı", "Measurement completeness")}</h3><Records rows={records(data.variables)} t={t}/></>}</DataState>
      <DataPanel key={selected} endpoint="stations/{station_id}/observations" selection={selected} title={t("Gözlemler ve QC bayrakları", "Observations and QC flags")} t={t}/>
    </div>}
  </section>;
}
