import contract from "./meteorology-contract.json";
import { z } from "zod";

export type Endpoint = keyof typeof contract;
export type Row = Record<string, unknown>;
type QueryParam = {
  type?: string; format?: string; minimum?: number; maximum?: number;
  maxLength?: number; enum?: readonly string[]; anyOf?: readonly QueryParam[];
};
export function operation(endpoint: Endpoint) {
  const entry = contract[endpoint];
  return { response: entry.response, query: entry.query as Record<string, QueryParam> };
}

const row = z.record(z.string(), z.unknown());
const page = z.looseObject({
  database_status: z.enum(["CONNECTED_EMPTY", "CONNECTED_POPULATED"]),
  items: z.array(row),
  next_offset: z.number().int().nonnegative().nullable(),
  total_count: z.number().int().nonnegative(),
  offset: z.number().int().nonnegative(),
  limit: z.number().int().positive(),
});
export function parseResult(endpoint: Endpoint, data: unknown): Row {
  return operation(endpoint).response === "PaginatedDbResponse" ? page.parse(data) : row.parse(data);
}
export function records(value: unknown): Row[] {
  return Array.isArray(value) ? value.filter((item): item is Row =>
    item !== null && typeof item === "object" && !Array.isArray(item)) : [];
}
export const numberValue = (value: unknown) => typeof value === "number" && Number.isFinite(value) ? value : null;
export const researchStates = [
  "MODEL_NOT_TRAINED", "NOT_MODEL_READY", "NOT_CALIBRATED", "baseline_frozen=false",
  "forecast_active=false", "official_warning=false", "strict_as_of_eligible=false", "negative_label_count=0",
];
