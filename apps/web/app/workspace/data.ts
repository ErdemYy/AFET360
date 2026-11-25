import { useMemo } from "react";
import { collection, empty, features, get, object, observations, sourceWindow, string, type Collection, type Grid, type LayerMetadata, type MapFeature, type Observation, type Page, type Properties, type Query } from "./catalog";
import { useRemote } from "./remote";

export type Range = { start: string; end: string };
export interface Filters { product: string; satellite: string; confidence: string; membership: string; magnitude: string; magnitudeType: string; location: string; run: string; variable: string }
export const noFilters: Filters = { product: "", satellite: "", confidence: "", membership: "", magnitude: "", magnitudeType: "", location: "", run: "", variable: "" };
export type ObservationData = { data: Collection; partial: boolean; catalog: Map<string, Properties> };

export async function items<T>(path: string, query: Query, signal: AbortSignal): Promise<T[]> {
  const result: T[] = [];
  let offset: number | null = 0;
  while (offset !== null) {
    const page: Page<T> = await get(path, { ...query, limit: 100, offset }, signal);
    result.push(...page.items);
    offset = page.next_offset && page.next_offset > offset && page.next_offset <= 10000 ? page.next_offset : null;
  }
  return result;
}

export function useObservations(id: Observation, gridId: string, metadata: LayerMetadata | undefined, enabled: boolean, range: Range | undefined, filters: Filters, inspectCatalog: boolean, revision: number, bbox?: string) {
  const window = sourceWindow(metadata?.latest_valid_at, range);
  const key = JSON.stringify([id, gridId, window, inspectCatalog, revision, bbox]);
  const remote = useRemote<ObservationData>(key, async (signal) => {
    const spatial = window && bbox !== "outside" ? await features(`geospatial/layers/${id}/features`, { grid_id: gridId, ...window, bbox }, signal) : { data: empty, partial: false };
    const catalog = new Map<string, Properties>();
    if (inspectCatalog && spatial.data.features.length && id.startsWith("firms")) {
      for (const item of await items<Properties>("wildfire/observations", { acquisition_mode: id === "firms-live" ? "LIVE" : "HISTORICAL" }, signal)) {
        catalog.set(string(item.observation_id), item);
      }
    }
    if (inspectCatalog && spatial.data.features.length && id === "usgs") {
      for (const item of await items<Properties>("earthquakes/events", {}, signal)) catalog.set(string(item.revision_id), item);
    }
    return { ...spatial, catalog, partial: spatial.partial || (!range && !bbox && spatial.data.features.length < (metadata?.feature_count ?? 0)) };
  }, enabled && !!metadata && !!gridId, 165);
  const data = useMemo(() => {
    if (!remote.data) return empty;
    const filtered = remote.data.data.features.filter((item) => {
      const { properties } = item;
      const details = object(properties.details);
      const metadata = remote.data?.catalog.get(item.id);
      if (filters.membership === "inside" && !properties.cell_id) return false;
      if (filters.membership === "outside" && properties.cell_id) return false;
      if (id.startsWith("firms")) {
        return (!filters.product || details.product === filters.product) && (!filters.satellite || details.satellite === filters.satellite) &&
          (!filters.confidence || metadata?.confidence_class === filters.confidence);
      }
      if (id === "usgs") {
        return (!filters.magnitude || (typeof metadata?.magnitude === "number" && metadata.magnitude >= Number(filters.magnitude))) &&
          (!filters.magnitudeType || metadata?.magnitude_type === filters.magnitudeType);
      }
      return (!filters.location || (details.location_id ?? "mugla-central") === filters.location) &&
        (!filters.run || item.id === filters.run);
    });
    return collection(filtered);
  }, [remote.data, id, filters]);
  return { ...remote, filtered: data };
}

export function withRequested(data: Collection): Collection {
  return collection(data.features.flatMap((item): MapFeature[] => {
    const point = item.geometry;
    const requested = object(item.properties.requested_location);
    const coordinates = requested.coordinates;
    if (point.type !== "Point" || !Array.isArray(coordinates) || coordinates.length !== 2 ||
        !coordinates.every((value) => typeof value === "number") ||
        (coordinates[0] === point.coordinates[0] && coordinates[1] === point.coordinates[1])) return [item];
    return [
      { ...item, id: `${item.id}-link`, geometry: { type: "LineString", coordinates: [coordinates, point.coordinates] } },
      { ...item, id: `${item.id}-request`, properties: { ...item.properties, request_marker: true, original_id: item.id }, geometry: { type: "Point", coordinates } },
      item,
    ];
  }));
}

export function useGeography(resolution: number, revision: number) {
  const grids = useRemote(`grids-${revision}`, (signal) => get<Page<Grid>>("geospatial/grids", {}, signal));
  const aoi = useRemote(`aoi-${revision}`, (signal) => get<Collection>("geospatial/aois", {}, signal));
  const reference = useRemote(`reference-${revision}`, (signal) => get<Collection>("geospatial/reference-boundaries", {}, signal));
  const area = aoi.data?.features.find((feature) => feature.properties.key === "mugla-research" && feature.properties.version === "1");
  const grid = grids.data?.items.find((item) => item.details.aoi_id === area?.id && item.details.resolution_m === resolution);
  const gridId = grid?.details.grid_id ?? "";
  const cells = useRemote(`cells-${gridId}-${revision}`, (signal) => features(`geospatial/grids/${gridId}/cells`, {}, signal), !!gridId);
  const catalog = useRemote(`layers-${gridId}-${revision}`, (signal) => get<Page<LayerMetadata>>("geospatial/layers", { grid_id: gridId }, signal), !!gridId);
  const metadata = useMemo(() => new Map(catalog.data?.items.map((item) => [item.id, item])), [catalog.data]);
  return { grids, aoi, area, reference, grid, gridId, cells, catalog, metadata };
}

export function useSampling(gridId: string, metadata: Map<string, LayerMetadata>, enabled: boolean, revision: number) {
  return useRemote(`sampling-${gridId}-${revision}`, async (signal) => {
    const weather = await Promise.all(observations.filter((id) => id.startsWith("weather")).map(async (id) => {
      const window = sourceWindow(metadata.get(id)?.latest_valid_at);
      return window ? features(`geospatial/layers/${id}/features`, { grid_id: gridId, ...window }, signal) : { data: empty, partial: false };
    }));
    if (weather.some((result) => result.partial)) throw new Error("Incomplete sampling data");
    return {
      forecast: new Set(weather[0].data.features.map((item) => string(item.properties.cell_id)).filter(Boolean)),
      archive: new Set(weather[1].data.features.map((item) => string(item.properties.cell_id)).filter(Boolean)),
    };
  }, enabled && !!gridId && metadata.has("weather-live"));
}
