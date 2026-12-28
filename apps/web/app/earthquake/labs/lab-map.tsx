"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { Crosshair, Minus, Plus } from "lucide-react";
import type { FeatureCollection } from "geojson";
import type { GeoJSONSource, Map, MapMouseEvent } from "maplibre-gl";
import { empty, layers, type Layer } from "../../workspace/catalog";
import { MapView, type Bounds, type MapActions } from "../../workspace/map-view";
import type { View } from "./shared";

const overlays = Object.fromEntries(layers.map((layer) => [layer, { data: empty, visible: false, opacity: 1 }])) as Record<Layer, {
  data: typeof empty; visible: boolean; opacity: number;
}>;
const ignore = () => {};
const source = "eq-lab-study";
const fill = "eq-lab-area";
const points = "eq-lab-points";
const outlines = "eq-lab-outline";
const lines = "eq-lab-lines";
const radius = "eq-lab-search-radius";
const selection = "eq-lab-selected";

export function LabMap({ model, data, title, pick, selected, fitBounds, raster, sample }: {
  model: View; data: FeatureCollection; title: string; pick?: (key: string) => void; selected?: string; fitBounds?: Bounds;
  raster?: { tiles: string; bounds: Bounds; minzoom: number; maxzoom: number }; sample?: (lon: number, lat: number) => void;
}) {
  const { dark, t } = model;
  const [map, setMap] = useState<Map | null>(null);
  const [status, setStatus] = useState<"loading" | "ready" | "fallback" | "unavailable">("loading");
  const [retry, setRetry] = useState(0);
  const actions = useRef<MapActions>(null);
  const bounds = useMemo<Bounds | undefined>(() => {
    if (fitBounds) return fitBounds;
    const places = data.features.flatMap(({ geometry }) =>
      geometry.type === "Point" ? [geometry.coordinates] : geometry.type === "Polygon" ? geometry.coordinates[0] : []);
    if (!places.length) return;
    return [Math.min(...places.map(([x]) => x)) - .08, Math.min(...places.map(([, y]) => y)) - .08,
      Math.max(...places.map(([x]) => x)) + .08, Math.max(...places.map(([, y]) => y)) + .08];
  }, [data, fitBounds]);
  useEffect(() => {
    if (!map) return;
    const sync = () => {
      const existing = map.getSource<GeoJSONSource>(source);
      if (existing) void existing.setData(data);
      else {
        map.addSource(source, { type: "geojson", data });
        map.addLayer({ id: fill, type: "fill", source, filter: ["==", ["geometry-type"], "Polygon"], paint: {
          "fill-color": ["match", ["get", "grade"], "valid", dark ? "#68e0d4" : "#006c67", "limited", dark ? "#ffd18f" : "#835013", dark ? "#aabccd" : "#465f72"],
          "fill-opacity": ["case", ["==", ["get", "id"], selected ?? ""], .7,
            ["interpolate", ["linear"], ["coalesce", ["get", "intensity"], 0], 0, .19, 1, .52]],
        } });
        map.addLayer({ id: outlines, type: "line", source, filter: ["==", ["geometry-type"], "Polygon"], paint: {
          "line-color": dark ? "#aabccd" : "#465f72", "line-width": 1.1, "line-opacity": .82,
        } });
        map.addLayer({ id: lines, type: "line", source, filter: ["all", ["==", ["geometry-type"], "LineString"], ["!=", ["get", "kind"], "search-radius"]], paint: {
          "line-color": ["case", ["==", ["get", "kind"], "aoi"], dark ? "#68e0d4" : "#006c67", dark ? "#e4ac78" : "#8a4921"],
          "line-width": ["case", ["==", ["get", "kind"], "aoi"], 2, 1.2], "line-opacity": .82,
        } });
        map.addLayer({ id: radius, type: "line", source, filter: ["==", ["get", "kind"], "search-radius"], paint: {
          "line-color": dark ? "#dbbdf9" : "#713499", "line-width": 1.6, "line-dasharray": [3, 3],
        } });
        map.addLayer({ id: points, type: "circle", source, filter: ["==", ["geometry-type"], "Point"], paint: {
          "circle-color": ["case", ["==", ["get", "kind"], "density"],
            ["interpolate", ["linear"], ["coalesce", ["get", "intensity"], 0], 0, dark ? "#345a77" : "#acceea", 1, dark ? "#68e0d4" : "#006c67"],
            ["match", ["get", "kind"], "eligible", dark ? "#68e0d4" : "#006c67", "noise", dark ? "#b6c0cb" : "#6a7282",
              "below-mc", dark ? "#ffc789" : "#9a4e14", dark ? "#dbbdf9" : "#713499"]],
          "circle-stroke-color": dark ? "#0b141d" : "#f3f6f7", "circle-stroke-width": 1.7,
          "circle-radius": ["interpolate", ["linear"], ["coalesce", ["get", "event_count"], 1], 1, 4, 100, 9, 900, 17],
        } });
        map.addLayer({ id: selection, type: "circle", source, paint: {
          "circle-color": "transparent", "circle-stroke-color": dark ? "#68e0d4" : "#006c67", "circle-stroke-width": 3, "circle-radius": 19,
        } });
      }
      map.setFilter(selection, ["all", ["==", ["geometry-type"], "Point"], ["==", ["get", "id"], selected ?? ""]]);
      map.setPaintProperty(fill, "fill-opacity", ["case", ["==", ["get", "id"], selected ?? ""], .7,
        ["interpolate", ["linear"], ["coalesce", ["get", "intensity"], 0], 0, .19, 1, .52]]);
    };
    const click = ({ point }: MapMouseEvent) => {
      const active = [points, fill].filter((layer) => map.getLayer(layer));
      const id = active.length ? map.queryRenderedFeatures(point, { layers: active })[0]?.properties?.id : undefined;
      if (typeof id === "string") pick?.(id);
    };
    if (map.isStyleLoaded() || map.getSource(source)) sync();
    map.on("style.load", sync);
    map.on("click", click);
    return () => { map.off("style.load", sync); map.off("click", click); };
  }, [data, map, dark, selected, pick]);
  useEffect(() => {
    if (!map || !raster) return;
    const id = "eq-lab-raster";
    const sync = () => {
      if (map.getSource(id)) return;
      map.addSource(id, { type: "raster", tiles: [raster.tiles], tileSize: 256, bounds: raster.bounds,
        minzoom: raster.minzoom, maxzoom: raster.maxzoom });
      map.addLayer({ id, source: id, type: "raster", paint: { "raster-resampling": "nearest", "raster-fade-duration": 0 } });
    };
    const inspect = ({ lngLat }: MapMouseEvent) => sample?.(lngLat.lng, lngLat.lat);
    if (map.isStyleLoaded() || map.getSource(source)) sync();
    map.on("style.load", sync);
    map.on("click", inspect);
    return () => {
      map.off("style.load", sync);
      map.off("click", inspect);
      if (map.getLayer(id)) map.removeLayer(id);
      if (map.getSource(id)) map.removeSource(id);
    };
  }, [map, raster, sample]);
  return <div className="lab-map-frame" aria-label={title} role="group" data-map-status={status}>
    <MapView overlays={overlays} bounds={bounds} fitKey={bounds?.join(",")} dark={dark} vector reduced
      selected={null} actions={actions} retry={retry} onMap={setMap} onStatus={setStatus}
      onCandidates={ignore} onCamera={ignore} onSelect={ignore}/>
    <div className="lab-map-toolbar">
      <button type="button" onClick={() => actions.current?.zoom(1)} aria-label={t("Yakınlaştır", "Zoom in")}><Plus size={17}/></button>
      <button type="button" onClick={() => actions.current?.zoom(-1)} aria-label={t("Uzaklaştır", "Zoom out")}><Minus size={17}/></button>
      <button type="button" onClick={() => actions.current?.fit()} aria-label={t("Araştırma alanına dön", "Fit study area")}><Crosshair size={17}/></button>
    </div>
    {status === "loading" && <p className="lab-map-state" role="status">{t("Harita hazırlanıyor…", "Preparing map…")}</p>}
    {status === "fallback" && <p className="lab-map-state" role="status">{t("Temel harita sınırlı", "Limited basemap")}</p>}
    {status === "unavailable" && <div className="lab-map-state" role="status">{t("Harita kullanılamıyor. Tabloyu kullanabilirsiniz.", "Map unavailable. The table is available.")}
      <button onClick={() => setRetry((value) => value + 1)}>{t("Tekrar dene", "Retry")}</button></div>}
  </div>;
}
