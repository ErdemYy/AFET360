"use client";

import { useEffect, useState } from "react";
import { parseResult, type Endpoint, type Row } from "../../lib/drought";
import type { Query } from "../workspace/catalog";

type Result =
  | { state: "idle" | "loading" }
  | { state: "ready"; data: Row }
  | { state: "error"; code: number };

const cache = new Map<string, { expires: number; data: Row }>();

export function useDrought(endpoint: Endpoint, query: Query = {}, id?: string, enabled = true) {
  const path = endpoint.replace(/\{[^}]+}/g, id === undefined ? "" : encodeURIComponent(id));
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(query)) {
    if (value !== undefined && value !== "") search.set(key, String(value));
  }
  const url = "/api/drought/" + path + "?" + search;
  const [revision, setRevision] = useState(0);
  const key = revision + ":" + url;
  const [result, setResult] = useState<{ key: string; result: Result }>();
  useEffect(() => {
    if (!enabled) return;
    const controller = new AbortController();
    const update = (result: Result) => {
      if (!controller.signal.aborted) setResult({ key, result });
    };
    async function read() {
      try {
        const hit = cache.get(url);
        if (!revision && hit && hit.expires > Date.now()) return update({ state: "ready", data: hit.data });
        const response = await fetch(url, {
          cache: "no-store",
          signal: AbortSignal.any([controller.signal, AbortSignal.timeout(11000)]),
        });
        if (!response.ok) return update({ state: "error", code: response.status });
        try {
          const data = parseResult(endpoint, await response.json());
          if (controller.signal.aborted) return;
          if (cache.size >= 32) cache.delete(cache.keys().next().value!);
          cache.set(url, { expires: Date.now() + 30000, data });
          update({ state: "ready", data });
        } catch {
          update({ state: "error", code: 502 });
        }
      } catch {
        update({ state: "error", code: 503 });
      }
    }
    void read();
    return () => controller.abort();
  }, [enabled, endpoint, key, url, revision]);
  const remote: Result = !enabled ? { state: "idle" } : result?.key === key ? result.result : { state: "loading" };
  return { remote, retry: () => setRevision((old) => old + 1) };
}

export type ReadResult = ReturnType<typeof useDrought>;
