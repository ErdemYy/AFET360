"use client";

import { useMemo, useState } from "react";
import { Compass, Crosshair, Mountain, Route, SunMedium, TrendingUp, Waves, X } from "lucide-react";
import { get, type Grid, type Locale } from "./catalog";
import { useRemote } from "./remote";
import { count, stateName, type Translate } from "./strings";
import { Fields, IconButton, Note, Status } from "./ui";

export type TerrainOverlayId = "elevation" | "slope" | "aspect" | "hillshade" | "contours";
export type TerrainTool = "none" | "sample" | "profile";

export interface TerrainStatusData {
  status: "TERRAIN_AVAILABLE" | "ASSET_MISSING" | "NOT_GENERATED";
  datasets: number;
  assets: number;
  assets_present_on_disk: number;
  assets_missing_on_disk: number;
  grid_summaries: number;
  automatic_collection_enabled: boolean;
  surface_type: string;
  vertical_datum: string;
  processing_crs: string;
}

export interface TerrainDisplayManifest {
  status: "DISPLAY_READY" | "ASSET_MISSING" | "NOT_GENERATED";
  dataset_id?: string;
  product_id?: string;
  product_version?: string;
  surface_type?: string;
  vertical_datum?: string;
  vertical_crs?: string;
  nominal_resolution_m?: number;
  style_version?: string;
  tile_crs?: string;
  min_zoom?: number;
  max_zoom?: number;
  bounds_wgs84?: [number, number, number, number];
  encoding?: string;
  license_ref?: string;
  attribution?: string;
  layers?: Record<string, { asset_id: string; tile_url: string; encoding?: string; unit?: string }>;
  contours_url?: string;
  profile_url?: string;
}

export interface GridTerrainSummaryData {
  grid_id: string;
  cell_id: string;
  raster_dataset_id: string;
  algorithm_version: string;
  source_revision_id: string;
  provenance_id: string;
  product_id: string;
  product_version: string;
  surface_type: string;
  vertical_datum: string;
  quality_status: string;
  inclusion_policy: string;
  coverage: {
    expected_pixel_count: number;
    valid_elevation_pixels: number;
    nodata_elevation_pixels: number;
    valid_elevation_fraction: number;
    valid_slope_pixels: number;
    valid_slope_fraction: number;
    valid_aspect_pixels: number;
    flat_pixel_count: number;
    undefined_aspect_pixels: number;
    valid_aspect_fraction: number;
  };
  elevation_m: {
    min: number | null;
    max: number | null;
    mean: number | null;
    median: number | null;
    std: number | null;
    range: number | null;
    p10: number | null;
    p90: number | null;
  };
  slope_deg: {
    min: number | null;
    max: number | null;
    mean: number | null;
    median: number | null;
    std: number | null;
    p90: number | null;
    flat_pixel_fraction: number | null;
  };
  aspect_deg: {
    circular_mean: number | null;
    mean_resultant_length: number | null;
    mean_sin: number | null;
    mean_cos: number | null;
    dominant_sector: string | null;
    reliable_direction: boolean;
  };
  license_ref: string;
  attribution: string;
  computed_at: string;
}

export interface TerrainSampleData {
  status: string;
  dataset_id: string;
  product_id: string;
  product_version: string;
  surface_type: string;
  longitude: number;
  latitude: number;
  projected_x: number;
  projected_y: number;
  projected_crs: string;
  vertical_datum: string;
  method: string;
  aspect_method: string;
  elevation_m: number | null;
  slope_deg: number | null;
  aspect_deg: number | null;
  elevation_unit: string;
  slope_unit: string;
  aspect_unit: string;
  license_ref: string;
  attribution: string;
  disclaimer: string;
}

export interface ElevationProfilePoint {
  index: number;
  distance_m: number;
  longitude: number;
  latitude: number;
  elevation_m: number | null;
  slope_deg: number | null;
  status: string;
}

export interface ElevationProfileData {
  dataset_id: string;
  product_id: string;
  product_version: string;
  surface_type: string;
  vertical_datum: string;
  total_distance_m: number;
  sample_count: number;
  valid_samples: number;
  min_elevation_m: number | null;
  max_elevation_m: number | null;
  elevation_gain_m: number | null;
  points: ElevationProfilePoint[];
  license_ref: string;
  attribution: string;
}

export const terrainOverlayOrder: TerrainOverlayId[] = [
  "elevation",
  "slope",
  "aspect",
  "hillshade",
  "contours",
];

export const opaqueTerrainOverlays = new Set<TerrainOverlayId>(["elevation", "slope", "aspect"]);

export const defaultTerrainVisibility: Record<TerrainOverlayId, boolean> = {
  elevation: false,
  slope: false,
  aspect: false,
  hillshade: false,
  contours: false,
};

export const defaultTerrainOpacity: Record<TerrainOverlayId, number> = {
  elevation: 75,
  slope: 75,
  aspect: 75,
  hillshade: 45,
  contours: 80,
};

export function useTerrainCatalog(revision: number) {
  const status = useRemote(
    `terrain:status:${revision}`,
    (signal) => get<TerrainStatusData>("terrain/status", {}, signal),
    true,
  );
  const manifest = useRemote(
    `terrain:manifest:${revision}`,
    (signal) => get<TerrainDisplayManifest>("terrain/display/manifest", {}, signal),
    true,
  );
  return { status, manifest };
}

export function terrainLayerName(t: Translate, id: TerrainOverlayId): string {
  return {
    elevation: t("Yükseklik (DEM)", "Elevation (DEM)"),
    slope: t("Eğim", "Slope"),
    aspect: t("Bakı", "Aspect"),
    hillshade: t("Gölgeli Arazi", "Hillshade"),
    contours: t("Eşyükselti Çizgileri", "Contours"),
  }[id];
}

export function sectorLabel(t: Translate, sector: string | null): string {
  if (!sector) return t("Belirsiz", "Undefined");
  return ({
    N: t("K", "N"),
    NE: t("KD", "NE"),
    E: t("D", "E"),
    SE: t("GD", "SE"),
    S: t("G", "S"),
    SW: t("GB", "SW"),
    W: t("B", "W"),
    NW: t("KB", "NW"),
  } as Record<string, string>)[sector] ?? sector;
}

const terrainIcons: Record<TerrainOverlayId, typeof Mountain> = {
  elevation: Mountain,
  slope: TrendingUp,
  aspect: Compass,
  hillshade: SunMedium,
  contours: Waves,
};

const terrainColors: Record<TerrainOverlayId, string> = {
  elevation: "#4ea674",
  slope: "#f4a261",
  aspect: "#3b82f6",
  hillshade: "#9aaebd",
  contours: "#d8c390",
};

const fmtNum = (locale: Locale, value: number | null | undefined, unit = "", precision = 1) =>
  typeof value === "number" ? `${count(locale, value, precision)}${unit ? " " + unit : ""}` : "—";

export function TerrainLayerGroup({
  t,
  ready,
  statusText,
  visibility,
  opacity,
  contourInterval,
  onToggle,
  onOpacity,
  onContourInterval,
}: {
  t: Translate;
  ready: boolean;
  statusText: string;
  visibility: Record<TerrainOverlayId, boolean>;
  opacity: Record<TerrainOverlayId, number>;
  contourInterval: 100 | 200 | 250;
  onToggle: (id: TerrainOverlayId, visible: boolean) => void;
  onOpacity: (id: TerrainOverlayId, value: number) => void;
  onContourInterval: (interval: 100 | 200 | 250) => void;
}) {
  return (
    <section className="layer-group" data-testid="terrain-layer-group">
      <h3>{t("Topografya", "Terrain")}</h3>
      {!ready && <p className="muted terrain-note">{statusText}</p>}
      {terrainOverlayOrder.map((id) => {
        const Icon = terrainIcons[id];
        const name = terrainLayerName(t, id);
        return (
          <div key={id} className="layer-item">
            <label className="layer-row">
              <input
                type="checkbox"
                disabled={!ready}
                checked={ready && visibility[id]}
                onChange={(e) => onToggle(id, e.target.checked)}
                data-testid={`terrain-toggle-${id}`}
              />
              <Icon size={17} style={{ color: terrainColors[id] }} />
              <span>{name}</span>
            </label>
            {ready && visibility[id] && (
              <div className="layer-detail">
                <input
                  type="range"
                  min="0"
                  max="100"
                  step="5"
                  aria-label={`${name} · ${t("Opaklık", "Opacity")}`}
                  value={opacity[id]}
                  onChange={(e) => onOpacity(id, Number(e.target.value))}
                />
                <span>{opacity[id]}%</span>
              </div>
            )}
            {ready && id === "contours" && visibility.contours && (
              <div className="layer-detail">
                <label className="terrain-inline-select">
                  <span>{t("Aralık", "Interval")}</span>
                  <select
                    aria-label={t("Eşyükselti aralığı", "Contour interval")}
                    value={String(contourInterval)}
                    onChange={(e) => onContourInterval(Number(e.target.value) as 100 | 200 | 250)}
                  >
                    <option value="100">100 m</option>
                    <option value="200">200 m</option>
                    <option value="250">250 m</option>
                  </select>
                </label>
              </div>
            )}
          </div>
        );
      })}
    </section>
  );
}

export function TerrainLegend({
  t,
  visibility,
  mode3d,
  exaggeration,
  contourInterval,
}: {
  t: Translate;
  visibility: Record<TerrainOverlayId, boolean>;
  mode3d: boolean;
  exaggeration: number;
  contourInterval: number;
}) {
  const anyVisible = mode3d || terrainOverlayOrder.some((id) => visibility[id]);
  if (!anyVisible) return null;
  return (
    <div className="terrain-legend" data-testid="terrain-legend" aria-label={t("Topografya lejandı", "Terrain legend")}>
      {mode3d && (
        <div className="terrain-legend-row">
          <strong>{t("3B Arazi", "3D Terrain")}</strong>
          <span>
            {t("Dikey Abartı", "Vertical Exaggeration")}: {exaggeration}× · DSM · EGM2008
          </span>
        </div>
      )}
      {visibility.elevation && (
        <div className="terrain-legend-bar">
          <div className="terrain-legend-head">
            <span>{t("Yükseklik (DEM)", "Elevation (DEM)")}</span>
            <span>m · EGM2008</span>
          </div>
          <div className="ramp ramp-elevation" />
          <div className="ramp-ticks">
            <span>0</span><span>500</span><span>1000</span><span>1500</span><span>2000</span><span>3000 m</span>
          </div>
        </div>
      )}
      {visibility.slope && (
        <div className="terrain-legend-bar">
          <div className="terrain-legend-head">
            <span>{t("Eğim", "Slope")} (Horn)</span>
            <span>0° – 75°+</span>
          </div>
          <div className="ramp ramp-slope" />
          <div className="ramp-ticks">
            <span>0°</span><span>15°</span><span>30°</span><span>45°</span><span>60°</span><span>75°+</span>
          </div>
        </div>
      )}
      {visibility.aspect && (
        <div className="terrain-legend-bar">
          <div className="terrain-legend-head">
            <span>{t("Bakı", "Aspect")} · {t("UTM Grid Kuzeyi", "UTM Grid North")}</span>
            <span className="flat-chip">{t("Düz / Yön Tanımsız", "Flat / Undefined")}</span>
          </div>
          <div className="ramp ramp-aspect" />
          <div className="ramp-ticks">
            <span>{t("K", "N")}</span><span>{t("D", "E")}</span><span>{t("G", "S")}</span><span>{t("B", "W")}</span><span>{t("K", "N")}</span>
          </div>
        </div>
      )}
      {visibility.hillshade && (
        <div className="terrain-legend-row">
          <strong>{t("Gölgeli Arazi", "Hillshade")}</strong>
          <span>Az 315° · Alt 45° · z=1</span>
        </div>
      )}
      {visibility.contours && (
        <div className="terrain-legend-row">
          <strong>{t("Eşyükselti Çizgileri", "Contours")}</strong>
          <span>{contourInterval} m · EGM2008</span>
        </div>
      )}
    </div>
  );
}

export function CellTerrainPanel({
  t,
  locale,
  grid,
  cellId,
}: {
  t: Translate;
  locale: Locale;
  grid?: Grid;
  cellId: string;
}) {
  const path = grid ? `terrain/grids/${grid.details.grid_id}/cells/${cellId}` : "";
  const remote = useRemote(
    path ? `terrain-cell:${path}` : "terrain-cell:none",
    (signal) => get<GridTerrainSummaryData>(path, {}, signal),
    !!path,
  );
  if (!grid) return <Note>{t("Grid seçilmedi.", "No grid selected.")}</Note>;
  if (remote.status === "loading") return <Status remote={remote} t={t} />;
  if (remote.status === "error" || !remote.data) {
    return <Note>{t("Bu hücre için topografik özet bulunamadı.", "No topographic summary found for this cell.")}</Note>;
  }
  const d = remote.data;
  const e = d.elevation_m;
  const s = d.slope_deg;
  const a = d.aspect_deg;
  const cov = d.coverage;
  const minE = e.min ?? 0;
  const maxE = e.max ?? 0;
  const meanPct = maxE > minE && e.mean !== null ? ((e.mean - minE) / (maxE - minE)) * 100 : 50;

  return (
    <div className="terrain-inspector" data-testid="grid-terrain-inspector">
      <section className="detail-block">
        <h3>{t("Yükseklik özeti", "Elevation summary")} · m (EGM2008)</h3>
        {e.min !== null && e.max !== null ? (
          <div className="elev-range-card">
            <div className="elev-range-labels">
              <span>{t("Min", "Min")}: {fmtNum(locale, e.min, "m", 1)}</span>
              <strong>{t("Ort.", "Mean")}: {fmtNum(locale, e.mean, "m", 1)}</strong>
              <span>{t("Maks", "Max")}: {fmtNum(locale, e.max, "m", 1)}</span>
            </div>
            <div className="elev-range-track" aria-hidden="true">
              <span className="elev-range-marker" style={{ left: `${Math.max(4, Math.min(96, meanPct))}%` }} />
            </div>
          </div>
        ) : (
          <Note>{t("Veri Bulunmuyor", "No Data")}</Note>
        )}
        <Fields
          rows={[
            [t("Medyan / Std", "Median / Std"), `${fmtNum(locale, e.median, "m", 1)} / ${fmtNum(locale, e.std, "m", 1)}`],
            [t("Yükseklik aralığı", "Elevation range"), fmtNum(locale, e.range, "m", 1)],
            [t("P10 / P90", "P10 / P90"), `${fmtNum(locale, e.p10, "m", 1)} / ${fmtNum(locale, e.p90, "m", 1)}`],
          ]}
        />
      </section>

      <section className="detail-block">
        <h3>{t("Eğim özeti", "Slope summary")} · Horn (1981)</h3>
        <Fields
          rows={[
            [t("Ortalama / Maks", "Mean / Max"), `${fmtNum(locale, s.mean, "°", 2)} / ${fmtNum(locale, s.max, "°", 2)}`],
            [t("Medyan / P90", "Median / P90"), `${fmtNum(locale, s.median, "°", 2)} / ${fmtNum(locale, s.p90, "°", 2)}`],
            [t("Düz piksel oranı", "Flat pixel fraction"), s.flat_pixel_fraction !== null ? fmtNum(locale, s.flat_pixel_fraction * 100, "%", 1) : "—"],
          ]}
        />
      </section>

      <section className="detail-block">
        <h3>{t("Bakı (Dairesel)", "Aspect (Circular)")} · {t("UTM Grid Kuzeyi", "UTM Grid North")}</h3>
        <div className="aspect-compass-row">
          <svg viewBox="0 0 64 64" className="aspect-compass" role="img" aria-label={t("Bakı pusulası", "Aspect compass")}>
            <circle cx="32" cy="32" r="28" fill="none" stroke="var(--edge)" strokeWidth="2" />
            <text x="32" y="12" textAnchor="middle" fontSize="9" fill="var(--sub)">{t("K", "N")}</text>
            <text x="54" y="35" textAnchor="middle" fontSize="9" fill="var(--sub)">{t("D", "E")}</text>
            <text x="32" y="58" textAnchor="middle" fontSize="9" fill="var(--sub)">{t("G", "S")}</text>
            <text x="10" y="35" textAnchor="middle" fontSize="9" fill="var(--sub)">{t("B", "W")}</text>
            {a.reliable_direction && a.circular_mean !== null ? (
              <g transform={`rotate(${a.circular_mean} 32 32)`}>
                <line x1="32" y1="32" x2="32" y2="15" stroke="var(--accent)" strokeWidth="2.5" strokeLinecap="round" />
                <polygon points="32,12 28,19 36,19" fill="var(--accent)" />
              </g>
            ) : (
              <circle cx="32" cy="32" r="4" fill="var(--sub)" />
            )}
          </svg>
          <div className="aspect-compass-meta">
            <strong>
              {a.reliable_direction && a.circular_mean !== null
                ? `${fmtNum(locale, a.circular_mean, "°", 1)} · ${sectorLabel(t, a.dominant_sector)}`
                : t("Düz / Yön Tanımsız", "Flat / Undefined")}
            </strong>
            <span>
              R = {fmtNum(locale, a.mean_resultant_length, "", 3)} ·{" "}
              {a.reliable_direction ? t("Güvenilir yön", "Reliable direction") : t("Zayıf / düz yön dağılımı", "Weak / flat directionality")}
            </span>
          </div>
        </div>
      </section>

      <section className="detail-block">
        <h3>{t("Topografik kapsam ve kaynak", "Topographic coverage & source")}</h3>
        <Fields
          rows={[
            [t("Kalite durumu", "Quality status"), stateName(t, d.quality_status)],
            [t("Yükseklik kapsamı", "Elevation coverage"), `${count(locale, cov.valid_elevation_pixels)} (${fmtNum(locale, cov.valid_elevation_fraction * 100, "%", 1)})`],
            [t("Eğim kapsamı", "Slope coverage"), `${count(locale, cov.valid_slope_pixels)} (${fmtNum(locale, cov.valid_slope_fraction * 100, "%", 1)})`],
            [t("Yönlü bakı / düz", "Directional / flat"), `${count(locale, cov.valid_aspect_pixels)} / ${count(locale, cov.flat_pixel_count)}`],
            [t("Yüzey / Datum", "Surface / Datum"), `${d.surface_type} (DTM değil) · ${d.vertical_datum}`],
            [t("Ürün sürümü", "Product version"), `${d.product_id} · ${d.product_version}`],
          ]}
        />
      </section>
    </div>
  );
}

export function TerrainSamplePanel({
  t,
  locale,
  point,
  data,
  loading,
  error,
  onClear,
}: {
  t: Translate;
  locale: Locale;
  point: [number, number] | null;
  data?: TerrainSampleData;
  loading: boolean;
  error?: string;
  onClear: () => void;
}) {
  return (
    <section className="detail-block" data-testid="terrain-sample-panel">
      <div className="section-heading">
        <h3><Crosshair size={15} /> {t("Topografik Nokta Örnekleme", "Topographic Point Sample")}</h3>
        <IconButton label={t("Kapat", "Close")} onClick={onClear}><X size={16} /></IconButton>
      </div>
      {!point && <Note>{t("Yükseklik, eğim ve bakı okumak için haritada bir noktaya tıklayın.", "Click any point on the map to sample elevation, slope, and aspect.")}</Note>}
      {loading && <Note>{t("DEM örneklemesi yapılıyor...", "Sampling DEM...")}</Note>}
      {error && <Note>{error}</Note>}
      {data && (
        <>
          <Fields
            rows={[
              [t("Durum", "Status"), stateName(t, data.status)],
              [t("Yükseklik", "Elevation"), data.elevation_m !== null ? fmtNum(locale, data.elevation_m, "m", 2) : t("Veri Bulunmuyor", "No Data")],
              [t("Eğim", "Slope"), data.slope_deg !== null ? fmtNum(locale, data.slope_deg, "°", 2) : "—"],
              [t("Bakı (nearest)", "Aspect (nearest)"), data.aspect_deg !== null ? fmtNum(locale, data.aspect_deg, "°", 1) : t("Düz / Yön Tanımsız", "Flat / Undefined")],
              [t("Koordinat · WGS84", "Coordinates · WGS84"), `${count(locale, data.latitude, 5)}°, ${count(locale, data.longitude, 5)}°`],
              [t("Dikey datum / Yüzey", "Vertical datum / Surface"), `${data.vertical_datum} · ${data.surface_type}`],
              [t("Yöntem", "Method"), `${data.method} / aspect: ${data.aspect_method}`],
            ]}
          />
          <p className="muted terrain-disclaimer">{data.disclaimer}</p>
        </>
      )}
    </section>
  );
}

export function ElevationProfilePanel({
  t,
  locale,
  start,
  end,
  data,
  loading,
  error,
  cursorIndex,
  onCursor,
  onClear,
}: {
  t: Translate;
  locale: Locale;
  start: [number, number] | null;
  end: [number, number] | null;
  data?: ElevationProfileData;
  loading: boolean;
  error?: string;
  cursorIndex: number;
  onCursor: (index: number) => void;
  onClear: () => void;
}) {
  const validPts = useMemo(
    () => (data ? data.points.filter((p) => p.elevation_m !== null) : []),
    [data],
  );
  const left = 44;
  const top = 12;
  const width = 298;
  const height = 114;
  const viewWidth = 354;

  const minE = data?.min_elevation_m ?? 0;
  const maxE = data?.max_elevation_m ?? 100;
  const ymin = minE === maxE ? minE - 10 : minE;
  const ymax = minE === maxE ? maxE + 10 : maxE;
  const totalD = Math.max(data?.total_distance_m ?? 1, 1);

  const projX = (dist: number) => left + (dist / totalD) * width;
  const projY = (elev: number) => top + ((ymax - elev) / (ymax - ymin)) * height;

  const pathD = useMemo(() => {
    if (!data) return "";
    let d = "";
    let prevValid = false;
    for (const pt of data.points) {
      if (pt.elevation_m === null) {
        prevValid = false;
        continue;
      }
      const cmd = prevValid ? "L" : "M";
      const x = left + (pt.distance_m / totalD) * width;
      const y = top + ((ymax - pt.elevation_m) / (ymax - ymin)) * height;
      d += `${cmd}${x.toFixed(1)},${y.toFixed(1)} `;
      prevValid = true;
    }
    return d.trim();
  }, [data, ymin, ymax, totalD]);

  const active = data?.points[Math.min(cursorIndex, (data?.points.length ?? 1) - 1)];

  return (
    <section className="detail-block chart" data-testid="elevation-profile-panel">
      <div className="section-heading">
        <h3><Route size={15} /> {t("Arazi Profili", "Elevation Profile")}</h3>
        <IconButton label={t("Profili temizle", "Clear profile")} onClick={onClear}><X size={16} /></IconButton>
      </div>
      {!start && <Note>{t("1. Haritada başlangıç noktasını seçin.", "1. Click the start point on the map.")}</Note>}
      {start && !end && <Note>{t("2. Haritada bitiş noktasını seçin.", "2. Click the end point on the map.")}</Note>}
      {loading && <Note>{t("Gerçek DEM profili hesaplanıyor...", "Computing real DEM profile...")}</Note>}
      {error && <Note>{error}</Note>}
      {data && validPts.length > 0 && active && (
        <>
          <div className="chart-caption">
            <strong>{fmtNum(locale, data.total_distance_m / 1000, "km", 2)}</strong>
            <span>
              {t("Min / Maks", "Min / Max")} {fmtNum(locale, minE, "m", 0)} / {fmtNum(locale, maxE, "m", 0)}
            </span>
          </div>
          <div className="chart-plot">
            <svg
              viewBox={`0 0 ${viewWidth} 148`}
              role="img"
              aria-label={t("Arazi yüksekliği profili grafiği", "Elevation profile chart")}
              onPointerMove={(event) => {
                const rect = event.currentTarget.getBoundingClientRect();
                const target = ((event.clientX - rect.left) / rect.width) * viewWidth;
                const closest = data.points.reduce(
                  (best, pt, i) =>
                    Math.abs(projX(pt.distance_m) - target) <
                    Math.abs(projX(data.points[best].distance_m) - target)
                      ? i
                      : best,
                  0,
                );
                onCursor(closest);
              }}
            >
              {[0, 0.25, 0.5, 0.75, 1].map((part) => (
                <g key={part}>
                  <line x1={left} y1={top + part * height} x2={left + width} y2={top + part * height} className="chart-grid" />
                  <text x={left - 6} y={top + part * height + 4} textAnchor="end">
                    {fmtNum(locale, ymax - part * (ymax - ymin), "", 0)}
                  </text>
                </g>
              ))}
              <text x={left} y="143" textAnchor="start">0 km</text>
              <text x={left + width / 2} y="143" textAnchor="middle">{fmtNum(locale, totalD / 2000, "km", 1)}</text>
              <text x={left + width} y="143" textAnchor="end">{fmtNum(locale, totalD / 1000, "km", 1)}</text>
              <path d={pathD} fill="none" stroke="var(--accent)" strokeWidth="2.2" strokeLinecap="round" vectorEffect="non-scaling-stroke" />
              <line x1={projX(active.distance_m)} x2={projX(active.distance_m)} y1={top} y2={top + height} className="chart-cursor" />
              {active.elevation_m !== null && (
                <circle cx={projX(active.distance_m)} cy={projY(active.elevation_m)} r="3.5" fill="var(--accent)" />
              )}
            </svg>
            <div className="chart-reading">
              <label>
                {t("Konum seç", "Select position")}
                <input
                  type="range"
                  min="0"
                  max={data.points.length - 1}
                  value={Math.min(cursorIndex, data.points.length - 1)}
                  onChange={(e) => onCursor(Number(e.target.value))}
                />
              </label>
              <output>
                {fmtNum(locale, active.distance_m / 1000, "km", 2)} ·{" "}
                {active.elevation_m !== null ? fmtNum(locale, active.elevation_m, "m", 1) : t("Veri Bulunmuyor", "No Data")}
                {active.slope_deg !== null ? ` · ${fmtNum(locale, active.slope_deg, "°", 1)}` : ""}
              </output>
            </div>
          </div>
          <Fields
            rows={[
              [t("Toplam kazanım", "Elevation gain"), fmtNum(locale, data.elevation_gain_m, "m", 1)],
              [t("Geçerli örnek", "Valid samples"), `${data.valid_samples} / ${data.sample_count}`],
              [t("Kaynak / Datum", "Source / Datum"), `${data.surface_type} · ${data.vertical_datum}`],
            ]}
          />
          <details>
            <summary>{t("Profil veri tablosu", "Profile data table")}</summary>
            <div className="series-table">
              <table>
                <thead>
                  <tr>
                    <th>{t("Mesafe (km)", "Dist (km)")}</th>
                    <th>{t("Yükseklik (m)", "Elev (m)")}</th>
                    <th>{t("Eğim (°)", "Slope (°)")}</th>
                  </tr>
                </thead>
                <tbody>
                  {data.points.map((pt) => (
                    <tr key={pt.index}>
                      <td>{fmtNum(locale, pt.distance_m / 1000, "", 2)}</td>
                      <td>{pt.elevation_m !== null ? fmtNum(locale, pt.elevation_m, "", 1) : "—"}</td>
                      <td>{pt.slope_deg !== null ? fmtNum(locale, pt.slope_deg, "", 1) : "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>
        </>
      )}
    </section>
  );
}

export function CopernicusAttribution({ t, attribution }: { t: Translate; attribution?: string }) {
  const [expanded, setExpanded] = useState(false);
  if (!attribution) return null;
  return (
    <span className="terrain-attribution" data-testid="copernicus-attribution">
      {" · "}
      <button
        type="button"
        className="link-button"
        onClick={() => setExpanded((v) => !v)}
        aria-expanded={expanded}
        aria-label={t("Copernicus DEM atıf bilgisi", "Copernicus DEM attribution")}
        title={attribution}
      >
        © Copernicus DEM GLO-30 (DLR/Airbus/ESA)
      </button>
      {expanded && <span className="terrain-attribution-full"> — {attribution}</span>}
    </span>
  );
}
