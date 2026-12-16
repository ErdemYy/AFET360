"use client";
import {useState} from "react";
import {items,rasterMode} from "../../lib/landslide";
import {Detail,Feed,Pager,type Props} from "./data";
import {Metrics,Panel,Tag} from "./ui";
import {Pixels} from "./pixels";

function Catalogue({model,units=false}:Props&{units?:boolean}){
 const [offset,set]=useState(0);
 const [id,pick]=useState("");
 const base=units?"terrain/slope-units":"terrain/assets";
 return <><Feed model={model} path={base+"?limit=20&offset="+offset}>{d=><>
  {items(d,units?"slope_units":"assets").map(r=>{
   const key=String(units?r.unit_id:r.asset_id);
   return <button className="ls-choice" key={key} aria-pressed={id===key} onClick={()=>pick(key)}>{units?key:String(r.factor_id)+" · "+key}</button>;
  })}<Pager model={model} offset={offset} total={Number(d.total_matching)} set={n=>{set(n);pick("");}}/></>}</Feed>
  {id&&<Feed model={model} path={base+"/"+id}>{d=><Detail data={d} model={model}/>}</Feed>}</>;
}
export function Terrain({model}:Props){
 const {t}=model;
 const [factor,pick]=useState("elevation");
 const [record,set]=useState("");
 return <div className="lab-grid">
  <Panel title={t("Faktör sicili","Factor registry")} description={t("Rize · EPSG:32637 · Copernicus GLO-30 yüzey modelidir (DSM). Düzlüklerde bakı tanımsızdır.","Rize · EPSG:32637 · Copernicus GLO-30 is a DSM. Aspect is undefined on flats.")}>
   <Tag>{rasterMode}</Tag><Feed model={model} path="terrain/factors">{d=>{
    const factors=items(d,"factors");
    return <><label className="lab-field">{t("Arazi faktörü","Terrain factor")}<select value={factor} onChange={e=>pick(e.target.value)}>{factors.map(f=><option key={String(f.factor_id)} value={String(f.factor_id)}>{String(f.category)} · {String(f.factor_id)}</option>)}</select></label>
    <Detail model={model} data={factors.find(f=>f.factor_id===factor)??{}}/></>;
   }}</Feed>
   <p className="lab-copy">{t("Koşullandırılmış DEM, D8 akış birikimi ve SCA için ayrı tanım sunulmuyor. Sınırdaki akış belirsizdir. TWI ve SPI gözlenmiş nem veya heyelan olasılığı vermez.","Conditioned DEM, D8 flow accumulation and SCA lack separate definitions. Edge flow is uncertain. TWI and SPI provide neither measured moisture nor landslide probability.")}</p>
  </Panel>
  <div className="ls-stack"><Panel title={t("Aday yamaç birimleri","Candidate slope units")} description={t("Alternatif segmentasyon · GRASS r.slopeunits kullanılmadı. Modelleme birimi onaylanmadı.","Alternative segmentation without GRASS r.slopeunits. Modeling unit pending validation.")}>
   <Feed model={model} path="analysis/terrain-associations">{d=><><Tag>{t("Çevrimdışı araştırma","Offline research")}</Tag>
   <Metrics rows={[[t("Aday","Candidates"),String(d.candidate_slope_unit_count)],["MultiPolygon",String(d.disconnected_slope_unit_count)],[t("Pilot içi","In pilot"),String(d.in_pilot_footprint_count)],[t("Pilot dışı","Outside pilot"),String(d.out_of_pilot_footprint_count)]]}/></>}</Feed>
   <h3>PostGIS</h3><Catalogue model={model} units/>
  </Panel>
  <Panel title="SoilGrids 2.0 · 250 m" description={t("Çevrimdışı LS-3R · 16.12.2026 · GLO-30 WBM · 24 GeoTIFF","Offline LS-3R · 2026-12-16 · GLO-30 WBM · 24 GeoTIFF")}>
   <p className="lab-copy">{t("Kil, kum, silt ve hacim ağırlığı","Clay, sand, silt and bulk density")} · 0–5 / 30–60 cm · mean / Q05 / Q95</p>
   <Metrics rows={[[t("Geçerli toprak","Valid soil"),27110],[t("Doğrulanmış su","Verified water"),10855],[t("Sıfır kodlu kara","Zero-coded land"),6290],[t("Çözümsüz sıfır","Unresolved zero"),0]]}/>
   <p className="lab-copy">{t("Bilinmeyen değerler korunur. Kohezyon, sürtünme açısı veya güvenlik katsayısı çıkarılamaz.","Unknown values remain missing. Cohesion, friction angle and factor of safety cannot be inferred.")}</p>
  </Panel></div>
  <Panel title={t("Piksel desteği · PostGIS","Pixel support · PostGIS")} description={t("LS-3R çevrimdışı incelemesinde 1.211 poligonun 1.209’unda efektif destek yetersiz. Bu bir eğitim kararı değildir.","Offline LS-3R found insufficient effective support for 1,209 of 1,211 footprints. Training eligibility remains undecided.")}>
   <form onSubmit={e=>{e.preventDefault();set(String(new FormData(e.currentTarget).get("record")));}}><label className="lab-field">{t("Envanter kaydı","Inventory record")}<input required name="record" pattern="[A-Za-z0-9_.:\-]+" maxLength={128}/></label><button>{t("İncele","Inspect")}</button></form>
   {record&&<Pixels model={model} id={record}/>}
  </Panel>
  <Panel title={t("Raster sicili · PostGIS","Raster assets · PostGIS")}><Catalogue model={model}/><Feed model={model} path="terrain/overview">{d=><Detail model={model} data={d}/>}</Feed>
  {["coverage","quality"].map(key=><Feed key={key} model={model} path={"terrain/"+key}>{d=><Detail model={model} data={d}/>}</Feed>)}</Panel>
 </div>;
}
