import { z, ZodError, type ZodType } from "zod";
import { apiBaseUrl, request, UpstreamStatusError } from "../../../../../lib/api";
import { localResearchRequest, proxyResearchTile, researchHeaders, tileCoordinates } from "../../../../../lib/earthquake-proxy";
import { eventDetail, eventPage, eventProviders, eventQuery, faultDatasets, faultDetail, faultMap,
  faultProvenance, faultQuery, providerRecord, proximity, atlasDensity, atlasHistogram,
  densityQuery, histogramQuery, vectorQuery } from "../../../../../lib/earthquake-atlas";

const headers = researchHeaders;
const respond = (data: unknown, status = 200) => Response.json(data, { status, headers });
const uuid = z.uuid();

function endpoint(parts: string[], query: URLSearchParams): { path: string; schema: ZodType } | { path: string; type: string } | undefined {
  const params = Object.fromEntries(query);
  if (query.size !== Object.keys(params).length) return;
  const [kind, identity, detail] = parts;
  if (kind === "events" && parts.length === 1 && eventQuery.safeParse(params).success) {
    query.set("limit", "100");
    return { path: `canonical-events?${query}`, schema: eventPage };
  }
  if (kind === "histogram" && parts.length === 1 && histogramQuery.safeParse(params).success) {
    return { path: `canonical-events/temporal-aggregation?${query}`, schema: atlasHistogram };
  }
  if (kind === "density" && parts.length === 1 && densityQuery.safeParse(params).success) {
    query.set("max_cells", "2000");
    return { path: `canonical-events/density?${query}`, schema: atlasDensity };
  }
  if (kind === "tiles" && vectorQuery.safeParse(params).success) {
    const coordinates = tileCoordinates(parts.slice(1), "mvt", 4, 14);
    if (coordinates) return { path: `canonical-events/tiles/${coordinates}?${query}`, type: "application/vnd.mapbox-vector-tile" };
  }
  if (kind === "faults" && parts.length === 1 && faultQuery.safeParse(params).success) {
    query.set("geometry_mode", "clipped");
    query.set("limit", "500");
    return { path: `faults/geojson?${query}`, schema: faultMap };
  }
  if (query.size) return;
  if (kind === "fault-datasets" && parts.length === 1) return { path: "faults/datasets", schema: faultDatasets };
  if (kind === "provider" && parts.length === 3 &&
      (identity === "usgs" || identity === "emsc") && /^[a-zA-Z0-9._-]{1,80}$/.test(detail) &&
      detail !== "." && detail !== "..") {
    return { path: `provider-events/${identity}/${encodeURIComponent(detail)}`, schema: providerRecord };
  }
  if (!uuid.safeParse(identity).success || parts.length > 3) return;
  if (kind === "event") {
    if (parts.length === 2) return { path: `canonical-events/${identity}`, schema: eventDetail };
    if (detail === "providers") return { path: `canonical-events/${identity}/providers`, schema: eventProviders };
    if (detail === "proximity") return { path: `canonical-events/${identity}/fault-proximity`, schema: proximity };
  }
  if (kind === "fault") {
    if (parts.length === 2) return { path: `faults/segments/${identity}`, schema: faultDetail };
    if (detail === "provenance") return { path: `faults/segments/${identity}/provenance`, schema: faultProvenance };
  }
}

export async function GET(incoming: Request, { params }: { params: Promise<{ path: string[] }> }) {
  if (!localResearchRequest(incoming)) {
    return respond({ error: "unavailable" }, 403);
  }
  const search = new URL(incoming.url).search;
  const target = search.length <= 2048 && endpoint((await params).path, new URLSearchParams(search));
  if (!target) return respond({ error: "invalid-query" }, 422);
  const timeout = AbortSignal.timeout(8200);
  try {
    const base = apiBaseUrl(process.env.AFET360_EARTHQUAKE_API_URL);
    const path = `/api/v1/earthquakes/${target.path}`;
    const signal = AbortSignal.any([incoming.signal, timeout]);
    if ("type" in target) return await proxyResearchTile(base, path, target.type, signal);
    const result = await request(base, path, target.schema, signal);
    return respond(result.data);
  } catch (error) {
    if (timeout.aborted) return respond({ error: "timeout" }, 504);
    if (error instanceof UpstreamStatusError && [404, 413, 422, 429].includes(error.status)) {
      return respond({ error: "upstream" }, error.status);
    }
    if (error instanceof ZodError || error instanceof SyntaxError) return respond({ error: "invalid-contract" }, 502);
    return respond({ error: "unavailable" }, 503);
  }
}
