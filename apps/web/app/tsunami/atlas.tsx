import { Compass, Minus, Plus } from "lucide-react";
import { useState, useRef, useMemo } from "react";
import type { Geometry } from "geojson";
import { collection, layers, type Layer, type MapFeature, type Preferences } from "../workspace/catalog";
import { MapView, type MapActions, type Bounds } from "../workspace/map-view";
import { object, type Row, type Endpoint } from "../../lib/tsunami";
import type { Translate } from "../workspace/strings";
import { query, useRead } from "./read";

const classes: Record<string, string> = {
  TRUE_MARINE_COASTLINE: "#00b4ae",
  PROVINCIAL_INTERNAL_BOUNDARY: "#8496a8",
  INTERNATIONAL_LAND_BORDER: "#caa16d",
  LAKE_OR_INLAND_WATER_BOUNDARY: "#5086dc",
  RIVER_BOUNDARY: "#56caff",
  ISLAND_COASTLINE: "#bc84e7",
  STRAIT_COASTLINE: "#f59e42",
  AMBIGUOUS_COASTAL_SEGMENT: "#d47691",
};
const extent: Bounds = [25, 35, 45, 42.6];
export type Context = { dark: boolean; preferences: Preferences; t: Translate };
export default function Atlas({
  endpoint,
  rows,
  dark,
  t,
  preferences,
  select,
}: Context & { endpoint: Endpoint; rows: Row[]; select?: (row: Row) => void }) {
  const actions = useRef<MapActions | null>(null);
  const [bounds, setBounds] = useState("");
  const [status, setStatus] = useState("loading");
  const [retry, again] = useState(0);
  const [selected, choose] = useState("");
  const [show, change] = useState({
    coast: true,
    marine: endpoint === "marine-systems",
    stations: false,
    survey: false,
    events: false,
  });
  const [opacity, fade] = useState(95);
  const [box, filter] = useState("");
  const coast = useRead(
    show.coast && endpoint !== "coastal-segments" ? query("coastal-segments", 0, box) : "",
  );
  const marine = useRead(show.marine && endpoint !== "marine-systems" ? query("marine-systems", 0, box) : "");
  const stations = useRead(show.stations ? query("sea-level/stations") : "");
  const survey = useRead(show.survey ? query("history/field-surveys") : "");
  const events = useRead(show.events ? query("history/events") : "");
  const options = {
    coast: t("Kıyı kesimleri", "Shorelines"),
    marine: t("Geçici deniz zarfları", "Provisional envelopes"),
    stations: t("Mareograflar", "Gauges"),
    survey: t("Saha", "Surveys"),
    events: t("Olaylar", "Events"),
  };
  const { overlays, points, legend } = useMemo(() => {
    const points = new Map<
      string,
      { feature: MapFeature; row: Row; layer: Layer; label: string; primary: boolean }
    >();
    const legend = new Map<string, string>();
    function add(
      row: Row,
      layer: Layer,
      geometry: Geometry,
      label: string,
      color: string,
      kind: string,
      primary: boolean,
    ) {
      const id =
        layer +
        "-" +
        String(
          row.system_id ??
            row.segment_id ??
            row.station_id ??
            row.survey_record_id ??
            row.source_event_id ??
            row.observation_id ??
            row.event_id ??
            points.size,
        );
      points.set(id, {
        row,
        label,
        layer,
        primary,
        feature: { type: "Feature", id, geometry, properties: { stroke: color } },
      });
      legend.set(kind, color);
    }
    function load(source: Row[] | undefined, primary = false) {
      source?.forEach((r) => {
        const label = String(
          r[t("name_tr", "name_en")] ??
            r.province_name ??
            r.name ??
            r.location_name ??
            r.place ??
            r.event_id ??
            r.observation_id,
        );
        if (object(r.geometry) && Array.isArray(r.geometry.coordinates)) {
          const system = !!r.system_id;
          if (system ? show.marine : show.coast)
            add(
              r,
              system ? "reference" : "aoi",
              r.geometry as unknown as Geometry,
              label + (system ? "" : " · " + r.segment_class),
              system ? (dark ? "#c1dafa" : "#344f76") : (classes[String(r.segment_class)] ?? "#8994a9"),
              system ? t("Kesikli · geçici", "Dashed · provisional") : String(r.segment_class),
              primary,
            );
        }
        function point(x: unknown, y: unknown, layer: Layer, kind: string, color: string) {
          if (typeof x === "number" && typeof y === "number" && Math.abs(x) <= 180 && Math.abs(y) <= 90)
            add(r, layer, { type: "Point", coordinates: [x, y] }, label + " · " + kind, color, kind, primary);
        }
        if (r.hypocenter_lat != null) {
          point(r.hypocenter_lon, r.hypocenter_lat, "usgs", t("Hiposantr", "Hypocentre"), "#ad83ff");
          point(r.centroid_lon, r.centroid_lat, "weather-live", t("Centroid", "Centroid"), "#43baff");
        } else if (r.station_id) {
          const high = r.sampling_resolution_sufficient_for_tsunami === true;
          point(
            r.longitude,
            r.latitude,
            high ? "weather-live" : "usgs",
            high
              ? t("Yüksek frekans adayı", "High-frequency candidate")
              : t("Düşük frekans", "Low frequency"),
            high ? "#43baff" : "#ad83ff",
          );
        } else if (!String(r.extraction_level).includes("METADATA"))
          point(
            r.longitude_deg ?? r.longitude,
            r.latitude_deg ?? r.latitude,
            "firms-live",
            r.survey_record_id
              ? t("Saha", "Survey")
              : r.observation_id
                ? t("Gözlem", "Observation")
                : t("Olay", "Event"),
            "#ffbd68",
          );
      });
    }
    load(rows, true);
    load(coast.data?.items);
    load(marine.data?.items);
    load(stations.data?.items);
    load(survey.data?.items);
    load(events.data?.items);
    const overlays = Object.fromEntries(
      layers.map((layer) => [
        layer,
        {
          data: collection([...points.values()].filter((p) => p.layer === layer).map((p) => p.feature)),
          visible: true,
          opacity: opacity / 100,
          featureStroke: layer === "aoi" || layer === "reference",
        },
      ]),
    ) as React.ComponentProps<typeof MapView>["overlays"];
    return { overlays, points, legend };
  }, [rows, coast.data, marine.data, stations.data, survey.data, events.data, opacity, show, dark, t]);
  const focus = points.get(selected);
  function pick(id: string) {
    choose(id);
    const p = points.get(id);
    if (p?.primary) select?.(p.row);
  }
  const advanced = ["overview", "marine-systems", "coastal-segments", "coastal-provinces"].includes(endpoint);
  return (
    <>
      <div className="met-map" data-status={status}>
        <MapView
          key={retry}
          actions={actions}
          bounds={extent}
          dark={dark}
          vector={preferences.basemap}
          reduced={preferences.reduce}
          overlays={overlays}
          selected={focus ?? null}
          onSelect={(p) => pick(p.feature.id)}
          onCandidates={(p) => pick(p[0]?.feature.id ?? "")}
          onCamera={(_, __, ___, b) =>
            setBounds(
              b.map((v, i) => Math.max(i % 2 ? -90 : -180, Math.min(i % 2 ? 90 : 180, v)).toFixed(5)).join(),
            )
          }
          onStatus={setStatus}
          retry={retry}
        />
        <div className="met-map-tools">
          {[Plus, Minus, Compass].map((Icon, i) => (
            <button
              key={i}
              aria-label={
                [
                  t("Yakınlaştır", "Zoom in"),
                  t("Uzaklaştır", "Zoom out"),
                  t("Türkiye görünümü", "Fit Türkiye"),
                ][i]
              }
              onClick={() => (i === 2 ? actions.current?.fit() : actions.current?.zoom(i ? -1 : 1))}
            >
              <Icon size={17} />
            </button>
          ))}
        </div>
        <span className="met-map-credit">
          {status === "ready" ? "OpenFreeMap · © OpenStreetMap" : t("Nötr altlık", "Neutral basemap")} ·
          WGS84
        </span>
        {status === "loading" && (
          <span role="status" className="dr-map-note">
            {t("Harita yükleniyor…", "Loading map…")}
          </span>
        )}
        {status === "unavailable" && (
          <button className="dr-map-note" onClick={() => again(retry + 1)}>
            {t("Harita açılamadı · Tekrar dene", "Map unavailable · Retry")}
          </button>
        )}
      </div>
      <div className="ts-legend">
        {[...legend].map(([kind, c]) => (
          <span key={kind}>
            <i style={{ background: c }} />
            {kind.replaceAll("_", " ")}
          </span>
        ))}
      </div>
      {advanced && (
        <div className="ts-legend">
          {(Object.keys(options) as (keyof typeof show)[]).map((k) => (
            <label key={k}>
              <input
                type="checkbox"
                checked={show[k]}
                onChange={() => {
                  choose("");
                  change({ ...show, [k]: !show[k] });
                }}
              />
              {options[k]}
            </label>
          ))}
        </div>
      )}
      {advanced && (
        <p className="met-caption">
          {t(
            "İl sınırları, batimetri ve DEM için yalnızca metadata mevcuttur. Kesikli araştırma zarfları resmî sınır değildir.",
            "Province boundaries, bathymetry and DEM are metadata only. Dashed envelopes are unofficial.",
          )}
        </p>
      )}
      {[coast, marine, stations, survey, events].map((r, i) =>
        r.error ? (
          <button key={i} onClick={r.retry}>
            {Object.values(options)[i]} · {r.error} ↻
          </button>
        ) : r.data?.items?.length === 0 || r.data?.payload_truncated ? (
          <small key={i}>
            {Object.values(options)[i]} ·{" "}
            {r.data.payload_truncated ? "PARTIAL_COVERAGE" : t("Kayıt yok", "No records")}
          </small>
        ) : null,
      )}
      <div className="met-controls">
        <label>
          {t("Haritada seç", "Select on map")}
          <select value={focus ? selected : ""} onChange={(e) => pick(e.target.value)}>
            <option value="">—</option>
            {[...points].map(([id, p]) => (
              <option key={id} value={id}>
                {p.label}
              </option>
            ))}
          </select>
        </label>
        <label>
          {t("Saydamlık", "Transparency")}
          <input
            type="range"
            min="0"
            max="90"
            value={100 - opacity}
            onChange={(e) => fade(100 - Number(e.target.value))}
          />
        </label>
        {advanced &&
          ((endpoint !== "coastal-segments" && show.coast) ||
            (endpoint !== "marine-systems" && show.marine) ||
            !!box) && (
            <button disabled={!bounds} onClick={() => filter(box ? "" : bounds)}>
              {box
                ? t("Alanı temizle", "Clear bounds")
                : t("Ek kıyı katmanlarını süz", "Filter extra coastal layers")}
            </button>
          )}
      </div>
      {focus && (
        <p>
          {focus.label} ·{" "}
          {String(
            focus.row.source_reference ??
              focus.row.source_id ??
              focus.row.provider_id ??
              focus.row.doi ??
              "—",
          )}
        </p>
      )}
    </>
  );
}
