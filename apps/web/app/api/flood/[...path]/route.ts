import { apiBaseUrl } from "../../../../lib/api";
import { floodTarget } from "../../../../lib/flood-proxy";

export async function GET(request: Request, context: { params: Promise<{ path: string[] }> }) {
  const query = new URL(request.url).searchParams;
  const route = floodTarget((await context.params).path, query);
  if (typeof route === "number") return Response.json({}, { status: route });
  try {
    const target = new URL("/api/v1/flood/" + route, apiBaseUrl(process.env.AFET360_WEB_API_BASE_URL));
    target.search = query.toString();
    const upstream = await fetch(target, {
      cache: "no-store", redirect: "error",
      signal: AbortSignal.any([request.signal, AbortSignal.timeout(15000)]),
      headers: { Accept: "application/json, application/geo+json, application/vnd.mapbox-vector-tile" },
    });
    if (!upstream.ok) return new Response(null, { status: upstream.status });
    const type = upstream.headers.get("Content-Type") ?? "";
    if (!/^(application\/(json|geo\+json|vnd\.mapbox-vector-tile|x-protobuf|octet-stream))(;|$)/i.test(type)) {
      return Response.json({}, { status: 502 });
    }
    return new Response(upstream.status === 204 ? null : upstream.body, { status: upstream.status, headers: { "Content-Type": type, "Cache-Control": "no-store" } });
  } catch {
    return Response.json({}, { status: 503 });
  }
}
