const id = "[A-Za-z0-9_-]{1,100}";
const layers = "(provinces|hydrobasins_l6|hydrobasins_l8|hydrorivers)";
const rules = [
  [/^(capabilities|geography\/(overview|coverage|pilot-areas)|events\/statistics|data-quality|map\/layers|analysis\/(adequacy|model-status))$/, ""],
  [/^analysis\/spatiotemporal$/, "eps_km min_samples"],
  [/^geography\/provinces$/, "limit offset bbox"],
  [/^geography\/basins$/, "limit offset"],
  [/^geography\/subbasins$/, "level official_basin_code turkey_only bbox limit offset"],
  [/^geography\/catchments$/, "official_basin_code turkey_only bbox limit offset"],
  [/^geography\/river-reaches$/, "min_strahler turkey_only bbox limit offset"],
  [/^geography\/crosswalk$/, "province_code hybas_id exclude_slivers limit offset"],
  [/^terrain\/assets$/, "pilot_id asset_role limit offset"],
  [/^sources$/, "category ingestion_status limit offset"],
  [/^events$/, "start_date end_date province_id basin_id river_id event_type verification_status source_id severity bbox limit offset"],
  [/^events\/geojson$/, "bbox event_type verification_status limit offset"],
  [new RegExp(`^map/geojson/${layers}$`), "bbox turkey_only min_strahler simplify limit offset"],
  [new RegExp(`^map/tiles/${layers}/(?:[4-9]|1[0-4])/\\d{1,5}/\\d{1,5}\\.mvt$`), "turkey_only"],
  [new RegExp(`^geography/(provinces|basins)/${id}$`), ""],
  [new RegExp(`^geography/(provinces|subbasins)/${id}/geometry$`), "simplify"],
  [new RegExp(`^(geography/river-reaches/\\d+/geometry|terrain/assets/${id}|events/${id}(?:/(sources|impacts|geometry))?)$`), ""],
] as const;

export function floodTarget(path: string[], query: URLSearchParams) {
  if (path.some((segment) => !/^[a-z0-9_.-]+$/i.test(segment) || segment === "." || segment === "..")) return 404;
  const route = path.join("/");
  const allowed = rules.find(([pattern]) => pattern.test(route));
  if (!allowed) return 404;
  const keys = new Set(allowed[1].split(" ").filter(Boolean));
  if ([...query].some(([key, value]) => !keys.has(key) || value.length > 180 || query.getAll(key).length !== 1)) return 422;
  if ((route.startsWith("map/geojson/") && !route.endsWith("/provinces") || route === "events/geojson") && !query.has("bbox")) return 422;
  return route;
}
