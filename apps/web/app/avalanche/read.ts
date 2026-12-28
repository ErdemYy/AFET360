import { useEffect, useState } from "react";
import { contract, queries } from "../../lib/avalanche";
export type Row = Record<string, unknown>;
export const object = (v: unknown): v is Row => !!v && typeof v === "object" && !Array.isArray(v);
export const records = (v: unknown): Row[] => (Array.isArray(v) ? v.filter(object) : []);
export const angles = [28, 24, 20, 18].map((n) => "ANGLE_" + n + "_RESEARCH");
export function query(path: string, params: Row) {
  const search = new URLSearchParams();
  for (const k of queries[path] ?? []) {
    const v = params[k];
    if (v !== undefined && v !== "" && v !== null) search.set(k, String(v));
  }
  return path + "?" + search;
}
export function valid(data: Row) {
  const flags = object(data.immutable_statuses) ? data.immutable_statuses : {};
  return [flags, data, ...records(data.items)].every(
    (r) =>
      r.is_synthetic !== true &&
      r.revision_status !== "SUPERSEDED" &&
      Object.entries(contract).every(
        ([k, v]) =>
          !(k in r) ||
          r[k] === v ||
          (k === "calibration_status" &&
            ["RESEARCH_PARAMETER_SET_NOT_CALIBRATED", "UNCALIBRATED_RESEARCH_SCENARIO"].includes(
              String(r[k]),
            )),
      ),
  );
}
export async function read(url: string, signal: AbortSignal) {
  const response = await fetch("/api/avalanche/" + url, { signal, cache: "no-store" });
  if (!response.ok) throw Error(String(response.status));
  const data: unknown = await response.json();
  if (!object(data) || !valid(data)) throw Error("CONTRACT_MISMATCH");
  return data;
}
type Result = { url: string; data?: Row; error?: string };
export function useRead(url: string) {
  const [result, set] = useState<Result>();
  const [attempt, retry] = useState(0);
  useEffect(() => {
    if (!url) return;
    const controller = new AbortController();
    const { signal } = controller;
    read(url, signal)
      .then((data) => {
        if (!signal.aborted) set({ url, data });
      })
      .catch((e) => {
        if (!signal.aborted) set({ url, error: e.message });
      });
    return () => controller.abort();
  }, [url, attempt]);
  return {
    ...(result?.url === url ? result : {}),
    retry: () => {
      set(undefined);
      retry(attempt + 1);
    },
  };
}
export function bbox(extent: number[]) {
  const [w, s, e, n] = extent;
  const b = [Math.max(25, w), Math.max(35, s), Math.min(45, e), Math.min(43, n)].map((x) =>
    Number(x.toFixed(5)),
  );
  return b[0] < b[2] && b[1] < b[3] ? b.join(",") : "";
}
