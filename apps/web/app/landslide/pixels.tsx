import {Detail,Feed,type Props} from "./data";
import {Tag} from "./ui";

export const support=["footprint_area_m2","nominal_pixel_count","intersecting_pixel_count","valid_pixel_count","effective_area_weighted_pixel_support","terrain_coverage_fraction","nodata_fraction"];
export function Pixels({model,id}:Props&{id:string}){
 return <><Tag>{model.t("Piksel desteği","Pixel support")}</Tag>
 <Feed model={model} path={"inventory/"+id+"/terrain"}>{d=><Detail model={model} data={d} keys={[...new Set([...support,...Object.keys(d)])]}/>}</Feed></>;
}
