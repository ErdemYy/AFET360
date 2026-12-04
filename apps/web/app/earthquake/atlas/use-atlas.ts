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

type Pages = Remote<AtlasEventPage> & { cursor?: string; attempt?: number; pageCount?: number };
export function useAtlasEvents(query: string, revision: number) {
  const key = query ? `${revision}|${query}` : "";
  const [request, setRequest] = useState<{ key: string; cursor?: string; attempt: number }>({ key: "", attempt: 0 });
  const [state, setState] = useState<Pages>({ key: "" });
  const cursor = request.key === key ? request.cursor : undefined;
  const attempt = request.key === key ? request.attempt : 0;
  useEffect(() => {
    if (!key) return;
    const controller = new AbortController();
    const params = new URLSearchParams(query);
    if (cursor) params.set("cursor", cursor);
    const timer = window.setTimeout(() => {
      readAtlas(`events?${params}`, eventPage, controller.signal).then((data) => {
        if (controller.signal.aborted) return;
        if (data.items.some((event) => event.snapshot_label !== params.get("snapshot_label") ||
            event.reconciliation_run_id !== params.get("run_id"))) {
          setState((old) => ({ ...old, key, cursor, attempt, data: old.key === key ? old.data : undefined, error: true }));
          return;
        }
        setState((old) => {
          const merge = !!cursor && old.key === key;
          const unique = new Map((merge ? old.data?.items ?? [] : [])
            .map((event) => [event.canonical_event_id, event]));
          for (const event of data.items) unique.set(event.canonical_event_id, event);
          return { key, cursor, attempt, pageCount: merge ? (old.pageCount ?? 0) + 1 : 1,
            data: { ...data, items: [...unique.values()] } };
        });
      }, () => {
        if (!controller.signal.aborted) setState((old) => ({ ...old, key, cursor, attempt,
          data: old.key === key ? old.data : undefined, error: true }));
      });
    }, cursor ? 0 : 280);
    return () => { window.clearTimeout(timer); controller.abort(); };
  }, [key, cursor, attempt, query]);
  const active = state.key === key ? state : undefined;
  const loading = !!key && (!active || active.cursor !== cursor || active.attempt !== attempt);
  const items = active?.data?.items;
  const pageLimit = (items?.length ?? 0) >= browserLimit;
  const next = active?.data?.next_cursor;
  return {
    items, error: active?.error, loading, partial: next != null,
    total: active?.data?.total_filtered_count, pageCount: active?.pageCount,
    pageLimit, canLoadMore: !loading && !pageLimit && !active?.error && next != null,
    more: () => { if (next != null && next !== cursor) setRequest({ key, cursor: next, attempt: 0 }); },
    retry: () => setRequest((old) => ({ key, cursor, attempt: old.attempt + 1 })),
  };
}
