"use client";

import { useEffect, useState } from "react";
import { ZodError, type ZodType } from "zod";
import { integrationSchemas, type IntegrationData, type IntegrationKey } from "../../../lib/earthquake-integration";

type Status = "loading" | "missing" | "unavailable" | "invalid";
export type Remote<T> = { status: Status; data?: undefined } | { status: "ready"; data: T };

export function useResearchRead<T>(path: string | null, schema: ZodType) {
  const [revision, setRevision] = useState(0);
  const token = `${path}|${revision}`;
  const [state, setState] = useState<{ token: string; read: Remote<T> }>();
  useEffect(() => {
    if (!path) return;
    const controller = new AbortController();
    const update = (read: Remote<T>) => {
      if (!controller.signal.aborted) setState({ token, read });
    };
    async function load(url: string) {
      const response = await fetch(url, {
        signal: AbortSignal.any([controller.signal, AbortSignal.timeout(8500)]), cache: "no-store", redirect: "error",
      });
      if (response.status === 404) return update({ status: "missing" });
      if (response.status === 502) return update({ status: "invalid" });
      if (!response.ok) return update({ status: "unavailable" });
      const data = schema.parse(await response.json()) as T;
      update({ status: "ready", data });
    }
    void load(path).catch((error: unknown) => update({
      status: error instanceof ZodError || error instanceof SyntaxError ? "invalid" : "unavailable",
    }));
    return () => controller.abort();
  }, [schema, path, token]);
  const read: Remote<T> = state?.token === token ? state.read : { status: "loading" };
  return { ...read, retry: () => setRevision((current) => current + 1) };
}

export function useIntegration<K extends IntegrationKey>(key: K, suffix: string | null = "") {
  return useResearchRead<IntegrationData<K>>(suffix === null ? null : `/api/earthquake/labs/integration/${key}${suffix}`, integrationSchemas[key]);
}
