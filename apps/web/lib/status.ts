import { z } from "zod";

export const readiness = z.strictObject({
  status: z.enum(["AVAILABLE", "DEGRADED"]),
  postgres: z.enum(["AVAILABLE", "UNAVAILABLE"]),
  postgis: z.enum(["AVAILABLE", "UNAVAILABLE", "NOT_CHECKED"]),
}).refine((value) => {
  if (value.postgres === "UNAVAILABLE") {
    return value.status === "DEGRADED" && value.postgis === "NOT_CHECKED";
  }
  return value.postgis !== "NOT_CHECKED" &&
    (value.status === "AVAILABLE") === (value.postgis === "AVAILABLE");
});

export const info = z.strictObject({
  name: z.literal("AFET360"),
  version: z.string().min(1),
  api_version: z.literal("v1"),
  environment: z.enum(["development", "test"]),
  checked_at: z.iso.datetime({ offset: true }),
});

const capabilityStatus = z.enum(["AVAILABLE", "NOT_IMPLEMENTED", "DEGRADED", "DISABLED"]);
export const capabilities = z.array(z.strictObject({
  id: z.string().min(1),
  status: capabilityStatus,
}));

export const statusSnapshot = z.discriminatedUnion("backend", [
  z.strictObject({
    backend: z.literal("UNAVAILABLE"),
    checkedAt: z.iso.datetime(),
  }),
  z.strictObject({
    backend: z.literal("AVAILABLE"),
    checkedAt: z.iso.datetime(),
    info,
    readiness,
    capabilities,
  }),
]);

export type StatusSnapshot = z.infer<typeof statusSnapshot>;
