"use client";
import {useState,useEffect,type ReactNode} from "react";
import {parse,occurrence,items,type Row} from "../../lib/landslide";
import {Tag, type View} from "./ui";
import {Fields} from "../workspace/ui";

export type Props={model:View};
export function useData(path:string){
  const [attempt,set]=useState(0);
  const key=path+"#"+attempt;
  const [state,update]=useState<{key:string;result?:ReturnType<typeof parse>;error?:number}>();
  useEffect(()=>{
    if(!path)return;
    const controller=new AbortController();
    const signal=controller.signal;
    async function load(){
      const response=await fetch("/api/landslide/"+path,{signal,cache:"no-store"});
      if(!response.ok)throw response.status;
      const result=parse(path,await response.json());
      if(!signal.aborted)update({key,result});
    }
    load().catch(error=>{if(!signal.aborted)update({key,error:typeof error==="number"?error:502});});
    return ()=>controller.abort();
  },[path,key]);
  return {path,...(state?.key===key?state:{}),retry:()=>set(a=>a+1)};
}
type Read=ReturnType<typeof useData>;
export function Status({model,read}:Props&{read:Read}){
  const {t}=model;
  const {error,result,path}=read;
  if(!path)return null;
  if(error){
    const message=error===404?t("Kayıt bulunamadı","Record not found"):error===413?t("Alanı daraltın","Narrow the extent"):error===503?t("Servis veya veritabanı erişilemiyor","Service or database unavailable"):error===422?t("Geçersiz sorgu","Invalid query"):t("Yanıt doğrulanamadı","Invalid response");
    return <div role="status" className="lab-status">{message} · HTTP {error} <button onClick={read.retry}>{t("Yeniden dene","Retry")}</button></div>;
  }
  if(!result)return <p role="status" className="lab-status">{t("Yükleniyor…","Loading…")}</p>;
  if(result.data.database_status==="CONNECTED_EMPTY")return <Tag tone="limited">{t("Bağlı · Sorguda kayıt yok","Connected · Empty result")}</Tag>;
  if(result.data.database_availability==="UNAVAILABLE")return <Tag tone="limited">{t("PostGIS erişilemiyor","PostGIS unavailable")}</Tag>;
  if(result.record_count===0)return <Tag>{t("Kayıt yok","No records")}</Tag>;
  return null;
}
export function Provenance({model,read}:Props&{read:Read}){
  const a=read.result;
  if(!a)return null;
  return <details className="lab-disclosure"><summary>{model.t("Kaynak ve sınırlamalar","Source and limitations")} · {a.phase}</summary>
    <p>{read.path} · {a.contract_version} · {a.generated_at}</p><p>{a.data_origin} · {a.concept_class} · {a.capability_state}</p>
    {a.limitations.map(note=><p key={note}>{note}</p>)}</details>;
}
export function Feed({path,model,children}:Props&{path:string;children:(data:Row)=>ReactNode}){
  const read=useData(path);
  return <><Status model={model} read={read}/>{read.result&&<>
    {!["AVAILABLE","RESEARCH_ONLY","MODEL_NOT_TRAINED"].includes(read.result.capability_state)&&<Tag tone="limited">{read.result.capability_state}</Tag>}
    {children(read.result.data)}<Provenance model={model} read={read}/></>}</>;
}
export function value(model:View,v:unknown):string{
  if(v==null||v==="UNKNOWN")return model.t("Bilinmiyor","Unknown");
  if(typeof v==="boolean")return v?model.t("Evet","Yes"):model.t("Hayır","No");
  if(typeof v==="number")return v.toLocaleString(model.locale,{maximumFractionDigits:6});
  if(Array.isArray(v))return v.map(x=>value(model,x)).join(" · ");
  if(typeof v==="object")return Object.entries(v).map(([k,x])=>k+" = "+value(model,x)).join(" · ");
  return String(v);
}
export function Detail({model,data,keys}:Props&{data:Row;keys?:string[]}){
  const {t}=model;
  const names:Record<string,string>={
    status:t("Durum","Status"),pilot_id:t("Pilot","Pilot"),in_pilot_footprint_count:t("Pilot içi poligon","In-pilot footprints"),out_of_pilot_footprint_count:t("Pilot dışı poligon","Out-of-pilot footprints"),
    area_weighted_lt_4px_count:t("Efektif destek < 4 piksel","Effective support < 4 pixels"),candidate_slope_unit_count:t("Aday yamaç birimi","Candidate slope units"),
    disconnected_slope_unit_count:t("Parçalı birim","Disconnected units"),inferential_p_values_reported:t("Çıkarımsal p değeri","Inferential p-values"),
    date_verified_episode_count:t("Tarihi doğrulanan","Date verified"),year_only_blocked_episode_count:t("Yıl hassasiyetinde bloklu","Year-only blocked"),
    independent_meteorological_episodes:t("Meteoroloji destekli epizot","Weather-supported episodes"),threshold_forecast_active:t("Eşik tahmini etkin","Threshold forecast active"),
    as_of_eligible:t("Gerçek zamanlı kullanıma uygun","As-of eligible"),occurrence_date_utc:t("Oluş tarihi","Occurrence"),occurrence_date_precision:t("Tarih hassasiyeti","Date precision"),
    geometry_precision:t("Konum hassasiyeti","Geometry precision"),source_dataset_id:t("Veri kümesi","Dataset"),
    movement_type:t("Hareket","Movement"),material_class:t("Malzeme","Material"),activity_state:t("Aktivite","Activity"),
    trigger_type:t("Tetikleyici","Trigger"),mapping_date_utc:t("Haritalama tarihi","Mapping date"),observation_date_utc:t("Gözlem tarihi","Observation date"),
    province_id:t("İl","Province"),terrain_coverage_fraction:t("Kapsama oranı","Coverage fraction"),valid_pixel_count:t("Geçerli piksel","Valid pixels"),
    reference_cutoff_utc:t("Kesim zamanı (UTC)","Cutoff (UTC)"),scientific_limitation:t("Bilimsel sınır","Scientific limitation"),
    units:t("Birim","Units"),source_resolution_m:t("Kaynak çözünürlüğü (m)","Native resolution (m)")
  };
  return <Fields rows={(keys??Object.keys(data)).filter(k=>!["geometry","coordinates","bbox_wgs84","geometries"].includes(k)).map(k=>[names[k]??k.replaceAll("_"," "),value(model,k==="occurrence_date_utc"?occurrence(data):data[k])])}/>;
}
export function Blocks({model}:Props){
  return <div className="ls-blockers"><Feed model={model} path="analysis/limitations">{d=><Fields rows={items(d,"open_scientific_blockers").map(b=>[String(b.source),<Tag key={String(b.source)} tone="limited">{String(b.status)}</Tag>])}/>}</Feed></div>;
}
export function Pager({model,offset,set,total,size=20}:Props&{offset:number;set:(n:number)=>void;total:number;size?:number}){
  return <div className="landslide-pagination"><span>{total?offset+1:0}–{Math.min(offset+size,total)} / {total}</span>
    <button disabled={!offset} onClick={()=>set(offset-size)}>{model.t("Önceki","Previous")}</button>
    <button disabled={offset+size>=total} onClick={()=>set(offset+size)}>{model.t("Sonraki","Next")}</button></div>;
}
export function Province({model,selected,select}:Props&{selected:string;select:(id:string)=>void}){
  return <Feed model={model} path="geography/provinces">{d=><label className="lab-field">{model.t("İl","Province")}
    <select value={selected} onChange={e=>select(e.target.value)}><option value="">{model.t("Türkiye geneli","All Türkiye")}</option>
      {items(d,"provinces").map(p=><option value={String(p.province_id)} key={String(p.province_id)}>{String(p.name_tr)}</option>)}</select></label>}</Feed>;
}
