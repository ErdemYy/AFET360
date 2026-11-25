import { apiBaseUrl } from "../../../../lib/api";

const uuid = "[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}";
const allowed = [
  /^geospatial\/(status|aois|grids|layers|lookup|reference-boundaries)$/,
  new RegExp(`^geospatial/grids/${uuid}/cells(?:/${uuid}(?:/summary)?)?$`),
  /^geospatial\/layers\/(weather-live|weather-historical|firms-live|firms-historical|usgs)\/features$/,
  new RegExp(`^wildfire/observations(?:/status|/sources|/${uuid})?$`),
  new RegExp(`^weather/(status|locations|variables|forecasts(?:/${uuid}/hourly)?)$`),
  new RegExp(`^earthquakes/(status|events(?:/${uuid}(?:/revisions)?)?)$`),
  new RegExp(`^data/(quality|readiness|manifests(?:/${uuid})?)$`),
  /^operations\/providers\/readiness$/,
  /^terrain\/(status|datasets|assets|sample|profile|contours|display\/manifest)$/,
  new RegExp(`^terrain/(?:datasets|assets)/${uuid}$`),
  new RegExp(`^terrain/grids/${uuid}/(?:summaries|cells/${uuid})$`),
  /^terrain\/tiles\/(dem-terrarium|elevation|slope|aspect|hillshade)\/\d{1,2}\/\d+\/\d+\.png$/,
];
const queryKeys = new Set("grid_id aoi_id resolution limit offset start end bbox longitude latitude location variable source confidence acquisition_mode satellite provider min_magnitude magnitude_type method dataset_id asset_role quality_status start_lon start_lat end_lon end_lat samples interval_m".split(" "));

export async function GET(request: Request, context: { params: Promise<{ path: string[] }> }) {
  const path = (await context.params).path.join("/");
  if (!allowed.some((rule) => rule.test(path))) return Response.json({}, { status: 404 });
  const search = new URL(request.url).searchParams;
  if ([...search].some(([key, value]) => !queryKeys.has(key) || value.length > 180 || search.getAll(key).length !== 1)) {
    return Response.json({}, { status: 422 });
  }
  try {
    const target = new URL(`/api/v1/${path}`, apiBaseUrl(process.env.AFET360_WEB_API_BASE_URL));
    target.search = search.toString();
    const upstream = await fetch(target, {
      cache: "no-store", redirect: "error",
      signal: AbortSignal.any([request.signal, AbortSignal.timeout(15000)]),
      headers: { Accept: "application/json, application/geo+json, image/png" },
    });
    if (!upstream.ok) return Response.json({}, { status: upstream.status });
    const contentType = upstream.headers.get("Content-Type") ?? "application/json";
    return new Response(upstream.body, {
      headers: {
        "Content-Type": contentType,
        "Cache-Control": contentType.startsWith("image/") ? "public, max-age=3600" : "no-store",
      },
    });
  } catch {
    return Response.json({}, { status: 503 });
  }
}
