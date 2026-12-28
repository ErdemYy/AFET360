"use client";
import {Crosshair,Minus,Plus,Navigation} from "lucide-react";
import {useState,useRef,useEffect,useMemo} from "react";
import type {Map as Instance,GeoJSONSource,MapMouseEvent} from "maplibre-gl";
import type {FeatureCollection} from "geojson";
import {features} from "../../lib/landslide-geometry";
import {items,row,rasterMode,type Row} from "../../lib/landslide";
import {empty,layers,type Layer} from "../workspace/catalog";
import {MapView,type Bounds,type MapActions} from "../workspace/map-view";
import {Feed,Detail,Province,Provenance,Status,useData,type Props} from "./data";
import {Panel,Tag} from "./ui";

const national:Bounds=[25.6654,35.8077,44.8177,42.1048];
// The visible map can exceed the API extent on narrow screens.
function queryBox([west, south, east, north]: Bounds) {
 const [w,s,e,n] = [Math.max(west,national[0]), Math.max(south,national[1]),
   Math.min(east,national[2]), Math.min(north,national[3])].map(value => Number(value.toFixed(6)));
 return w < e && s < n ? [w,s,e,n].join(",") : "";
}
const overlays=Object.fromEntries(layers.map(l=>[l,{data:empty,visible:false,opacity:0}])) as Record<Layer,{data:typeof empty;visible:boolean;opacity:number}>;
const palette={CENTROID:"#529bc3",PROVINCE:"#829bb4",LANDSLIDE_FOOTPRINT:"#e4873c",APPROXIMATE_POINT:"#af7fe2",SLOPE_UNIT:"#26aaa3"};
type Role=keyof typeof palette;
const roles=Object.keys(palette) as Role[];
export function Atlas({model}:Props){
 const {t}=model;
 const labels={CENTROID:t("İl merkez noktası","Province centroid"),PROVINCE:t("Seçili il sınırı","Selected province"),LANDSLIDE_FOOTPRINT:t("Heyelan poligonu","Footprint"),APPROXIMATE_POINT:t("Yaklaşık nokta","Approximate point"),SLOPE_UNIT:t("Aday yamaç","Candidate slope")};
 const [visible,toggle]=useState({CENTROID:true,PROVINCE:true,LANDSLIDE_FOOTPRINT:true,APPROXIMATE_POINT:true,SLOPE_UNIT:false});
 const [opacity,setOpacity]=useState(80);
 const [map,setMap]=useState<Instance|null>(null);
 const [status,setStatus]=useState("loading");
 const [province,select]=useState("");
 const [box,setBox]=useState(national.join(","));
 const [hit,pick]=useState<Row>();
 const controls=useRef<MapActions>(null);
 const references=useData("geography/provinces");
 const registry=useData(province?"geography/provinces/"+province:"");
 const boundary=useData(province&&visible.PROVINCE?"geography/provinces/"+province+"/geometry":"");
 const events=useData(box&&(visible.LANDSLIDE_FOOTPRINT||visible.APPROXIMATE_POINT)?"events/geojson?limit=100&bbox="+box:"");
 const units=useData(box&&visible.SLOPE_UNIT?"terrain/slope-units?limit=30&bbox="+box:"");
 const provinceData=registry.result?.data;
 useEffect(()=>{
  const bounds=provinceData?.bbox_wgs84;
  if(map&&Array.isArray(bounds)&&bounds.length===4)map.fitBounds(bounds as Bounds,{duration:0,padding:36});
 },[map,provinceData]);
 const data=useMemo<FeatureCollection>(()=>{
  const e=events.result?.data;
  const u=units.result?.data;
  const p=boundary.result?.data;
  return {type:"FeatureCollection",features:[
   ...(references.result?items(references.result.data,"provinces").flatMap(p=>features({type:"Point",coordinates:p.centroid_wgs84},{geometry_role:"CENTROID",province_id:p.province_id,name:p.name_tr,source:p.source,license:p.license,pilot_role:p.pilot_role})):[]),
   ...(p?.geometry_available?features(p.geometry,{province_id:p.province_id,geometry_role:"PROVINCE",license:p.license}):[]),
   ...(u?items(u,"slope_units").flatMap(({geometry,...props})=>features(geometry,{...props,geometry_role:"SLOPE_UNIT"})):[]),
   ...(e?items(e,"features").flatMap(f=>features(f.geometry,row.parse(f.properties))):[])
  ].filter(f=>visible[f.properties.geometry_role as Role])};
 },[references.result,boundary.result,events.result,units.result,visible]);
 useEffect(()=>{
  if(!map)return;
  const sync=()=>{
    const source="ls-geography";
    if(!map.getSource(source))map.addSource(source,{type:"geojson",data});
    else void map.getSource<GeoJSONSource>(source)?.setData(data);
    for(const role of roles){
      const filter=["==",["get","geometry_role"],role] as ["==",["get",string],string];
      const color=palette[role];
      if(!map.getLayer(role)){
        if((role==="APPROXIMATE_POINT"||role==="CENTROID"))map.addLayer({id:role,source,filter,type:"circle",paint:{"circle-color":color,"circle-radius":role==="CENTROID"?3.5:5,"circle-stroke-width":1,"circle-stroke-color":"#11334a"}});
        else map.addLayer({id:role,source,filter,type:"fill",paint:{"fill-color":color,"fill-outline-color":color}});
      }
      map.setPaintProperty(role,(role==="APPROXIMATE_POINT"||role==="CENTROID")?"circle-opacity":"fill-opacity",opacity/(role==="PROVINCE"?350:100));
    }
  };
  const inspect=({point}:MapMouseEvent)=>{
    const layers=roles.filter(r=>map.getLayer(r));
    if(layers.length)pick(map.queryRenderedFeatures(point,{layers})[0]?.properties);
  };
  if(map.getStyle()?.layers?.length||map.getSource("ls-geography"))sync();
  map.on("style.load",sync);map.on("click",inspect);
  return ()=>{map.off("style.load",sync);map.off("click",inspect);};
 },[map,data,opacity]);
 return <><div className="atlas-body" data-inspector={!!hit}>
  <section className="atlas-filter"><header className="atlas-panel-title"><h2>{t("Katmanlar","Layers")}</h2></header><div className="atlas-filter-body">
   <fieldset>{roles.map(r=><label key={r} className="atlas-checkbox"><input type="checkbox" checked={visible[r]} onChange={()=>{toggle({...visible,[r]:!visible[r]});pick(undefined);}}/>{labels[r]}</label>)}</fieldset>
   <label>{t("Opaklık","Opacity")} · {opacity}%<input type="range" value={opacity} onChange={e=>setOpacity(+e.target.value)}/></label>
   <Province model={model} selected={province} select={id=>{select(id);pick(undefined);if(!id)controls.current?.fit();}}/>
   <Tag>COG · {rasterMode}</Tag>
   <p className="lab-copy">{t("Görünümde ilk 100 geometri ve 30 birim. Ayrıntı için yakınlaştırın. Nokta ve poligon aynı olayı temsil edebilir.","First 100 geometries and 30 units per extent. Zoom for detail. Point and polygon may represent one event.")}</p>
   {[registry,boundary,events,units].map(read=>read.path&&<div key={read.path}><small>{read.path.split("?")[0]}</small><Status model={model} read={read}/><Provenance model={model} read={read}/></div>)}
  </div></section>
  <div className="atlas-stage">
   <MapView bounds={national} overlays={overlays} onMap={setMap} dark={model.dark} vector={model.preferences.basemap} reduced={model.preferences.reduce} selected={null} actions={controls} onStatus={setStatus} retry={0} onSelect={()=>{}} onCandidates={()=>{}}
    onCamera={(_p,_z,_b,extent)=>setBox(queryBox(extent))}/>
   <div className="atlas-map-controls">
    <button aria-label={t("Yakınlaştır","Zoom in")} onClick={()=>controls.current?.zoom(1)}><Plus size={16}/></button>
    <button aria-label={t("Uzaklaştır","Zoom out")} onClick={()=>controls.current?.zoom(-1)}><Minus size={16}/></button>
    <button aria-label={t("Türkiye görünümü","Fit Türkiye")} onClick={()=>{select("");pick(undefined);controls.current?.fit();}}><Crosshair size={16}/></button>
    <button aria-label={t("Kuzeye döndür","Reset north")} onClick={()=>controls.current?.north()}><Navigation size={16}/></button>
   </div>
   {status!=="ready"&&<div role="status" className="atlas-map-status">{status==="fallback"?t("Nötr altlık","Neutral basemap"):status==="loading"?t("Altlık yükleniyor…","Loading basemap…"):t("Harita kullanılamıyor","Map unavailable")}</div>}
   <div className="atlas-legend">{roles.filter(r=>visible[r]).map(r=><span key={r}><i style={{background:palette[r]}}/>{labels[r]}</span>)}</div>
   <div className="atlas-attribution">© OpenStreetMap · OpenFreeMap · OpenMapTiles · geoBoundaries CC BY-SA 2.0</div>
  </div>
  {hit&&<aside className="atlas-inspector"><header className="atlas-panel-title"><h2>{t("Seçim","Selection")}</h2><button onClick={()=>pick(undefined)}>{t("Kapat","Close")}</button></header><Detail model={model} data={hit}/></aside>}
 </div>
 <div className="lab-grid landslide-spaced">
  <Panel title={t("Görünümdeki geometriler","Geometries in view")} description={box || t("Ulusal kapsam dışında","Outside national coverage")}>
   {data.features.filter(f=>f.properties?.geometry_role!=="CENTROID").map((f,i)=><button className="ls-choice" key={i} onClick={()=>pick(f.properties??undefined)}>{String(f.properties?.event_id??f.properties?.unit_id??f.properties?.province_id)} · {String(f.properties?.geometry_role)}</button>)}
   <p className="lab-copy">{t("İl noktaları geometrik merkezlerdir. Bir heyelan gözlemi göstermez.","Province centroids are geographic references only.")}</p>
   <Status model={model} read={references}/><Provenance model={model} read={references}/>
   {provinceData&&<Detail data={provinceData} model={model}/>}
  </Panel>
  <Panel title={t("Kaynak ve kapsam","Source and coverage")}><Feed model={model} path="map/layers">{d=>items(d,"entries").map(l=><details className="lab-disclosure" key={String(l.layer_id)}><summary>{String(l["title_"+model.locale])}</summary><Detail model={model} data={l}/></details>)}</Feed>
   <Feed model={model} path="geography/pilot-areas">{d=>items(d,"candidates").map(c=><details className="lab-disclosure" key={String(c.candidate_id)}><summary>{t("Aday","Candidate")} · {String(c["region_name_"+model.locale])}</summary><Detail model={model} data={c}/></details>)}</Feed>
  </Panel>
 </div></>;
}
