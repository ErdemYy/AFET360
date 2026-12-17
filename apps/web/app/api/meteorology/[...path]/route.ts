import { apiBaseUrl } from "../../../../lib/api";
import contract from "../../../../lib/meteorology-contract.json";
import { operation, parseResult, type Endpoint } from "../../../../lib/meteorology";

const privateField = /^(?:raw(?:_payload|_properties|_record|_response|_json|_data)|.*(?:filepath|file_path|local_path|storage_path|storage_uri|object_key|password|credential|secret|token|dsn|database_url))$/i;
const maxBytes = 2_250_000;
const responseHeaders = { "Cache-Control": "no-store" };

export async function GET(request: Request, context: { params: Promise<{ path: string[] }> }) {
  const parts = (await context.params).path;
  const path = parts.join("/");
  if (parts.some((part) => part === "." || part === ".." || !/^[A-Za-z0-9_.:+-]{1,160}$/.test(part))) {
    return Response.json({}, { status: 404, headers: responseHeaders });
  }
  const endpoint = (Object.hasOwn(contract, path) ? path : Object.keys(contract).find((key) => {
    const template = key.split("/");
    return template.length === parts.length &&
      template.every((part, index) => part.startsWith("{") || part === parts[index]);
  })) as Endpoint | undefined;
  if (!endpoint) return Response.json({}, { status: 404, headers: responseHeaders });

  const search = new URL(request.url).searchParams;
  const { query } = operation(endpoint);
  for (const [key, value] of search) {
    if (!Object.hasOwn(query, key) || search.getAll(key).length !== 1 || value.length > 180 || /[\x00-\x1f]/.test(value)) {
      return Response.json({}, { status: 422, headers: responseHeaders });
    }
  }
  if (Object.hasOwn(query, "include_synthetic")) search.set("include_synthetic", "false");
  try {
    const target = new URL("/api/v1/meteorology/" + parts.map(encodeURIComponent).join("/"), apiBaseUrl(process.env.AFET360_WEB_API_BASE_URL));
    target.search = search.toString();
    const upstream = await fetch(target, {
      cache: "no-store", redirect: "error",
      signal: AbortSignal.any([request.signal, AbortSignal.timeout(9000)]),
      headers: { Accept: "application/json" },
    });
    if (!upstream.ok) return Response.json({}, { status: upstream.status, headers: responseHeaders });
    if (!upstream.body || !upstream.headers.get("content-type")?.includes("application/json")) {
      return Response.json({}, { status: 502, headers: responseHeaders });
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
        return Response.json({}, { status: 413, headers: responseHeaders });
      }
      body += decoder.decode(chunk.value, { stream: true });
    }
    body += decoder.decode();
    try {
      const data = parseResult(endpoint, JSON.parse(body, (key, value: unknown) =>
        privateField.test(key) ? undefined : value));
      return Response.json(data, { headers: responseHeaders });
    } catch {
      return Response.json({}, { status: 502, headers: responseHeaders });
    }
  } catch {
    return Response.json({}, { status: 503, headers: responseHeaders });
  }
}
