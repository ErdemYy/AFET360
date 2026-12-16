import { z } from "zod";

export const row = z.record(z.string(), z.unknown());
export type Row = z.infer<typeof row>;
const id = z.string().min(1);
const count = z.int().nonnegative();
export const episode = z.object({
  episode_id:id, date_precision:id, footprint_count:count, footprint_share_pct:z.number(),
  reference_cutoff_utc:z.iso.datetime({offset:true}).nullable(), antecedent_feature_eligible:z.boolean()
}).passthrough();
export const hour = z.object({
  valid_time_utc:z.iso.datetime({offset:true}), period_class:z.enum(["EVENT_PERIOD","PRE_EVENT_ANTECEDENT","POST_EVENT_CONTEXT"]),
  precipitation_mm:z.number().nonnegative().nullable(), as_of_eligible:z.literal(false), is_station_observation:z.literal(false)
}).passthrough();
export const ready = z.object({
  overall_readiness:z.literal("NOT_MODEL_READY"),model_status:z.literal("MODEL_NOT_TRAINED"),
  confirmed_independent_event_count:z.null(), negative_label_count:z.literal(0),
  forecast_active:z.literal(false), official_warning:z.literal(false),
  dimensions:z.array(z.object({dimension_id:id,title:id,status:z.enum(["PASS","PARTIAL","BLOCKED"]),current_evidence:id}).passthrough()),
  passed_dimension_count:count,partial_dimension_count:count,blocked_dimension_count:count
});
export const envelope = z.object({
  module:z.literal("landslide"),contract_version:z.literal("landslide-ls0.v1"),hazard_type:z.literal("LANDSLIDE"),
  phase:z.enum(["LS-0","LS-1","LS-2","LS-3","LS-4"]), data_origin:id,concept_class:id,
  research_only:z.literal(true),official_warning:z.literal(false),forecast_active:z.literal(false),
  capability_state:z.enum(["AVAILABLE","PARTIAL","NOT_AVAILABLE","INSUFFICIENT_DATA","LICENSE_REVIEW_REQUIRED","AUTH_REQUIRED","PURCHASE_REQUIRED","NO_TURKEY_COVERAGE","RESEARCH_ONLY","NOT_VALIDATED","MODEL_NOT_TRAINED","DISABLED"]),
  generated_at:z.iso.datetime({offset:true}),limitations:z.array(z.string()),record_count:count.nullable(),
  data:z.union([row,z.array(row)])
});
export function items(data:Row,key:string) {
  return z.array(row).parse(data[key]);
}
export function canReadHours(ep:z.infer<typeof episode>) {
  return ep.antecedent_feature_eligible && ep.date_precision==="EXACT_DATE" && !!ep.reference_cutoff_utc;
}
export function occurrence(record:Row) {
  const date = record.occurrence_date_utc;
  if(typeof date!=="string") return null;
  switch(record.occurrence_date_precision){
    case "YEAR":return date.slice(0,4);
    case "MONTH":return date.slice(0,7);
    case "EXACT_DATE":return date.slice(0,10);
    case "EXACT_TIMESTAMP":return date;
    default:return null;
  }
}
const lists:Record<string,string>={
  events:"events",inventory:"records","terrain/slope-units":"slope_units","terrain/assets":"assets",
  "geography/provinces":"provinces","terrain/factors":"factors","events/geojson":"features",
  "analysis/limitations":"open_scientific_blockers","geography/pilot-areas":"candidates",coverage:"coverage_records","data-quality":"quality_checks"
};
export function parse(path:string, body:unknown){
  const result=envelope.parse(body);
  const route=path.split("?")[0];
  const data=Array.isArray(result.data)?{entries:result.data}:result.data;
  if(route==="analysis/episode-distribution") items(data,"episodes");
  if(route==="events/geojson") z.array(z.object({properties:row,geometry:row})).parse(data.features);
  if(route==="taxonomy") items(data,"trigger_types");
  if(/^events\/[^/]+\/sources$/.test(route)) items(data,"sources");
  if(/^events\/[^/]+\/geometry$/.test(route)) items(data,"geometries");
  if(lists[route]) items(data,lists[route]);
  if(["sources","map/layers"].includes(route)) items(data,"entries");
  if(route==="episodes") z.array(episode).parse(data.episodes);
  if(route.endsWith("/weather")) z.array(hour).parse(data.series);
  if(route.endsWith("/antecedent-factors")) items(data,"windows");
  if(route==="analysis/readiness") ready.parse(data);
  if(route==="events") z.array(z.object({event_id:id})).parse(data.events);
  if(route==="inventory") z.array(z.object({record_id:id})).parse(data.records);
  if(route==="analysis/episode-distribution") z.object({total_footprints:count,total_rainfall_episodes:count,effective_independent_episode_count:count}).parse(data);
  return {...result,data};
}
export const rasterMode="METADATA_ONLY";
