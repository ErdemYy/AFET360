"use client";

import { Activity, ArrowDownRight, ArrowLeft, ArrowUpRight, Boxes, ChevronDown, Database, FlaskConical, Gauge, Globe, Layers3, Moon, RefreshCw, Sun, Waves } from "lucide-react";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { selectSnapshot } from "../../lib/earthquake";
import { defaults, preferenceStorageKey, readPreferences, type Preferences } from "../workspace/catalog";
import { time, translator } from "../workspace/strings";
import { BrandMark } from "../workspace/ui";
import { AreaPreview, Boundaries, CapabilityExplorer, CatalogueFacts, Completeness, Provenance, ScientificNotes, SourceRegistry, Tag } from "./panels";
import { snapshotName } from "./strings";
import { useOverview } from "./use-overview";

export function EarthquakeWorkspace() {
  const [view, setView] = useState({ preferences: defaults, systemDark: true, requested: null as string | null });
  const { preferences, systemDark, requested } = view;
  const { locale } = preferences;
  const dark = preferences.theme === "dark" || (preferences.theme === "system" && systemDark);
  const [anchor, setAnchor] = useState("");
  const planned = useRef<HTMLDetailsElement>(null);
  const { remote, retry } = useOverview();
  const data = "data" in remote ? remote.data : undefined;
  const snapshot = data ? selectSnapshot(data, requested) : undefined;
  const t = translator(locale);

  useEffect(() => {
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const syncLocation = () => {
      setAnchor(window.location.hash);
      setView((previous) => ({ ...previous, requested: new URLSearchParams(window.location.search).get("snapshot") }));
    };
    const syncTheme = () => setView((previous) => ({ ...previous, systemDark: media.matches }));
    const frame = window.requestAnimationFrame(() => {
      let saved = defaults;
      try { saved = readPreferences(localStorage.getItem(preferenceStorageKey)); } catch { /* Storage is optional. */ }
      setView((previous) => ({ ...previous, preferences: saved, systemDark: media.matches }));
      syncLocation();
      if (planned.current && window.matchMedia("(max-width: 860px)").matches) planned.current.open = false;
    });
    media.addEventListener("change", syncTheme);
    window.addEventListener("hashchange", syncLocation);
    window.addEventListener("popstate", syncLocation);
    return () => {
      window.cancelAnimationFrame(frame);
      media.removeEventListener("change", syncTheme);
      window.removeEventListener("hashchange", syncLocation);
      window.removeEventListener("popstate", syncLocation);
      document.documentElement.lang = "tr";
    };
  }, []);
  useEffect(() => { document.documentElement.lang = locale; }, [locale]);
  useEffect(() => {
    if (data && window.location.hash && !window.scrollY) {
      document.getElementById(window.location.hash.slice(1))?.scrollIntoView();
    }
  }, [data]);

  function setPreferences(patch: Partial<Preferences>) {
    const updated = { ...preferences, ...patch };
    setView({ ...view, preferences: updated });
    try { localStorage.setItem(preferenceStorageKey, JSON.stringify(updated)); } catch { /* Storage is optional. */ }
  }

  function pickSnapshot(label: string) {
    const url = new URL(window.location.href);
    url.searchParams.set("snapshot", label);
    window.history.replaceState(null, "", url);
    setView({ ...view, requested: label });
  }

  const future = [
    [Globe, t("Deprem Atlası", "Earthquake Atlas")],
    [Activity, t("Sismisite Laboratuvarı", "Seismicity Laboratory")],
    [Boxes, t("Mekânsal Kümelendirme", "Spatial Clustering")],
    [Waves, t("Artçı Deprem Laboratuvarı", "Aftershock Laboratory")],
    [Gauge, t("Yer Hareketi Araştırmaları", "Ground Motion Research")],
  ] as const;
  const errorLabels = {
    offline: t("Tarayıcı çevrimdışı.", "The browser is offline."),
    timeout: t("Araştırma API’si zamanında yanıt vermedi.", "The research API timed out."),
    invalid: t("API yanıtı bilimsel veri sözleşmesiyle uyuşmuyor.", "The API response failed scientific contract validation."),
    upstream: t("Araştırma uç noktası isteği reddetti.", "A research endpoint rejected the request."),
    unavailable: t("Yerel araştırma API’sine bağlanılamadı.", "The local research API is unavailable."),
  };

  return <div className="eq" data-theme={dark ? "dark" : "light"} data-reduced={preferences.reduce} lang={locale}>
    <a className="eq-skip" href="#overview">{t("İçeriğe geç", "Skip to content")}</a>
    <header className="eq-header">
      <Link href="/" className="eq-brand" aria-label={t("AFET360 ana sayfa", "AFET360 home")}><BrandMark/><b>AFET<span>360</span></b></Link>
      <span className="eq-platform">{t("Coğrafi Afet İstihbaratı", "Geospatial Disaster Intelligence")}</span>
      <nav aria-label={t("Platform", "Platform")} className="eq-global">
        <Link href="/"><Layers3 size={16} aria-hidden="true"/>{t("Ana Harita", "Main Map")}</Link>
        <Link href="/earthquake" aria-current="page"><Activity size={16} aria-hidden="true"/>{t("Deprem", "Earthquake")}</Link>
      </nav>
      <div className="eq-actions">
        <button aria-label={t("Dili İngilizceye değiştir", "Switch language to Turkish")} onClick={() => setPreferences({ locale: locale === "tr" ? "en" : "tr" })}>{locale.toUpperCase()}</button>
        <button aria-label={dark ? t("Açık tema", "Light theme") : t("Koyu tema", "Dark theme")} onClick={() => setPreferences({ theme: dark ? "light" : "dark" })}>{dark ? <Sun size={18} aria-hidden="true"/> : <Moon size={18} aria-hidden="true"/>}</button>
      </div>
    </header>
    <div className="eq-shell">
      <nav className="eq-rail" aria-label={t("Deprem araştırma menüsü", "Earthquake research navigation")}>
        <span className="eq-nav-title">{t("Araştırma alanları", "Research workspaces")}</span>
        <a href="#overview" aria-current={!["#sources", "#capabilities"].includes(anchor) ? "location" : undefined}><Activity size={17} aria-hidden="true"/>{t("Genel Bakış", "Overview")}</a>
        <a href="#capabilities" aria-current={anchor === "#capabilities" ? "location" : undefined}><FlaskConical size={17} aria-hidden="true"/>{t("Bilimsel Yetenekler", "Scientific Capabilities")}</a>
        <a href="#sources" aria-current={anchor === "#sources" ? "location" : undefined}><Database size={17} aria-hidden="true"/>{t("Bilimsel Kaynak Merkezi", "Scientific Source Centre")}</a>
        <details className="eq-rail-future" ref={planned} open>
          <summary className="eq-nav-title">{t("Planlanan alanlar", "Planned workspaces")}</summary>
          <ul>{future.map(([Icon, label]) => <li key={label}><Icon size={17} aria-hidden="true"/><span>{label}<small>{t("Başlatılmadı", "Not started")}</small></span></li>)}</ul>
        </details>
        <Link className="eq-back" href="/?mode=earthquake"><ArrowLeft size={15} aria-hidden="true"/>{t("Platform deprem katmanı", "Platform earthquake layer")}</Link>
      </nav>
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
                <div className="eq-catalogue-foot"><code>{snapshot.label}</code><a href="#sources">{t("Kaynak sicilini incele", "Explore source registry")} <ArrowDownRight size={15} aria-hidden="true"/></a></div>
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
              <CapabilityExplorer data={data} t={t} locale={locale}/>
              <SourceRegistry data={data} t={t}/>
              <Provenance snapshot={snapshot} data={data} t={t} locale={locale}/>
            </>}
            {!data && <section className="eq-section" id="sources"><h2>{t("Kaynak merkezi", "Source centre")}</h2>
              <p>{remote.state === "loading" ? t("Veri yükleniyor.", "Loading data.") : t("Kaynak siciline erişilemiyor.", "The source registry is unavailable.")}</p></section>}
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
