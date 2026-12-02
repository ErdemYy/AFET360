"use client";

import { useEffect, useState } from "react";
import { ZodError } from "zod";
import { aftershockSchemas, type AftershockData, type AftershockKey } from "../../../lib/earthquake-aftershocks";

type Status = "loading" | "missing" | "unavailable" | "invalid";
export type Remote<T> = { status: Status; data?: undefined } | { status: "ready"; data: T };

export function useAftershock<K extends AftershockKey>(key: K, suffix: string | null = "") {
  const [revision, setRevision] = useState(0);
  const path = suffix === null ? null : `/api/earthquake/labs/aftershocks/${key}${suffix}`;
  const token = `${path}|${revision}`;
  const [state, setState] = useState<{ token: string; read: Remote<AftershockData<K>> }>();
  useEffect(() => {
    if (!path) return;
    const controller = new AbortController();
    const update = (read: Remote<AftershockData<K>>) => {
      if (!controller.signal.aborted) setState({ token, read });
    };
    async function load(url: string) {
      const response = await fetch(url, {
        signal: AbortSignal.any([controller.signal, AbortSignal.timeout(8500)]), cache: "no-store", redirect: "error",
      });
      if (response.status === 404) return update({ status: "missing" });
      if (response.status === 502) return update({ status: "invalid" });
      if (!response.ok) return update({ status: "unavailable" });
      const data = aftershockSchemas[key].parse(await response.json()) as AftershockData<K>;
      update({ status: "ready", data });
    }
    void load(path).catch((error: unknown) => update({
      status: error instanceof ZodError || error instanceof SyntaxError ? "invalid" : "unavailable",
    }));
    return () => controller.abort();
  }, [key, path, token]);
  const read: Remote<AftershockData<K>> = state?.token === token ? state.read : { status: "loading" };
  return { ...read, retry: () => setRevision((current) => current + 1) };
}
