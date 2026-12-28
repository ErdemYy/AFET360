"use client";
import {useState} from "react";
import {items,occurrence,type Row} from "../../lib/landslide";
import {Detail,Feed,Pager,Province,value,type Props} from "./data";
import {Panel,Records} from "./ui";
import {Pixels} from "./pixels";

function Inspector({model,path}:Props&{path:string}){
 const {t}=model;
 const event=path.startsWith("events/");
 return <Panel title={event?t("Kanonik aday","Canonical candidate"):t("Kaynak kaydı","Source record")}>
   <Feed path={path} model={model}>{d=><Detail model={model} data={d} keys={[...Object.keys(d),...["geometry_role","trigger_evidence","verification_state"].filter(k=>!(k in d))]}/>}</Feed>
   {event?<><Feed path={path+"/geometry"} model={model}>{d=>items(d,"geometries").map((g,i)=><Detail model={model} key={i} data={g}/>)}</Feed>
   <Feed path={path+"/sources"} model={model}>{d=>items(d,"sources").map(s=><details className="lab-disclosure" key={String(s.record_id)}><summary>{String(s.source_dataset_id)}</summary><Detail model={model} data={s}/><Pixels model={model} id={String(s.record_id)}/></details>)}</Feed></>:<Pixels model={model} id={path.split("/")[1]}/>}
 </Panel>;
}
export function History({model}:Props){
 const {t}=model;
 const [events,mode]=useState(true);
 const [offset,page]=useState(0);
 const [selected,pick]=useState("");
 const [filters,set]=useState<Record<string,string>>({});
 function change(next:Record<string,string>){set(next);page(0);pick("");}
 const base=events?"events":"inventory";
 const query=new URLSearchParams({...filters,limit:"20",offset:String(offset)});
 function select(label:string,key:string,rows:Row[],id:string,name:string){
  return <label className="lab-field">{label}<select value={filters[key]??""} onChange={e=>change({...filters,[key]:e.target.value})}>
    <option value="">{t("Tümü","All")}</option>{rows.map(r=><option key={String(r[id])} value={String(r[id])}>{String(r[name])}</option>)}</select></label>;
 }
 for(const [key,v] of [...query])if(!v)query.delete(key);
 return <div className="lab-grid">
   <Panel wide title={t("PostGIS · Kayıt türü","PostGIS · Record type")} description={t("Bir kaynak kaydı veya aday olay, teyitli bağımsız bir olay sayılmaz.","Source records and canonical candidates do not establish independent events.")}>
    <div className="landslide-pagination">{[true,false].map(flag=><button key={String(flag)} aria-pressed={events===flag} onClick={()=>{mode(flag);change({});}}>{flag?t("Kanonik adaylar","Canonical candidates"):t("Kaynak envanteri","Source inventory")}</button>)}</div>
    <div className="landslide-form"><div><Province model={model} selected={filters.province_id??""} select={id=>change({...filters,province_id:id})}/></div>
    <div><Feed model={model} path="episodes">{d=>select(t("Epizot","Episode"),"rainfall_episode_id",items(d,"episodes"),"episode_id","episode_id")}</Feed></div>
    <div>{events?<Feed model={model} path="taxonomy">{d=>select(t("Tetikleyici","Trigger"),"trigger_type",items(d,"trigger_types"),"code","label_"+model.locale)}</Feed>:
      <Feed model={model} path="sources">{d=>select(t("Kaynak","Source"),"source_dataset_id",items(d,"entries"),"dataset_id","dataset_title")}</Feed>}</div></div>
   </Panel>
   <Panel wide={!selected} title={t("Sorgu sonuçları","Query results")}>
    <Feed model={model} path={base+"?"+query}>{d=><>
      <Records caption={base} columns={["ID",t("Oluş tarihi","Occurrence"),t("Hassasiyet","Precision"),t("Epizot","Episode"),t("Hareket","Movement")]} rows={items(d,events?"events":"records").map(r=>{
        const id=String(events?r.event_id:r.record_id);
        return [<button key={id} onClick={()=>pick(base+"/"+id)}>{id}</button>,value(model,occurrence(r)),value(model,r.occurrence_date_precision),value(model,r.rainfall_episode_id),value(model,r.movement_type)];
      })}/><Pager model={model} offset={offset} total={Number(d.total_matching)} set={i=>{page(i);pick("");}}/>
    </>}</Feed>
   </Panel>{selected&&<Inspector model={model} path={selected}/>}
   <Panel wide title={t("Haritalama kapsamı","Mapping coverage")} description={t("Kapsama alanları heyelan poligonu veya negatif etiket değildir.","Coverage areas provide neither footprints nor negative labels.")}><Feed path="coverage" model={model}>{d=>items(d,"coverage_records").map((r,i)=><Detail key={i} model={model} data={r}/>)}</Feed></Panel>
 </div>;
}
