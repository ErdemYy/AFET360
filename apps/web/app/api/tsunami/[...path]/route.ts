import { apiBaseUrl } from "../../../../lib/api";
import { queries } from "../../../../lib/tsunami";

export async function GET(request: Request, context: { params: Promise<{ path: string[] }> }) {
  const parts = (await context.params).path;
  const path = parts.join("/");
  if (!parts.every((x) => /^[a-zA-Z0-9_-]+$/.test(x) && x.length <= 160))
    return Response.json({}, { status: 404 });
  if (!Object.hasOwn(queries, path)) return Response.json({}, { status: 404 });
  const allowed: readonly string[] = queries[path as keyof typeof queries];
  const search = new URL(request.url).searchParams;
  if (
    [...search].some(
      ([k, v]) => !allowed.includes(k) || v.length > 180 || search.getAll(k).length !== 1,
    )
  )
    return Response.json({}, { status: 422 });
  try {
    const url = new URL("/api/v1/tsunami/" + path, apiBaseUrl(process.env.AFET360_WEB_API_BASE_URL));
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
