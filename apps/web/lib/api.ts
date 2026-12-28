import type { ZodType } from "zod";
import { capabilities, info, readiness, type StatusSnapshot } from "./status";

export function apiBaseUrl(raw: string | undefined): URL {
  if (!raw) throw new Error("Missing API configuration");
  const url = new URL(raw);
  if (url.protocol !== "http:" || !["127.0.0.1", "[::1]"].includes(url.hostname) ||
      !url.port || url.username || url.password || url.pathname !== "/" || url.search || url.hash) {
    throw new Error("Invalid API configuration");
  }
  return url;
}

export async function request<T>(
  url: URL, path: string, schema: ZodType<T>, signal: AbortSignal, allowDegraded = false,
): Promise<{ data: T; code: number }> {
  const response = await fetch(new URL(path, url), {
    cache: "no-store",
    redirect: "error",
    signal,
    headers: { Accept: "application/json" },
  });
  if (!response.ok && !(allowDegraded && response.status === 503)) {
    throw new UpstreamStatusError(response.status);
  }
  return { data: schema.parse(await response.json()), code: response.status };
}

export class UpstreamStatusError extends Error {
  constructor(readonly status: number) {
    super("Unexpected API status");
  }
}

export async function getStatus(rawUrl: string | undefined): Promise<StatusSnapshot> {
  try {
    const url = apiBaseUrl(rawUrl);
    const signal = AbortSignal.timeout(4500);
    const [systemInfo, db, features] = await Promise.all([
      request(url, "/api/v1/system/info", info, signal),
      request(url, "/health/ready", readiness, signal, true),
      request(url, "/api/v1/system/capabilities", capabilities, signal),
    ]);
    if ((db.code === 503) !== (db.data.status === "DEGRADED")) {
      throw new Error("Unexpected readiness status");
    }
    return {
      backend: "AVAILABLE", info: systemInfo.data, readiness: db.data,
      capabilities: features.data, checkedAt: new Date().toISOString(),
    };
  } catch {
    return { backend: "UNAVAILABLE", checkedAt: new Date().toISOString() };
  }
}
