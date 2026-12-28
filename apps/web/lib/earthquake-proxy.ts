import { UpstreamStatusError } from "./api";

export function localResearchRequest(request: Request) {
  const host = request.headers.get("host") ?? "";
  const origin = request.headers.get("origin");
  const forwarded = request.headers.get("x-forwarded-for");
  return process.env.AFET360_EARTHQUAKE_LOCAL_RESEARCH === "1" &&
    /^(127\.0\.0\.1|\[::1\])(?::\d+)?$/.test(host) &&
    (!origin || origin === `http://${host}`) &&
    !["cross-site", "same-site"].includes(request.headers.get("sec-fetch-site") ?? "") &&
    !request.headers.has("forwarded") &&
    (!forwarded || /^(127\.0\.0\.1|::1|::ffff:127\.0\.0\.1)$/.test(forwarded));
}

export const researchHeaders = { "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff" };

export function tileCoordinates(parts: string[], extension: "mvt" | "png", min: number, max: number) {
  const [zoom, column, file] = parts;
  if (parts.length !== 3 || !/^\d{1,2}$/.test(zoom) || !/^\d{1,5}$/.test(column) ||
      !new RegExp(`^\\d{1,5}\\.${extension}$`).test(file)) return;
  const z = Number(zoom), x = Number(column), y = Number(file.split(".")[0]);
  if (z < min || z > max || x >= 2 ** z || y >= 2 ** z) return;
  return `${z}/${x}/${y}.${extension}`;
}

export async function proxyResearchTile(base: URL, path: string, contentType: string, signal: AbortSignal) {
  const response = await fetch(new URL(path, base), {
    signal, redirect: "error", cache: "no-store", headers: { Accept: contentType },
  });
  if (!response.ok) throw new UpstreamStatusError(response.status);
  if (response.headers.get("content-type")?.split(";")[0] !== contentType || !response.body) {
    return Response.json({ error: "invalid-contract" }, { status: 502, headers: researchHeaders });
  }
  const maxBytes = 1024 * 1024;
  const reader = response.body.getReader();
  const buffer = new Uint8Array(maxBytes);
  let size = 0;
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      if (size + value.byteLength > maxBytes) {
        await reader.cancel();
        return Response.json({ error: "tile-too-large" }, { status: 502, headers: researchHeaders });
      }
      buffer.set(value, size);
      size += value.byteLength;
    }
  } finally {
    reader.releaseLock();
  }
  const headers = new Headers({ ...researchHeaders, "Content-Type": contentType });
  const cap = response.headers.get("x-afet360-zoom-feature-cap");
  if (cap && ["500", "1500", "3000"].includes(cap)) headers.set("X-AFET360-Zoom-Feature-Cap", cap);
  return new Response(buffer.subarray(0, size), { headers });
}
