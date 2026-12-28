import { useEffect, useState } from "react";
import { queries, type Endpoint, type ResponseData, parseResponse } from "../../lib/tsunami";

const cache = new Map<string, { at: number; data: ResponseData }>();
export function query(endpoint: Endpoint, offset = 0, bbox = "") {
  const allowed: readonly string[] = queries[endpoint];
  const params = new URLSearchParams();
  if (allowed.includes("limit")) {
    params.set("limit", "200");
    params.set("offset", String(offset));
  }
  if (allowed.includes("include_geometry")) {
    params.set("include_geometry", "true");
    params.set("simplify", "0.008");
    if (bbox) params.set("bbox", bbox);
  }
  return endpoint + (params.size ? "?" + params : "");
}

export async function read(key: string, signal: AbortSignal) {
  const entry = cache.get(key);
  if (entry && Date.now() - entry.at < 60000) return entry.data;
  const res = await fetch("/api/tsunami/" + key, {
    signal: AbortSignal.any([signal, AbortSignal.timeout(16000)]),
  });
  if (!res.ok) throw new Error(String(res.status));
  const data = parseResponse(await res.json());
  if (cache.size >= 25) cache.delete(cache.keys().next().value!);
  cache.set(key, { at: Date.now(), data });
  return data;
}
export function useRead(key: string) {
  const [retry, again] = useState(0);
  const [result, set] = useState<{ key: string; data?: ResponseData; error?: string }>();
  useEffect(() => {
    if (!key) return;
    const controller = new AbortController();
    const timer = setTimeout(() => {
      read(key, controller.signal)
        .then((data) => {
          if (!controller.signal.aborted) set({ key, data });
        })
        .catch((error) => {
          if (!controller.signal.aborted)
            set({
              key,
              error:
                error.message === "422"
                  ? "HTTP 422"
                  : error.message === "503"
                    ? "DB_UNAVAILABLE"
                    : "NOT_AVAILABLE",
            });
        });
    }, 180);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [key, retry]);
  return {
    ...(result?.key === key ? result : {}),
    retry: () => {
      set(undefined);
      again(retry + 1);
    },
  };
}
