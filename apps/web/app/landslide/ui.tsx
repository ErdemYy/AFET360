"use client";

import { Activity, ArrowLeft, ChevronDown, Database, FlaskConical, Globe, Layers3, Moon, Radio, ShieldCheck, Sun, Mountain } from "lucide-react";
import Link from "next/link";
import { useEffect, useId, useRef, useState, type ReactNode } from "react";

import { defaults, preferenceStorageKey, readPreferences } from "../workspace/catalog";
import { translator, type Translate } from "../workspace/strings";
import { BrandMark, Fields } from "../workspace/ui";

export const pages = {
  overview: ["Genel Bakış", "Overview", Activity],
  atlas: ["Heyelan Atlası", "Landslide Atlas", Globe],
  history: ["Tarihsel Envanter", "Historical Inventory", Database],
  terrain: ["Arazi ve Yamaç Birimleri", "Terrain and Slope Units", Mountain],
  triggers: ["Yağış ve Tetikleyiciler", "Rainfall and Triggers", Activity],
  analysis: ["Bilimsel Analiz Laboratuvarı", "Scientific Analysis Laboratory", FlaskConical],
  sources: ["Bilimsel Kaynak Merkezi", "Scientific Source Center", Database],
} as const;
export type Screen = keyof typeof pages;
const href = (screen: Screen) => screen === "overview" ? "/landslide" : "/landslide/" + screen;

function usePreferences() {
  const [preferences, save] = useState(defaults);
  const [systemDark, setSystemDark] = useState(true);
  useEffect(() => {
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const sync = () => setSystemDark(media.matches);
    const frame = requestAnimationFrame(() => {
      try { save(readPreferences(localStorage.getItem(preferenceStorageKey))); } catch { /* Storage is optional. */ }
      sync();
    });
    media.addEventListener("change", sync);
    return () => { cancelAnimationFrame(frame); media.removeEventListener("change", sync); };
  }, []);
  useEffect(() => {
    document.documentElement.lang = preferences.locale;
    return () => { document.documentElement.lang = "tr"; };
  }, [preferences.locale]);
  const change = (patch: Partial<typeof defaults>) => {
    const next = { ...preferences, ...patch };
    save(next);
    try { localStorage.setItem(preferenceStorageKey, JSON.stringify(next)); } catch { /* Storage is optional. */ }
  };
  return { preferences, change, locale: preferences.locale, t: translator(preferences.locale),
    dark: preferences.theme === "dark" || (preferences.theme === "system" && systemDark) };
}
export type View = ReturnType<typeof usePreferences>;

export function Shell({ screen, children }: { screen: Screen; children: (model: View) => ReactNode }) {
  const model = usePreferences();
  const { t, locale, dark, preferences, change } = model;
  const [expanded, setExpanded] = useState(false);
  const toggle = useRef<HTMLButtonElement>(null);
  const id = useId();
  const [tr, en] = pages[screen];
  const atlas = screen === "atlas";
  const navigation = t("Araştırma alanları", "Research workspaces");
  return <div className={`landslide eq-lab ${atlas ? "eq-atlas" : screen === "sources" || screen === "terrain" ? "eq-research-workspace" : ""}`} data-theme={dark ? "dark" : "light"} data-reduced={preferences.reduce} lang={locale}>
    <a className="eq-skip" href="#landslide-main">{t("İçeriğe geç", "Skip to content")}</a>
    <header className="eq-header">
      <Link href="/" className="eq-brand" aria-label={t("AFET360 ana sayfa", "AFET360 home")}><BrandMark/><b>AFET<span>360</span></b></Link>
      <span className="eq-platform">{t("Coğrafi Afet İstihbaratı", "Geospatial Disaster Intelligence")}</span>
      <nav className="eq-global" aria-label={t("Platform", "Platform")}>
        <Link href="/"><Layers3 size={16} aria-hidden="true"/>{t("Ana Harita", "Main Map")}</Link>
        <Link href="/live"><Radio size={16} aria-hidden="true"/>{t("Canlı", "Live")}</Link>
        <Link href="/landslide" aria-current="page"><Mountain size={16} aria-hidden="true"/>{t("Heyelan", "Landslide")}</Link>
      </nav>
      <div className="eq-actions">
        <button onClick={() => change({ locale: locale === "tr" ? "en" : "tr" })} aria-label={t("Dili İngilizceye değiştir", "Switch language to Turkish")}>{locale.toUpperCase()}</button>
        <button onClick={() => change({ theme: dark ? "light" : "dark" })} aria-label={dark ? t("Açık tema", "Light theme") : t("Koyu tema", "Dark theme")}>{dark ? <Sun size={18}/> : <Moon size={18}/>}</button>
        {preferences.theme !== "system" && <button onClick={() => change({ theme: "system" })} aria-label={t("Sistem teması", "System theme")}>A</button>}
      </div>
    </header>
    <div className={`eq-shell ${atlas ? "atlas-shell" : ""}`}>
      <nav className="eq-rail" aria-label={navigation} onKeyDown={(event) => {
        if (event.key === "Escape" && expanded) { setExpanded(false); toggle.current?.focus(); }
      }}>
        <span className="eq-nav-title">{navigation}</span>
        <button className="eq-rail-toggle" ref={toggle} aria-expanded={expanded} aria-controls={id} onClick={() => setExpanded(!expanded)}>
          <span><small>{navigation}</small>{t(tr, en)}</span><ChevronDown size={18} aria-hidden="true"/>
        </button>
        <div className="eq-rail-links" id={id} data-expanded={expanded}>
          {Object.entries(pages).map(([key, [label, english, Icon]]) => <Link key={key} href={href(key as Screen)} prefetch={false} aria-current={key === screen ? "page" : undefined} onClick={() => setExpanded(false)}><Icon size={17} aria-hidden="true"/>{t(label, english)}</Link>)}
          <Link className="eq-back" href="/"><ArrowLeft size={15} aria-hidden="true"/>{t("Ana araştırma haritası", "Main research map")}</Link>
        </div>
      </nav>
      <main id="landslide-main" className={`eq-main ${atlas ? "atlas-main" : ""}`} tabIndex={-1}>{children(model)}</main>
    </div>
  </div>;
}

export function Tag({ children, tone = "research" }: { children: ReactNode; tone?: "research" | "good" | "limited" }) {
  return <span className="eq-tag" data-tone={tone}>{children}</span>;
}
export function Hero({ screen, t }: { screen: Screen; t: Translate }) {
  const [tr, en, Icon] = pages[screen];
  const descriptions = {
    overview: t("Türkiye genelinde coğrafi referansları, tarihsel heyelan envanterini ve bilimsel veri kaynaklarını inceleyin.", "Explore Türkiye’s geographic references, historical landslide inventory and scientific data sources."),
    atlas: t("Türkiye coğrafi referansı · WGS84", "Türkiye geographic reference · WGS84"),
    history: t("Olay zamanı, kaynak kanıtı ve mekânsal hassasiyet bilgisiyle üretim kataloğunu sorgulayın.", "Query the production catalogue with event time, source evidence and spatial precision."),
    triggers: t("Yağış epizotlarında olay öncesi koşulları ve olay dönemini karşılaştırın.", "Compare antecedent conditions and rainfall during each episode."),
    terrain: t("Rize pilotu · Yüzey şekilleri, hidroloji ve toprak özellikleri", "Rize pilot · Landforms, hydrology and soil properties"),
    analysis: t("Tarihsel kayıtların zaman dağılımı, mekânsal inceleme kapsamı ve model yeterlilik kapıları.", "Temporal distributions, spatial analysis scope and model adequacy gates for historical records."),
    sources: t("Kaynak erişimini, veri haklarını, kaynak kökenini ve kalite denetimlerini inceleyin.", "Review source access, data rights, provenance and quality checks."),
  };
  const title = screen === "overview" ? t("Heyelan Araştırmaları", "Landslide Research") : t(tr, en);
  return screen === "atlas" ? <div className="atlas-heading"><div><h1>{title}</h1><p><Tag>{t("Yalnızca araştırma", "Research only")}</Tag>{descriptions.atlas}</p></div></div>
    : <div className="eq-hero"><div className="eq-hero-meta"><Icon size={17} aria-hidden="true"/><Tag>{t("Yalnızca araştırma", "Research only")}</Tag>{t("Heyelan araştırmaları", "Landslide research")}</div>
      <h1>{title}</h1><p>{descriptions[screen]}</p></div>;
}
export function Boundaries({ t }: { t: Translate }) {
  return <aside className="eq-inspector"><span className="eq-inspector-icon"><ShieldCheck size={19} aria-hidden="true"/></span>
    <h2>{t("Bilimsel sınırlar", "Scientific boundaries")}</h2>
    <p>{t("Coğrafi referans kapsamı, olay gözlem kapsamından bağımsızdır. Bu yüzey araştırma verilerini sunar.", "Geographic reference coverage is independent of event observation coverage. This workspace presents research data.")}</p>
    <Fields rows={[[t("Uyarılar", "Warnings"), t("Resmî uyarı bu çalışma alanında yayımlanmaz.", "Official warnings are outside this workspace.")],
      [t("Operasyonel kullanım", "Operational use"), t("Araştırma kapsamıyla sınırlı", "Limited to research")]]}/>
  </aside>;
}
export function Panel({ title, description, wide, children }: { title: string; description?: string; wide?: boolean; children: ReactNode }) {
  return <section className={`lab-panel ${wide ? "lab-wide" : ""}`}><header><h2>{title}</h2>{description && <p>{description}</p>}</header>{children}</section>;
}
export function Records({ caption, columns, rows }: { caption: string; columns: string[]; rows: ReactNode[][] }) {
  return <div className="lab-table-scroll" role="region" aria-label={caption} tabIndex={0}><table className="lab-table">
    <caption className="lab-visually-hidden">{caption}</caption>
    <thead><tr>{columns.map((column) => <th key={column} scope="col">{column}</th>)}</tr></thead>
    <tbody>{rows.map(([name, ...values], index) => <tr key={index}><th scope="row">{name}</th>
      {values.map((value, cell) => <td key={cell}>{value ?? "—"}</td>)}</tr>)}</tbody>
  </table></div>;
}
export function Metrics({ rows }: { rows: [string, ReactNode][] }) {
  return <dl className="lab-metrics">{rows.map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl>;
}
