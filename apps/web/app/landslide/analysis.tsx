"use client";
import {items,ready} from "../../lib/landslide";
import {Blocks,Feed,Detail,value,type Props} from "./data";
import {Metrics,Panel,Tag} from "./ui";

export function Distribution({model}:Props){
  const {t}=model;
  return <Feed model={model} path="analysis/episode-distribution">{d=><>
    <Metrics rows={[[t("Heyelan poligonu","Footprints"),value(model,d.total_footprints)],[t("Bağımsız epizot","Independent episodes"),value(model,d.effective_independent_episode_count)],[t("Epizot başına medyan","Median per episode"),value(model,d.per_episode_footprint_median)]]}/>
    {items(d,"episodes").sort((a,b)=>Number(b.footprint_count)-Number(a.footprint_count)).map(ep=><div className="ls-bar" key={String(ep.episode_id)}>
      <span>{String(ep.episode_id).replace("_"," ")}</span><span><i style={{width:Number(ep.share_pct)+"%"}}/></span>
      <b>{value(model,ep.footprint_count)} · {value(model,ep.share_pct)}%</b></div>)}
    <p className="lab-copy">{t("Aynı yağışın tetiklediği poligonlar bağımsız örnek sayılamaz. Paylar envanter içindeki dağılımı gösterir.","Polygons from one storm are dependent observations. Shares describe inventory composition.")}</p>
  </>}</Feed>;
}
export function Readiness({model,expanded=false}:Props&{expanded?:boolean}){
  const {t}=model;
  return <Feed model={model} path="analysis/readiness">{data=>{
    const d=ready.parse(data);
    return <><Tag tone="limited">{d.overall_readiness}</Tag> <Tag>{d.model_status}</Tag>
      <div className="ls-gates"><Metrics rows={[["PASS",d.passed_dimension_count],["PARTIAL",d.partial_dimension_count],["BLOCKED",d.blocked_dimension_count]]}/></div>
      <Metrics rows={[[t("Bağımsız olay (teyitli)","Confirmed independent events"),value(model,d.confirmed_independent_event_count)],[t("Negatif etiket","Negative labels"),d.negative_label_count],[t("Tahmin etkin","Forecast active"),value(model,d.forecast_active)],[t("Resmî uyarı","Official warning"),value(model,d.official_warning)]]}/>
      {expanded&&d.dimensions.map(g=><details className="lab-disclosure" key={g.dimension_id}><summary><Tag tone={g.status==="PASS"?"good":"limited"}>{g.status}</Tag> {g.title}</summary><Detail data={g} model={model}/></details>)}</>;
  }}</Feed>;
}
export function Associations({model}:Props){
  const {t}=model;
  return <><Panel title={t("Rize · Arazi ilişkileri","Rize · Terrain associations")} description={t("Araştırma özeti · Pilot dışı değerler eksiktir.","Research snapshot · Values outside the pilot are missing.")}>
    <Feed model={model} path="analysis/terrain-associations">{d=><Detail data={d} model={model}/>}</Feed></Panel>
    <Panel title={t("Meteorolojik kapsam","Weather coverage")} description={t("Epizot düzeyinde araştırma özeti","Episode-level research snapshot")}><Feed model={model} path="analysis/trigger-associations">{d=><Detail data={d} model={model}/>}</Feed></Panel></>;
}
export function Analysis({model}:Props){
  const {t}=model;
  return <div className="lab-grid"><div className="ls-stack"><Panel title={t("Doğu Karadeniz · Epizot dağılımı","Eastern Black Sea · Episode distribution")} description="Zenodo 15017591 · LS-4"><Distribution model={model}/></Panel>
    <Panel title={t("Açık engeller","Open blockers")}><Blocks model={model}/></Panel></div>
    <Panel title={t("Model yeterliliği","Model readiness")} description={t("Önerilen eşikler henüz onaylanmadı.","Proposed thresholds await approval.")}><Readiness model={model} expanded/></Panel>
    <Associations model={model}/></div>;
}
