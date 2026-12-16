import type { Feature, FeatureCollection, Geometry, Point } from "geojson";
import type { BoundingBox, CoverageStatus, SourceRevision } from "../../../../packages/contracts/scientific";

export const preferenceStorageKey = "afet360-workspace-preferences-v1";

export const modes = ["map", "wildfire", "weather", "earthquake", "quality", "sources"] as const;
export type Mode = typeof modes[number];
export const observations = ["firms-historical", "firms-live", "weather-live", "weather-historical", "usgs"] as const;
export type Observation = typeof observations[number];
export const layers = ["reference", "aoi", "grid", ...observations, "availability"] as const;
export type Layer = typeof layers[number];
export type Locale = "tr" | "en";
export type Theme = "dark" | "light" | "system";
export type Resolution = 10000 | 5000;
export type Properties = Record<string, unknown>;
export type MapFeature = Feature<Geometry, Properties> & { id: string };
export type Collection = Omit<FeatureCollection<Geometry, Properties>, "features"> & { features: MapFeature[] };
export interface Page<T> { items: T[]; next_offset?: number | null }
export interface Grid {
  details: { grid_id: string; aoi_id: string; version: string; srid: number; resolution_m: Resolution; cell_count: number; role: string; algorithm: string; attribution: string; license_url: string };
  created_at: string;
  checksum: string;
}
export interface LayerMetadata {
  id: string; feature_count: number; latest_valid_at: string | null; latest_association_at: string | null;
  attribution: string; license_ref: string; coverage_status: CoverageStatus; mode: string;
}
export interface Association extends Properties {
  source_revision_id: SourceRevision["id"];
  provenance_id: string;
  details: Record<string, string>;
  requested_location: Point | null;
  requested_to_returned_m: number | null;
  cell_id: string | null;
  provider: string;
  mode: string;
  valid_from: string;
  valid_to: string;
}
export interface Hourly { variable: string; unit: string; value: number | null; valid_at: string }
export interface Selection { layer: Layer; feature: MapFeature }
export type Query = Record<string, string | number | undefined>;
export const empty: Collection = { type: "FeatureCollection", features: [] };
export const collection = (features: MapFeature[]): Collection => ({ type: "FeatureCollection", features });
export const object = (value: unknown): Properties => value !== null && typeof value === "object" && !Array.isArray(value) ? value as Properties : {};
export const string = (value: unknown) => typeof value === "string" ? value : "";
export const box = (bounds: BoundingBox) => [bounds.west, bounds.south, bounds.east, bounds.north].join(",");
export const dayMs = 86_400_000;
export const uuidPattern = /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i;
export const interpolate = (key: string, value: unknown) => object(value)[key];

export class ApiError extends Error {
  constructor(readonly status: number) { super(`HTTP ${status}`); }
}

export async function get<T>(path: string, query: Query = {}, signal?: AbortSignal): Promise<T> {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(query)) {
    if (value !== undefined && value !== "") params.set(key, String(value));
  }
  const response = await fetch(`/api/research/${path}?${params}`, { signal, cache: "no-store" });
  if (!response.ok) throw new ApiError(response.status);
  return response.json() as Promise<T>;
}

export async function features(path: string, query: Query, signal: AbortSignal): Promise<{ data: Collection; partial: boolean }> {
  const unique = new Map<string, MapFeature>();
  let limit = 100;
  let offset = 0;
  while (offset <= 10000) {
    try {
      const page = await get<Collection>(path, { ...query, offset, limit }, signal);
      for (const feature of page.features) unique.set(feature.id, feature);
      if (page.features.length < limit) return { data: collection([...unique.values()]), partial: false };
      offset += limit;
    } catch (error) {
      if (error instanceof ApiError && error.status === 413 && limit > 1) {
        limit = Math.floor(limit / 2);
        continue;
      }
      if (unique.size && !signal.aborted) return { data: collection([...unique.values()]), partial: true };
      throw error;
    }
  }
  return { data: collection([...unique.values()]), partial: true };
}

export function sourceWindow(latest: string | null | undefined, range?: { start: string; end: string }): Query | null {
  if (range) return range;
  if (!latest) return null;
  const last = Date.parse(latest);
  if (!Number.isFinite(last)) return null;
  const end = last + 1000;
  return { start: new Date(end - 366 * dayMs).toISOString(), end: new Date(end).toISOString() };
}

export function dateRange(start: string, end: string) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(start) || !/^\d{4}-\d{2}-\d{2}$/.test(end)) return null;
  const first = Date.parse(`${start}T00:00:00Z`);
  const last = Date.parse(`${end}T00:00:00Z`);
  if (!Number.isFinite(first) || !Number.isFinite(last) || last < first || last - first >= 366 * dayMs) return null;
  if (new Date(first).toISOString().slice(0, 10) !== start || new Date(last).toISOString().slice(0, 10) !== end) return null;
  return { start: new Date(first).toISOString(), end: new Date(last + dayMs).toISOString() };
}

export function coordinate(value: string): [number, number] | null {
  const match = value.trim().match(/^([+-]?\d+(?:\.\d+)?)\s*[, ]\s*([+-]?\d+(?:\.\d+)?)$/);
  if (!match) return null;
  const latitude = Number(match[1]), longitude = Number(match[2]);
  return Math.abs(latitude) <= 90 && Math.abs(longitude) <= 180 ? [longitude, latitude] : null;
}

export interface Preferences {
  theme: Theme; locale: Locale; resolution: Resolution; basemap: boolean; left: boolean; right: boolean;
  reduce: boolean; visibility: Partial<Record<Layer, boolean>>;
}
export const defaults: Preferences = { theme: "dark", locale: "tr", resolution: 10000, basemap: true, left: true, right: true, reduce: false, visibility: {} };
export function readPreferences(raw: string | null): Preferences {
  try {
    const saved = object(JSON.parse(raw ?? "{}"));
    return {
      theme: saved.theme === "light" || saved.theme === "system" ? saved.theme : "dark",
      locale: saved.locale === "en" ? "en" : "tr",
      resolution: saved.resolution === 5000 ? 5000 : 10000,
      basemap: saved.basemap !== false, left: saved.left !== false, right: saved.right !== false,
      reduce: saved.reduce === true,
      visibility: Object.fromEntries(layers.flatMap((layer) => {
        const value = object(saved.visibility)[layer];
        return typeof value === "boolean" ? [[layer, value]] : [];
      })),
    };
  } catch { return defaults; }
}
export function parseMode(value: string | null): Mode {
  return modes.find((mode) => mode === value) ?? "map";
}
export function enabledIn(mode: Mode, layer: Layer): boolean {
  if (layer === "availability") return mode === "weather";
  if (layer === "reference" || layer === "firms-live" || layer === "weather-historical") return false;
  return layer === "grid" || layer === "aoi" || mode === "map" ||
    (mode === "wildfire" && layer === "firms-historical") || (mode === "weather" && layer === "weather-live") ||
    (mode === "earthquake" && layer === "usgs");
}
