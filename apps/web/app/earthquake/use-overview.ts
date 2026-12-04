"use client";

import { useEffect, useState } from "react";
import { overviewSchema, type Overview } from "../../lib/earthquake";

type Failure = "offline" | "timeout" | "invalid" | "upstream" | "unavailable";
type Remote =
  | { state: "loading" }
  | { state: "ready"; data: Overview }
  | { state: "error"; reason: Failure; data?: Overview };

class ReadFailure extends Error {
  constructor(readonly reason: Failure, readonly retry = false) {
    super(reason);
  }
}

async function load(signal: AbortSignal): Promise<Overview> {
  const timeout = AbortSignal.timeout(9_000);
  try {
    if (!navigator.onLine) throw new ReadFailure("offline");
    const response = await fetch("/api/earthquake/overview", {
      signal: AbortSignal.any([signal, timeout]), cache: "no-store", redirect: "error",
    });
    if (!response.ok) {
      if (response.status === 504) throw new ReadFailure("timeout");
      if (response.status === 503 || response.status === 429) throw new ReadFailure("unavailable", true);
      const failure = await response.json().catch(() => null);
      throw new ReadFailure(failure?.error === "invalid" ? "invalid" : "upstream");
    }
    const result = overviewSchema.safeParse(await response.json());
    if (!result.success) throw new ReadFailure("invalid");
    return result.data;
  } catch (error) {
    if (error instanceof ReadFailure) throw error;
    if (!navigator.onLine) throw new ReadFailure("offline");
    if (timeout.aborted) throw new ReadFailure("timeout");
    if (error instanceof SyntaxError) throw new ReadFailure("invalid");
    throw new ReadFailure("unavailable", true);
  }
}

export function useOverview() {
  const [remote, setRemote] = useState<Remote>({ state: "loading" });
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    let retry: number | undefined;
    async function refresh(attempt: number) {
      try {
        const data = await load(controller.signal);
        if (!controller.signal.aborted) setRemote({ state: "ready", data });
      } catch (error) {
        if (controller.signal.aborted || !(error instanceof ReadFailure)) return;
        if (error.retry && attempt === 0) {
          retry = window.setTimeout(() => { void refresh(1); }, 400);
          return;
        }
        setRemote((previous) => ({ state: "error", reason: error.reason,
          data: "data" in previous ? previous.data : undefined }));
      }
    }
    // Defer the initial fetch so a development Strict Mode probe can cancel it before dispatch.
    retry = window.setTimeout(() => { void refresh(0); }, 0);
    const offline = () => {
      controller.abort();
      window.clearTimeout(retry);
      setRemote((previous) => ({ state: "error", reason: "offline",
        data: "data" in previous ? previous.data : undefined }));
    };
    const online = () => setRevision((value) => value + 1);
    window.addEventListener("offline", offline);
    window.addEventListener("online", online);
    return () => {
      controller.abort();
      window.clearTimeout(retry);
      window.removeEventListener("offline", offline);
      window.removeEventListener("online", online);
    };
  }, [revision]);

  return { remote, retry: () => {
    setRemote((previous) => "data" in previous && previous.data ? previous : { state: "loading" });
    setRevision((value) => value + 1);
  } };
}
