"use client";
import {Blocks,Feed,value,type Props} from "./data";
import {Panel,Metrics,Boundaries} from "./ui";
import {Associations,Distribution,Readiness} from "./analysis";
import {HazardLiveReadinessBanner} from "../live/hazard-live-strip";

export function Overview({model}:Props){
  const {t}=model;
  return <div className="eq-content"><div className="lab-grid">
    <Panel wide title={t("Türkiye · Coğrafi referans","Türkiye · Geographic reference")} description={t("Doğu Karadeniz envanteri · Rize arazi ve SoilGrids pilotu · Bağımsız doğrulama bölgesi aday aşamasında. Doğrulanmış model kapsamı yok.","Eastern Black Sea inventory · Rize terrain and SoilGrids pilot · Geographic holdout pending. No validated model coverage.")}>
      <Feed model={model} path="geography/coverage">{d=><Metrics rows={[[t("Referans il","Reference provinces"),value(model,d.reference_provinces_registered)],[t("PostGIS il kaydı","PostGIS provinces"),value(model,d.database_availability==="AVAILABLE"?d.persisted_province_records:null)],[t("Geçerli geometri","Valid geometry"),value(model,d.database_availability==="AVAILABLE"?d.valid_persisted_geometries:null)]]}/>}</Feed>
    </Panel>
    <Panel title={t("Tarihsel envanter","Historical inventory")} description={t("Çevrimdışı araştırma özeti · Zenodo 15017591","Offline research snapshot · Zenodo 15017591")}><Distribution model={model}/></Panel>
    <div className="ls-stack"><Panel title={t("Bilimsel yeterlilik","Scientific readiness")}><Readiness model={model}/></Panel>
    <Panel title={t("Canlı katalog · PostGIS","Live catalogue · PostGIS")}>
      <Feed model={model} path="events/statistics">{d=><Metrics rows={[[t("Kanonik aday","Canonical candidates"),value(model,d.candidate_event_count)]]}/>}</Feed>
      <Feed model={model} path="inventory/statistics">{d=><Metrics rows={[[t("Kaynak kaydı","Source records"),value(model,d.persisted_inventory_records)]]}/>}</Feed>
    </Panel></div><Associations model={model}/>
    <div style={{gridColumn:"1 / -1"}}><HazardLiveReadinessBanner hazard="landslide" t={t} locale={model.locale}/></div>
    </div><div className="ls-stack"><Boundaries t={t}/><Panel title={t("Açık engeller","Open blockers")}><Blocks model={model}/></Panel></div></div>;
}
