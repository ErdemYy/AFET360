"use client";

import { useEffect, useMemo, useRef, useState, type RefObject } from "react";
import type { FeatureCollection } from "geojson";
import type { ExpressionSpecification, GeoJSONSource, Map as MapInstance, MapMouseEvent } from "maplibre-gl";
import { collection, empty, layers, type Layer } from "../../workspace/catalog";
import { MapView, type Bounds, type MapActions, type MapTerrainProps } from "../../workspace/map-view";
import type { AtlasEvent, AtlasFaults } from "../../../lib/earthquake-atlas";

export type AtlasMode = "magnitude" | "depth" | "time" | "provider";
export type AtlasSelection = { kind: "event"; event: AtlasEvent } | { kind: "fault"; id: string };
type MapStatus = "loading" | "ready" | "fallback" | "unavailable";
export const atlasColors = {
  dark: { magnitude: "#dbbdf9", shallow: "#a5ddfa", middle: "#7fb0fa", deep: "#bf9ae9", old: "#9cb1f0",
    recent: "#80dac4", usgs: "#a7c4f7", emsc: "#80dbc0", isc: "#c4a7ef", unknown: "#a8b7c1", fault: "#e4ac78", outline: "#0b141d" },
  light: { magnitude: "#713499", shallow: "#156c8b", middle: "#225eb2", deep: "#6c3698", old: "#65509a",
    recent: "#146e60", usgs: "#244e86", emsc: "#156c53", isc: "#68398c", unknown: "#536776", fault: "#8a4921", outline: "#f6f9fb" },
};

interface Props {
  bounds?: Bounds; cameraBounds?: Bounds; fitKey?: string; events: AtlasEvent[]; faults?: AtlasFaults;
  density?: FeatureCollection; vectorTiles?: string; onTileCount: (count: number) => void;
  displayEvents: boolean; displayFaults: boolean; displayAoi: boolean; clustered: boolean;
  opacity: number; dark: boolean; vector: boolean; reduced: boolean; retry: number;
  mode: AtlasMode; selection?: AtlasSelection; actions: RefObject<MapActions | null>; terrain?: MapTerrainProps;
  onSelection: (value: AtlasSelection) => void; onCluster: (count: number) => void;
  onCamera: (point: [number, number], zoom: number, bearing: number, extent: Bounds) => void;
  onStatus: (state: MapStatus) => void;
}

const emptyGeo: FeatureCollection = { type: "FeatureCollection", features: [] };
const eventSource = "eq-atlas-events";
const faultSource = "eq-atlas-faults";
const pointLayer = "eq-atlas-point";
const clusterLayer = "eq-atlas-cluster";
const clusterLabel = "eq-atlas-cluster-label";
const faultLayer = "eq-atlas-fault";
const selectedLayer = "eq-atlas-selected";
const selectedPointLayer = "eq-atlas-selected-point";

export const densityStops = [[0, "#afd9d0"], [10, "#5aaf9e"], [100, "#237e75"], [1000, "#125153"]] as const;

export function AtlasMap(props: Props) {
  const [map, setMap] = useState<MapInstance | null>(null);
  const live = useRef(props);
  useEffect(() => { live.current = props; }, [props]);
  const { bounds, displayAoi, events } = props;
  const overlays = useMemo(() => {
    const aoi = bounds ? collection([{
      type: "Feature", id: "atlas-aoi", properties: {},
      geometry: { type: "Polygon", coordinates: [[
        [bounds[0], bounds[1]], [bounds[2], bounds[1]], [bounds[2], bounds[3]],
        [bounds[0], bounds[3]], [bounds[0], bounds[1]],
      ]] },
    }]) : empty;
    return Object.fromEntries(layers.map((layer) => [layer, {
      data: layer === "aoi" ? aoi : empty, visible: layer === "aoi" && displayAoi, opacity: .72,
    }])) as Record<Layer, { data: typeof empty; visible: boolean; opacity: number }>;
  }, [bounds, displayAoi]);

  const points = useMemo<FeatureCollection>(() => {
    const dates = events.map(({ origin_time }) => Date.parse(origin_time));
    const low = dates.length ? Math.min(...dates) : 0;
    const span = dates.length ? Math.max(...dates) - low : 0;
    return { type: "FeatureCollection", features: events.map((event, index) => ({
      type: "Feature", id: event.canonical_event_id,
      geometry: { type: "Point", coordinates: [event.longitude, event.latitude] },
      properties: { eventId: event.canonical_event_id, magnitude: event.magnitude,
        depth: event.depth_km, provider: event.preferred_provider, age: span ? (dates[index] - low) / span : 1 },
    })) };
  }, [events]);
  const { clustered, faults, dark, mode, displayEvents, displayFaults, opacity, selection } = props;
  const previousPoints = useRef<FeatureCollection>(null);
  const previousFaults = useRef<AtlasFaults | undefined>(undefined);
  useEffect(() => {
    if (!map) return;
    const palette = dark ? atlasColors.dark : atlasColors.light;
    const color: string | ExpressionSpecification = mode === "magnitude" ? palette.magnitude :
      mode === "depth" ? ["case", ["==", ["get", "depth"], null], palette.unknown,
        ["step", ["number", ["get", "depth"], 0], palette.shallow, 10, palette.middle, 35, palette.deep]] :
        mode === "time" ? ["interpolate", ["linear"], ["get", "age"], 0, palette.old, 1, palette.recent] :
          ["match", ["get", "provider"], "usgs", palette.usgs, "emsc", palette.emsc, "isc", palette.isc, palette.unknown];
    const sync = () => {
      if (!map.getSource(faultSource)) {
        map.addSource(faultSource, { type: "geojson", data: faults ?? emptyGeo });
        previousFaults.current = faults;
        map.addLayer({ id: faultLayer, type: "line", source: faultSource, layout: { "line-join": "round" },
          paint: { "line-width": ["interpolate", ["linear"], ["zoom"], 5, 1.1, 10, 2.3] } });
        map.addLayer({ id: selectedLayer, type: "line", source: faultSource,
          paint: { "line-width": 4 } });
      } else if (previousFaults.current !== faults) {
        void map.getSource<GeoJSONSource>(faultSource)?.setData(faults ?? emptyGeo);
        previousFaults.current = faults;
      }
      if (!map.getSource(eventSource)) {
        map.addSource(eventSource, { type: "geojson", data: points, cluster: true, clusterRadius: 42, clusterMaxZoom: 10 });
        map.addSource(`${eventSource}-single`, { type: "geojson", data: points });
        previousPoints.current = points;
        map.addLayer({ id: clusterLayer, type: "circle", source: eventSource, filter: ["has", "point_count"],
          paint: { "circle-radius": ["step", ["get", "point_count"], 13, 10, 16, 50, 21], "circle-stroke-width": 1.4 } });
        if (map.getStyle().glyphs) {
          map.addLayer({ id: clusterLabel, type: "symbol", source: eventSource, filter: ["has", "point_count"],
            layout: { "text-field": ["to-string", ["get", "point_count"]], "text-size": 11 } });
        }
        for (const suffix of ["", "-single"]) {
          map.addLayer({ id: pointLayer + suffix, type: "circle", source: eventSource + suffix,
            filter: ["!", ["has", "point_count"]], paint: {
              "circle-radius": ["case", ["==", ["get", "magnitude"], null], 3,
                ["interpolate", ["linear"], ["number", ["get", "magnitude"], 0], 0, 3.5, 3, 5, 5, 8, 8, 12]],
              "circle-stroke-width": ["case", ["==", ["get", "magnitude"], null], 2, 1.1],
            } });
        }
        map.addLayer({ id: selectedPointLayer, type: "circle", source: `${eventSource}-single`,
          paint: { "circle-radius": 12, "circle-opacity": .18, "circle-stroke-width": 2.4 } });
      } else if (previousPoints.current !== points) {
        void map.getSource<GeoJSONSource>(eventSource)?.setData(points);
        void map.getSource<GeoJSONSource>(`${eventSource}-single`)?.setData(points);
        previousPoints.current = points;
      }
      for (const [layer, visible] of [[faultLayer, displayFaults], [selectedLayer, displayFaults],
        [clusterLayer, displayEvents && clustered], [clusterLabel, displayEvents && clustered && props.vector],
        [pointLayer, displayEvents && clustered], [pointLayer + "-single", displayEvents && !clustered],
        [selectedPointLayer, displayEvents]] as const) {
        if (map.getLayer(layer)) map.setLayoutProperty(layer, "visibility", visible ? "visible" : "none");
      }
      map.setFilter(selectedLayer, ["==", ["get", "segment_id"], selection?.kind === "fault" ? selection.id : ""]);
      map.setFilter(selectedPointLayer, ["==", ["get", "eventId"], selection?.kind === "event" ? selection.event.canonical_event_id : ""]);
      map.setPaintProperty(faultLayer, "line-color", palette.fault);
      map.setPaintProperty(faultLayer, "line-opacity", opacity);
      map.setPaintProperty(selectedLayer, "line-color", dark ? "#fff1c9" : "#572308");
      for (const layer of [pointLayer, pointLayer + "-single"]) {
        map.setPaintProperty(layer, "circle-color", color);
        map.setPaintProperty(layer, "circle-stroke-color", palette.outline);
        map.setPaintProperty(layer, "circle-opacity", opacity);
      }
      map.setPaintProperty(clusterLayer, "circle-color", palette.magnitude);
      map.setPaintProperty(clusterLayer, "circle-stroke-color", palette.outline);
      if (map.getLayer(clusterLabel)) map.setPaintProperty(clusterLabel, "text-color", palette.outline);
      map.setPaintProperty(selectedPointLayer, "circle-color", palette.recent);
      map.setPaintProperty(selectedPointLayer, "circle-stroke-color", palette.recent);
    };
    if (map.isStyleLoaded() || map.getSource(eventSource)) sync();
    map.on("style.load", sync);
    return () => { map.off("style.load", sync); };
  }, [map, points, faults, dark, mode, clustered, displayEvents, displayFaults, opacity, selection, props.vector]);

  const { density, vectorTiles, onTileCount } = props;
  useEffect(() => {
    if (!map || (!density && !vectorTiles)) return;
    const source = "eq-catalogue-overlay";
    const layer = `${source}-rendering`;
    const sync = () => {
      if (map.getSource(source)) return;
      if (density) {
        map.addSource(source, { type: "geojson", data: density });
        map.addLayer({ id: layer, type: "fill", source, paint: {
          "fill-color": ["step", ["get", "count"], densityStops[0][1], 10, densityStops[1][1], 100, densityStops[2][1], 1000, densityStops[3][1]],
          "fill-opacity": opacity * .85, "fill-outline-color": dark ? "#a7ddd4" : "#225951",
        } }, map.getLayer(faultLayer) ? faultLayer : undefined);
      } else if (vectorTiles) {
        map.addSource(source, { type: "vector", tiles: [vectorTiles], minzoom: 4, maxzoom: 14 });
        map.addLayer({ id: layer, type: "circle", source, "source-layer": "canonical_events", paint: {
          "circle-color": dark ? "#83dacc" : "#176e63", "circle-opacity": opacity,
          "circle-radius": ["interpolate", ["linear"], ["coalesce", ["get", "magnitude"], 0], 0, 2, 7, 8],
        } });
      }
    };
    const countTiles = () => {
      if (!vectorTiles || !map.getLayer(layer)) return;
      const rendered = map.queryRenderedFeatures({ layers: [layer] });
      onTileCount(new Set(rendered.map(feature => feature.properties.canonical_event_id).filter(Boolean)).size);
    };
    if (map.isStyleLoaded() || map.getSource(eventSource)) sync();
    map.on("style.load", sync);
    map.on("idle", countTiles);
    return () => {
      map.off("style.load", sync);
      map.off("idle", countTiles);
      if (map.getLayer(layer)) map.removeLayer(layer);
      if (map.getSource(source)) map.removeSource(source);
    };
  }, [map, density, vectorTiles, dark, opacity, onTileCount]);

  useEffect(() => {
    if (!map) return;
    let current = true;
    const hits = ({ point }: MapMouseEvent) => {
      const { displayEvents, displayFaults, clustered } = live.current;
      const visible = [
        ...(displayEvents ? clustered ? [pointLayer, clusterLayer] : [pointLayer + "-single"] : []),
        ...(displayFaults ? [faultLayer] : []),
      ].filter((layer) => map.getLayer(layer));
      return visible.length ? map.queryRenderedFeatures(
        [[point.x - 7, point.y - 7], [point.x + 7, point.y + 7]], { layers: visible },
      ) : [];
    };
    function select(event: MapMouseEvent) {
      const found = hits(event);
      const point = found.find((feature) => feature.properties.eventId);
      if (point) {
        const item = live.current.events.find((candidate) => candidate.canonical_event_id === point.properties.eventId);
        if (item) live.current.onSelection({ kind: "event", event: item });
        return;
      }
      const cluster = found.find((feature) => feature.layer.id === clusterLayer);
      if (cluster && cluster.geometry.type === "Point") {
        const layerSource = map?.getSource<GeoJSONSource>(eventSource);
        live.current.onCluster(Number(cluster.properties.point_count));
        const [longitude, latitude] = cluster.geometry.coordinates;
        const items = live.current.events;
        void layerSource?.getClusterExpansionZoom(Number(cluster.properties.cluster_id)).then((zoom) => {
          if (!current || items !== live.current.events) return;
          map?.easeTo({ center: [longitude, latitude], zoom,
            duration: live.current.reduced || matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 350 });
        }).catch(() => { /* A style or source change can invalidate the cluster. */ });
        return;
      }
      const line = found.find((feature) => feature.properties.segment_id);
      if (line) live.current.onSelection({ kind: "fault", id: String(line.properties.segment_id) });
    }
    const cursor = (event: MapMouseEvent) => { if (hits(event).length) map.getCanvas().style.cursor = "pointer"; };
    map.on("click", select);
    map.on("mousemove", cursor);
    return () => { current = false; map.off("click", select); map.off("mousemove", cursor); };
  }, [map]);

  return <MapView overlays={overlays} selected={null} bounds={props.cameraBounds ?? props.bounds} fitKey={props.fitKey}
    dark={props.dark} vector={props.vector} reduced={props.reduced} retry={props.retry}
    actions={props.actions} terrain={props.terrain} onMap={setMap} onSelect={() => {}}
    onCandidates={() => {}} onCamera={props.onCamera} onStatus={props.onStatus}/>;
}
