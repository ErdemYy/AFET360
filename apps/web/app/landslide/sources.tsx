"use client";
import {useState} from "react";
import {items} from "../../lib/landslide";
import {Blocks,Detail,Feed,type Props} from "./data";
import {Panel,Tag} from "./ui";

export function Sources({model}:Props){
 const {t}=model;
 const [search,set]=useState("");
 return <div className="eq-content"><Panel title={t("Kaynak sicili","Source registry")} description={t("LS-0 erişim koşullarını LS-4 engelleriyle birlikte değerlendirin.","Read LS-0 access terms alongside LS-4 blockers.")}>
  <label className="lab-field">{t("Sağlayıcı, veri kümesi veya DOI","Provider, dataset or DOI")}<input type="search" value={search} onChange={e=>set(e.target.value)}/></label>
  <Feed model={model} path="sources">{d=>{
    const list=items(d,"entries").filter(s=>[s.provider,s.dataset_title,s.dataset_id,s.doi].join(" ").toLowerCase().includes(search.toLowerCase()));
    return <div className="eq-folds">{!list.length&&<p>{t("Eşleşme yok","No matches")}</p>}
    {list.map(s=><details key={String(s.dataset_id)}><summary>{String(s.dataset_title)}<Tag tone={s.production_ingestion_eligible?"research":"limited"}>{String(s.license_status)}</Tag></summary>
      <Detail model={model} data={s} keys={[...new Set(["provider","dataset_id","version","doi","source_revision_id","license","redistribution_rights","attribution","quality_status",...Object.keys(s)])]}/></details>)}</div>;
  }}</Feed></Panel><div className="ls-stack"><Panel title={t("Erişim engelleri","Access blockers")}><Blocks model={model}/></Panel>
  <Panel title={t("Kalite · PostGIS","Quality · PostGIS")}><Feed model={model} path="data-quality">{d=>items(d,"quality_checks").map((r,i)=><Detail model={model} data={r} key={i}/>)}</Feed></Panel></div></div>;
}
