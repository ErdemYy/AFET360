"use client";

import { Crosshair, Minus, Navigation, Plus } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import type { FeatureCollection, Geometry } from "geojson";
import type { GeoJSONSource, Map as Instance, MapMouseEvent, ErrorEvent, FilterSpecification } from "maplibre-gl";
import { eventSymbol, tileLayers, type Row } from "../../lib/flood";
import { empty, layers, type Layer } from "../workspace/catalog";
import { MapView, type Bounds, type MapActions } from "../workspace/map-view";
import type { View } from "./ui";

export const national: Bounds = [25.6654, 35.8077, 44.8177, 42.1048];
const overlays = Object.fromEntries(layers.map((layer) => [layer, { data: empty, visible: false, opacity: 0 }])) as Record<Layer, { data: typeof empty; visible: boolean; opacity: number }>;
const initialEvents: FeatureCollection = { type: "FeatureCollection", features: [] };
type LayerId = typeof tileLayers[number];
export type Hit = { layer: LayerId | "events"; properties: Row; id?: string };
export type Visibility = Record<LayerId | "events", boolean>;
export const initialVisibility: Visibility = { provinces: true, hydrobasins_l6: true, hydrobasins_l8: false, hydrorivers: false, events: true };
const zooms: Record<LayerId, number> = { provinces: 4, hydrobasins_l6: 4, hydrobasins_l8: 6, hydrorivers: 5 };
const colors = {
  dark: { provinces: "#9eb8ca", hydrobasins_l6: "#68e0d4", hydrobasins_l8: "#e4ac78", hydrorivers: "#8dceff", point: "#a5ddfa", approximate: "#dbbdf9", context: "#b2bec8" },
  light: { provinces: "#536776", hydrobasins_l6: "#006c67", hydrobasins_l8: "#8a4921", hydrorivers: "#1c6392", point: "#156c8b", approximate: "#713499", context: "#536776" },
};
const renderId = (layer: string) => "flood-research-" + layer;
const eventSource = renderId("events");
const geometryFilter = (types: string[]): FilterSpecification => ["in", ["geometry-type"], ["literal", types]];

export function FloodMap({ model, visible, opacity, events = initialEvents, onHit, onBounds, selected, vector = true }: {
  model: View; visible: Visibility; opacity: number; events?: FeatureCollection<Geometry | null>; onHit: (hit: Hit) => void;
  onBounds?: (bounds: Bounds) => void; selected?: string; vector?: boolean;
}) {
  const { dark, t, preferences } = model;
  const [map, setMap] = useState<Instance | null>(null);
  const [baseStatus, setBaseStatus] = useState("loading");
  const [tileError, setTileError] = useState(false);
  const [revision, retry] = useState(0);
  const actions = useRef<MapActions>(null);
  const live = useRef(onHit);
  useEffect(() => { live.current = onHit; }, [onHit]);

  useEffect(() => {
    if (!map) return;
    const palette = colors[dark ? "dark" : "light"];
    const update = () => {
      for (const layer of tileLayers) {
        const id = renderId(layer);
        if (!map.getSource(id)) {
          map.addSource(id, {
            type: "vector", tiles: [location.origin + "/api/flood/map/tiles/" + layer + "/{z}/{x}/{y}.mvt"],
            minzoom: zooms[layer], maxzoom: 14,
          });
          map.addLayer({ id, type: "line", source: id, "source-layer": layer,
            minzoom: zooms[layer], paint: { "line-width": layer === "hydrorivers" ? 1.35 : 1.1 } });
        }
        map.setLayoutProperty(id, "visibility", visible[layer] ? "visible" : "none");
        map.setPaintProperty(id, "line-color", palette[layer]);
        map.setPaintProperty(id, "line-opacity", opacity);
      }
      const data: FeatureCollection = { ...events, features: events.features.flatMap((item) => item.geometry ? [{
        ...item, geometry: item.geometry, properties: { ...item.properties, flood_id: String(item.id ?? item.properties?.event_uid ?? ""), symbol: eventSymbol(item.properties ?? {}) },
      }] : []) };
      if (!map.getSource(eventSource)) {
        map.addSource(eventSource, { type: "geojson", data });
        map.addLayer({ id: renderId("event-context"), type: "line", source: eventSource,
          filter: geometryFilter(["Polygon", "LineString"]),
          paint: { "line-dasharray": [2, 2], "line-width": 2 } });
        map.addLayer({ id: renderId("event-point"), type: "circle", source: eventSource,
          filter: geometryFilter(["Point", "MultiPoint"]), paint: {
            "circle-radius": ["match", ["get", "symbol"], "exact", 5, 7], "circle-stroke-width": 2,
          } });
        map.addLayer({ id: renderId("event-selected"), type: "circle", source: eventSource,
          paint: { "circle-radius": 11, "circle-opacity": 0, "circle-stroke-width": 2.5 } });
      } else void map.getSource<GeoJSONSource>(eventSource)?.setData(data);
      for (const suffix of ["event-context", "event-point", "event-selected"]) map.setLayoutProperty(renderId(suffix), "visibility", visible.events ? "visible" : "none");
      map.setPaintProperty(renderId("event-context"), "line-color", palette.context);
      map.setPaintProperty(renderId("event-context"), "line-opacity", opacity);
      map.setPaintProperty(renderId("event-point"), "circle-color", ["match", ["get", "symbol"], "exact", palette.point, "approximate", palette.approximate, palette.context]);
      map.setPaintProperty(renderId("event-point"), "circle-opacity", ["match", ["get", "symbol"], "exact", opacity, 0]);
      map.setPaintProperty(renderId("event-point"), "circle-stroke-color", ["match", ["get", "symbol"], "exact", palette.point, "approximate", palette.approximate, palette.context]);
      map.setPaintProperty(renderId("event-point"), "circle-stroke-opacity", opacity);
      map.setPaintProperty(renderId("event-selected"), "circle-stroke-color", palette.hydrobasins_l6);
      map.setFilter(renderId("event-selected"), ["all", ["==", ["geometry-type"], "Point"], ["==", ["get", "flood_id"], selected || "__none__"]]);
    };
    if (map.isStyleLoaded() || map.getSource(eventSource)) update();
    map.on("style.load", update);
    return () => { map.off("style.load", update); };
  }, [map, dark, events, opacity, visible, selected, revision]);

  useEffect(() => {
    if (!map) return;
    const hitLayers = [...tileLayers.map(renderId), renderId("event-context"), renderId("event-point")];
    const hits = ({ point }: MapMouseEvent) => {
      const active = hitLayers.filter((id) => map.getLayer(id));
      return active.length ? map.queryRenderedFeatures([[point.x - 4, point.y - 4], [point.x + 4, point.y + 4]], { layers: active }) : [];
    };
    const click = (event: MapMouseEvent) => {
      const feature = hits(event)[0];
      if (feature) live.current({ layer: feature.source === eventSource ? "events" : feature.source.replace("flood-research-", "") as LayerId,
        properties: feature.properties, id: String(feature.properties.flood_id ?? feature.id ?? "") || undefined });
    };
    const hover = (event: MapMouseEvent) => { map.getCanvas().style.cursor = hits(event).length ? "pointer" : ""; };
    const error = (event: ErrorEvent & { sourceId?: string }) => {
      if (event.sourceId?.startsWith("flood-research-")) setTileError(true);
    };
    map.on("click", click); map.on("mousemove", hover); map.on("error", error);
    return () => { map.off("click", click); map.off("mousemove", hover); map.off("error", error); };
  }, [map]);

  const zoom = (amount: number) => actions.current?.zoom(amount);
  return <>
    <MapView bounds={national} overlays={overlays} onMap={setMap} dark={dark} vector={vector} reduced={preferences.reduce}
      selected={null} actions={actions} onStatus={setBaseStatus} retry={revision} onSelect={() => {}} onCandidates={() => {}}
      onCamera={(_point, _zoom, _bearing, extent) => onBounds?.(extent)}/>
    <div className="atlas-map-controls" data-map-status={baseStatus}>
      <button aria-label={t("Yakınlaştır", "Zoom in")} onClick={() => zoom(1)} disabled={!map}><Plus size={16}/></button>
      <button aria-label={t("Uzaklaştır", "Zoom out")} onClick={() => zoom(-1)} disabled={!map}><Minus size={16}/></button>
      <button aria-label={t("Türkiye görünümüne dön", "Fit Türkiye extent")} onClick={() => actions.current?.fit()} disabled={!map}><Crosshair size={16}/></button>
      <button aria-label={t("Kuzeye döndür", "Reset north")} onClick={() => actions.current?.north()} disabled={!map}><Navigation size={16}/></button>
    </div>
    <div className="atlas-map-status" role="status">
      {baseStatus === "loading" && t("Harita yükleniyor…", "Loading map…")}
      {baseStatus === "fallback" && vector && t("Nötr altlık", "Neutral basemap")}
      {baseStatus === "unavailable" && t("Harita kullanılamıyor. Kayıt kataloğu erişilebilir.", "Map unavailable. The record catalogue is accessible.")}
      {tileError && t("Bazı araştırma karoları alınamadı.", "Some research tiles could not be loaded.")}
      {(tileError || baseStatus === "unavailable") && <button onClick={() => { setTileError(false); retry((n) => n + 1); }}>{t("Yeniden dene", "Retry")}</button>}
    </div>
    <div className="atlas-attribution">
      {baseStatus === "ready" && <><a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">© OpenStreetMap</a> · <a href="https://openfreemap.org/" target="_blank" rel="noreferrer">OpenFreeMap</a> · OpenMapTiles · </>}
      {visible.provinces && "geoBoundaries · "}{(visible.hydrobasins_l6 || visible.hydrobasins_l8 || visible.hydrorivers) && "HydroSHEDS"}
    </div>
    <div className="atlas-legend">
      {visible.events && <><span><i style={{ background: colors[dark ? "dark" : "light"].point }}/>{t("Kesin nokta sınıfı", "Exact point class")}</span>
        <span><i style={{ border: `2px solid ${colors[dark ? "dark" : "light"].approximate}` }}/>{t("Yaklaşık nokta", "Approximate point")}</span>
        <span>{t("Kesik çizgi · bölgesel bağlam", "Dashed line · regional context")}</span></>}
      {tileLayers.filter((layer) => visible[layer]).map((layer) => <span key={layer}><i style={{ background: colors[dark ? "dark" : "light"][layer] }}/>{layerLabels(t)[layer]}</span>)}
    </div>
  </>;
}
export const layerLabels = (t: View["t"]) => ({
  provinces: t("İl geometrileri", "Province geometry"), hydrobasins_l6: "HydroBASINS L6", hydrobasins_l8: "HydroBASINS L8",
  hydrorivers: "HydroRIVERS", events: t("Tarihsel taşkın kayıtları", "Historical flood records"),
});
