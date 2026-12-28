"use client";

import { useEffect, useRef, useState, type RefObject } from "react";
import type { Map as MapInstance, StyleSpecification, MapLayerMouseEvent, GeoJSONSource, MapGeoJSONFeature } from "maplibre-gl";
import { collection, empty, layers, type Collection, type Layer, type Selection } from "./catalog";
import type { TerrainDisplayManifest, TerrainOverlayId, TerrainTool } from "./terrain";
import "maplibre-gl/dist/maplibre-gl.css";

export const colors: Record<Layer, string> = {
  aoi: "#00e5dc", reference: "#9aaebd", grid: "#62bfc3", availability: "#86939e",
  "firms-historical": "#ff923e", "firms-live": "#ffbd68",
  "weather-live": "#43baff", "weather-historical": "#237adc", usgs: "#ad83ff",
};
export type Bounds = [number, number, number, number];
interface Overlay { data: Collection; visible: boolean; opacity: number; featureStroke?: boolean }
export interface MapTerrainProps {
  mode3d: boolean;
  exaggeration: number;
  manifest?: TerrainDisplayManifest;
  visibility: Record<TerrainOverlayId, boolean>;
  opacity: Record<TerrainOverlayId, number>;
  contours?: Collection;
  tool: TerrainTool;
  samplePoint: [number, number] | null;
  profileStart: [number, number] | null;
  profileEnd: [number, number] | null;
  profileCursorPoint: [number, number] | null;
  onPick: (point: [number, number]) => void;
}
export interface MapActions {
  zoom: (amount: number) => void; fit: (target?: Bounds) => void; north: () => void; fly: (point: [number, number]) => void;
}
interface Props {
  overlays: Record<Layer, Overlay>; bounds?: Bounds; dark: boolean; vector: boolean; reduced: boolean;
  selected: Selection | null; actions: RefObject<MapActions | null>; onSelect: (selection: Selection) => void;
  onCandidates: (items: Selection[]) => void;
  onCamera: (point: [number, number], zoom: number, bearing: number, extent: Bounds) => void;
  onStatus: (status: "loading" | "ready" | "fallback" | "unavailable") => void; retry: number;
  terrain?: MapTerrainProps;
  onMap?: (instance: MapInstance | null) => void;
  fitKey?: string;
}

const rasterTerrainLayers = ["elevation", "slope", "aspect", "hillshade"] as const;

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
const earthquakeTiles = /^\/api\/earthquake\/(?:atlas\/tiles\/\d{1,2}\/\d{1,5}\/\d{1,5}\.mvt|labs\/integration\/hazard-tile\/[0-9a-f-]{36}\/\d{1,2}\/\d{1,5}\/\d{1,5}\.png)$/i;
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
        attributionControl: false, maxPitch: 68, maxZoom: 18, canvasContextAttributes: { antialias: true },
        transformRequest: (url) => {
          try {
            const parsed = new URL(url, window.location.origin);
            if (parsed.origin === tileOrigin) return { url };
            if (parsed.origin === window.location.origin &&
                (parsed.pathname.startsWith("/api/research/terrain/") || earthquakeTiles.test(parsed.pathname))) {
              return { url: parsed.toString() };
            }
          } catch { /* Block malformed URLs */ }
          return { url: "data:application/json,{}" };
        },
      });
      mapRef.current = map;
      map.addControl(new ScaleControl({ maxWidth: 105, unit: "metric" }), "bottom-left");
      const canvas = map.getCanvas();
      canvas.setAttribute("aria-label", "AFET360 · MapLibre");
      const instance = map;
      const motion = () => live.current.reduced || matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 450;
      const fit = (duration: number, target?: Bounds) => {
        const bounds = target ?? live.current.bounds;
        const width = elementNode.clientWidth;
        const height = elementNode.clientHeight;
        if (!bounds || width < 160 || height < 180) return;
        instance.fitBounds(bounds, { padding: { top: 35, bottom: Math.min(100, height / 5), left: Math.min(64, width / 7), right: Math.min(64, width / 7) }, duration, maxZoom: 12 });
        fitted = true;
      };
      observer = new ResizeObserver(() => { instance.resize(); if (!fitted) fit(0); });
      observer.observe(elementNode);
      live.current.actions.current = {
        fit: target => fit(motion(), target),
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
        const terrainTool = live.current.terrain?.tool;
        if (terrainTool && terrainTool !== "none") {
          live.current.terrain?.onPick([event.lngLat.lng, event.lngLat.lat]);
          return;
        }
        const active = priority.concat(layers.filter(id => live.current.overlays[id].featureStroke)).filter((layer) => live.current.overlays[layer].visible && live.current.overlays[layer].opacity > 0 && instance.getLayer(hitLayer(layer)));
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
        const terrainTool = live.current.terrain?.tool;
        if (terrainTool && terrainTool !== "none") {
          canvas.style.cursor = "crosshair";
          if (hovered !== undefined && instance.getSource("af-grid")) {
            instance.removeFeatureState({ source:"af-grid", id:hovered }, "hover");
            hovered = undefined;
          }
          return;
        }
        const active = priority.concat(layers.filter(id => live.current.overlays[id].featureStroke)).filter((layer) => live.current.overlays[layer].visible &&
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
      instance.once("load", () => { fit(0); updateCamera(); setInitialized(true); live.current.onMap?.(instance); });
    }).catch(() => { if (!disposed) live.current.onStatus("unavailable"); });
    return () => {
      disposed = true; observer?.disconnect(); live.current.onMap?.(null); map?.remove(); mapRef.current = null; live.current.actions.current = null;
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

  const { overlays, selected, bounds, terrain, fitKey } = props;
  const mode3d = terrain?.mode3d ?? false;
  const fittedKey = useRef<string | undefined>(undefined);
  const prevMode3d = useRef(false);
  useEffect(() => {
    const request = fitKey ?? "";
    if (initialized && bounds && fittedKey.current !== request) {
      fittedKey.current = request;
      live.current.actions.current?.fit();
    }
  }, [initialized, bounds, fitKey]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !initialized) return;
    if (prevMode3d.current === mode3d) return;
    prevMode3d.current = mode3d;
    const duration = live.current.reduced || matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 450;
    map.easeTo({ pitch: mode3d ? 54 : 0, duration });
  }, [initialized, mode3d]);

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
              "line-color": overlay.featureStroke ? ["get", "stroke"] : layer === "grid" ? (dark ? "#71b1b7" : "#3e7983") : colors[layer],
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

      // Phase 3C Terrain Integration (real 3D DEM, raster overlays, contours, sample/profile markers)
      if (terrain) {
        const ready = terrain.manifest?.status === "DISPLAY_READY";
        const origin = window.location.origin;
        const minzoom = terrain.manifest?.min_zoom ?? 6;
        const maxzoom = terrain.manifest?.max_zoom ?? 13;
        const tBounds = terrain.manifest?.bounds_wgs84;
        const anchor = map.getLayer("af-aoi-fill") ? "af-aoi-fill" : undefined;

        if (ready && terrain.mode3d) {
          if (!map.getSource("af-terrain-dem")) {
            map.addSource("af-terrain-dem", {
              type: "raster-dem",
              tiles: [`${origin}/api/research/terrain/tiles/dem-terrarium/{z}/{x}/{y}.png`],
              tileSize: 256,
              encoding: "terrarium",
              minzoom,
              maxzoom,
              ...(tBounds ? { bounds: tBounds } : {}),
            });
          }
          map.setTerrain({ source: "af-terrain-dem", exaggeration: terrain.exaggeration });
        } else if (map.getTerrain()) {
          map.setTerrain(null);
        }

        for (const rLayer of rasterTerrainLayers) {
          const sid = `af-terrain-${rLayer}`;
          const visible = ready && terrain.visibility[rLayer] && terrain.opacity[rLayer] > 0;
          if (visible && !map.getSource(sid)) {
            map.addSource(sid, {
              type: "raster",
              tiles: [`${origin}/api/research/terrain/tiles/${rLayer}/{z}/{x}/{y}.png`],
              tileSize: 256,
              minzoom,
              maxzoom,
              ...(tBounds ? { bounds: tBounds } : {}),
            });
            map.addLayer(
              {
                id: sid,
                type: "raster",
                source: sid,
                paint: {
                  "raster-opacity": terrain.opacity[rLayer] / 100,
                  "raster-fade-duration": 0,
                  "raster-resampling": rLayer === "aspect" ? "nearest" : "linear",
                },
              },
              anchor,
            );
          } else if (map.getLayer(sid)) {
            map.setLayoutProperty(sid, "visibility", visible ? "visible" : "none");
            map.setPaintProperty(sid, "raster-opacity", terrain.opacity[rLayer] / 100);
          }
        }

        const contourVisible = ready && terrain.visibility.contours && terrain.opacity.contours > 0;
        if (!map.getSource("af-terrain-contours")) {
          map.addSource("af-terrain-contours", { type: "geojson", data: terrain.contours ?? empty });
          map.addLayer(
            {
              id: "af-terrain-contours-line",
              type: "line",
              source: "af-terrain-contours",
              layout: { visibility: contourVisible ? "visible" : "none" },
              paint: {
                "line-color": dark ? "#d9c79b" : "#6c5938",
                "line-width": ["case", ["==", ["%", ["coalesce", ["get", "elevation_m"], 0], 500], 0], 1.45, 0.7],
                "line-opacity": (terrain.opacity.contours / 100) * (dark ? 0.72 : 0.65),
              },
            },
            anchor,
          );
        } else {
          void map.getSource<GeoJSONSource>("af-terrain-contours")?.setData(terrain.contours ?? empty);
          map.setLayoutProperty("af-terrain-contours-line", "visibility", contourVisible ? "visible" : "none");
          map.setPaintProperty("af-terrain-contours-line", "line-opacity", (terrain.opacity.contours / 100) * (dark ? 0.72 : 0.65));
        }

        const analysisFeatures = [];
        if (terrain.profileStart && terrain.profileEnd) {
          analysisFeatures.push({
            type: "Feature" as const,
            id: "profile-line",
            geometry: { type: "LineString" as const, coordinates: [terrain.profileStart, terrain.profileEnd] },
            properties: { kind: "profile-line" },
          });
        }
        if (terrain.profileStart) {
          analysisFeatures.push({
            type: "Feature" as const,
            id: "profile-start",
            geometry: { type: "Point" as const, coordinates: terrain.profileStart },
            properties: { kind: "profile-end" },
          });
        }
        if (terrain.profileEnd) {
          analysisFeatures.push({
            type: "Feature" as const,
            id: "profile-end",
            geometry: { type: "Point" as const, coordinates: terrain.profileEnd },
            properties: { kind: "profile-end" },
          });
        }
        if (terrain.profileCursorPoint) {
          analysisFeatures.push({
            type: "Feature" as const,
            id: "profile-cursor",
            geometry: { type: "Point" as const, coordinates: terrain.profileCursorPoint },
            properties: { kind: "profile-cursor" },
          });
        }
        if (terrain.samplePoint) {
          analysisFeatures.push({
            type: "Feature" as const,
            id: "sample-point",
            geometry: { type: "Point" as const, coordinates: terrain.samplePoint },
            properties: { kind: "sample-point" },
          });
        }
        if (!map.getSource("af-terrain-analysis")) {
          map.addSource("af-terrain-analysis", { type: "geojson", data: empty });
          map.addLayer({
            id: "af-terrain-profile-line",
            type: "line",
            source: "af-terrain-analysis",
            filter: ["==", ["get", "kind"], "profile-line"],
            paint: { "line-color": "#00e5dc", "line-width": 2.8, "line-dasharray": [2, 1.5] },
          });
          map.addLayer({
            id: "af-terrain-profile-endpoints",
            type: "circle",
            source: "af-terrain-analysis",
            filter: ["==", ["get", "kind"], "profile-end"],
            paint: { "circle-color": "#00e5dc", "circle-radius": 5.5, "circle-stroke-color": "#08212e", "circle-stroke-width": 2 },
          });
          map.addLayer({
            id: "af-terrain-profile-cursor",
            type: "circle",
            source: "af-terrain-analysis",
            filter: ["==", ["get", "kind"], "profile-cursor"],
            paint: { "circle-color": "#ffbd68", "circle-radius": 6, "circle-stroke-color": "#08212e", "circle-stroke-width": 2 },
          });
          map.addLayer({
            id: "af-terrain-sample-point",
            type: "circle",
            source: "af-terrain-analysis",
            filter: ["==", ["get", "kind"], "sample-point"],
            paint: { "circle-color": "#45ffec", "circle-radius": 6.5, "circle-stroke-color": "#08212e", "circle-stroke-width": 2.2 },
          });
        }
        void map.getSource<GeoJSONSource>("af-terrain-analysis")?.setData(collection(analysisFeatures));
      }
    };
    if (map.isStyleLoaded() || map.getSource("af-selection")) sync();
    map.on("style.load", sync);
    return () => { map.off("style.load", sync); };
  }, [initialized, overlays, selected, dark, terrain]);
  return <div className="geo-canvas" ref={element} data-testid="map-canvas" />;
}
