import { ArrowUpRight, Database, Globe } from "lucide-react";
import Link from "next/link";
import { floodUrl, row, statistics } from "../../lib/flood";
import { Boundaries, Feed, Metrics, numeric, Panel, Tag, type View } from "./ui";
import { Fields } from "../workspace/ui";
import { HazardLiveReadinessBanner } from "../live/hazard-live-strip";

export function Overview({ model }: { model: View }) {
  const { t, locale } = model;
  return <div className="eq-content"><div className="eq-primary">
    <section className="eq-catalogue">
      <header className="eq-catalogue-head"><div className="eq-catalogue-title">
        <span className="eq-catalogue-icon"><Database size={20} aria-hidden="true"/></span>
        <div><h2>{t("Katalog görünümü", "Catalogue view")}</h2><span>{t("PostGIS üretim kapsamı", "PostGIS production scope")}</span></div>
      </div><Tag>{t("Tarihsel gözlem", "Historical observation")}</Tag></header>
      <div className="eq-catalogue-grid">
        <div className="eq-facts"><Feed model={model} schema={statistics} url={floodUrl("events/statistics")}>{(data) => <>
          <div className="eq-total"><span>{t("Tarihsel olay satırları", "Historical event rows")}</span><strong>{numeric(locale, data.persisted_historical_event_rows)}</strong>
            <small>{data.persisted_historical_event_rows === 0 ? t("Üretim kataloğunda kayıt yok.", "The production catalogue is empty.") : t("Kayıtlı üretim kapsamı", "Persisted production scope")}</small></div>
          <Fields rows={[[t("Üretim kaynak kayıtları", "Production source records"), numeric(locale, data.persisted_production_source_records)],
            [t("Doğrulanmış bağımsız fiziksel olay", "Confirmed independent physical events"), data.confirmed_independent_physical_event_count === null ? t("Bilinmiyor", "Unknown") : numeric(locale, data.confirmed_independent_physical_event_count)],
            [t("Kanonik değerlendirme", "Canonical assessment"), data.canonical_assessment_status]]}/>
        </>}</Feed></div>
        <figure className="eq-map">
          <div className="eq-map-label"><Globe size={16} aria-hidden="true"/>{t("Ulusal araştırma görünümü", "National research view")}<code>EPSG:4326</code></div>
          <svg viewBox="0 0 475 246" role="img" aria-label={t("Türkiye referans görünümü, şematik koordinat kapsamı", "Türkiye reference view, schematic coordinate extent")}>
            <rect className="eq-map-frame" x="45" y="28" width="385" height="165"/>
            {[100, 160, 220, 280, 340, 400].map((x) => <line key={x} x1={x} y1="28" x2={x} y2="193"/>)}
            {[72, 113, 154].map((y) => <line key={y} x1="45" y1={y} x2="430" y2={y}/>)}
            <rect className="eq-map-extent" x="64" y="44" width="351" height="127"/>
            <text className="eq-map-name" x="240" y="113" textAnchor="middle">Türkiye</text>
            <text x="46" y="211">25°</text><text x="402" y="211">45°</text><text x="13" y="34">43°</text><text x="13" y="196">35°</text>
            <path className="eq-map-north" d="M447 58V36l-5 5m5-5 5 5"/>
          </svg>
          <figcaption><span><i/>{t("Türkiye referans sınır kutusu", "Türkiye reference bounding box")}</span><span>{t("Boylam / Enlem", "Longitude / Latitude")}</span></figcaption>
        </figure>
      </div>
      <footer className="eq-catalogue-foot"><Link href="/flood/history">{t("Kataloğu incele", "Explore catalogue")} <ArrowUpRight size={15}/></Link>
        <Link href="/flood/atlas">{t("Taşkın Atlasını Aç", "Open Flood Atlas")} <ArrowUpRight size={15}/></Link>
        <Link href="/flood/sources">{t("Kaynak sicili", "Source registry")} <ArrowUpRight size={15}/></Link></footer>
    </section>
    <div className="eq-section"><Panel title={t("Ulusal coğrafi referans", "National geographic reference")}>
      <Feed model={model} schema={row} url={floodUrl("geography/overview")}>{(data) => <Metrics rows={[
        [t("İl referansları", "Province references"), numeric(locale, data.provinces)],
        [t("SYGM havza metadata kayıtları", "SYGM basin metadata records"), numeric(locale, data.official_basins)],
        [t("Resmî havza geometrileri", "Official basin geometries"), numeric(locale, data.official_basin_geometry_count)],
        ["HydroBASINS L6", numeric(locale, data.hybas_l6)], ["HydroBASINS L8", numeric(locale, data.hybas_l8)],
        [t("Nehir segmentleri", "River reaches"), numeric(locale, data.rivers)],
        [t("Arazi varlıkları", "Terrain assets"), numeric(locale, data.terrain_assets)],
      ]}/>}</Feed>
      <p className="lab-copy">{t("HydroBASINS alternatif araştırma geometrisi sağlar. SYGM sicili havza metadata’sı sağlar.", "HydroBASINS provides alternative research geometry. The SYGM registry provides basin metadata.")}</p>
    </Panel></div>
    <div className="eq-section"><Panel title={t("Bilimsel yetenekler", "Scientific capabilities")}>
      <Feed model={model} schema={row} url={floodUrl("capabilities")}>{(data) => <div className="eq-folds">
        {Array.isArray(data.capabilities) && data.capabilities.flatMap((item) => {
          const parsed = row.safeParse(item);
          if (!parsed.success) return [];
          const capability = parsed.data;
          return <details key={String(capability.capability)}><summary>{String(capability.capability)}<Tag>{String(capability.state)}</Tag></summary>
            <div className="eq-source-detail"><p>{String(capability.authority_status ?? "—")}</p>
              {Array.isArray(capability.limitations) && capability.limitations.map((note) => <p key={String(note)}>{String(note)}</p>)}</div></details>;
        })}
      </div>}</Feed>
    </Panel></div>
    <HazardLiveReadinessBanner hazard="flood" t={t} locale={locale} />
  </div><div className="eq-context">
    <Boundaries t={t}/>
    <div className="eq-context-note"><Feed model={model} schema={row} url={floodUrl("analysis/model-status")}>{(data) => <>
      <h2>{t("Model hazırlığı", "Model readiness")}</h2><Tag tone="limited">{String(data.model_status)}</Tag>
      <p><Link className="eq-text-link" href="/flood/analysis">{t("Yeterlilik kapılarını incele", "Inspect adequacy gates")} <ArrowUpRight size={14}/></Link></p>
    </>}</Feed></div>
  </div></div>;
}
