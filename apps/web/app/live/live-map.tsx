"use client";

import { useEffect, useRef, useState } from "react";
import * as maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import {
  PILOT_CITIES,
  type LiveEarthquakeItem,
  type LiveSeaLevelStationCatalogItem,
} from "../../lib/live";
import type { Translate } from "../workspace/strings";

export type LiveMapSelection =
  | { kind: "earthquake"; item: LiveEarthquakeItem }
  | { kind: "meteorology"; locationKey: string }
  | { kind: "sea-level"; stationCode: string; hasMeasurements: boolean };

interface LiveMapProps {
  dark: boolean;
  earthquakes: LiveEarthquakeItem[];
  stations: LiveSeaLevelStationCatalogItem[];
  measurementStationCodes: Set<string>;
  showEarthquakes: boolean;
  showMeteorology: boolean;
  showSeaLevel: boolean;
  selectedId: string | null;
  onSelect: (selection: LiveMapSelection) => void;
  t: Translate;
}

const TURKEY_CENTER: [number, number] = [35.2, 39.0];

function neutralStyle(dark: boolean): maplibregl.StyleSpecification {
  return {
    version: 8,
    sources: {},
    layers: [
      {
        id: "bg",
        type: "background",
        paint: {
          "background-color": dark ? "#0a1628" : "#dbeafe",
        },
      },
    ],
  };
}

export default function LiveMap({
  dark,
  earthquakes,
  stations,
  measurementStationCodes,
  showEarthquakes,
  showMeteorology,
  showSeaLevel,
  selectedId,
  onSelect,
  t,
}: LiveMapProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const markersRef = useRef<maplibregl.Marker[]>([]);
  const [mapError, setMapError] = useState(false);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    let map: maplibregl.Map | null = null;
    try {
      map = new maplibregl.Map({
        container,
        style: neutralStyle(dark),
        center: TURKEY_CENTER,
        zoom: 5.1,
        minZoom: 4,
        maxZoom: 14,
        attributionControl: false,
      });
      map.addControl(new maplibregl.NavigationControl({ showCompass: true }), "top-right");
      map.addControl(
        new maplibregl.AttributionControl({
          compact: true,
          customAttribution: "AFET360 Live · USGS ComCat · Open-Meteo · UNESCO IOC",
        }),
        "bottom-right",
      );
      mapRef.current = map;
    } catch {
      queueMicrotask(() => setMapError(true));
      return;
    }

    return () => {
      markersRef.current.forEach((m) => m.remove());
      markersRef.current = [];
      map?.remove();
      mapRef.current = null;
    };
  }, [dark]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    markersRef.current.forEach((m) => m.remove());
    markersRef.current = [];

    const addMarker = (
      lon: number,
      lat: number,
      color: string,
      size: number,
      title: string,
      isSelected: boolean,
      onClick: () => void,
    ) => {
      const el = document.createElement("button");
      el.type = "button";
      el.title = title;
      el.setAttribute("aria-label", title);
      el.style.width = `${size}px`;
      el.style.height = `${size}px`;
      el.style.borderRadius = "999px";
      el.style.background = color;
      el.style.border = isSelected ? "3px solid #22d3ee" : "2px solid rgba(255,255,255,0.9)";
      el.style.cursor = "pointer";
      el.style.padding = "0";
      el.style.boxShadow = isSelected
        ? "0 0 0 4px rgba(34,211,238,0.35)"
        : "0 1px 4px rgba(0,0,0,0.45)";
      el.addEventListener("click", (e) => {
        e.stopPropagation();
        onClick();
      });
      const marker = new maplibregl.Marker({ element: el })
        .setLngLat([lon, lat])
        .addTo(map);
      markersRef.current.push(marker);
    };

    if (showSeaLevel) {
      for (const st of stations) {
        if (st.latitude == null || st.longitude == null) continue;
        const hasMeas = measurementStationCodes.has(st.station_code);
        addMarker(
          st.longitude,
          st.latitude,
          hasMeas ? "#06b6d4" : "#64748b",
          hasMeas ? 14 : 9,
          `${st.station_code.toUpperCase()} · ${st.location ?? ""} (${hasMeas ? t("Gerçek Ölçüm", "Real Measurements") : t("Yalnız Katalog", "Catalog Only")})`,
          selectedId === `sea-${st.station_code}`,
          () => onSelect({ kind: "sea-level", stationCode: st.station_code, hasMeasurements: hasMeas }),
        );
      }
    }

    if (showMeteorology) {
      for (const [key, city] of Object.entries(PILOT_CITIES)) {
        addMarker(
          city.lon,
          city.lat,
          "#f59e0b",
          14,
          `${t(city.tr, city.en)} · Open-Meteo ${t("Pilot Nokta", "Pilot Point")}`,
          selectedId === `met-${key}`,
          () => onSelect({ kind: "meteorology", locationKey: key }),
        );
      }
    }

    if (showEarthquakes) {
      for (const eq of earthquakes) {
        if (eq.latitude == null || eq.longitude == null) continue;
        const mag = eq.magnitude ?? 2.0;
        const size = Math.max(11, Math.min(26, Math.round(8 + mag * 3.2)));
        const color = mag >= 4.5 ? "#ef4444" : mag >= 3.5 ? "#f97316" : "#fb7185";
        addMarker(
          eq.longitude,
          eq.latitude,
          color,
          size,
          `M${mag.toFixed(1)} · ${eq.place ?? eq.provider_event_id}`,
          selectedId === `eq-${eq.id}`,
          () => onSelect({ kind: "earthquake", item: eq }),
        );
      }
    }
  }, [
    earthquakes,
    stations,
    measurementStationCodes,
    showEarthquakes,
    showMeteorology,
    showSeaLevel,
    selectedId,
    onSelect,
    t,
  ]);

  if (mapError) {
    return (
      <div className="live-notice">
        {t(
          "WebGL harita başlatılamadı. Tüm canlı deprem, meteoroloji pilot noktası ve deniz seviyesi kayıtlarını aşağıdaki tablolardan inceleyebilirsiniz.",
          "WebGL map could not initialize. You can inspect all live earthquakes, meteorology pilot points, and sea-level records from the tables below.",
        )}
      </div>
    );
  }

  return (
    <div className="live-map-shell" data-testid="live-map-container">
      <div ref={containerRef} className="live-map-canvas" />
    </div>
  );
}
