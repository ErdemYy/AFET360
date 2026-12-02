"use client";

import { useEffect, useState } from "react";
import type { ZodType } from "zod";
import { eventPage, type AtlasEventPage } from "../../../lib/earthquake-atlas";

const prefix = "/api/earthquake/atlas/";
const browserLimit = 1500;
export async function readAtlas<T>(path: string, schema: ZodType<T>, signal: AbortSignal): Promise<T> {
  const response = await fetch(path.startsWith("/") ? path : prefix + path, {
    signal: AbortSignal.any([signal, AbortSignal.timeout(8500)]), cache: "no-store", redirect: "error",
  });
  if (!response.ok) throw new Error(String(response.status));
  return schema.parse(await response.json());
}

type Remote<T> = { key: string; data?: T; error?: boolean };
export function useAtlasRead<T>(path: string, schema: ZodType<T>, revision = 0, delay = 0) {
  const key = path ? `${revision}|${path}` : "";
  const [state, setState] = useState<Remote<T>>({ key: "" });
  useEffect(() => {
    if (!key) return;
    const controller = new AbortController();
    const timer = window.setTimeout(() => {
      readAtlas(path, schema, controller.signal).then(
        (data) => { if (!controller.signal.aborted) setState({ key, data }); },
        () => { if (!controller.signal.aborted) setState({ key, error: true }); },
      );
    }, delay);
    return () => { window.clearTimeout(timer); controller.abort(); };
  }, [key, path, schema, delay]);
  return state.key === key ? { ...state, loading: false } : { key, loading: !!key };
}

type Pages = Remote<AtlasEventPage> & { offset?: number; attempt?: number };
export function useAtlasEvents(query: string, revision: number) {
  const key = query ? `${revision}|${query}` : "";
  const [request, setRequest] = useState({ key: "", offset: 0, attempt: 0 });
  const [state, setState] = useState<Pages>({ key: "" });
  const offset = request.key === key ? request.offset : 0;
  const attempt = request.key === key ? request.attempt : 0;
  useEffect(() => {
    if (!key) return;
    const controller = new AbortController();
    const params = new URLSearchParams(query);
    params.set("offset", String(offset));
    const timer = window.setTimeout(() => {
      readAtlas(`events?${params}`, eventPage, controller.signal).then((data) => {
        if (controller.signal.aborted) return;
        if (data.items.some((event) => event.snapshot_label !== params.get("snapshot_label") ||
            event.reconciliation_run_id !== params.get("run_id"))) {
          setState((old) => ({ key, offset, attempt, data: old.key === key ? old.data : undefined, error: true }));
          return;
        }
        setState((old) => {
          const unique = new Map((offset && old.key === key ? old.data?.items ?? [] : [])
            .map((event) => [event.canonical_event_id, event]));
          for (const event of data.items) unique.set(event.canonical_event_id, event);
          return { key, offset, attempt, data: { ...data, items: [...unique.values()] } };
        });
      }, () => {
        if (!controller.signal.aborted) setState((old) => ({ key, offset, attempt, data: old.key === key ? old.data : undefined, error: true }));
      });
    }, offset ? 0 : 280);
    return () => { window.clearTimeout(timer); controller.abort(); };
  }, [key, offset, attempt, query]);
  const active = state.key === key ? state : undefined;
  const loading = !!key && (active?.offset !== offset || active.attempt !== attempt);
  const items = active?.data?.items;
  const pageLimit = (items?.length ?? 0) >= browserLimit;
  const next = active?.data?.next_offset;
  return {
    items, error: active?.error, loading, partial: next != null || offset + 100 > 10_000,
    pageLimit, canLoadMore: !loading && !pageLimit && !active?.error && next != null,
    more: () => { if (next != null) setRequest({ key, offset: next, attempt: 0 }); },
    retry: () => setRequest((old) => ({ key, offset, attempt: old.attempt + 1 })),
  };
}
