import { ZodError, type ZodType } from "zod";
import { apiBaseUrl, request, UpstreamStatusError } from "../../../../../lib/api";
import { labEndpoint } from "../../../../../lib/earthquake-labs";
import { aftershockEndpoint } from "../../../../../lib/earthquake-aftershocks";
import { researchEndpoint } from "../../../../../lib/earthquake-research";

const headers = { "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff" };
const respond = (data: unknown, status = 200) => Response.json(data, { status, headers });

export async function GET(incoming: Request, { params }: { params: Promise<{ path: string[] }> }) {
  const host = incoming.headers.get("host") ?? "";
  if (process.env.AFET360_EARTHQUAKE_LOCAL_RESEARCH !== "1" ||
      !/^(127\.0\.0\.1|\[::1\])(?::\d+)?$/.test(host) ||
      ["cross-site", "same-site"].includes(incoming.headers.get("sec-fetch-site") ?? "") ||
      incoming.headers.has("forwarded") || incoming.headers.has("x-forwarded-for") &&
        !/^(127\.0\.0\.1|::1|::ffff:127\.0\.0\.1)$/.test(incoming.headers.get("x-forwarded-for") ?? "")) {
    return respond({ error: "local-research-only" }, 403);
  }
  const { path } = await params;
  const query = new URL(incoming.url).searchParams;
  const origin = incoming.headers.get("origin");
  if (path[0] === "research" && origin && origin !== `http://${host}`) {
    return respond({ error: "local-research-only" }, 403);
  }
  const target = path[0] === "research" ? researchEndpoint(path.slice(1), query) :
    path[0] === "aftershocks" ? aftershockEndpoint(path.slice(1), query) : labEndpoint(path, query);
  if (!target) return respond({ error: "invalid-query" }, 422);
  const timeout = AbortSignal.timeout(6500);
  try {
    const upstream = apiBaseUrl(process.env.AFET360_EARTHQUAKE_API_URL);
    const result = await request(upstream, target.path, target.schema as ZodType<unknown>, AbortSignal.any([incoming.signal, timeout]));
    return respond(result.data);
  } catch (error) {
    if (timeout.aborted) return respond({ error: "timeout" }, 504);
    if (error instanceof UpstreamStatusError && [404, 422, 429].includes(error.status)) return respond({ error: "upstream" }, error.status);
    if (error instanceof ZodError || error instanceof SyntaxError) return respond({ error: "invalid-contract" }, 502);
    return respond({ error: "unavailable" }, 503);
  }
}
