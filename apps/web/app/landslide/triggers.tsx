"use client";
import {useState} from "react";
import {z} from "zod";
import {canReadHours,episode,hour,items,type Row} from "../../lib/landslide";
import {Detail,Feed,value,type Props} from "./data";
import {Metrics,Panel,Tag,Records} from "./ui";

type Episode=z.infer<typeof episode>;
function Series({model,ep,event}:Props&{ep:Episode;event:boolean}){
 const {t}=model;
 const [offset,set]=useState(0);
 const period=event?"EVENT_PERIOD":"PRE_EVENT_ANTECEDENT";
 const title=event?t("Olay dönemi","Event period"):t("Olay öncesi","Pre-event");
 return <Panel title={title} description={period+" · ERA5 · mm · UTC"}>
  <Feed model={model} path={"episodes/"+ep.episode_id+"/weather?period_class="+period+"&limit=169&offset="+offset}>{d=>{
    const all=z.array(hour).parse(d.series);
    const cutoff=Date.parse(ep.reference_cutoff_utc!);
    if(d.episode_id!==ep.episode_id||all.some(h=>h.period_class!==period||(Date.parse(h.valid_time_utc)<cutoff)===event))return <Tag tone="limited">BLOCKED · {t("Dönem uyuşmuyor","Period mismatch")}</Tag>;
    const rows=all.slice(0,168);
    const peak=Math.max(...rows.map(h=>h.precipitation_mm??0));
    const mean=(key:string)=>{
      const values=rows.flatMap(h=>typeof h[key]==="number"?[h[key]]:[]);
      return value(model,values.length?values.reduce((a,b)=>a+b,0)/values.length:null);
    };
    return <>{rows.length>0&&<>
      <Metrics rows={[[t("En yüksek (mm)","Peak (mm)"),value(model,rows.some(h=>h.precipitation_mm!==null)?peak:null)],[t("Geçerli yağış","Valid rain"),rows.filter(h=>h.precipitation_mm!=null).length+" / "+rows.length]]}/>
      <svg className="ls-series" viewBox="0 0 504 132" role="img" aria-label={title+" · mm"}>
        {rows.map((h,i)=>{
          const height=h.precipitation_mm===null?0:120*h.precipitation_mm/(peak||1);
          return <rect key={i} x={i*504/rows.length} y={h.precipitation_mm===null?126:121-height} width={450/rows.length} height={h.precipitation_mm===null?5:height} fill={h.precipitation_mm===null?"var(--limited)":event?"var(--research)":"var(--accent)"}><title>{h.valid_time_utc} · {value(model,h.precipitation_mm)} mm</title></rect>;
        })}
      </svg>
      <p className="lab-copy">{rows[0].valid_time_utc} — {rows.at(-1)?.valid_time_utc} · {t("Sarı işaret eksik kaydı gösterir.","Amber marks missing values.")}</p>
      <p className="lab-copy">{t("Sayfa ortalaması · Toprak nemi","Page average · Soil moisture")}</p>
      <Metrics rows={[["0–7 cm",mean("soil_moisture_0_7cm")],["7–28 cm",mean("soil_moisture_7_28cm")]]}/>
      <details className="lab-disclosure"><summary>{t("Saatlik tablo","Hourly table")}</summary>
       <Records caption={title} columns={["UTC","mm","0–7 cm","7–28 cm"]} rows={rows.map(h=>[h.valid_time_utc,value(model,h.precipitation_mm),value(model,h.soil_moisture_0_7cm),value(model,h.soil_moisture_7_28cm)])}/></details></>}
       <div className="landslide-pagination"><button disabled={!offset} onClick={()=>set(offset-168)}>{t("Önceki","Previous")}</button><button disabled={all.length<=168} onClick={()=>set(offset+168)}>{t("Sonraki","Next")}</button></div>
    </>;
  }}</Feed></Panel>;
}
function Windows({model,ep,data}:Props&{ep:Episode;data:Row}){
 const {t}=model;
 const windows=items(data,"windows");
 return <>{["24h","72h","7d","30d"].map(name=>{
   const w=windows.find(r=>r.window_label===name);
   if(!w||w.as_of_eligible!==false||Date.parse(String(w.reference_cutoff_utc))!==Date.parse(ep.reference_cutoff_utc!)||!(Date.parse(String(w.window_end_utc))<=Date.parse(ep.reference_cutoff_utc!)))return <Tag key={name} tone="limited">{name} · NOT_AVAILABLE</Tag>;
   return <details className="lab-disclosure" key={name}><summary>{name} · {value(model,w.precip_sum_mm)} mm · {value(model,w.valid_hours)} / {value(model,w.expected_hours)} h · {value(model,w.window_status)}</summary><Detail model={model} data={w}/></details>;
 })}<p className="lab-copy">{t("Geçerli saat / beklenen saat","Valid hours / expected hours")}</p></>;
}
function Lab({model,episodes}:Props&{episodes:Episode[]}){
 const {t}=model;
 const [id,select]=useState("");
 const ep=episodes.find(e=>e.episode_id===id)??episodes.find(canReadHours)??episodes[0];
 if(!ep)return <Tag>{t("Epizot yok","No episodes")}</Tag>;
 const base="episodes/"+ep.episode_id;
 return <div className="lab-grid">
  <Panel title={t("Yağış epizodu","Rainfall episode")} description="Zenodo 15017591 · LS-4">
   <label className="lab-field">{t("Epizot","Episode")}<select value={ep.episode_id} onChange={e=>select(e.target.value)}>{episodes.map(e=><option value={e.episode_id} key={e.episode_id}>{e.episode_id} · {e.date_precision}</option>)}</select></label>
   <Metrics rows={[[t("Poligon","Footprints"),ep.footprint_count],[t("Kesim · UTC","Cutoff · UTC"),value(model,ep.reference_cutoff_utc)]]}/>
   <Feed model={model} path={base+"/temporal-evidence"}>{d=><details className="lab-disclosure"><summary>{t("Zaman kanıtı","Temporal evidence")}</summary><Detail model={model} data={d}/></details>}</Feed>
  </Panel>
  <Panel title={t("Öncül yağış · PostGIS","Antecedent rain · PostGIS")} description={t("ERA5 · 0,25° · Geriye dönük yeniden analiz. İstasyon gözlemi değildir.","ERA5 · 0.25° · Retrospective reanalysis, independent of station readings.")}>
   <Tag>as_of_eligible=false</Tag>
   {canReadHours(ep)?<Feed model={model} path={base+"/antecedent-factors"}>{d=><Windows model={model} ep={ep} data={d}/>}</Feed>:<Tag tone="limited">BLOCKED · {t("Yalnızca yıl biliniyor","Year only")}</Tag>}
  </Panel>
  {canReadHours(ep)&&<><Series key={base+"pre"} model={model} ep={ep} event={false}/><Series key={base+"event"} model={model} ep={ep} event/></>}
  <Panel wide title={t("Deprem tetiklemesi · Kahramanmaraş","Earthquake triggers · Kahramanmaraş")} description={t("Yakınlık nedensellik göstermez. Sarsıntı ürünü yok.","Proximity cannot establish causality. Shaking product unavailable.")}><Tag tone="limited">LICENSE_REVIEW_REQUIRED</Tag></Panel>
 </div>;
}
export function Triggers({model}:Props){
 return <Feed model={model} path="episodes">{d=><Lab model={model} episodes={z.array(episode).parse(d.episodes)}/>}</Feed>;
}
