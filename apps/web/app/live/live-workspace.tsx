"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import dynamic from "next/dynamic";
import Link from "next/link";
import {
  Activity,
  ArrowLeft,
  ChevronDown,
  Clock,
  CloudSun,
  Database,
  Globe,
  Layers3,
  Moon,
  Radio,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  Sun,
  Waves,
} from "lucide-react";
import {
  PILOT_CITIES,
  clearLiveCache,
  fetchLive,
  formatBytes,
  formatDurationSeconds,
  hazardLabel,
  liveErrorMessage,
  liveStatusLabel,
  statusTone,
  type LiveAcquisitionsHistoryResponse,
  type LiveAdaptersReadinessResponse,
  type LiveCoverageResponse,
  type LiveEarthquakeItem,
  type LiveEarthquakesResponse,
  type LiveFreshnessResponse,
  type LiveMeteorologyForecastsResponse,
  type LiveObservationRevisionsResponse,
  type LiveObservationsResponse,
  type LiveRetrievalsLatestResponse,
  type LiveSchedulerJobsResponse,
  type LiveSeaLevelAvailabilityResponse,
  type LiveSourcesHealthResponse,
  type LiveStatusResponse,
} from "../../lib/live";
import { defaults, preferenceStorageKey, readPreferences, type Preferences } from "../workspace/catalog";
import { count, time, translator } from "../workspace/strings";
import { BrandMark } from "../workspace/ui";
import { MeteorologyForecastCharts, SeaLevelSeriesChart } from "./live-charts";
import type { LiveMapSelection } from "./live-map";
import "./live.css";

const LiveMap = dynamic(() => import("./live-map"), { ssr: false });

type LiveTab = "overview" | "earthquakes" | "meteorology" | "sea-level" | "health" | "runtime";

const TABS: Array<{ id: LiveTab; tr: string; en: string }> = [
  { id: "overview", tr: "Canlı Harita & Kontrol Merkezi", en: "Live Map & Control Center" },
  { id: "earthquakes", tr: "Canlı Depremler (USGS)", en: "Live Earthquakes (USGS)" },
  { id: "meteorology", tr: "Meteoroloji (5 Pilot)", en: "Meteorology (5 Pilots)" },
  { id: "sea-level", tr: "Deniz Seviyesi (IOC)", en: "Sea Level (IOC)" },
  { id: "health", tr: "Kaynak Sağlığı & Tazelik (30)", en: "Source Health & Freshness (30)" },
  { id: "runtime", tr: "Zamanlayıcı & Edinim Geçmişi", en: "Scheduler & Acquisition Audit" },
];

const HAZARDS = [
  "all",
  "earthquake",
  "meteorology",
  "tsunami",
  "flood",
  "landslide",
  "drought",
  "avalanche",
  "wildfire",
] as const;

export function LiveWorkspace() {
  const [preferences, setPreferences] = useState(defaults);
  const [systemDark, setSystemDark] = useState(true);
  const [tab, setTab] = useState<LiveTab>("overview");
  const [railExpanded, setRailExpanded] = useState(false);

  // Filters
  const [hazardFilter, setHazardFilter] = useState<string>("all");
  const [minMagnitude, setMinMagnitude] = useState<string>("");
  const [debouncedMinMag, setDebouncedMinMag] = useState<string>("");
  const [pilotCity, setPilotCity] = useState<string>("TR_ISTANBUL_PILOT");
  const [selectedStation, setSelectedStation] = useState<string>("");
  const [pollingEnabled, setPollingEnabled] = useState<boolean>(false);

  // Map layer toggles
  const [showEarthquakes, setShowEarthquakes] = useState(true);
  const [showMeteorology, setShowMeteorology] = useState(true);
  const [showSeaLevel, setShowSeaLevel] = useState(true);
  const [selection, setSelection] = useState<LiveMapSelection | null>(null);

  // Data states
  const [statusData, setStatusData] = useState<LiveStatusResponse | null>(null);
  const [healthData, setHealthData] = useState<LiveSourcesHealthResponse | null>(null);
  const [freshnessData, setFreshnessData] = useState<LiveFreshnessResponse | null>(null);
  const [coverageData, setCoverageData] = useState<LiveCoverageResponse | null>(null);
  const [retrievalsData, setRetrievalsData] = useState<LiveRetrievalsLatestResponse | null>(null);
  const [earthquakesData, setEarthquakesData] = useState<LiveEarthquakesResponse | null>(null);
  const [forecastsData, setForecastsData] = useState<LiveMeteorologyForecastsResponse | null>(null);
  const [seaLevelAvail, setSeaLevelAvail] = useState<LiveSeaLevelAvailabilityResponse | null>(null);
  const [seaLevelObs, setSeaLevelObs] = useState<LiveObservationsResponse | null>(null);
  const [historyData, setHistoryData] = useState<LiveAcquisitionsHistoryResponse | null>(null);
  const [schedulerData, setSchedulerData] = useState<LiveSchedulerJobsResponse | null>(null);
  const [adaptersData, setAdaptersData] = useState<LiveAdaptersReadinessResponse | null>(null);
  const [revisionsData, setRevisionsData] = useState<LiveObservationRevisionsResponse | null>(null);

  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [refreshTick, setRefreshTick] = useState(0);
  const menuRef = useRef<HTMLButtonElement>(null);

  const locale = preferences.locale;
  const t = useMemo(() => translator(locale), [locale]);
  const dark = preferences.theme === "dark" || (preferences.theme === "system" && systemDark);

  useEffect(() => {
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const sync = () => setSystemDark(media.matches);
    const frame = requestAnimationFrame(() => {
      try {
        setPreferences(readPreferences(localStorage.getItem(preferenceStorageKey)));
      } catch {
        /* optional */
      }
      sync();
      const params = new URLSearchParams(window.location.search);
      const qTab = params.get("tab") as LiveTab | null;
      if (qTab && TABS.some((x) => x.id === qTab)) setTab(qTab);
      const qHazard = params.get("hazard");
      if (qHazard && HAZARDS.includes(qHazard as (typeof HAZARDS)[number])) {
        setHazardFilter(qHazard);
      }
    });
    media.addEventListener("change", sync);
    return () => {
      cancelAnimationFrame(frame);
      media.removeEventListener("change", sync);
    };
  }, []);

  useEffect(() => {
    document.documentElement.lang = locale;
    return () => {
      document.documentElement.lang = "tr";
    };
  }, [locale]);

  // Debounce minMagnitude filter
  useEffect(() => {
    const timer = setTimeout(() => setDebouncedMinMag(minMagnitude), 300);
    return () => clearTimeout(timer);
  }, [minMagnitude]);

  const changePrefs = (patch: Partial<Preferences>) => {
    const next = { ...preferences, ...patch };
    setPreferences(next);
    try {
      localStorage.setItem(preferenceStorageKey, JSON.stringify(next));
    } catch {
      /* optional */
    }
  };

  // Visibility-aware controlled polling (NEVER polls when tab is hidden)
  useEffect(() => {
    if (!pollingEnabled) return;
    const interval = setInterval(() => {
      if (document.visibilityState === "visible") {
        setRefreshTick((n) => n + 1);
      }
    }, 60_000);
    return () => clearInterval(interval);
  }, [pollingEnabled]);

  useEffect(() => {
    const ac = new AbortController();
    const bypassCache = refreshTick > 0;
    const hzParam = hazardFilter === "all" ? undefined : hazardFilter;
    const eqParams: Record<string, string | number | undefined> = {
      limit: 50,
      offset: 0,
      min_magnitude: debouncedMinMag ? Number(debouncedMinMag) : undefined,
    };
    Promise.all([
      fetchLive<LiveStatusResponse>("status", { signal: ac.signal, bypassCache }),
      fetchLive<LiveSourcesHealthResponse>("sources/health", {
        params: { hazard_module: hzParam },
        signal: ac.signal,
        bypassCache,
      }),
      fetchLive<LiveFreshnessResponse>("freshness", {
        params: { hazard_module: hzParam },
        signal: ac.signal,
        bypassCache,
      }),
      fetchLive<LiveCoverageResponse>("coverage", { signal: ac.signal, bypassCache }),
      fetchLive<LiveRetrievalsLatestResponse>("retrievals/latest", {
        params: { hazard_module: hzParam },
        signal: ac.signal,
        bypassCache,
      }),
      fetchLive<LiveEarthquakesResponse>("earthquakes", {
        params: eqParams,
        signal: ac.signal,
        bypassCache,
      }).catch(() => null),
      fetchLive<LiveSeaLevelAvailabilityResponse>("sea-level/availability", {
        params: { limit: 100 },
        signal: ac.signal,
        bypassCache,
      }).catch(() => null),
      fetchLive<LiveAcquisitionsHistoryResponse>("acquisitions/history", {
        params: { limit: 30, offset: 0 },
        signal: ac.signal,
        bypassCache,
      }).catch(() => null),
      fetchLive<LiveSchedulerJobsResponse>("scheduler/jobs", {
        params: { hazard_module: hzParam },
        signal: ac.signal,
        bypassCache,
      }).catch(() => null),
      fetchLive<LiveAdaptersReadinessResponse>("adapters/readiness", {
        params: { hazard_module: hzParam },
        signal: ac.signal,
        bypassCache,
      }),
    ])
      .then(([st, hl, fr, cov, ret, eq, sea, hist, sch, adp]) => {
        if (ac.signal.aborted) return;
        setStatusData(st);
        setHealthData(hl);
        setFreshnessData(fr);
        setCoverageData(cov);
        setRetrievalsData(ret);
        setEarthquakesData(eq);
        setSeaLevelAvail(sea);
        setHistoryData(hist);
        setSchedulerData(sch);
        setAdaptersData(adp);
        if (sea?.measurement_stations?.length) {
          setSelectedStation((prev) => prev || sea.measurement_stations![0].station_code);
        }
        setErrorMsg(null);
      })
      .catch((err) => {
        if (!ac.signal.aborted) {
          setErrorMsg(liveErrorMessage(t, err));
        }
      })
      .finally(() => {
        if (!ac.signal.aborted) setLoading(false);
      });
    return () => ac.abort();
  }, [hazardFilter, debouncedMinMag, locale, t, refreshTick]);

  // Fetch 48h meteorology forecasts for selected pilot city
  useEffect(() => {
    const ac = new AbortController();
    fetchLive<LiveMeteorologyForecastsResponse>("meteorology/forecasts", {
      params: { location_key: pilotCity, limit: 60, offset: 0 },
      signal: ac.signal,
      bypassCache: refreshTick > 0,
    })
      .then((res) => {
        if (!ac.signal.aborted) setForecastsData(res);
      })
      .catch(() => {
        if (!ac.signal.aborted) setForecastsData(null);
      });
    return () => ac.abort();
  }, [pilotCity, refreshTick]);

  // Fetch real sea-level observations for selected station
  useEffect(() => {
    if (!selectedStation) return;
    const ac = new AbortController();
    fetchLive<LiveObservationsResponse>("observations", {
      params: {
        source_id: "ts_ioc_slsmf_stations",
        record_type: "OBSERVATION",
        location_key: selectedStation,
        limit: 200,
      },
      signal: ac.signal,
      bypassCache: refreshTick > 0,
    })
      .then((res) => {
        if (!ac.signal.aborted) setSeaLevelObs(res);
      })
      .catch(() => {
        if (!ac.signal.aborted) setSeaLevelObs(null);
      });
    return () => ac.abort();
  }, [selectedStation, refreshTick]);

  // Fetch earthquake revision history when an earthquake is selected
  const selectedEq: LiveEarthquakeItem | null =
    selection?.kind === "earthquake" ? selection.item : null;

  useEffect(() => {
    if (!selectedEq) return;
    const ac = new AbortController();
    fetchLive<LiveObservationRevisionsResponse>(`observations/${selectedEq.id}/revisions`, {
      params: { limit: 20 },
      signal: ac.signal,
    })
      .then((res) => {
        if (!ac.signal.aborted) setRevisionsData(res);
      })
      .catch(() => {
        if (!ac.signal.aborted) setRevisionsData(null);
      });
    return () => ac.abort();
  }, [selectedEq]);

  const measurementStationCodes = useMemo(
    () => new Set((seaLevelAvail?.measurement_stations ?? []).map((s) => s.station_code)),
    [seaLevelAvail],
  );

  const selectedId = selection
    ? selection.kind === "earthquake"
      ? `eq-${selection.item.id}`
      : selection.kind === "meteorology"
        ? `met-${selection.locationKey}`
        : `sea-${selection.stationCode}`
    : null;

  const runtime = statusData?.scheduler_runtime ?? schedulerData?.scheduler_runtime;

  const handleManualRefresh = () => {
    clearLiveCache();
    setRefreshTick((n) => n + 1);
  };

  return (
    <div
      className="eq live-center"
      data-theme={dark ? "dark" : "light"}
      data-reduced={preferences.reduce}
      lang={locale}
      data-testid="live-workspace"
    >
      <a className="eq-skip" href="#live-main">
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
        <nav className="eq-global" aria-label={t("Platform", "Platform")}>
          <Link href="/">
            <Layers3 size={16} aria-hidden="true" />
            {t("Ana Harita", "Main Map")}
          </Link>
          <Link href="/live" aria-current="page">
            <Radio size={16} aria-hidden="true" />
            {t("Canlı İzleme", "Live Monitoring")}
          </Link>
        </nav>
        <div className="eq-actions">
          <button
            type="button"
            aria-label={t("Dili değiştir", "Switch language")}
            onClick={() => changePrefs({ locale: locale === "tr" ? "en" : "tr" })}
          >
            {locale.toUpperCase()}
          </button>
          <button
            type="button"
            aria-label={dark ? t("Açık tema", "Light theme") : t("Koyu tema", "Dark theme")}
            onClick={() => changePrefs({ theme: dark ? "light" : "dark" })}
          >
            {dark ? <Sun size={18} aria-hidden="true" /> : <Moon size={18} aria-hidden="true" />}
          </button>
        </div>
      </header>

      <div className="eq-shell">
        <nav className="eq-rail" aria-label={t("Canlı izleme görünümleri", "Live monitoring views")}>
          <span className="eq-nav-title">{t("Canlı İzleme Merkezi", "Live Control Center")}</span>
          <button
            type="button"
            className="eq-rail-toggle"
            ref={menuRef}
            aria-expanded={railExpanded}
            onClick={() => setRailExpanded((v) => !v)}
          >
            <span>
              <small>{t("Canlı İzleme", "Live Monitoring")}</small>
              {t(
                TABS.find((x) => x.id === tab)?.tr ?? "",
                TABS.find((x) => x.id === tab)?.en ?? "",
              )}
            </span>
            <ChevronDown size={18} aria-hidden="true" />
          </button>
          <div className="eq-rail-links" data-expanded={railExpanded}>
            {TABS.map((item) => (
              <button
                key={item.id}
                type="button"
                className="live-btn"
                style={{ justifyContent: "flex-start", width: "100%", border: "none", background: "transparent" }}
                aria-current={tab === item.id ? "page" : undefined}
                data-active={tab === item.id}
                onClick={() => {
                  setTab(item.id);
                  setRailExpanded(false);
                }}
              >
                {item.id === "overview" && <Globe size={16} aria-hidden="true" />}
                {item.id === "earthquakes" && <Activity size={16} aria-hidden="true" />}
                {item.id === "meteorology" && <CloudSun size={16} aria-hidden="true" />}
                {item.id === "sea-level" && <Waves size={16} aria-hidden="true" />}
                {item.id === "health" && <ShieldCheck size={16} aria-hidden="true" />}
                {item.id === "runtime" && <Clock size={16} aria-hidden="true" />}
                <span>{t(item.tr, item.en)}</span>
              </button>
            ))}
            <Link className="eq-back" href="/">
              <ArrowLeft size={15} aria-hidden="true" />
              {t("Ana araştırma haritası", "Main research map")}
            </Link>
          </div>
        </nav>

        <main id="live-main" className="eq-main" tabIndex={-1}>
          <div className="eq-hero">
            <div className="eq-hero-meta">
              <Radio size={17} aria-hidden="true" />
              <span className="eq-tag" data-tone="research">
                {t("Yalnızca salt okunur canlı veri", "Read-only live data")}
              </span>
              <span>
                {t(
                  "Resmî erken uyarı veya aktif tahmin sistemi değildir",
                  "Not an official early warning or active forecast system",
                )}
              </span>
            </div>
            <h1>{t("Canlı İzleme ve Veri Kontrol Merkezi", "Live Monitoring & Data Control Center")}</h1>
            <p>
              {t(
                "USGS ComCat gerçek deprem olayları, Open-Meteo 5 pilot nokta tahminleri, UNESCO IOC deniz seviyesi ölçümleri ve 30 kayıtlı kaynağın sağlık, tazelik ve zamanlayıcı durumu.",
                "Real USGS ComCat earthquake events, Open-Meteo 5 pilot point forecasts, UNESCO IOC sea-level measurements, and health, freshness, and scheduler status across 30 registered sources.",
              )}
            </p>
          </div>

          <div className="live-banner" role="region" aria-label={t("Bilimsel ve çalışma zamanı sınırları", "Scientific and runtime boundaries")}>
            <div className="live-banner-badges">
              <span className="live-badge" data-tone="research">
                {statusData?.model_status ?? "MODEL_NOT_TRAINED"}
              </span>
              <span className="live-badge" data-tone="research">
                {statusData?.model_readiness ?? "NOT_MODEL_READY"}
              </span>
              <span className="live-badge" data-tone="research">
                {statusData?.calibration_status ?? "NOT_CALIBRATED"}
              </span>
              <span className="live-badge" data-tone="limited">
                forecast_active=false · official_warning=false
              </span>
              <span className="live-badge" data-tone={statusTone(runtime?.runtime_state ?? "STOPPED_CONFIG_DISABLED")}>
                {t("Zamanlayıcı", "Scheduler")}: {liveStatusLabel(t, runtime?.runtime_state ?? "STOPPED_CONFIG_DISABLED")}
              </span>
            </div>
            <div className="live-banner-badges">
              <button
                type="button"
                className="live-btn"
                aria-pressed={pollingEnabled}
                onClick={() => setPollingEnabled((v) => !v)}
              >
                <Clock size={14} aria-hidden="true" />
                {pollingEnabled
                  ? t("Otomatik Yenileme Açık (60s)", "Auto-Poll On (60s)")
                  : t("Otomatik Yenileme Kapalı", "Auto-Poll Off")}
              </button>
              <button type="button" className="live-btn" onClick={handleManualRefresh} disabled={loading}>
                <RefreshCw size={14} aria-hidden="true" />
                {t("Şimdi Yenile", "Refresh Now")}
              </button>
            </div>
          </div>

          {errorMsg && (
            <div className="live-error" role="alert">
              <span>{errorMsg}</span>
              <button type="button" className="live-btn" onClick={handleManualRefresh}>
                {t("Yeniden dene", "Retry")}
              </button>
            </div>
          )}

          {/* Global summary strip */}
          <div className="live-summary-row">
            <div className="live-stat-card">
              <small>{t("Kayıtlı Kaynak", "Registered Sources")}</small>
              <strong className="mono">{statusData?.registered_sources ?? "—"}</strong>
              <span>
                {statusData
                  ? `${statusData.permitted_open_sources} ${t("açık", "open")} · ${statusData.fail_closed_restricted_sources} ${t("kilitli", "locked")}`
                  : "—"}
              </span>
            </div>
            <div className="live-stat-card">
              <small>{t("Canlı Deprem (USGS)", "Live Earthquakes (USGS)")}</small>
              <strong className="mono" data-testid="live-eq-count">
                {earthquakesData ? count(locale, earthquakesData.total) : "—"}
              </strong>
              <span>{t("Olay tespiti · Tahmin değil", "Event detection · Not prediction")}</span>
            </div>
            <div className="live-stat-card">
              <small>{t("Meteoroloji Pilotları", "Meteorology Pilots")}</small>
              <strong className="mono">5 · 48h</strong>
              <span>{t("Dış sağlayıcı (Open-Meteo)", "External provider (Open-Meteo)")}</span>
            </div>
            <div className="live-stat-card">
              <small>{t("Deniz Seviyesi (IOC)", "Sea Level (IOC)")}</small>
              <strong className="mono">
                {seaLevelAvail ? count(locale, seaLevelAvail.sea_level_measurement_count) : "—"}
              </strong>
              <span>
                {seaLevelAvail
                  ? `${seaLevelAvail.station_catalog_count} ${t("katalog istasyonu", "catalog stations")}`
                  : "—"}
              </span>
            </div>
          </div>

          {/* TAB 1: OVERVIEW & MAP */}
          {tab === "overview" && (
            <div className="live-grid">
              <section className="live-panel" aria-label={t("Türkiye canlı veri haritası", "Türkiye live data map")}>
                <div className="live-panel-head">
                  <h2>
                    <Globe size={16} aria-hidden="true" />
                    {t("Türkiye Merkezli Canlı Veri Haritası", "Türkiye-Centered Live Data Map")}
                  </h2>
                  <div className="live-map-toggles">
                    <button
                      type="button"
                      className="live-btn"
                      aria-pressed={showEarthquakes}
                      onClick={() => setShowEarthquakes((v) => !v)}
                    >
                      {t("Depremler (USGS)", "Earthquakes (USGS)")}
                    </button>
                    <button
                      type="button"
                      className="live-btn"
                      aria-pressed={showMeteorology}
                      onClick={() => setShowMeteorology((v) => !v)}
                    >
                      {t("Meteoroloji (5 Pilot)", "Meteorology (5 Pilots)")}
                    </button>
                    <button
                      type="button"
                      className="live-btn"
                      aria-pressed={showSeaLevel}
                      onClick={() => setShowSeaLevel((v) => !v)}
                    >
                      {t("Deniz Seviyesi (IOC)", "Sea Level (IOC)")}
                    </button>
                  </div>
                </div>
                <p className="live-subtext">
                  {t(
                    "Harita yalnızca gerçek edinilmiş olayları, 5 ayrık meteoroloji pilot noktasını ve UNESCO IOC istasyonlarını gösterir. Mevcut olmayan risk alanları veya ulusal kesintisiz tahmin katmanı uydurulmaz.",
                    "Map shows only real acquired events, 5 discrete meteorology pilot points, and UNESCO IOC stations. No unverified risk zones or interpolated national forecast grids are fabricated.",
                  )}
                </p>
                <LiveMap
                  dark={dark}
                  earthquakes={earthquakesData?.items ?? []}
                  stations={seaLevelAvail?.stations ?? []}
                  measurementStationCodes={measurementStationCodes}
                  showEarthquakes={showEarthquakes}
                  showMeteorology={showMeteorology}
                  showSeaLevel={showSeaLevel}
                  selectedId={selectedId}
                  onSelect={(sel) => {
                    setSelection(sel);
                    if (sel.kind === "meteorology") setPilotCity(sel.locationKey);
                    if (sel.kind === "sea-level" && sel.hasMeasurements) {
                      setSelectedStation(sel.stationCode);
                    }
                  }}
                  t={t}
                />
                <div className="live-map-legend">
                  <span>
                    <i className="live-legend-dot" style={{ background: "#ef4444" }} />
                    {t("USGS Deprem (M≥4.5)", "USGS Earthquake (M≥4.5)")}
                  </span>
                  <span>
                    <i className="live-legend-dot" style={{ background: "#fb7185" }} />
                    {t("USGS Deprem (M<4.5)", "USGS Earthquake (M<4.5)")}
                  </span>
                  <span>
                    <i className="live-legend-dot" style={{ background: "#f59e0b" }} />
                    {t("Open-Meteo 5 Pilot Nokta (Ayrık)", "Open-Meteo 5 Pilot Points (Discrete)")}
                  </span>
                  <span>
                    <i className="live-legend-dot" style={{ background: "#06b6d4" }} />
                    {t("IOC İstasyon (Gerçek Ölçüm)", "IOC Station (Real Measurements)")}
                  </span>
                  <span>
                    <i className="live-legend-dot" style={{ background: "#64748b" }} />
                    {t("IOC İstasyon (Yalnız Katalog)", "IOC Station (Catalog Only)")}
                  </span>
                </div>
              </section>

              <aside className="live-panel" aria-label={t("Olay ve istasyon ayrıntısı", "Event and station details")}>
                <div className="live-panel-head">
                  <h3>{t("Seçili Kayıt Ayrıntısı", "Selected Record Detail")}</h3>
                  {selection && (
                    <button type="button" className="live-btn" onClick={() => setSelection(null)}>
                      {t("Temizle", "Clear")}
                    </button>
                  )}
                </div>

                {!selection && (
                  <>
                    <p className="live-subtext">
                      {t(
                        "Haritadan bir deprem noktası, meteoroloji pilot şehri veya deniz seviyesi istasyonu seçin.",
                        "Select an earthquake marker, meteorology pilot city, or sea-level station on the map.",
                      )}
                    </p>
                    <h4 style={{ margin: "12px 0 6px", fontSize: 13 }}>
                      {t("Son Gerçek Deprem Kayıtları", "Latest Real Earthquake Records")}
                    </h4>
                    {(earthquakesData?.items ?? []).slice(0, 6).map((eq) => (
                      <button
                        key={eq.id}
                        type="button"
                        className="live-btn"
                        style={{ width: "100%", justifyContent: "space-between", marginBottom: 6 }}
                        onClick={() => setSelection({ kind: "earthquake", item: eq })}
                      >
                        <span>
                          <strong>M{eq.magnitude?.toFixed(1) ?? "—"}</strong> · {(eq.place ?? eq.provider_event_id).slice(0, 26)}
                        </span>
                        <span className="mono" style={{ fontSize: 11 }}>
                          r{eq.revision_count}
                        </span>
                      </button>
                    ))}
                    <h4 style={{ margin: "12px 0 6px", fontSize: 13 }}>
                      {t("Afet Bazlı Canlı Kapsam", "Live Coverage by Hazard")}
                    </h4>
                    <dl className="live-detail-dl">
                      {coverageData &&
                        Object.entries(coverageData.by_hazard).map(([hz, stat]) => (
                          <div key={hz}>
                            <dt>{hazardLabel(t, hz)}</dt>
                            <dd className="mono">
                              {stat.acquired}/{stat.total} {t("edinildi", "acq")} · {stat.fail_closed_restricted} {t("kilitli", "locked")}
                            </dd>
                          </div>
                        ))}
                    </dl>
                  </>
                )}

                {selection?.kind === "earthquake" && (
                  <div>
                    <div className="live-banner-badges" style={{ marginBottom: 8 }}>
                      <span className="live-badge" data-tone="research">LIVE_EVENT_DETECTION</span>
                      <span className="live-badge" data-tone="limited">official_warning=false</span>
                    </div>
                    <dl className="live-detail-dl">
                      <div><dt>{t("Konum", "Location")}</dt><dd>{selection.item.place ?? "—"}</dd></div>
                      <div><dt>{t("Büyüklük", "Magnitude")}</dt><dd className="mono">{selection.item.magnitude ?? "—"} {selection.item.mag_type ?? ""}</dd></div>
                      <div><dt>{t("Derinlik", "Depth")}</dt><dd className="mono">{selection.item.depth_km != null ? `${selection.item.depth_km} km` : "—"}</dd></div>
                      <div><dt>{t("Olay Zamanı", "Event Time")}</dt><dd className="mono">{selection.item.event_time_utc ?? "—"}</dd></div>
                      <div><dt>{t("Yayın Zamanı", "Publication")}</dt><dd className="mono">{selection.item.publication_time_utc ?? "—"}</dd></div>
                      <div><dt>{t("Revizyon Zamanı", "Revision")}</dt><dd className="mono">{selection.item.revision_available_at_utc ?? "—"}</dd></div>
                      <div><dt>{t("Edinim Zamanı", "Retrieved")}</dt><dd className="mono">{selection.item.retrieval_time_utc ?? "—"}</dd></div>
                      <div><dt>{t("Kaynak / QC", "Source / QC")}</dt><dd className="mono">{selection.item.source_id} · {selection.item.qc_status}</dd></div>
                    </dl>
                    <h4 style={{ margin: "12px 0 6px", fontSize: 13 }}>
                      {t("Revizyon Geçmişi", "Revision History")} ({revisionsData?.count ?? 0})
                    </h4>
                    {revisionsData && revisionsData.items.length > 0 ? (
                      <div className="live-table-wrap">
                        <table className="live-table">
                          <thead>
                            <tr>
                              <th>#</th>
                              <th>{t("Değer", "Value")}</th>
                              <th>{t("Edinim", "Retrieved")}</th>
                            </tr>
                          </thead>
                          <tbody>
                            {revisionsData.items.map((rev) => (
                              <tr key={rev.id}>
                                <td className="mono">r{rev.revision_seq}</td>
                                <td className="mono">{rev.value ?? "—"} {rev.unit ?? ""}</td>
                                <td className="mono">{rev.retrieval_time_utc ? time(locale, rev.retrieval_time_utc) : "—"}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    ) : (
                      <p className="live-subtext">{t("Revizyon kaydı yükleniyor veya yok.", "Loading or no revision records.")}</p>
                    )}
                  </div>
                )}

                {selection?.kind === "meteorology" && (
                  <div>
                    <div className="live-banner-badges" style={{ marginBottom: 8 }}>
                      <span className="live-badge" data-tone="limited">NOT_CALIBRATED</span>
                      <span className="live-badge" data-tone="limited">strict_as_of_eligible=false</span>
                    </div>
                    <dl className="live-detail-dl">
                      <div><dt>{t("Pilot Nokta", "Pilot Point")}</dt><dd>{t(PILOT_CITIES[selection.locationKey]?.tr ?? selection.locationKey, PILOT_CITIES[selection.locationKey]?.en ?? selection.locationKey)}</dd></div>
                      <div><dt>{t("Sağlayıcı", "Provider")}</dt><dd>Open-Meteo (External Forecast)</dd></div>
                      <div><dt>{t("Kayıt Sayısı", "Forecast Hours")}</dt><dd className="mono">{forecastsData?.count ?? "—"}</dd></div>
                    </dl>
                    <button
                      type="button"
                      className="live-btn"
                      style={{ marginTop: 10, width: "100%", justifyContent: "center" }}
                      onClick={() => setTab("meteorology")}
                    >
                      {t("48 Saatlik Grafikleri Aç", "Open 48-Hour Charts")}
                    </button>
                  </div>
                )}

                {selection?.kind === "sea-level" && (
                  <div>
                    <div className="live-banner-badges" style={{ marginBottom: 8 }}>
                      <span className="live-badge" data-tone={selection.hasMeasurements ? "good" : "limited"}>
                        {selection.hasMeasurements ? t("Gerçek Ölçüm Mevcut", "Real Measurements") : t("Yalnız Katalog", "Catalog Only")}
                      </span>
                    </div>
                    <dl className="live-detail-dl">
                      <div><dt>{t("İstasyon Kodu", "Station Code")}</dt><dd className="mono">{selection.stationCode.toUpperCase()}</dd></div>
                      <div><dt>{t("Kaynak", "Source")}</dt><dd>UNESCO IOC SLSMF</dd></div>
                      <div><dt>{t("Dikey Datum", "Vertical Datum")}</dt><dd className="mono">UNVERIFIED_STATION_DATUM</dd></div>
                    </dl>
                    <button
                      type="button"
                      className="live-btn"
                      style={{ marginTop: 10, width: "100%", justifyContent: "center" }}
                      onClick={() => setTab("sea-level")}
                    >
                      {t("Deniz Seviyesi Görünümünü Aç", "Open Sea-Level View")}
                    </button>
                  </div>
                )}
              </aside>
            </div>
          )}

          {/* TAB 2: LIVE EARTHQUAKES */}
          {tab === "earthquakes" && (
            <section className="live-panel">
              <div className="live-panel-head">
                <h2>
                  <Activity size={16} aria-hidden="true" />
                  {t("Gerçek Canlı Depremler (USGS ComCat)", "Real Live Earthquakes (USGS ComCat)")}
                </h2>
                <div className="live-controls" style={{ marginBottom: 0 }}>
                  <label className="live-field">
                    <span>{t("Min. Büyüklük", "Min. Magnitude")}</span>
                    <input
                      type="number"
                      step="0.5"
                      min="0"
                      max="9"
                      placeholder="2.0"
                      value={minMagnitude}
                      onChange={(e) => setMinMagnitude(e.target.value)}
                    />
                  </label>
                </div>
              </div>
              <div className="live-notice">
                {t(
                  "Gerçek zamanlı deprem olayı tespiti; tarihsel deprem kataloğu, tehlike araştırması ve artçı deprem analizinden kesin olarak ayrılır. earthquake_prediction_active=false · official_warning=false.",
                  "Live earthquake event detection is strictly separated from historical catalogues, hazard research, and aftershock analysis. earthquake_prediction_active=false · official_warning=false.",
                )}
              </div>
              {!earthquakesData ? (
                <p className="live-subtext">{t("Deprem verisi yüklenemedi veya veritabanı erişilemiyor.", "Earthquake data unavailable or database offline.")}</p>
              ) : earthquakesData.items.length === 0 ? (
                <p className="live-subtext">{t("Filtreye uyan canlı deprem kaydı bulunamadı (CONNECTED_EMPTY).", "No live earthquakes match the filter (CONNECTED_EMPTY).")}</p>
              ) : (
                <div className="live-table-wrap">
                  <table className="live-table">
                    <thead>
                      <tr>
                        <th>{t("Büyüklük", "Magnitude")}</th>
                        <th>{t("Konum", "Location")}</th>
                        <th>{t("Koordinat", "Coords")}</th>
                        <th>{t("Derinlik", "Depth")}</th>
                        <th>{t("Olay Zamanı", "Event Time")}</th>
                        <th>{t("Yayın / Revizyon", "Pub / Rev")}</th>
                        <th>{t("Edinim", "Retrieved")}</th>
                        <th>{t("Durum", "Status")}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {earthquakesData.items.map((eq) => (
                        <tr
                          key={eq.id}
                          data-selected={selectedEq?.id === eq.id}
                          style={{ cursor: "pointer" }}
                          onClick={() => setSelection({ kind: "earthquake", item: eq })}
                        >
                          <td className="mono"><strong>{eq.magnitude?.toFixed(1) ?? "—"} {eq.mag_type ?? ""}</strong></td>
                          <td>{eq.place ?? eq.provider_event_id}</td>
                          <td className="mono">{eq.latitude?.toFixed(3)}, {eq.longitude?.toFixed(3)}</td>
                          <td className="mono">{eq.depth_km != null ? `${eq.depth_km.toFixed(1)} km` : "—"}</td>
                          <td className="mono">{eq.event_time_utc ? `${time(locale, eq.event_time_utc)} UTC` : "—"}</td>
                          <td className="mono">r{eq.revision_count} · {eq.publication_time_utc ? time(locale, eq.publication_time_utc) : "—"}</td>
                          <td className="mono">{eq.retrieval_time_utc ? time(locale, eq.retrieval_time_utc) : "—"}</td>
                          <td>
                            <span className="live-badge" data-tone={eq.is_late_arriving ? "limited" : "good"}>
                              {eq.qc_status}{eq.is_late_arriving ? " · LATE" : ""}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
              {selectedEq && revisionsData && (
                <div className="live-panel" style={{ marginTop: 12 }}>
                  <div className="live-panel-head">
                    <h3>{t("Revizyon Geçmişi", "Revision History")} · {selectedEq.provider_event_id}</h3>
                  </div>
                  <div className="live-table-wrap">
                    <table className="live-table">
                      <thead>
                        <tr>
                          <th>Seq</th>
                          <th>Revision ID</th>
                          <th>{t("Büyüklük", "Mag")}</th>
                          <th>{t("Revizyon Zamanı", "Revision Time")}</th>
                          <th>{t("Sıra Dışı / Geç", "Out-of-Order / Late")}</th>
                        </tr>
                      </thead>
                      <tbody>
                        {revisionsData.items.map((r) => (
                          <tr key={r.id}>
                            <td className="mono">{r.revision_seq}</td>
                            <td className="mono">{r.revision_id}</td>
                            <td className="mono">{r.value ?? "—"} {r.unit ?? ""}</td>
                            <td className="mono">{r.revision_available_at_utc ?? "—"}</td>
                            <td>{r.is_out_of_order ? "OUT_OF_ORDER " : ""}{r.is_late_arriving ? "LATE_ARRIVING" : "NORMAL"}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </section>
          )}

          {/* TAB 3: METEOROLOGY 5 PILOT POINTS */}
          {tab === "meteorology" && (
            <section className="live-panel">
              <div className="live-panel-head">
                <h2>
                  <CloudSun size={16} aria-hidden="true" />
                  {t("Open-Meteo Gerçek Sağlayıcı Tahminleri (5 Pilot Nokta · 48 Saat)", "Open-Meteo Real Provider Forecasts (5 Pilot Points · 48h)")}
                </h2>
                <label className="live-field">
                  <span>{t("Pilot Nokta", "Pilot Point")}</span>
                  <select value={pilotCity} onChange={(e) => setPilotCity(e.target.value)}>
                    {Object.entries(PILOT_CITIES).map(([k, c]) => (
                      <option key={k} value={k}>{t(c.tr, c.en)}</option>
                    ))}
                  </select>
                </label>
              </div>
              <div className="live-notice">
                {t(
                  "Bu grafikler dış sağlayıcı (Open-Meteo) tahminleridir; AFET360 tarafından eğitilmiş model çıktısı veya Türkiye geneli kesintisiz grid değildir. strict_as_of_eligible=false · NOT_CALIBRATED · MODEL_NOT_TRAINED.",
                  "These charts show external provider (Open-Meteo) forecasts — not an AFET360-trained model or continuous national grid. strict_as_of_eligible=false · NOT_CALIBRATED · MODEL_NOT_TRAINED.",
                )}
              </div>
              <MeteorologyForecastCharts items={forecastsData?.items ?? []} locale={locale} t={t} />
            </section>
          )}

          {/* TAB 4: SEA LEVEL & TSUNAMI */}
          {tab === "sea-level" && (
            <section className="live-panel">
              <div className="live-panel-head">
                <h2>
                  <Waves size={16} aria-hidden="true" />
                  {t("UNESCO IOC Deniz Seviyesi İstasyonları ve Ölçümleri", "UNESCO IOC Sea-Level Stations & Measurements")}
                </h2>
              </div>
              <div className="live-notice">
                {t(
                  "İstasyon kataloğu gerçek deniz seviyesi ölçümü değildir. Doğrulanmamış dikey datumlar birleştirilmez, eksik ölçümler arasında interpolasyon yapılmaz ve otomatik tsunami uyarısı üretilmez (official_warning=false).",
                  "Station catalog metadata is not a real sea-level measurement. Unverified vertical datums are never merged, missing data is never interpolated, and no automated tsunami warning is issued (official_warning=false).",
                )}
              </div>
              {seaLevelAvail && (
                <>
                  <div className="live-banner-badges" style={{ marginBottom: 12 }}>
                    <span className="live-badge" data-tone={statusTone(seaLevelAvail.station_catalog_status)}>
                      {t("Katalog İstasyonları", "Catalog Stations")}: {seaLevelAvail.station_catalog_count} ({liveStatusLabel(t, seaLevelAvail.station_catalog_status)})
                    </span>
                    <span className="live-badge" data-tone={statusTone(seaLevelAvail.sea_level_measurements_status)}>
                      {t("Gerçek Ölçümler", "Real Measurements")}: {count(locale, seaLevelAvail.sea_level_measurement_count)} ({liveStatusLabel(t, seaLevelAvail.sea_level_measurements_status)})
                    </span>
                    <span className="live-badge" data-tone={statusTone(seaLevelAvail.data_freshness_status)}>
                      {t("Tazelik", "Freshness")}: {liveStatusLabel(t, seaLevelAvail.data_freshness_status)}
                    </span>
                  </div>
                  <div className="live-controls">
                    <label className="live-field">
                      <span>{t("İstasyon Seçimi (Ölçüm / Katalog)", "Select Station (Measurements / Catalog)")}</span>
                      <select value={selectedStation} onChange={(e) => setSelectedStation(e.target.value)}>
                        {(seaLevelAvail.measurement_stations ?? []).map((ms) => (
                          <option key={ms.station_code} value={ms.station_code}>
                            ★ {ms.station_code.toUpperCase()} — {ms.observation_count} {t("gerçek ölçüm", "real obs")}
                          </option>
                        ))}
                        {seaLevelAvail.stations
                          .filter((s) => !measurementStationCodes.has(s.station_code))
                          .slice(0, 30)
                          .map((s) => (
                            <option key={s.station_code} value={s.station_code}>
                              {s.station_code.toUpperCase()} — {s.location ?? s.country ?? "Catalog Only"} ({t("Yalnız Katalog", "Catalog Only")})
                            </option>
                          ))}
                      </select>
                    </label>
                  </div>
                  {selectedStation && (
                    <SeaLevelSeriesChart
                      stationCode={selectedStation}
                      observations={seaLevelObs?.items ?? []}
                      locale={locale}
                      t={t}
                    />
                  )}
                </>
              )}
            </section>
          )}

          {/* TAB 5: SOURCE HEALTH & FRESHNESS (30 SOURCES) */}
          {tab === "health" && (
            <section className="live-panel">
              <div className="live-panel-head">
                <h2>
                  <ShieldCheck size={16} aria-hidden="true" />
                  {t("30 Kaynak Sağlığı, Tazelik ve Kapsam Matrisi", "30-Source Health, Freshness & Coverage Matrix")}
                </h2>
                <label className="live-field">
                  <span>{t("Afet Filtresi", "Hazard Filter")}</span>
                  <select value={hazardFilter} onChange={(e) => setHazardFilter(e.target.value)}>
                    {HAZARDS.map((hz) => (
                      <option key={hz} value={hz}>
                        {hz === "all" ? t("Tüm Afetler (8)", "All Hazards (8)") : hazardLabel(t, hz)}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
              <p className="live-subtext">
                {t(
                  "Üç bağımsız eksen (erişilebilirlik, veri tazeliği, kapsam) ve sekiz ayrı zaman alanı birbirine karıştırılmadan dinamik UTC üzerinden hesaplanır. HTTP 200 veya HTTP 304 gerçek gözlem zamanını değiştirmez.",
                  "Three independent axes (availability, freshness, coverage) and eight separated timestamps are computed dynamically against current UTC. HTTP 200 or 304 never mutates accepted observation timestamps.",
                )}{" "}
                <span className="mono">
                  {t("Değerlendirme", "Evaluated")}: {freshnessData?.evaluated_at_utc ?? "—"}
                </span>
              </p>
              <div className="live-table-wrap">
                <table className="live-table">
                  <thead>
                    <tr>
                      <th>{t("Kaynak / Afet", "Source / Hazard")}</th>
                      <th>{t("Erişilebilirlik", "Availability")}</th>
                      <th>{t("Veri Tazeliği", "Data Freshness")}</th>
                      <th>{t("Kapsam", "Coverage")}</th>
                      <th>{t("Son HTTP Edinim", "Last HTTP Retrieval")}</th>
                      <th>{t("Son Kabul Gözlem", "Last Accepted Obs")}</th>
                      <th>{t("Yayın / Revizyon", "Pub / Revision")}</th>
                      <th>{t("Yaş / Gecikme", "Age / Latency")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {(freshnessData?.items ?? []).map((fr) => {
                      const hItem = healthData?.items.find((x) => x.source_id === fr.source_id);
                      const adp = adaptersData?.items.find((x) => x.source_id === fr.source_id);
                      return (
                        <tr key={fr.source_id}>
                          <td>
                            <strong>{hItem?.provider_name ?? fr.source_id}</strong>
                            <div className="mono" style={{ fontSize: 11, opacity: 0.75 }}>
                              {fr.source_id} · {hazardLabel(t, fr.hazard_module)}
                            </div>
                            {!hItem?.ingestion_permitted && (
                              <span className="live-badge" data-tone="limited" style={{ marginTop: 4 }}>
                                <ShieldAlert size={11} aria-hidden="true" />
                                {liveStatusLabel(t, hItem?.access_status ?? adp?.access_status)}
                              </span>
                            )}
                          </td>
                          <td>
                            <span className="live-badge" data-tone={statusTone(fr.source_availability_status)}>
                              {liveStatusLabel(t, fr.source_availability_status)}
                            </span>
                            {fr.last_run_was_not_modified && (
                              <div className="mono" style={{ fontSize: 10 }}>HTTP 304</div>
                            )}
                          </td>
                          <td>
                            <span className="live-badge" data-tone={statusTone(fr.data_freshness_status)}>
                              {liveStatusLabel(t, fr.data_freshness_status)}
                            </span>
                          </td>
                          <td>{liveStatusLabel(t, fr.data_coverage_status)}</td>
                          <td className="mono">{fr.last_successful_http_retrieval_utc ? time(locale, fr.last_successful_http_retrieval_utc) : "—"}</td>
                          <td className="mono">{fr.last_accepted_observation_utc ? time(locale, fr.last_accepted_observation_utc) : "—"}</td>
                          <td className="mono">
                            {fr.last_provider_publication_utc ? time(locale, fr.last_provider_publication_utc) : "—"}
                            {" / "}
                            {fr.last_data_revision_utc ? time(locale, fr.last_data_revision_utc) : "—"}
                          </td>
                          <td className="mono">
                            {formatDurationSeconds(fr.current_observation_age_seconds, t)}
                            {" / "}
                            {formatDurationSeconds(fr.provider_latency_seconds, t)}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </section>
          )}

          {/* TAB 6: SCHEDULER RUNTIME & ACQUISITION AUDIT */}
          {tab === "runtime" && (
            <div style={{ display: "grid", gap: 14 }}>
              <section className="live-panel">
                <div className="live-panel-head">
                  <h2>
                    <Clock size={16} aria-hidden="true" />
                    {t("Zamanlayıcı ve Çalışma Zamanı Doğruluğu", "Scheduler & Runtime Truthfulness")}
                  </h2>
                  <span className="live-badge" data-tone={statusTone(runtime?.runtime_state)}>
                    {liveStatusLabel(t, runtime?.runtime_state)}
                  </span>
                </div>
                <p className="live-subtext">
                  {t(
                    "Zamanlayıcı yazılımının varlığı, yapılandırma durumu, planlı işler, aktif worker lease’i, güncel heartbeat ve son başarılı veri edinimi ayrı doğrulanır. Yeni zamanlayıcı aktivasyonu açık kullanıcı onayı gerektirir.",
                    "Scheduler software presence, config state, scheduled jobs, active worker lease, fresh heartbeat, and last successful acquisition are verified independently. Activating continuous scheduling requires explicit user approval.",
                  )}
                </p>
                <dl className="live-detail-dl">
                  <div><dt>{t("1. Zamanlayıcı Yazılımı Mevcut", "1. Scheduler Software Present")}</dt><dd>{runtime?.scheduler_software_present ? t("Evet (LIVE-1)", "Yes (LIVE-1)") : "—"}</dd></div>
                  <div><dt>{t("2. Yapılandırma Etkin (Varsayılan Kapalı)", "2. Config Enabled (Default Off)")}</dt><dd className="mono">{String(runtime?.scheduler_config_enabled ?? false)}</dd></div>
                  <div><dt>{t("3. Yapılandırılmış / Etkin / Planlı İşler", "3. Configured / Enabled / Scheduled Jobs")}</dt><dd className="mono">{runtime ? `${runtime.jobs_configured_count} / ${runtime.jobs_enabled_count} / ${runtime.jobs_scheduled_count}` : "—"}</dd></div>
                  <div><dt>{t("4. Aktif Worker Lease", "4. Active Worker Lease")}</dt><dd className="mono">{String(runtime?.active_worker_lease ?? false)} {runtime?.active_worker_owner_id ? `(${runtime.active_worker_owner_id})` : ""}</dd></div>
                  <div><dt>{t("5. Güncel Heartbeat", "5. Fresh Heartbeat")}</dt><dd className="mono">{runtime?.latest_heartbeat_utc ?? "—"} ({runtime?.heartbeat_fresh ? t("Güncel", "Fresh") : t("Pasif / Eski", "Inactive / Stale")})</dd></div>
                  <div><dt>{t("6. Son Başarılı Veri Edinimi", "6. Last Successful Acquisition")}</dt><dd className="mono">{runtime?.last_successful_acquisition_utc ?? "—"}</dd></div>
                  <div><dt>{t("7. Çalışma Zamanı Durumu", "7. Runtime State")}</dt><dd className="mono">{runtime?.runtime_state ?? "—"}</dd></div>
                </dl>
              </section>

              <section className="live-panel">
                <div className="live-panel-head">
                  <h3>
                    <Database size={15} aria-hidden="true" />
                    {t("Son Başarılı Edinim Geçmişi & Denetim Günlüğü", "Acquisition History & Audit Log")}
                  </h3>
                  <span className="mono" style={{ fontSize: 11 }}>
                    {t("Toplam Pilot Transfer", "Total Pilot Transfer")}: {formatBytes(statusData?.total_pilot_transfer_bytes)} · {retrievalsData?.count ?? 0} {t("aktif kaynak", "active sources")}
                  </span>
                </div>
                <div className="live-table-wrap">
                  <table className="live-table">
                    <thead>
                      <tr>
                        <th>{t("Kaynak", "Source")}</th>
                        <th>{t("Sonuç", "Outcome")}</th>
                        <th>HTTP</th>
                        <th>{t("Transfer (Wire / Retry)", "Transfer (Wire / Retry)")}</th>
                        <th>{t("Eklenen / Revize / Dup", "Ins / Rev / Dup")}</th>
                        <th>{t("Başlangıç (UTC)", "Started (UTC)")}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {(historyData?.items ?? []).map((run) => (
                        <tr key={run.run_id}>
                          <td className="mono">{run.source_id}</td>
                          <td>
                            <span className="live-badge" data-tone={run.outcome_status === "SUCCESS" || run.outcome_status === "DUPLICATE_ONLY" ? "good" : "limited"}>
                              {run.outcome_status}
                            </span>
                          </td>
                          <td className="mono">{run.http_status ?? "—"}{run.not_modified ? " (304)" : ""}</td>
                          <td className="mono">{formatBytes(run.wire_transfer_bytes)} / {formatBytes(run.failed_or_retried_bytes)}</td>
                          <td className="mono">{run.records_inserted} / {run.records_revised} / {run.records_duplicate_skipped}</td>
                          <td className="mono">{run.started_at_utc ? time(locale, run.started_at_utc) : "—"}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
