import { z } from "zod";

const utc = z.iso.datetime({ offset: true });
const id = z.uuid();
const count = z.number().int().nonnegative();
const key = z.string().regex(/^[a-z0-9][a-z0-9_-]{0,95}$/);
const checksum = z.string().regex(/^[a-f0-9]{64}$/);
const envelope = z.object({
  official_warning: z.literal(false),
  official_early_warning: z.literal(false),
  as_of_eligible: z.literal(false),
  automatic_collection_enabled: z.literal(false),
});
const page = <T extends z.ZodType>(item: T) => envelope.extend({
  items: z.array(item),
  next_offset: count.nullable(),
});

export const capabilityStatus = z.enum([
  "IMPLEMENTED_AND_VALIDATED", "RESEARCH_ONLY", "FEASIBILITY_ONLY", "NOT_IMPLEMENTED",
]);
const capability = z.object({ status: capabilityStatus }).catchall(
  z.union([z.string(), z.array(z.string()), z.literal(false)]),
);
const aoi = z.object({
  key, version: z.string(), name: z.string(), crs: z.literal("EPSG:4326"),
  parent_aoi_key: key.nullable(), provenance_ref: z.string(),
  valid_from: utc, valid_to: utc.nullable(),
  west: z.number().min(-180).max(180), east: z.number().min(-180).max(180),
  south: z.number().min(-90).max(90), north: z.number().min(-90).max(90),
}).refine((area) => area.west < area.east && area.south < area.north);

export const endpoints = {
  capabilities: envelope.extend({
    phase: z.string(),
    capabilities: z.record(key, capability).and(z.object({
      earthquake_catalogue: capability.extend({
        snapshots: z.array(key).refine((labels) => new Set(labels).size === labels.length),
        default_frontend_snapshot: key,
      }),
    })),
    source_gates: z.record(key, z.string()),
    mandatory_disclaimers: z.object({ tr: z.array(z.string().min(1)).min(1), en: z.array(z.string().min(1)).min(1) }),
  }),
  status: envelope.omit({ official_early_warning: true }).extend({
    afad_record_access: z.string(), last_retrieved_at: utc.nullable(),
  }),
  aois: envelope.extend({ items: z.array(aoi) }),
  "historical/readiness": envelope.extend({
    reconciliation_runs: count, latest_reconciliation_at: utc.nullable(),
    completeness_analysis_status: z.string(),
  }),
  "historical/snapshots": page(z.object({
    id, provider: key, product_id: key, aoi_key: key,
    window_start: utc, window_end: utc, cutoff_at: utc, retrieved_at: utc,
    license_ref: z.string().nullable(), attribution: z.string(),
    automatic_collection_enabled: z.literal(false),
  })),
  "providers/readiness": envelope.extend({ items: z.array(z.object({
    provider_id: key, product_id: key, name: z.string(), ingestion_allowed: z.boolean(),
    rights_status: z.string(), tls_status: z.string(), attribution: z.string(),
    license_ref: z.string().nullable(), automatic_collection_enabled: z.literal(false),
  })) }),
  "faults/readiness": envelope.extend({
    readiness: z.object({
      sources: z.array(z.object({ source_code: key, status: z.string(), license_spdx: z.string().nullable() })),
    }),
    persisted_datasets: count, persisted_segments: count,
  }),
  "hazard/readiness": envelope.extend({
    research_only: z.literal(true), deterministic_earthquake_prediction: z.literal(false),
    psha_status: z.string(), gmm_version: z.string(), source_gates: z.record(key, z.string()),
  }),
  "reconciliation/runs": page(z.object({
    id, snapshot_label: key, canonical_event_count: count, multi_source_canonical_count: count,
    ambiguous_pair_count: count, algorithm_version: z.string(), source_preference_version: z.string(),
    output_checksum: checksum, provenance_ref: z.string(), created_at: utc,
  })),
  "analytics/runs": page(envelope.omit({ automatic_collection_enabled: true }).extend({
    id, snapshot_label: key, aoi_code: key, start_time: utc, end_time: utc,
    magnitude_type_group: z.string(), acquisition_magnitude_floor: z.number(),
    input_checksum: checksum, eligible_records: count,
  })),
  "analytics/completeness": envelope.extend({
    run_id: id, snapshot_label: key, aoi_code: key, magnitude_type_group: z.string(),
    estimates: z.array(z.object({
      method: z.enum(["MAXC", "GFT_90", "GFT_95", "MBS"]), algorithm_version: z.string(),
      estimated_mc: z.number().nullable(), effective_analysis_threshold: z.number().nullable(),
      method_validity: z.enum(["VALID", "CENSORED_BOUND_ONLY", "NO_CONVERGENCE", "INSUFFICIENT_SAMPLE"]),
      censoring_status: z.enum(["UNCENSORED", "LEFT_CENSORED", "LOWER_BOUND_LIMITED", "INSUFFICIENT_SAMPLE"]),
      sample_count_above_mc: count, uncertainty_mc: z.number().nonnegative().nullable(),
    })),
  }),
};

export const overviewSchema = z.object({
  checkedAt: utc,
  readOnlyEndpoints: z.number().int().nonnegative().optional(),
  capabilities: endpoints.capabilities,
  status: endpoints.status,
  aois: endpoints.aois,
  history: endpoints["historical/readiness"],
  acquisitions: endpoints["historical/snapshots"],
  providers: endpoints["providers/readiness"],
  faults: endpoints["faults/readiness"],
  hazard: endpoints["hazard/readiness"],
  runs: z.array(endpoints["reconciliation/runs"].shape.items.element),
  analyses: z.array(endpoints["analytics/runs"].shape.items.element),
  completeness: z.array(endpoints["analytics/completeness"]),
});
export type Overview = z.infer<typeof overviewSchema>;
export type Area = z.infer<typeof aoi>;

// These frozen EQ-7R catalogue scopes are independent of the persisted analysis runs.
const catalogueAreas = new Map([
  ["eq2-aegean-v1", "eq-aoi-aegean-v1"],
  ["eq4-mugla-offshore-lowmag-v1", "eq-aoi-mugla-offshore-v1"],
  ["eq4-mugla-offshore-lowmag-v2", "eq-aoi-mugla-offshore-v1"],
]);

export function selectSnapshot(overview: Overview, requested: string | null) {
  const catalogue = overview.capabilities.capabilities.earthquake_catalogue;
  const labels = catalogue.snapshots;
  const label = requested && labels.includes(requested) ? requested
    : labels.includes(catalogue.default_frontend_snapshot) ? catalogue.default_frontend_snapshot : labels[0];
  const run = overview.runs.find((entry) => entry.snapshot_label === label);
  const analysis = overview.analyses.find((entry) => entry.snapshot_label === label);
  const areaKey = analysis?.aoi_code ?? (run && catalogueAreas.get(run.snapshot_label));
  const area = overview.aois.items.find((entry) => entry.key === areaKey);
  const acquisitions = overview.acquisitions.items.filter((entry) => entry.aoi_key === area?.key);
  // The acquisition endpoint omits snapshot labels. Only expose an unambiguous AOI-wide cutoff.
  const cutoffs = new Set(acquisitions.map((entry) => Date.parse(entry.cutoff_at)));
  return {
    labels, label, run, analysis, area, acquisitions,
    cutoff: overview.acquisitions.next_offset === null && cutoffs.size === 1 ? acquisitions[0].cutoff_at : null,
    completeness: overview.completeness.find((entry) => entry.run_id === analysis?.id)?.estimates,
  };
}
