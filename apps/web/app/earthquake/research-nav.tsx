"use client";

import { Activity, ArrowLeft, Boxes, ChevronDown, Database, FlaskConical, Gauge, Globe, Layers3, Moon, Radio, Sun, Waves } from "lucide-react";
import Link from "next/link";
import { useEffect, useId, useRef, useState } from "react";
import { defaults, preferenceStorageKey, readPreferences, type Preferences } from "../workspace/catalog";
import { translator } from "../workspace/strings";
import { BrandMark } from "../workspace/ui";

type ResearchPage = "atlas" | "overview" | "seismicity" | "clustering" | "aftershocks" | "ground-motion" | "sources";

export function researchHref(view: ResearchPage, snapshot?: string | null, hash = "") {
  const path = view === "overview" ? "/earthquake" : `/earthquake/${view}`;
  return path + (snapshot ? `?snapshot=${encodeURIComponent(snapshot)}` : "") + hash;
}

export function useResearchView() {
  const [view, setView] = useState({ preferences: defaults, systemDark: true, requested: null as string | null, ready: false });
  const [anchor, setAnchor] = useState("");
  const { preferences, requested, systemDark } = view;
  const { locale } = preferences;
  const dark = preferences.theme === "dark" || (preferences.theme === "system" && systemDark);
  useEffect(() => {
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const syncLocation = () => {
      setAnchor(window.location.hash);
      setView((previous) => ({ ...previous, ready: true, requested: new URLSearchParams(window.location.search).get("snapshot") }));
    };
    const syncTheme = () => setView((previous) => ({ ...previous, systemDark: media.matches }));
    const frame = window.requestAnimationFrame(() => {
      let saved = defaults;
      try { saved = readPreferences(localStorage.getItem(preferenceStorageKey)); } catch { /* Storage is optional. */ }
      setView((previous) => ({ ...previous, preferences: saved, systemDark: media.matches }));
      syncLocation();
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

  function setPreferences(patch: Partial<Preferences>) {
    const updated = { ...preferences, ...patch };
    setView((previous) => ({ ...previous, preferences: updated }));
    try { localStorage.setItem(preferenceStorageKey, JSON.stringify(updated)); } catch { /* Storage is optional. */ }
  }
  function pickSnapshot(label: string) {
    const url = new URL(window.location.href);
    if (label) url.searchParams.set("snapshot", label);
    else url.searchParams.delete("snapshot");
    if (url.href !== window.location.href) window.history.pushState(null, "", url);
    setView((previous) => ({ ...previous, requested: label || null }));
  }
  return { preferences, dark, locale, requested, anchor, ready: view.ready, setPreferences, pickSnapshot, t: translator(locale) };
}
type View = ReturnType<typeof useResearchView>;

export function ResearchHeader({ model, target, snapshot }: { model: View; target: string; snapshot?: string }) {
  const { t, dark, locale, setPreferences } = model;
  return <>
    <a className="eq-skip" href={`#${target}`}>{t("İçeriğe geç", "Skip to content")}</a>
    <header className="eq-header">
      <Link href="/" className="eq-brand" aria-label={t("AFET360 ana sayfa", "AFET360 home")}><BrandMark/><b>AFET<span>360</span></b></Link>
      <span className="eq-platform">{t("Coğrafi Afet İstihbaratı", "Geospatial Disaster Intelligence")}</span>
      <nav aria-label={t("Platform", "Platform")} className="eq-global">
        <Link href="/"><Layers3 size={16} aria-hidden="true"/>{t("Ana Harita", "Main Map")}</Link>
        <Link href="/live"><Radio size={16} aria-hidden="true"/>{t("Canlı", "Live")}</Link>
        <Link href={researchHref("overview", snapshot)} aria-current="page"><Activity size={16} aria-hidden="true"/>{t("Deprem", "Earthquake")}</Link>
      </nav>
      <div className="eq-actions">
        <button aria-label={`${locale.toUpperCase()} · ${t("Dili İngilizceye değiştir", "Switch language to Turkish")}`}
          onClick={() => setPreferences({ locale: locale === "tr" ? "en" : "tr" })}>{locale.toUpperCase()}</button>
        <button aria-label={dark ? t("Açık tema", "Light theme") : t("Koyu tema", "Dark theme")} onClick={() => setPreferences({ theme: dark ? "light" : "dark" })}>{dark ? <Sun size={18} aria-hidden="true"/> : <Moon size={18} aria-hidden="true"/>}</button>
      </div>
    </header>
  </>;
}

export function ResearchRail({ model, page, snapshot }: { model: View; page: ResearchPage; snapshot?: string }) {
  const { t, anchor } = model;
  const [expanded, setExpanded] = useState(false);
  const menuId = useId();
  const toggle = useRef<HTMLButtonElement>(null);
  const toOverview = (hash: string) => page === "overview" ? hash : researchHref("overview", snapshot, hash);
  const pageLabels = {
    overview: anchor === "#capabilities" ? t("Bilimsel Yetenekler", "Scientific Capabilities") : t("Genel Bakış", "Overview"),
    atlas: t("Deprem Atlası", "Earthquake Atlas"),
    seismicity: t("Sismisite Laboratuvarı", "Seismicity Laboratory"),
    clustering: t("Mekânsal Kümelendirme", "Spatial Clustering"),
    aftershocks: t("Artçı Deprem Laboratuvarı", "Aftershock Laboratory"),
    "ground-motion": t("Yer Hareketi Araştırmaları", "Ground Motion Research"),
    sources: t("Bilimsel Kaynak Merkezi", "Scientific Source Center"),
  };
  return <nav className="eq-rail" aria-label={t("Deprem araştırma menüsü", "Earthquake research navigation")}
    onKeyDown={(event) => {
      if (event.key === "Escape" && expanded && toggle.current?.getClientRects().length) {
        event.stopPropagation();
        setExpanded(false);
        toggle.current.focus();
      }
    }}>
    <span className="eq-nav-title">{t("Araştırma alanları", "Research workspaces")}</span>
    <button type="button" className="eq-rail-toggle" ref={toggle} aria-controls={menuId} aria-expanded={expanded}
      onClick={() => setExpanded((current) => !current)}>
      <span><small>{t("Araştırma alanları", "Research workspaces")}</small>{pageLabels[page]}</span>
      <ChevronDown size={18} aria-hidden="true"/>
    </button>
    <div className="eq-rail-links" id={menuId} data-expanded={expanded} onClick={(event) => {
      if (event.target instanceof Element && event.target.closest("a") && toggle.current?.getClientRects().length) {
        setExpanded(false);
        toggle.current.focus({ preventScroll: true });
      }
    }}>
    <a href={toOverview("#overview")} aria-current={page === "overview" && anchor !== "#capabilities" ? "location" : undefined}><Activity size={17} aria-hidden="true"/>{t("Genel Bakış", "Overview")}</a>
    <Link prefetch={false} href={researchHref("atlas", snapshot)} aria-current={page === "atlas" ? "page" : undefined}><Globe size={17} aria-hidden="true"/>{pageLabels.atlas}</Link>
    <Link prefetch={false} href={researchHref("seismicity", snapshot)} aria-current={page === "seismicity" ? "page" : undefined}><Activity size={17} aria-hidden="true"/>{pageLabels.seismicity}</Link>
    <Link prefetch={false} href={researchHref("clustering", snapshot)} aria-current={page === "clustering" ? "page" : undefined}><Boxes size={17} aria-hidden="true"/>{pageLabels.clustering}</Link>
    <Link prefetch={false} href={researchHref("aftershocks", snapshot)} aria-current={page === "aftershocks" ? "page" : undefined}><Waves size={17} aria-hidden="true"/>{pageLabels.aftershocks}</Link>
    <Link prefetch={false} href={researchHref("ground-motion", snapshot)} aria-current={page === "ground-motion" ? "page" : undefined}><Gauge size={17} aria-hidden="true"/>{pageLabels["ground-motion"]}</Link>
    <a href={toOverview("#capabilities")} aria-current={page === "overview" && anchor === "#capabilities" ? "location" : undefined}><FlaskConical size={17} aria-hidden="true"/>{t("Bilimsel Yetenekler", "Scientific Capabilities")}</a>
    <Link prefetch={false} href={researchHref("sources", snapshot)} aria-current={page === "sources" ? "page" : undefined}><Database size={17} aria-hidden="true"/>{pageLabels.sources}</Link>
    <Link className="eq-back" href="/?mode=earthquake"><ArrowLeft size={15} aria-hidden="true"/>{t("Platform deprem katmanı", "Platform earthquake layer")}</Link>
    </div>
  </nav>;
}
