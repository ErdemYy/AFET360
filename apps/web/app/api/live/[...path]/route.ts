import { apiBaseUrl } from "../../../../lib/api";

const privateField =
  /^(?:raw(?:_payload|_properties|_record|_response|_json|_data)|.*(?:filepath|file_path|local_path|storage_path|storage_uri|object_key|password|credential|secret|token|dsn|database_url))$/i;

const maxBytes = 2_250_000;
const responseHeaders = { "Cache-Control": "no-store" };

const ALLOWED_LIVE_ROUTES: Record<string, readonly string[]> = {
  status: [],
  "sources/health": ["hazard_module", "permitted_only"],
  "retrievals/latest": ["hazard_module"],
  freshness: ["hazard_module"],
  coverage: [],
  audit: ["limit"],
  observations: [
    "hazard_module",
    "source_id",
    "record_type",
    "location_key",
    "min_lat",
    "max_lat",
    "min_lon",
    "max_lon",
    "start_utc",
    "end_utc",
    "limit",
    "offset",
  ],
  "observations/{observation_id}/revisions": ["limit"],
  earthquakes: [
    "min_magnitude",
    "min_lat",
    "max_lat",
    "min_lon",
    "max_lon",
    "start_utc",
    "end_utc",
    "limit",
    "offset",
  ],
  "meteorology/forecasts": [
    "source_id",
    "location_key",
    "min_lat",
    "max_lat",
    "min_lon",
    "max_lon",
    "start_utc",
    "end_utc",
    "limit",
    "offset",
  ],
  "sea-level/availability": ["limit"],
  "acquisitions/history": [
    "source_id",
    "outcome_status",
    "start_utc",
    "end_utc",
    "limit",
    "offset",
  ],
  "scheduler/jobs": ["hazard_module"],
  "adapters/readiness": ["hazard_module"],
};

function matchLiveRoute(parts: string[]): readonly string[] | null {
  const joined = parts.join("/");
  if (Object.hasOwn(ALLOWED_LIVE_ROUTES, joined)) {
    return ALLOWED_LIVE_ROUTES[joined];
  }
  if (
    parts.length === 3 &&
    parts[0] === "observations" &&
    /^\d{1,18}$/.test(parts[1]) &&
    parts[2] === "revisions"
  ) {
    return ALLOWED_LIVE_ROUTES["observations/{observation_id}/revisions"];
  }
  return null;
}

export async function GET(
  request: Request,
  context: { params: Promise<{ path: string[] }> },
) {
  const parts = (await context.params).path;
  if (
    !parts.length ||
    parts.some(
      (part) =>
        part === "." || part === ".." || !/^[A-Za-z0-9_.:+-]{1,160}$/.test(part),
    )
  ) {
    return Response.json(
      { detail: "Not found" },
      { status: 404, headers: responseHeaders },
    );
  }

  const allowedParams = matchLiveRoute(parts);
  if (!allowedParams) {
    return Response.json(
      { detail: "Live route not allowlisted" },
      { status: 404, headers: responseHeaders },
    );
  }

  const search = new URL(request.url).searchParams;
  for (const [key, value] of search) {
    if (
      !allowedParams.includes(key) ||
      search.getAll(key).length !== 1 ||
      value.length > 180 ||
      /[\x00-\x1f]/.test(value)
    ) {
      return Response.json(
        { detail: `Invalid query parameter: ${key}` },
        { status: 422, headers: responseHeaders },
      );
    }
  }

  try {
    const target = new URL(
      "/api/v1/live/" + parts.map(encodeURIComponent).join("/"),
      apiBaseUrl(process.env.AFET360_WEB_API_BASE_URL),
    );
    target.search = search.toString();

    const upstream = await fetch(target, {
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.any([request.signal, AbortSignal.timeout(9000)]),
      headers: { Accept: "application/json" },
    });

    if (!upstream.ok) {
      let detail = "Upstream error";
      try {
        const errJson = (await upstream.json()) as { detail?: string };
        if (typeof errJson?.detail === "string") detail = errJson.detail;
      } catch {
        /* ignore non-JSON error body */
      }
      return Response.json(
        { detail },
        { status: upstream.status, headers: responseHeaders },
      );
    }

    if (
      !upstream.body ||
      !upstream.headers.get("content-type")?.includes("application/json")
    ) {
      return Response.json(
        { detail: "Invalid upstream content type" },
        { status: 502, headers: responseHeaders },
      );
    }

    const reader = upstream.body.getReader();
    const decoder = new TextDecoder();
    let body = "";
    let bytes = 0;
    for (;;) {
      const chunk = await reader.read();
      if (chunk.done) break;
      bytes += chunk.value.length;
      if (bytes > maxBytes) {
        await reader.cancel();
        return Response.json(
          { detail: "Response size limit exceeded" },
          { status: 413, headers: responseHeaders },
        );
      }
      body += decoder.decode(chunk.value, { stream: true });
    }
    body += decoder.decode();

    try {
      const parsed: unknown = JSON.parse(body, (key, value: unknown) =>
        privateField.test(key) ? undefined : value,
      );
      return Response.json(parsed, { headers: responseHeaders });
    } catch {
      return Response.json(
        { detail: "Malformed JSON response" },
        { status: 502, headers: responseHeaders },
      );
    }
  } catch {
    return Response.json(
      { detail: "Live API unavailable" },
      { status: 503, headers: responseHeaders },
    );
  }
}
