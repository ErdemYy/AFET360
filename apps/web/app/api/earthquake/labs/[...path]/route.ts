import { z, ZodError, type ZodType } from "zod";
import { apiBaseUrl, request, UpstreamStatusError } from "../../../../../lib/api";
import { labEndpoint } from "../../../../../lib/earthquake-labs";
import { aftershockEndpoint } from "../../../../../lib/earthquake-aftershocks";
import { researchEndpoint } from "../../../../../lib/earthquake-research";
import { integrationEndpoint } from "../../../../../lib/earthquake-integration";
import { localResearchRequest, proxyResearchTile, researchHeaders, tileCoordinates } from "../../../../../lib/earthquake-proxy";

const headers = researchHeaders;
const respond = (data: unknown, status = 200) => Response.json(data, { status, headers });

export async function GET(incoming: Request, { params }: { params: Promise<{ path: string[] }> }) {
  if (!localResearchRequest(incoming)) {
    return respond({ error: "local-research-only" }, 403);
  }
  const { path } = await params;
  const search = new URL(incoming.url).search;
  if (search.length > 2048) return respond({ error: "invalid-query" }, 422);
  const query = new URLSearchParams(search);
  const rasterId = path[2];
  const tile = path[0] === "integration" && path[1] === "hazard-tile" && !query.size &&
    z.uuid().safeParse(rasterId).success ? tileCoordinates(path.slice(3), "png", 4, 11) : undefined;
  const target = path[0] === "research" ? researchEndpoint(path.slice(1), query) :
    path[0] === "aftershocks" ? aftershockEndpoint(path.slice(1), query) :
    path[0] === "integration" ? integrationEndpoint(path.slice(1), query) : labEndpoint(path, query);
  if (!target && !tile) return respond({ error: "invalid-query" }, 422);
  const timeout = AbortSignal.timeout(6500);
  try {
    const upstream = apiBaseUrl(process.env.AFET360_EARTHQUAKE_API_URL);
    const signal = AbortSignal.any([incoming.signal, timeout]);
    if (tile) return await proxyResearchTile(upstream, `/api/v1/earthquakes/hazard/rasters/${rasterId}/tiles/${tile}`, "image/png", signal);
    if (!target) return respond({ error: "invalid-query" }, 422);
    const result = await request(upstream, target.path, target.schema as ZodType<unknown>, signal);
    return respond(result.data);
  } catch (error) {
    if (timeout.aborted) return respond({ error: "timeout" }, 504);
    if (error instanceof UpstreamStatusError && [404, 422, 429].includes(error.status)) return respond({ error: "upstream" }, error.status);
    if (error instanceof ZodError || error instanceof SyntaxError) return respond({ error: "invalid-contract" }, 502);
    return respond({ error: "unavailable" }, 503);
  }
}
