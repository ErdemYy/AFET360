"use client";

import { ArrowDownRight, ArrowUpRight, ChevronDown, Database, FlaskConical, Globe, RefreshCw } from "lucide-react";
import Link from "next/link";
import { useEffect, useRef } from "react";
import { selectSnapshot } from "../../lib/earthquake";
import { count, time } from "../workspace/strings";
import { AreaPreview, Boundaries, CapabilityExplorer, CatalogueFacts, Completeness, Provenance, ScientificNotes, SourceRegistry, Tag } from "./panels";
import { snapshotName } from "./strings";
import { useIntegration } from "./labs/use-research-read";
import { useAftershock } from "./aftershocks/use-aftershocks";
import { researchHref, ResearchHeader, ResearchRail, useResearchView } from "./research-nav";
import { useOverview } from "./use-overview";
import { EarthquakeLiveSection } from "../live/hazard-live-strip";

export function EarthquakeWorkspace() {
  const products = useIntegration("products");
  const rasters = useIntegration("rasters");
  const cohorts = useAftershock("sequences");
  const view = useResearchView();
  const { preferences, dark, locale, requested, pickSnapshot, t } = view;
  const { remote, retry } = useOverview();
  const data = "data" in remote ? remote.data : undefined;
  const snapshot = data ? selectSnapshot(data, requested) : undefined;
  const restoredSection = useRef(false);
  useEffect(() => {
    if (!data || restoredSection.current) return;
    restoredSection.current = true;
    const hash = window.location.hash;
    if (hash === "#capabilities" || hash === "#sources") document.getElementById(hash.slice(1))?.scrollIntoView();
  }, [data]);

  const errorLabels = {
    offline: t("Tarayıcı çevrimdışı.", "The browser is offline."),
    timeout: t("Araştırma API’si zamanında yanıt vermedi.", "The research API timed out."),
    invalid: t("API yanıtı bilimsel veri sözleşmesiyle uyuşmuyor.", "The API response failed scientific contract validation."),
    upstream: t("Araştırma uç noktası isteği reddetti.", "A research endpoint rejected the request."),
    unavailable: t("Yerel araştırma API’sine bağlanılamadı.", "The local research API is unavailable."),
  };

  return <div className="eq" data-theme={dark ? "dark" : "light"} data-reduced={preferences.reduce} lang={locale}>
    <ResearchHeader model={view} target="overview" snapshot={snapshot?.label}/>
    <div className="eq-shell">
      <ResearchRail model={view} page="overview" snapshot={snapshot?.label}/>
      <main id="overview" className="eq-main" tabIndex={-1}>
        <div className="eq-hero">
          <div className="eq-hero-meta"><Tag tone="research"><FlaskConical size={14} aria-hidden="true"/>{t("Yalnızca araştırma", "Research only")}</Tag><span>{t("Tarihsel katalog", "Historical catalogue")}</span></div>
          <h1>{t("Deprem Araştırmaları", "Earthquake Research")}</h1>
          <p>{t("Ege ve Muğla açıklarında tarihsel sismisiteyi, katalog sürümlerini ve bilimsel veri kaynaklarını inceleyin.", "Explore historical seismicity, catalogue versions and scientific data sources across the Aegean and offshore Muğla.")}</p>
        </div>
        <div className="eq-content">
          <section className="eq-catalogue" aria-labelledby="eq-catalogue-title" aria-busy={remote.state === "loading"}>
              <div className="eq-catalogue-head">
                <div className="eq-catalogue-title"><span className="eq-catalogue-icon"><Database size={20} aria-hidden="true"/></span><div>
                  <h2 id="eq-catalogue-title">{t("Katalog görünümü", "Catalogue overview")}</h2>
                  <span>{t("Sabit tarihsel kesit", "Fixed historical snapshot")}</span>
                </div></div>
                {snapshot?.labels.length ? <label className="eq-select">
                  <span>{t("Katalog snapshot’ı", "Catalogue snapshot")}</span>
                  <select value={snapshot.label} onChange={(event) => pickSnapshot(event.target.value)}>
                    {snapshot.labels.map((label) => <option key={label} value={label}>{snapshotName(t, label)}</option>)}
                  </select><ChevronDown size={15} aria-hidden="true"/>
                </label> : null}
              </div>
              {remote.state === "loading" && <div className="eq-loading" role="status"><span>{t("Araştırma verileri yükleniyor", "Loading research data")}</span><div aria-hidden="true"><i/><i/><i/></div></div>}
              {remote.state === "error" && <div className="eq-error" role="status">
                <span>{errorLabels[remote.reason]} {data && t("Son doğrulanan görünüm gösteriliyor.", "Showing the last validated view.")}</span>
                <button onClick={retry}><RefreshCw size={15} aria-hidden="true"/>{t("Yeniden dene", "Retry")}</button>
              </div>}
              {data && snapshot && (snapshot.labels.length ? <>
                <div className="eq-catalogue-grid">
                  <CatalogueFacts snapshot={snapshot} t={t} locale={locale}/>
                  {snapshot.area ? <AreaPreview area={snapshot.area} all={data.aois.items} locale={locale} t={t}/>
                    : <p className="eq-map eq-map-empty">{t("Bu snapshot için AOI sınırı bulunamadı.", "No AOI extent is available for this snapshot.")}</p>}
                </div>
                <div className="eq-catalogue-foot">
                  <code>{snapshot.label}</code>
                  <Link href={researchHref("atlas", snapshot.label)}><Globe size={15} aria-hidden="true"/>{t("Deprem Atlasını Aç", "Open Earthquake Atlas")} <ArrowUpRight size={15} aria-hidden="true"/></Link>
                  <a href="#sources">{t("Kaynak sicilini incele", "Explore source registry")} <ArrowDownRight size={15} aria-hidden="true"/></a>
                </div>
              </> : <p className="eq-empty">{t("Katalog snapshot’ı bulunamadı.", "No catalogue snapshots are available.")}</p>)}
          </section>
          <div className="eq-context"><Boundaries t={t}/>{data && <div className="eq-context-note">
            <span>{t("Kaynak hazırlığı", "Source readiness")}</span>
            <p>{Object.keys(data.capabilities.source_gates).length} {t("kaynak kapısı", "source gates")} · {Object.values(data.capabilities.source_gates).filter((gate) => gate.startsWith("BLOCKED_")).length} {t("engelli", "blocked")}</p>
            <a className="eq-text-link" href="#sources">{t("Lisans ve erişimi incele", "Review licences and access")} <ArrowUpRight size={15} aria-hidden="true"/></a>
          </div>}<div className="eq-context-note">
            <span>{t("Veri kapsamı", "Data scope")}</span>
            <p>{t("Her snapshot ayrı bir katalog sürümüdür. Ortak olaylar farklı sürümlerde yer alabilir.", "Each snapshot is a distinct catalogue version. An event can appear in multiple versions.")}</p>
            <a className="eq-text-link" href="#capabilities">{t("Yöntemleri incele", "Explore methods")} <ArrowUpRight size={15} aria-hidden="true"/></a>
          </div></div>
          <div className="eq-primary">
            {!data && <section className="eq-section" id="capabilities"><h2>{t("Bilimsel yetenekler", "Scientific capabilities")}</h2>
              <p>{remote.state === "loading" ? t("Veri yükleniyor.", "Loading data.") : t("Yetenek siciline erişilemiyor.", "The capabilities registry is unavailable.")}</p></section>}
            {data && snapshot && <>
              <Completeness snapshot={snapshot} t={t} locale={locale}/>
              <CapabilityExplorer data={data} t={t} locale={locale} delivered={<ul className="eq-integration-inventory">
                <li>{count(locale,data.runs.length)} {t("katalog kesiti", "catalogue snapshots")}</li>
                <li>{count(locale,data.analyses.length)} {t("sismisite çalışması", "seismicity runs")}</li>
                {cohorts.data && <li>{count(locale,cohorts.data.sequences.length)} {t("artçı kohortu", "aftershock cohorts")}</li>}
                {products.data && <li>{count(locale,[...new Map(products.data.products.map(row => [row.intensity_measure_type,row.persisted_curve_count_for_imt])).values()].reduce((sum, value) => sum + value,0))} {t("ESHM20 eğrisi", "ESHM20 curves")}</li>}
                {rasters.data && <li>{count(locale,rasters.data.count)} {t("tehlike rasterı", "hazard rasters")}</li>}
              </ul>}/>
              <SourceRegistry data={data} t={t}/>
              <Provenance snapshot={snapshot} data={data} t={t} locale={locale}/>
            </>}
            {!data && <section className="eq-section" id="sources"><h2>{t("Kaynak merkezi", "Source centre")}</h2>
              <p>{remote.state === "loading" ? t("Veri yükleniyor.", "Loading data.") : t("Kaynak siciline erişilemiyor.", "The source registry is unavailable.")}</p></section>}
            <EarthquakeLiveSection t={t} locale={locale} />
          </div>
        </div>
        <ScientificNotes data={data} t={t} locale={locale}/>
      </main>
    </div>
    <footer className="eq-footer">
      <span><Database size={14} aria-hidden="true"/>{t("İzole yerel araştırma", "Isolated local research")}</span>
      <span>{data ? `${t("API doğrulaması", "API checked")} · ${time(locale, data.checkedAt)} UTC` : t("API doğrulaması bekleniyor", "Awaiting API validation")}</span>
      <span>{t("Otomatik toplama kapalı", "Automatic collection off")}</span>
    </footer>
  </div>;
}
