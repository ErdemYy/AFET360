"use client";

import {
  Activity,
  ArrowLeft,
  ArrowUpRight,
  ChevronDown,
  Waves,
  History,
  Database,
  FlaskConical,
  Globe,
  Layers3,
  Moon,
  Radio,
  ShieldCheck,
  Route,
  Sun,
  Orbit,
  Gauge,
  Building2,
} from "lucide-react";

import Link from "next/link";
import { useEffect, useId, useRef, useState } from "react";
import { researchStates } from "../../lib/tsunami";
import { defaults, readPreferences, type Preferences } from "../workspace/catalog";
import { translator } from "../workspace/strings";
import { BrandMark } from "../workspace/ui";

import { DataPanel } from "./data-panel";
import { screenHref, screens, type ScreenId } from "./screens";
import { TsunamiLiveSeaLevelSection } from "../live/hazard-live-strip";

const storageKey = "afet360-workspace-preferences-v1";
const icons = {
  overview: Waves,
  atlas: Globe,
  history: History,
  bathymetry: Layers3,
  "source-mechanisms": Orbit,
  propagation: Route,
  "sea-level": Gauge,
  inundation: Layers3,
  exposure: Building2,
  verification: FlaskConical,
  sources: Database,
  readiness: Activity,
};
const screenIds = Object.keys(screens) as ScreenId[];

export function TsunamiWorkspace({ screen }: { screen: ScreenId }) {
  const [preferences, setPreferences] = useState(defaults);
  const [systemDark, setSystemDark] = useState(true);
  const [expanded, setExpanded] = useState(false);
  const [active, setActive] = useState(0);
  const menu = useRef<HTMLButtonElement>(null);
  const id = useId();
  useEffect(() => {
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const sync = () => setSystemDark(media.matches);
    const frame = requestAnimationFrame(() => {
      try {
        setPreferences(readPreferences(localStorage.getItem(storageKey)));
      } catch {
        /* Storage is optional. */
      }
      sync();
    });
    media.addEventListener("change", sync);
    return () => {
      cancelAnimationFrame(frame);
      media.removeEventListener("change", sync);
    };
  }, []);
  useEffect(() => {
    document.documentElement.lang = preferences.locale;
    return () => {
      document.documentElement.lang = "tr";
    };
  }, [preferences.locale]);
  const change = (patch: Partial<Preferences>) => {
    const next = { ...preferences, ...patch };
    setPreferences(next);
    try {
      localStorage.setItem(storageKey, JSON.stringify(next));
    } catch {
      /* Storage is optional. */
    }
  };
  const t = translator(preferences.locale);
  const dark = preferences.theme === "dark" || (preferences.theme === "system" && systemDark);
  const current = screens[screen];
  const Icon = icons[screen];
  const navigation = t("Araştırma alanları", "Research workspaces");
  const [endpoint, tr, en] = current.panels[active] ?? current.panels[0];
  return (
    <div
      className="tsunami"
      data-theme={dark ? "dark" : "light"}
      data-reduced={preferences.reduce}
      lang={preferences.locale}
    >
      <a className="eq-skip" href="#tsunami-main">
        {t("İçeriğe geç", "Skip to content")}
      </a>
      <header className="eq-header">
        <Link href="/" className="eq-brand" aria-label={t("AFET360 ana sayfa", "AFET360 home")}>
          <BrandMark />
          <b>
            AFET<span>360</span>
          </b>
        </Link>
        <span className="eq-platform">
          {t("Coğrafi Afet İstihbaratı", "Geospatial Disaster Intelligence")}
        </span>
        <nav className="eq-global" aria-label="AFET360">
          <Link href="/">
            <Layers3 size={16} />
            {t("Ana Harita", "Main Map")}
          </Link>
          <Link href="/live">
            <Radio size={16} />
            {t("Canlı", "Live")}
          </Link>
          <Link href="/tsunami" aria-current={screen === "overview" ? "page" : undefined}>
            <Waves size={16} />
            {t("Tsunami", "Tsunami")}
          </Link>
        </nav>
        <div className="eq-actions">
          <button
            onClick={() => change({ locale: preferences.locale === "tr" ? "en" : "tr" })}
            aria-label={t("Dili İngilizceye değiştir", "Switch language to Turkish")}
          >
            {preferences.locale.toUpperCase()}
          </button>
          <button
            onClick={() => change({ theme: dark ? "light" : "dark" })}
            aria-label={dark ? t("Açık tema", "Light theme") : t("Koyu tema", "Dark theme")}
          >
            {dark ? <Sun size={18} /> : <Moon size={18} />}
          </button>
        </div>
      </header>
      <div className="eq-shell">
        <nav
          className="eq-rail"
          aria-label={navigation}
          onKeyDown={(event) => {
            if (event.key === "Escape" && expanded) {
              setExpanded(false);
              menu.current?.focus();
            }
          }}
        >
          <span className="eq-nav-title">{navigation}</span>
          <button
            className="eq-rail-toggle"
            ref={menu}
            aria-expanded={expanded}
            aria-controls={id}
            onClick={() => setExpanded(!expanded)}
          >
            <span>
              <small>{navigation}</small>
              {screen === "overview" ? t("Genel bakış", "Overview") : t(current.title[0], current.title[1])}
            </span>
            <ChevronDown size={18} />
          </button>
          <div className="eq-rail-links" data-expanded={expanded} id={id}>
            {screenIds.map((item) => {
              const ItemIcon = icons[item];
              return (
                <Link
                  key={item}
                  href={screenHref(item)}
                  prefetch={false}
                  aria-current={item === screen ? "page" : undefined}
                  onClick={() => setExpanded(false)}
                >
                  <ItemIcon size={17} />
                  {item === "overview"
                    ? t("Genel bakış", "Overview")
                    : t(screens[item].title[0], screens[item].title[1])}
                </Link>
              );
            })}
            <Link className="eq-back" href="/">
              <ArrowLeft size={15} />
              {t("Ana araştırma haritası", "Main research map")}
            </Link>
          </div>
        </nav>
        <main id="tsunami-main" className="eq-main" tabIndex={-1}>
          <div className="eq-hero">
            <div className="eq-hero-meta">
              <Icon size={18} />
              <span className="eq-tag" data-tone="research">
                {t("Yalnızca araştırma", "Research only")}
              </span>
              {t(
                "Resmî tsunami uyarısı değildir · Model eğitilmedi ve kalibre edilmedi · Tahmin kapalı",
                "No official tsunami warning · Model untrained and uncalibrated · Forecast inactive",
              )}
            </div>
            <h1>{t(current.title[0], current.title[1])}</h1>
            <p>{t(current.description[0], current.description[1])}</p>
          </div>
          <div className="met-content">
            <div className="met-primary">
              <div className="ts-tabs">
                {current.panels.map(([key, tr, en], i) => (
                  <button key={key} aria-pressed={active === i} onClick={() => setActive(i)}>
                    {t(tr, en)}
                  </button>
                ))}
              </div>
              <label className="met-section-selector">
                {t("Araştırma veri görünümü", "Research data view")}
                <select value={active} onChange={(event) => setActive(Number(event.target.value))}>
                  {current.panels.map(([key, label, english], index) => (
                    <option key={key} value={index}>
                      {t(label, english)}
                    </option>
                  ))}
                </select>
              </label>
              <DataPanel
                screen={screen}
                dark={dark}
                preferences={preferences}
                key={endpoint + active}
                endpoint={endpoint}
                t={t}
                title={t(tr, en)}
              />
              {(screen === "overview" || screen === "sea-level") && (
                <TsunamiLiveSeaLevelSection t={t} locale={preferences.locale} />
              )}
              {screen === "overview" && (
                <section className="met-links" aria-label={navigation}>
                  {screenIds.slice(1).map((item) => {
                    const ItemIcon = icons[item];
                    return (
                      <Link key={item} href={screenHref(item)} prefetch={false}>
                        <ItemIcon size={18} />
                        {t(screens[item].title[0], screens[item].title[1])}
                        <ArrowUpRight size={15} />
                      </Link>
                    );
                  })}
                </section>
              )}
            </div>
            <aside className="eq-inspector">
              <span className="eq-inspector-icon">
                <ShieldCheck size={19} />
              </span>
              <h2>{t("Bilimsel sınırlar", "Scientific boundaries")}</h2>
              <p>{t(current.boundary[0], current.boundary[1])}</p>
              <ul className="met-states">
                {researchStates.slice(0, 5).map((state) => (
                  <li key={state}>
                    <code>{state}</code>
                  </li>
                ))}
              </ul>
              <p>
                {t(
                  "DSM taramaları ve tamponlar tehlike veya tahliye sınırı göstermez. WorldPop 2020 gece nüfusu turizm hareketlerini içermez.",
                  "DSM screens and buffers do not define hazard or evacuation zones. WorldPop 2020 night-time estimates exclude seasonal tourism.",
                )}
              </p>
              <p>
                {t(
                  "Resmî uyarılar için KOERI-RETMC, AFAD ve UNESCO-IOC NEAMTWS duyurularını izleyin.",
                  "Consult KOERI-RETMC, AFAD and UNESCO-IOC NEAMTWS for official warnings.",
                )}
              </p>
              <details>
                <summary>{t("Yayın kısıtları", "Publication limits")}</summary>
                {researchStates.slice(5).map((state) => (
                  <code key={state}>
                    {state.replace("=", " = ")}
                    <br />
                  </code>
                ))}
              </details>
            </aside>
          </div>
        </main>
      </div>
    </div>
  );
}
