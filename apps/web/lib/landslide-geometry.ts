import {z} from "zod";
import type {Feature,Geometry} from "geojson";
import {row,type Row} from "./landslide";

const point=z.tuple([z.number().min(-180).max(180),z.number().min(-90).max(90)]);
const ring=z.array(point).min(4).refine(r=>r[0].every((n,i)=>n===r.at(-1)?.[i]));
const polygon=z.array(ring).min(1);
const geometry=z.discriminatedUnion("type",[
 z.object({type:z.literal("Point"),coordinates:point}),
 z.object({type:z.literal("Polygon"),coordinates:polygon}),
 z.object({type:z.literal("MultiPolygon"),coordinates:z.array(polygon).min(1)})
]);
export function features(raw:unknown,properties:Row,depth=0):Feature<Geometry,Row>[]{
 const role=properties.geometry_role;
 if(!["CENTROID","LANDSLIDE_FOOTPRINT","APPROXIMATE_POINT","PROVINCE","SLOPE_UNIT"].includes(String(role)))return [];
 const g=row.safeParse(raw);
 if(!g.success)return [];
 if(g.data.type==="GeometryCollection"&&Array.isArray(g.data.geometries)&&depth<3){
   return g.data.geometries.flatMap(child=>features(child,properties,depth+1));
 }
 const result=geometry.safeParse(raw);
 if(!result.success||(result.data.type==="Point")!==(role==="APPROXIMATE_POINT"||role==="CENTROID"))return [];
 return [{type:"Feature",properties,geometry:result.data}];
}
