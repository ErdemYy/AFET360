import { useEffect, useState } from "react";
import { ApiError } from "./catalog";

export interface Remote<T> { data?: T; status: "idle" | "loading" | "ready" | "error" | "stale"; error?: number }
export function useRemote<T>(key: string, load: (signal: AbortSignal) => Promise<T>, enabled = true, delay = 0): Remote<T> {
  const [result, setResult] = useState<{ key: string; value: Remote<T> }>();
  useEffect(() => {
    if (!enabled) return;
    const controller = new AbortController();
    const timer = setTimeout(() => {
      setResult((previous) => ({ key, value: { status: "loading", data: previous?.key === key ? previous.value.data : undefined } }));
      load(controller.signal).then((data) => {
        if (!controller.signal.aborted) setResult({ key, value: { status: "ready", data } });
      }).catch((error: unknown) => {
        if (controller.signal.aborted) return;
        setResult((previous) => {
          const data = previous?.key === key ? previous.value.data : undefined;
          return { key, value: { status: data ? "stale" : "error", data, error: error instanceof ApiError ? error.status : 503 } };
        });
      });
    }, delay);
    return () => { clearTimeout(timer); controller.abort(); };
    // The caller supplies a key containing all request inputs.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, enabled, delay]);
  return !enabled ? { status: "idle" } : result?.key === key ? result.value : { status: "loading" };
}
