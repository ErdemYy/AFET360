"use client";

import { useEffect, useRef, useState, type RefObject } from "react";
import type { Map as MapInstance, StyleSpecification, MapLayerMouseEvent, GeoJSONSource, MapGeoJSONFeature } from "maplibre-gl";
import { collection, empty, layers, type Collection, type Layer, type Selection } from "./catalog";
import "maplibre-gl/dist/maplibre-gl.css";

export const colors: Record<Layer, string> = {
  aoi: "#00e5dc", reference: "#9aaebd", grid: "#62bfc3", availability: "#86939e",
  "firms-historical": "#ff923e", "firms-live": "#ffbd68",
  "weather-live": "#43baff", "weather-historical": "#237adc", usgs: "#ad83ff",
};
export type Bounds = [number, number, number, number];
interface Overlay { data: Collection; visible: boolean; opacity: number }
export interface MapActions {
  zoom: (amount: number) => void; fit: () => void; north: () => void; fly: (point: [number, number]) => void;
}
interface Props {
  overlays: Record<Layer, Overlay>; bounds?: Bounds; dark: boolean; vector: boolean; reduced: boolean;
  selected: Selection | null; actions: RefObject<MapActions | null>; onSelect: (selection: Selection) => void;
  onCandidates: (items: Selection[]) => void;
  onCamera: (point: [number, number], zoom: number, bearing: number, extent: Bounds) => void;
  onStatus: (status: "loading" | "ready" | "fallback" | "unavailable") => void; retry: number;
}

const priority: Layer[] = ["firms-live", "firms-historical", "usgs", "weather-live", "weather-historical", "grid"];
const hitLayer = (layer: Layer) => layer === "grid" ? "af-grid-fill" : `af-${layer}`;
const renderData = (data: Collection): Collection => collection(data.features.map((feature) => ({
  ...feature, properties: { ...feature.properties, af_feature_id: feature.id },
})));
const background = (dark: boolean): StyleSpecification => ({
  version: 8, sources: {}, transition: {duration:0,delay:0},
  layers: [{ id: "af-background", type: "background", paint: { "background-color": dark ? "#112530" : "#dbe8eb" } }],
});
const firmsLayers = new Set<Layer>(["firms-historical", "firms-live"]);
const tileOrigin = "https://tiles.openfreemap.org";
const palette = (style: StyleSpecification, dark: boolean): StyleSpecification => ({
  ...style,
  layers: style.layers.map((layer) => {
    if (layer.id === "background" && layer.type === "background") {
      return { ...layer, paint: { ...layer.paint, "background-color": dark ? "#233e46" : "#ebeee7" } };
    }
    if (layer.id === "water" && layer.type === "fill") {
      return { ...layer, paint: { ...layer.paint, "fill-color": dark ? "#0b253a" : "#a9cbd9" } };
    }
    if (layer.type === "line" && /^(boundary|admin)/.test(layer.id)) {
      return { ...layer, paint: { ...layer.paint, "line-opacity": dark ? 0.26 : 0.4 } };
    }
    if (layer.type === "symbol" && ["place_city", "place_town", "place_suburb", "place_village"].includes(layer.id)) {
      return { ...layer, paint: { ...layer.paint, "text-color": dark ? "#d5e4e7" : "#314952", "text-halo-color": dark ? "#1b333d" : "#f3f2e8", "text-halo-width": 1.4 } };
    }
    return layer;
  }),
});
export function MapView(props: Props) {
  const element = useRef<HTMLDivElement>(null);
  const mapRef = useRef<MapInstance | null>(null);
  const live = useRef(props);
  const appliedData = useRef(new Map<Layer, Collection>());
  const [initialized, setInitialized] = useState(false);
  useEffect(() => { live.current = props; });

  useEffect(() => {
    let disposed = false;
    let map: MapInstance | undefined;
    let observer: ResizeObserver | undefined;
    let fitted = false;
    const elementNode = element.current;
    if (!elementNode) return;
    import("maplibre-gl").then(({ Map, ScaleControl, setWorkerUrl }) => {
      if (disposed) return;
      setWorkerUrl(new URL("maplibre-gl/dist/maplibre-gl-worker.mjs", import.meta.url).toString());
      map = new Map({
        container: elementNode, style: background(live.current.dark), center: [0, 0], zoom: 1,
        attributionControl: false, maxPitch: 0, maxZoom: 18, canvasContextAttributes: { antialias: true },
        transformRequest: (url) => ({ url: new URL(url).origin === tileOrigin ? url : "data:application/json,{}" }),
      });
      mapRef.current = map;
      map.addControl(new ScaleControl({ maxWidth: 105, unit: "metric" }), "bottom-left");
      const canvas = map.getCanvas();
      canvas.setAttribute("aria-label", "AFET360 · MapLibre");
      const instance = map;
      const motion = () => live.current.reduced || matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 450;
      const fit = (duration: number) => {
        const bounds = live.current.bounds;
        const width = elementNode.clientWidth;
        const height = elementNode.clientHeight;
        if (!bounds || width < 160 || height < 180) return;
        instance.fitBounds(bounds, { padding: { top: 35, bottom: Math.min(100, height / 5), left: Math.min(64, width / 7), right: Math.min(64, width / 7) }, duration, maxZoom: 12 });
        fitted = true;
      };
      observer = new ResizeObserver(() => { instance.resize(); if (!fitted) fit(0); });
      observer.observe(elementNode);
      live.current.actions.current = {
        fit: () => fit(motion()),
        zoom: (delta) => instance.easeTo({ zoom: instance.getZoom() + delta, duration: motion() }),
        north: () => instance.resetNorth({ duration: motion() }),
        fly: (point) => instance.easeTo({ center: point, zoom: Math.max(8, instance.getZoom()), duration: motion() }),
      };
      const updateCamera = () => {
        const { lng, lat } = instance.getCenter();
        const extent = instance.getBounds();
        live.current.onCamera([lng, lat], instance.getZoom(), instance.getBearing(),
          [extent.getWest(), extent.getSouth(), extent.getEast(), extent.getNorth()]);
      };
      const hit = (event: MapLayerMouseEvent) => {
        const active = priority.filter((layer) => live.current.overlays[layer].visible && live.current.overlays[layer].opacity > 0 && instance.getLayer(hitLayer(layer)));
        if (!active.length) return;
        const { x, y } = event.point;
        const found = instance.queryRenderedFeatures([[x - 8, y - 8], [x + 8, y + 8]], { layers: active.map(hitLayer) });
        const foundLayer = (layer: Layer) => found.find((item: MapGeoJSONFeature) => item.layer.id === hitLayer(layer));
        const layer = active.find((candidate) => foundLayer(candidate));
        if (layer && firmsLayers.has(layer)) {
          const matches = new globalThis.Map<string, Selection>();
          for (const candidate of active.filter((id) => firmsLayers.has(id))) {
            const hitIds = new Set(found.filter((item) => item.layer.id === hitLayer(candidate)).map((item) => item.properties.af_feature_id));
            for (const feature of live.current.overlays[candidate].data.features) {
              if (hitIds.has(feature.id)) matches.set(feature.id,{layer:candidate,feature});
            }
          }
          if (matches.size > 1) {
            live.current.onCandidates([...matches.values()]);
            return;
          }
        }
        const match = layer && foundLayer(layer);
        const feature = layer && live.current.overlays[layer].data.features.find((item) => item.id === match?.properties.af_feature_id);
        if (layer && feature) live.current.onSelect({ layer, feature });
      };
      instance.on("click", hit);
      let hovered: string | number | undefined;
      instance.on("mousemove", (event) => {
        const active = priority.filter((layer) => live.current.overlays[layer].visible &&
          live.current.overlays[layer].opacity > 0 && instance.getLayer(hitLayer(layer)));
        const matches = active.length ? instance.queryRenderedFeatures(event.point, {
          layers: active.map(hitLayer),
        }) : [];
        canvas.style.cursor = matches.length ? "pointer" : "";
        const id = matches.find((item) => item.layer.id === "af-grid-fill")?.id;
        if (instance.getSource("af-grid") && id !== hovered) {
          if (hovered !== undefined) instance.removeFeatureState({ source:"af-grid", id:hovered }, "hover");
          if (id !== undefined) instance.setFeatureState({ source:"af-grid", id }, { hover:true });
        }
        hovered = id;
      });
      instance.on("moveend", updateCamera);
      instance.on("webglcontextlost", () => live.current.onStatus("unavailable"));
      instance.on("webglcontextrestored", () => {
        live.current.onStatus(live.current.vector && instance.getStyle().sources.openmaptiles ? "ready" : "fallback");
        instance.resize();
      });
      instance.once("load", () => { fit(0); updateCamera(); setInitialized(true); });
    }).catch(() => { if (!disposed) live.current.onStatus("unavailable"); });
    return () => {
      disposed = true; observer?.disconnect(); map?.remove(); mapRef.current = null; live.current.actions.current = null;
    };
  }, []);

  const { dark, vector, retry } = props;
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !initialized) return;
    let settled = false;
    const cleanup = () => { clearTimeout(timeout); map.off("error", failed); map.off("idle", ready); };
    const fallback = () => {
      if (settled) return;
      settled = true; cleanup(); appliedData.current.clear(); map.setStyle(background(dark), { diff: false });
      live.current.onStatus("fallback");
    };
    const ready = () => {
      if (settled) return;
      settled = true; cleanup(); live.current.onStatus("ready");
    };
    const failed = () => fallback();
    const timeout = setTimeout(fallback, 9500);
    if (!vector) { fallback(); return cleanup; }
    live.current.onStatus("loading");
    appliedData.current.clear();
    map.on("error", failed);
    map.on("idle", ready);
    map.setStyle(`${tileOrigin}/styles/${dark ? "fiord" : "positron"}`, {
      diff: false, transformStyle: (_, style) => palette(style, dark),
    });
    return cleanup;
  }, [initialized, dark, vector, retry]);

  const { overlays, selected, bounds } = props;
  const firstBounds = useRef(false);
  useEffect(() => {
    if (initialized && bounds && !firstBounds.current) {
      firstBounds.current = true;
      live.current.actions.current?.fit();
    }
  }, [initialized, bounds]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !initialized) return;
    const sync = () => {
      for (const layer of layers) {
        const id = `af-${layer}`;
        const overlay = overlays[layer];
        const isPoint = priority.includes(layer) && layer !== "grid";
        const isFill = layer === "grid" || layer === "aoi";
        const fillId = `${id}-fill`;
        if (!map.getSource(id)) {
          map.addSource(id, { type: "geojson", data: renderData(overlay.data), promoteId:"af_feature_id" });
          appliedData.current.set(layer, overlay.data);
          if (isFill || layer === "availability") map.addLayer({ id: fillId, source: id, type: "fill", paint: { "fill-color": colors[layer], "fill-opacity": 0 } });
          if (isPoint) {
            if (layer.startsWith("weather")) map.addLayer({ id: `${id}-link`, source: id, type: "line", filter: ["==", ["geometry-type"], "LineString"],
              paint: { "line-color": colors[layer], "line-dasharray": [2, 2], "line-width": 1.5 } });
            map.addLayer({ id, source: id, type: "circle", filter: ["==", ["geometry-type"], "Point"],
              paint: { "circle-color": ["case", ["boolean", ["get", "request_marker"], false], dark ? "#112530" : "#dbe8eb", colors[layer]],
                "circle-radius": firmsLayers.has(layer) ? ["interpolate", ["linear"], ["zoom"], 6, 2.4, 10, 3.4, 14, 5.5] : 6, "circle-stroke-color": layer.startsWith("weather") ? colors[layer] : "#091a26", "circle-stroke-width": 1.5 } });
          } else {
            map.addLayer({ id, source: id, type: "line", paint: {
              "line-color": layer === "grid" ? (dark ? "#71b1b7" : "#3e7983") : colors[layer],
              "line-width": layer === "aoi" ? 2.6 : layer === "grid" ? ["interpolate", ["linear"], ["zoom"], 6, 0.38, 9, 0.68, 14, 1.15] : 1.1,
              ...(layer === "reference" || layer === "availability" ? { "line-dasharray": [2, 2] } : {}),
            } });
          }
        } else if (appliedData.current.get(layer) !== overlay.data) {
          void map.getSource<GeoJSONSource>(id)?.setData(renderData(overlay.data));
          appliedData.current.set(layer, overlay.data);
        }
        const visibility = overlay.visible && overlay.opacity > 0 ? "visible" : "none";
        map.setLayoutProperty(id, "visibility", visibility);
        map.setPaintProperty(id, isPoint ? "circle-opacity" : "line-opacity", overlay.opacity);
        if (isPoint) map.setPaintProperty(id, "circle-stroke-opacity", overlay.opacity);
        if (isFill || layer === "availability") {
          map.setLayoutProperty(fillId, "visibility", visibility);
          map.setPaintProperty(fillId, "fill-opacity", layer === "grid"
            ? ["case", ["boolean", ["feature-state", "hover"], false], overlay.opacity * .14, 0]
            : overlay.opacity * (layer === "aoi" ? 0.055 : 0.16));
        }
        if (layer.startsWith("weather")) {
          map.setLayoutProperty(`${id}-link`, "visibility", visibility);
          map.setPaintProperty(`${id}-link`, "line-opacity", overlay.opacity * 0.8);
        }
      }
      if (!map.getSource("af-selection")) {
        map.addSource("af-selection", { type: "geojson", data: empty });
        map.addLayer({ id: "af-selected-area", source: "af-selection", type: "fill", filter: ["==", ["geometry-type"], "Polygon"], paint: { "fill-color": "#04e2dd", "fill-opacity": 0.13 } });
        map.addLayer({ id: "af-selected-casing", source: "af-selection", type: "line", paint: { "line-color": dark ? "#08212e" : "#e8f6f5", "line-width": 5 } });
        map.addLayer({ id: "af-selected-outline", source: "af-selection", type: "line", paint: { "line-color": dark ? "#45ffec" : "#006e78", "line-width": 2.7 } });
        map.addLayer({ id: "af-selected-point", source: "af-selection", type: "circle", filter: ["==", ["geometry-type"], "Point"], paint: { "circle-color": "#ffffff", "circle-opacity": 0.15, "circle-radius": 11, "circle-stroke-color": "#ffffff", "circle-stroke-width": 2 } });
      }
      void map.getSource<GeoJSONSource>("af-selection")?.setData(selected ? collection([selected.feature]) : empty);
    };
    if (map.isStyleLoaded() || map.getSource("af-selection")) sync();
    map.on("style.load", sync);
    return () => { map.off("style.load", sync); };
  }, [initialized, overlays, selected, dark]);
  return <div className="geo-canvas" ref={element} data-testid="map-canvas" />;
}
