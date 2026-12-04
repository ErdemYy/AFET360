"use client";

import { aftershockSchemas, type AftershockData, type AftershockKey } from "../../../lib/earthquake-aftershocks";
import { useResearchRead } from "../labs/use-research-read";
export type { Remote } from "../labs/use-research-read";

export function useAftershock<K extends AftershockKey>(key: K, suffix: string | null = "") {
  const path = suffix === null ? null : `/api/earthquake/labs/aftershocks/${key}${suffix}`;
  return useResearchRead<AftershockData<K>>(path, aftershockSchemas[key]);
}
