"use client";

import { useEffect, useState } from "react";
import { parseResult, type Endpoint, type Row } from "../../lib/meteorology";
import type { Query } from "../workspace/catalog";

type Result =
  | { state: "idle" | "loading" }
  | { state: "ready"; data: Row }
  | { state: "error"; code: number };

export function useMeteorology(endpoint: Endpoint, query: Query = {}, id?: string, enabled = true) {
  const path = endpoint.replace(/\{[^}]+}/g, id === undefined ? "" : encodeURIComponent(id));
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(query)) {
    if (value !== undefined && value !== "") search.set(key, String(value));
  }
  const url = "/api/meteorology/" + path + "?" + search;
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
        const response = await fetch(url, {
          cache: "no-store",
          signal: AbortSignal.any([controller.signal, AbortSignal.timeout(11000)]),
        });
        if (!response.ok) return update({ state: "error", code: response.status });
        try {
          update({ state: "ready", data: parseResult(endpoint, await response.json()) });
        } catch {
          update({ state: "error", code: 502 });
        }
      } catch {
        update({ state: "error", code: 503 });
      }
    }
    void read();
    return () => controller.abort();
  }, [enabled, endpoint, key, url]);
  const remote: Result = !enabled ? { state: "idle" } : result?.key === key ? result.result : { state: "loading" };
  return { remote, retry: () => setRevision((old) => old + 1) };
}

export type ReadResult = ReturnType<typeof useMeteorology>;
