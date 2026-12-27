import { apiBaseUrl } from "../../../../lib/api";
import { queries } from "../../../../lib/avalanche";

export async function GET(request: Request, context: { params: Promise<{ path: string[] }> }) {
  const parts = (await context.params).path;
  const path = parts.join("/");
  if (!parts.every((x) => /^[a-zA-Z0-9_-]+$/.test(x) && x.length <= 160))
    return Response.json({}, { status: 404 });
  const route = Object.keys(queries).find((key) => {
    const segments = key.split("/");
    return segments.length === parts.length && segments.every((s, i) => s === parts[i] || s.startsWith("{"));
  });
  if (!route) return Response.json({}, { status: 404 });
  const search = new URL(request.url).searchParams;
  if (
    [...search].some(
      ([k, v]) => !queries[route].includes(k) || v.length > 180 || search.getAll(k).length !== 1,
    )
  )
    return Response.json({}, { status: 422 });
  try {
    const url = new URL("/api/v1/avalanche/" + path, apiBaseUrl(process.env.AFET360_WEB_API_BASE_URL));
    url.search = search.toString();
    const result = await fetch(url, {
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.any([request.signal, AbortSignal.timeout(15000)]),
    });
    if (!result.ok) return Response.json({}, { status: result.status });
    return new Response(result.body, {
      headers: { "Content-Type": "application/json", "Cache-Control": "no-store" },
    });
  } catch {
    return Response.json({}, { status: 503 });
  }
}
