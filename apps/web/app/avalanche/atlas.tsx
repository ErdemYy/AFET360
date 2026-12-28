import { Compass, Minus, Plus } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import type { Geometry } from "geojson";
import {
  collection,
  empty,
  layers,
  type Preferences,
  type Layer,
  type MapFeature,
} from "../workspace/catalog";
import { MapView, type MapActions, type Bounds } from "../workspace/map-view";
import type { Translate } from "../workspace/strings";
import { bbox, object, read, type Row } from "./read";

const turkey: Bounds = [25.6, 35.7, 45, 42.3];

export default function Atlas({
  endpoint,
  rows,
  dark,
  preferences,
  t,
  move,
}: {
  endpoint: string;
  rows: Row[];
  dark: boolean;
  preferences: Preferences;
  t: Translate;
  move: (v: string) => void;
}) {
  const actions = useRef<MapActions | null>(null);
  const [status, setStatus] = useState("loading");
  const [selected, choose] = useState("");
  const [result, set] = useState<{ key: string; features: MapFeature[]; errors: number }>();
  const [retry, again] = useState(0);
  const event = endpoint === "events";
  const terrain = endpoint === "terrain/province-summaries";
  const province = endpoint === "geography/provinces" || terrain;
  const pra = endpoint === "susceptibility/release-candidates";
  const key = JSON.stringify(
    rows
      .map((r) => (province ? r.province_id : pra ? r.candidate_id : null))
      .filter((id) => typeof id === "string" && /^[\w-]+$/.test(id)),
  );
  useEffect(() => {
    const ids: string[] = JSON.parse(key);
    if (!ids.length) return;
    const controller = new AbortController();
    async function load() {
      const features: MapFeature[] = [];
      let errors = 0;
      for (let i = 0; i < ids.length && !controller.signal.aborted; i += 3) {
        await Promise.all(
          ids.slice(i, i + 3).map(async (id) => {
            try {
              const { geometry } = await read(
                (terrain ? "geography/provinces" : endpoint) + "/" + id + "/geometry",
                controller.signal,
              );
              if (
                object(geometry) &&
                ["Polygon", "MultiPolygon"].includes(String(geometry.type)) &&
                Array.isArray(geometry.coordinates)
              ) {
                features.push({
                  type: "Feature",
                  geometry: geometry as unknown as Geometry,
                  id,
                  properties: {},
                });
              } else errors++;
            } catch {
              errors++;
            }
          }),
        );
        if (!controller.signal.aborted) set({ key, features: [...features], errors });
      }
    }
    void load();
    return () => controller.abort();
  }, [key, endpoint, retry, terrain]);
  const points: MapFeature[] = rows.flatMap((r) =>
    typeof r.longitude_deg === "number" &&
    typeof r.latitude_deg === "number" &&
    r.geometry_type === "SETTLEMENT_CENTROID"
      ? [
          {
            type: "Feature",
            id: String(r.event_id),
            geometry: { type: "Point", coordinates: [r.longitude_deg, r.latitude_deg] },
            properties: {},
          },
        ]
      : [],
  );
  const shapes = result?.key === key ? result.features : [];
  const layer = event ? "weather-live" : province ? "reference" : "aoi";
  const features = event ? points : shapes;
  const assessed = new Set(
    rows
      .filter((r) =>
        ["MODERATE_MOUNTAIN_RESEARCH", "HIGH_PRIORITY_ALPINE_RESEARCH"].includes(String(r.assessment_status)),
      )
      .map((r) => r.province_id),
  );
  const overlays = Object.fromEntries(
    layers.map((id) => [
      id,
      terrain && (id === "reference" || id === "aoi")
        ? {
            visible: true,
            opacity: 1,
            data: collection(features.filter((f) => assessed.has(f.id) === (id === "aoi"))),
          }
        : { visible: id === layer, opacity: 1, data: id === layer ? collection(features) : empty },
    ]),
  ) as Record<Layer, { data: typeof empty; visible: boolean; opacity: number }>;
  const match = rows.find((r) => [r.event_id, r.province_id, r.candidate_id].includes(selected));
  const focus = features.find((f) => f.id === selected);
  return (
    <>
      <div className="met-map">
        <MapView
          actions={actions}
          bounds={turkey}
          dark={dark}
          vector={preferences.basemap}
          reduced={preferences.reduce}
          overlays={overlays}
          selected={focus ? { layer, feature: focus } : null}
          onSelect={(v) => choose(v.feature.id)}
          onCandidates={(v) => choose(v[0]?.feature.id ?? "")}
          onCamera={(_, __, ___, extent) => move(bbox(extent))}
          onStatus={setStatus}
          retry={retry}
        />
        <span className="dr-map-note">
          {status === "unavailable"
            ? t("Harita kullanılamıyor", "Map unavailable")
            : event
              ? t("Yaklaşık yerleşim merkezi", "Approximate settlement centre")
              : province
                ? t("İdari sınır", "Administrative boundary")
                : pra
                  ? t("Araştırma adayı", "Research candidate")
                  : "METADATA_ONLY"}
          {(province || pra || event) && " · " + features.length + " / " + rows.length}
        </span>
        <div className="met-map-tools">
          {[1, -1, 0].map((n, i) => {
            const Icon = [Plus, Minus, Compass][i];
            return (
              <button
                key={n}
                aria-label={
                  [
                    t("Yakınlaştır", "Zoom in"),
                    t("Uzaklaştır", "Zoom out"),
                    t("Türkiye görünümü", "Fit Türkiye"),
                  ][i]
                }
                onClick={() => (n ? actions.current?.zoom(n) : actions.current?.fit())}
              >
                <Icon size={17} />
              </button>
            );
          })}
        </div>
        <div className="met-map-credit">
          {status === "ready" ? "OpenFreeMap · © OpenStreetMap" : t("Nötr altlık", "Neutral basemap")} ·
          WGS84
        </div>
      </div>
      {((result?.key === key && result.errors > 0) || status === "unavailable") && (
        <button onClick={() => again(retry + 1)}>
          {t("Eksik geometri · Yeniden dene", "Missing geometry · Retry")}
        </button>
      )}
      {features.length > 0 && (
        <div className="met-controls">
          <label>
            {t("Haritada seç", "Select on map")}
            <select value={focus ? selected : ""} onChange={(e) => choose(e.target.value)}>
              <option value="">—</option>
              {features.map((f) => (
                <option key={f.id} value={f.id}>
                  {String(rows.find((r) => r.province_id === f.id)?.province_name ?? f.id)}
                </option>
              ))}
            </select>
          </label>
          {focus && match && (
            <p>
              {String(match.province_name ?? match.province_code ?? selected)} ·{" "}
              {String(match.source_revision ?? match.method_version ?? "—")}{" "}
              {event && String(match.location_uncertainty_band ?? "LOCATION_UNCERTAIN")}
              {terrain && String(match.assessment_status ?? "—")}
              {pra && typeof match.centroid_lon === "number" && typeof match.centroid_lat === "number" && (
                <button
                  onClick={() =>
                    actions.current?.fly([Number(match.centroid_lon), Number(match.centroid_lat)])
                  }
                >
                  {t("Adaya yaklaş", "Zoom to candidate")}
                </button>
              )}
            </p>
          )}
        </div>
      )}
    </>
  );
}
