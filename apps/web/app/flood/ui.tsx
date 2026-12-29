"use client";

import { Activity, ArrowLeft, ChevronDown, Database, FlaskConical, Globe, Layers3, Moon, Radio, ShieldCheck, Sun, Waves } from "lucide-react";
import Link from "next/link";
import { useEffect, useId, useMemo, useRef, useState, type ReactNode } from "react";
import { z } from "zod";
import { envelope, FloodError, floodRead, type Envelope, type Row } from "../../lib/flood";
import { defaults, preferenceStorageKey, readPreferences } from "../workspace/catalog";
import { count, time, translator, type Translate } from "../workspace/strings";
import { BrandMark, Fields } from "../workspace/ui";

export const pages = {
  overview: ["Genel Bakış", "Overview", Activity],
  atlas: ["Sel ve Taşkın Atlası", "Flood Atlas", Globe],
  history: ["Tarihsel Katalog", "Historical Catalogue", Database],
  hydrology: ["Hidroloji ve Arazi", "Hydrology and Terrain", Waves],
  analysis: ["Bilimsel Analiz Laboratuvarı", "Scientific Analysis Laboratory", FlaskConical],
  sources: ["Bilimsel Kaynak Merkezi", "Scientific Source Center", Database],
} as const;
export type Screen = keyof typeof pages;
const href = (screen: Screen) => screen === "overview" ? "/flood" : "/flood/" + screen;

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
  return <div className={`flood eq-lab ${atlas ? "eq-atlas" : screen === "sources" || screen === "hydrology" ? "eq-research-workspace" : ""}`} data-theme={dark ? "dark" : "light"} data-reduced={preferences.reduce} lang={locale}>
    <a className="eq-skip" href="#flood-main">{t("İçeriğe geç", "Skip to content")}</a>
    <header className="eq-header">
      <Link href="/" className="eq-brand" aria-label={t("AFET360 ana sayfa", "AFET360 home")}><BrandMark/><b>AFET<span>360</span></b></Link>
      <span className="eq-platform">{t("Coğrafi Afet İstihbaratı", "Geospatial Disaster Intelligence")}</span>
      <nav className="eq-global" aria-label={t("Platform", "Platform")}>
        <Link href="/"><Layers3 size={16} aria-hidden="true"/>{t("Ana Harita", "Main Map")}</Link>
        <Link href="/live"><Radio size={16} aria-hidden="true"/>{t("Canlı", "Live")}</Link>
        <Link href="/flood" aria-current="page"><Waves size={16} aria-hidden="true"/>{t("Sel ve Taşkın", "Flood")}</Link>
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
      <main id="flood-main" className={`eq-main ${atlas ? "atlas-main" : ""}`} tabIndex={-1}>{children(model)}</main>
    </div>
  </div>;
}

export function Tag({ children, tone = "research" }: { children: ReactNode; tone?: "research" | "good" | "limited" }) {
  return <span className="eq-tag" data-tone={tone}>{children}</span>;
}
export function Hero({ screen, t }: { screen: Screen; t: Translate }) {
  const [tr, en, Icon] = pages[screen];
  const descriptions = {
    overview: t("Türkiye genelinde coğrafi referansları, tarihsel taşkın kataloğunu ve bilimsel veri kaynaklarını inceleyin.", "Explore Türkiye’s geographic references, historical flood catalogue and scientific data sources."),
    atlas: t("Türkiye coğrafi referansı · WGS84", "Türkiye geographic reference · WGS84"),
    history: t("Olay zamanı, kaynak kanıtı ve mekânsal hassasiyet bilgisiyle üretim kataloğunu sorgulayın.", "Query the production catalogue with event time, source evidence and spatial precision."),
    hydrology: t("Havza sicilini, akarsu ağını, il ilişkilerini ve pilot arazi ürünlerini inceleyin.", "Explore basin metadata, river networks, province relations and pilot terrain products."),
    analysis: t("Tarihsel kayıtların zaman dağılımı, mekânsal inceleme kapsamı ve model yeterlilik kapıları.", "Temporal distributions, spatial analysis scope and model adequacy gates for historical records."),
    sources: t("Kaynak erişimini, veri haklarını, kaynak kökenini ve kalite denetimlerini inceleyin.", "Review source access, data rights, provenance and quality checks."),
  };
  const title = screen === "overview" ? t("Sel ve Taşkın Araştırmaları", "Flood Research") : t(tr, en);
  return screen === "atlas" ? <div className="atlas-heading"><div><h1>{title}</h1><p><Tag>{t("Yalnızca araştırma", "Research only")}</Tag>{descriptions.atlas}</p></div></div>
    : <div className="eq-hero"><div className="eq-hero-meta"><Icon size={17} aria-hidden="true"/><Tag>{t("Yalnızca araştırma", "Research only")}</Tag>{t("Sel ve taşkın araştırmaları", "Flood research")}</div>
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
export const numeric = (locale: View["locale"], value: unknown, digits = 0) => typeof value === "number" && Number.isFinite(value) ? count(locale, value, digits) : "—";
export const when = (model: View, value: unknown) => typeof value === "string" && Number.isFinite(Date.parse(value)) ? time(model.locale, value) + " UTC" : model.t("Bilinmiyor", "Unknown");
export function valueText(value: unknown, t: Translate): string {
  if (value == null) return t("Bilinmiyor", "Unknown");
  if (typeof value === "boolean") return value ? t("Evet", "Yes") : t("Hayır", "No");
  if (Array.isArray(value)) return value.length ? value.map((item) => valueText(item, t)).join(" · ") : "—";
  return typeof value === "object" ? JSON.stringify(value) : String(value);
}
export function Detail({ data, t }: { data: Row; t: Translate }) {
  return <Fields rows={Object.entries(data).filter(([key]) => !/storage|file_path|local_path|raw_payload/i.test(key)).map(([key, value]) => [key.replaceAll("_", " "), valueText(value, t)])}/>;
}
export function Provenance({ data, model }: { data: Envelope<unknown>; model: View }) {
  const { t } = model;
  return <details className="lab-disclosure"><summary>{t("Kapsam, kaynak ve veri kökeni", "Scope, source and provenance")}</summary>
    <Fields rows={[[t("API sürümü / faz", "API version / phase"), data.api_version + " / " + data.phase],
      [t("Üretim zamanı", "Generated at"), when(model, data.generated_at)],
      [t("Veri sınıfı", "Data classification"), data.output_class], [t("Veri kökeni", "Data origin"), data.data_origin],
      [t("Yetenek durumu", "Capability"), data.capability_state]]}/>
    <Detail data={data.provenance} t={t}/>
    {data.limitations.length > 0 && <ul>{data.limitations.map((note) => <li key={note}>{note}</li>)}</ul>}
  </details>;
}
type Result<T> = { key: string; data?: T; error?: number };
export function useRead<T>(url: string, schema: z.ZodType<T>) {
  const [attempt, retry] = useState(0);
  const [result, setResult] = useState<Result<T>>();
  const key = url + "#" + attempt;
  useEffect(() => {
    if (!url) return;
    const controller = new AbortController();
    floodRead(url, schema, controller.signal).then(
      (data) => { if (!controller.signal.aborted) setResult({ key, data }); },
      (error) => { if (!controller.signal.aborted) setResult((old) => ({ key, error: error instanceof FloodError ? error.status : 502, data: old?.key.startsWith(url + "#") ? old.data : undefined })); },
    );
    return () => controller.abort();
  }, [key, url, schema]);
  const current = result?.key === key ? result : undefined;
  const data = current?.data ?? (result?.key.startsWith(url + "#") ? result.data : undefined);
  return { data, loading: Boolean(url) && !current, error: current?.error, retry: () => retry((n) => n + 1) };
}
export function ReadState({ read, t }: { read: ReturnType<typeof useRead<unknown>>; t: Translate }) {
  if (read.loading) return <p className="lab-status" role="status">{t("Araştırma verileri yükleniyor…", "Loading research data…")}</p>;
  if (!read.error) return null;
  const message = ({
    404: t("Kayıt bulunamadı.", "Record not found."),
    413: t("Yanıt sınırı aşıldı. Görünümü veya kayıt kapsamını daraltın.", "Response limit exceeded. Narrow the map view or query."),
    422: t("Sorgu sunucu tarafından reddedildi.", "The server rejected the query."),
    502: t("Yanıt sözleşmesi doğrulanamadı.", "The response contract could not be validated."),
    503: t("Araştırma API’sine erişilemiyor.", "Research API unavailable."),
  } as Record<number, string>)[read.error] ?? t("Veri alınamadı.", "Data could not be loaded.");
  return <div className="lab-status" role="status">{read.data ? t("Önceki yanıt gösteriliyor. ", "Showing a previous response. ") : null}{message} <code>HTTP {read.error}</code>
    <button onClick={read.retry}>{t("Yeniden dene", "Retry")}</button></div>;
}
export function Feed<T>({ url, schema, model, children }: { url: string; schema: z.ZodType<T>; model: View; children: (data: T) => ReactNode }) {
  const contract = useMemo(() => envelope(schema), [schema]);
  const read = useRead(url, contract);
  return <><ReadState read={read} t={model.t}/>{read.data && <>
    {read.data.capability_state !== "AVAILABLE" && <Tag tone="limited">{read.data.capability_state}</Tag>}
    {children(read.data.data)}<Provenance data={read.data} model={model}/>
  </>}</>;
}
export function Metrics({ rows }: { rows: [string, ReactNode][] }) {
  return <dl className="lab-metrics">{rows.map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl>;
}
