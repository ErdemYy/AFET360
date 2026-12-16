import {expect,it} from "vitest";
import {canReadHours,episode,hour,occurrence,parse,rasterMode,ready} from "./landslide";
import {target,publicValue} from "./landslide-proxy";
import {features} from "./landslide-geometry";
import {support} from "../app/landslide/pixels";

const base={module:"landslide",hazard_type:"LANDSLIDE",contract_version:"landslide-ls0.v1",phase:"LS-4",data_origin:"DERIVED",concept_class:"METADATA_FOUNDATION",capability_state:"RESEARCH_ONLY",generated_at:"2026-12-16T10:00:00Z",forecast_active:false,official_warning:false,research_only:true,record_count:0,limitations:[],data:{}};
it("rejects future phases, warnings and malformed capability claims",()=>{
 for(const patch of [{phase:"LS-5"},{official_warning:true},{forecast_active:true},{research_only:false},{capability_state:"LIVE"}])expect(()=>parse("model-status",{...base,...patch})).toThrow();
 expect(parse("model-status",{...base,capability_state:"LICENSE_REVIEW_REQUIRED"}).capability_state).toBe("LICENSE_REVIEW_REQUIRED");
});
it("separates source IDs, event IDs and snapshot distributions",()=>{
 const data={records:[{record_id:"A"}],database_status:"CONNECTED_EMPTY"};
 expect(()=>parse("events",{...base,data})).toThrow();
 expect(()=>parse("inventory",{...base,data:{records:[{event_id:"A"}]}})).toThrow();
 expect(parse("inventory",{...base,data:{...data,records:[]}}).data.total_footprints).toBeUndefined();
 expect(()=>parse("analysis/episode-distribution",{...base,data})).toThrow();
});
it("keeps unknown precision, year and null independent counts",()=>{
 const d={occurrence_date_utc:"2012-01-01T00:00:00Z"};
 expect(occurrence({...d,occurrence_date_precision:"YEAR"})).toBe("2012");
 expect(occurrence(d)).toBeNull();
 expect(occurrence({...d,occurrence_date_precision:"MONTH"})).toBe("2012-01");
 expect(ready.shape.confirmed_independent_event_count.safeParse(0).success).toBe(false);
 expect(ready.shape.overall_readiness.safeParse("READY").success).toBe(false);
});
it("never promotes coverage or collection remnants to footprints",()=>{
 const point={type:"Point",coordinates:[39,41]};
 expect(features(point,{geometry_role:"LANDSLIDE_FOOTPRINT"})).toEqual([]);
 expect(features(point,{geometry_role:"MAPPING_COVERAGE"})).toEqual([]);
 expect(features({type:"GeometryCollection",geometries:[point,{type:"LineString"}]},{geometry_role:"APPROXIMATE_POINT"})).toHaveLength(1);
 expect(features({...point,coordinates:[39,400]},{geometry_role:"APPROXIMATE_POINT"})).toEqual([]);
});
it("keeps partial support and raster metadata independent",()=>{
 const data={valid_pixel_count:0,terrain_coverage_fraction:null};
 expect(support).toHaveLength(7);
 expect(parse("inventory/A/terrain",{...base,data}).data).toEqual(data);
 expect(rasterMode).toBe("METADATA_ONLY");
});
it("requires daily evidence and a cutoff, preserves missing rain and reanalysis flags",()=>{
 const ep=episode.parse({episode_id:"T",date_precision:"YEAR",antecedent_feature_eligible:true,reference_cutoff_utc:null,footprint_count:1,footprint_share_pct:100});
 expect(canReadHours(ep)).toBe(false);
 expect(canReadHours({...ep,date_precision:"EXACT_DATE"})).toBe(false);
 expect(canReadHours({...ep,date_precision:"EXACT_DATE",reference_cutoff_utc:base.generated_at})).toBe(true);
 const row={valid_time_utc:base.generated_at,precipitation_mm:null,period_class:"EVENT_PERIOD",is_station_observation:false,as_of_eligible:false};
 expect(hour.parse(row).precipitation_mm).toBeNull();
 for(const patch of [{as_of_eligible:true},{is_station_observation:true},{precipitation_mm:-1}])expect(hour.safeParse({...row,...patch}).success).toBe(false);
});
it("only forwards bounded GET route parameters",()=>{
 const check=(s:string)=>{const [route,q]=s.split("?");return target(route.split("/"),new URLSearchParams(q));};
 for(const path of ["quality","terrain/tiles","geography/crosswalk","events/..","events?limit=101","events/geojson?offset=10","events?limit=0","inventory?offset=-2","events?bbox=5,4,1,2","events?limit=1&limit=2","events?url=x","episodes/a/weather?limit=501"])expect(check(path)).toBeNull();
 expect(check("events/geojson?bbox=25,35,45,43&limit=100")).toBe("events/geojson");
 expect(check("data-quality")).toBe("data-quality");
 expect(check("episodes/a/weather?period_class=EVENT_PERIOD")).toBeTruthy();
});
it("strips raw metadata and sensitive locations",()=>{
 expect(JSON.parse(JSON.stringify({raw_attributes:{},storage:"x",token:"x",note:"C:\\data\\x",url:"http://localhost",license:"OPEN_VERIFIED"}),publicValue)).toEqual({license:"OPEN_VERIFIED"});
});
