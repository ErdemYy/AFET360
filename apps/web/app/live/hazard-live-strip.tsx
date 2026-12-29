"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { Activity, ArrowUpRight, CloudSun, Radio, RefreshCw, ShieldAlert, Waves } from "lucide-react";
import {
  PILOT_CITIES,
  fetchLive,
  hazardLabel,
  liveErrorMessage,
  liveStatusLabel,
  statusTone,
  type LiveEarthquakeItem,
  type LiveEarthquakesResponse,
  type LiveMeteorologyForecastsResponse,
  type LiveObservationRevisionsResponse,
  type LiveObservationsResponse,
  type LiveSeaLevelAvailabilityResponse,
  type LiveSourcesHealthResponse,
} from "../../lib/live";
import type { Locale } from "../workspace/catalog";
import { count, time, translator, type Translate } from "../workspace/strings";
import { MeteorologyForecastCharts, SeaLevelSeriesChart } from "./live-charts";
import "./live.css";

export function HazardLiveReadinessBanner({
  hazard,
  t,
  locale,
}: {
  hazard: string;
  t: Translate;
  locale: Locale;
}) {
  const [health, setHealth] = useState<LiveSourcesHealthResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const stableT = useMemo(() => translator(locale), [locale]);

  useEffect(() => {
    const ac = new AbortController();
    fetchLive<LiveSourcesHealthResponse>("sources/health", {
      params: { hazard_module: hazard },
      signal: ac.signal,
    })
      .then((res) => {
        if (!ac.signal.aborted) {
          setHealth(res);
          setError(null);
        }
      })
      .catch((err) => {
        if (!ac.signal.aborted) setError(liveErrorMessage(stableT, err));
      })
      .finally(() => {
        if (!ac.signal.aborted) setLoading(false);
      });
    return () => ac.abort();
  }, [hazard, stableT]);

  const items = health?.items ?? [];
  const restricted = items.filter((i) => !i.ingestion_permitted);
  const acquired = items.filter((i) => i.last_successful_retrieval_utc !== null);

  return (
    <section
      className="live-embedded"
      aria-label={t("Canlı veri kaynağı hazırlığı", "Live data source readiness")}
      data-testid={`hazard-live-banner-${hazard}`}
    >
      <div className="live-embedded-head">
        <h3>
          <Radio size={15} aria-hidden="true" />
          {t("Canlı Veri Altyapısı Durumu", "Live Data Infrastructure Status")} · {hazardLabel(t, hazard)}
        </h3>
        <Link href={`/live?hazard=${encodeURIComponent(hazard)}`} className="live-btn">
          {t("Canlı İzleme Merkezi", "Live Monitoring Center")}
          <ArrowUpRight size={14} aria-hidden="true" />
        </Link>
      </div>
      {loading && <p className="live-subtext">{t("Canlı kaynak durumu yükleniyor…", "Loading live source status…")}</p>}
      {error && <div className="live-error"><span>{error}</span></div>}
      {!loading && !error && (
        <>
          <div className="live-banner-badges" style={{ marginBottom: 8 }}>
            <span className="live-badge" data-tone={acquired.length > 0 ? "good" : "limited"}>
              {t("Edinilen", "Acquired")}: {acquired.length}/{items.length}
            </span>
            {restricted.length > 0 && (
              <span className="live-badge" data-tone="limited">
                <ShieldAlert size={12} aria-hidden="true" />
                {t("Yetki/İzin Kilitli", "Auth/Permission Locked")}: {restricted.length}
              </span>
            )}
            <span className="live-badge" data-tone="research">
              MODEL_NOT_TRAINED · official_warning=false
            </span>
          </div>
          {items.length > 0 && (
            <div className="live-table-wrap">
              <table className="live-table">
                <thead>
                  <tr>
                    <th>{t("Kaynak", "Source")}</th>
                    <th>{t("Erişim", "Availability")}</th>
                    <th>{t("Tazelik", "Freshness")}</th>
                    <th>{t("Kapsam", "Coverage")}</th>
                    <th>{t("Son Edinim (UTC)", "Last Retrieval (UTC)")}</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((src) => (
                    <tr key={src.source_id}>
                      <td>
                        <strong>{src.provider_name}</strong>
                        <div className="mono" style={{ fontSize: 11, opacity: 0.75 }}>{src.source_id}</div>
                      </td>
                      <td>
                        <span className="live-badge" data-tone={statusTone(src.source_availability_status)}>
                          {liveStatusLabel(t, src.source_availability_status)}
                        </span>
                      </td>
                      <td>
                        <span className="live-badge" data-tone={statusTone(src.data_freshness_status)}>
                          {liveStatusLabel(t, src.data_freshness_status)}
                        </span>
                      </td>
                      <td>{liveStatusLabel(t, src.data_coverage_status)}</td>
                      <td className="mono">
                        {src.last_successful_retrieval_utc ? `${time(locale, src.last_successful_retrieval_utc)} UTC` : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <p className="live-subtext" style={{ marginTop: 8, marginBottom: 0 }}>
            {t(
              "Gerçek canlı verisi edinilmemiş kaynaklar için sahte tahmin veya sahte canlı grafik üretilmez; mevcut bilimsel araştırma ürünleri korunur.",
              "No synthetic forecasts or live charts are fabricated for unacquired sources; existing scientific research products remain intact.",
            )}
          </p>
        </>
      )}
    </section>
  );
}

export function EarthquakeLiveSection({ t, locale }: { t: Translate; locale: Locale }) {
  const [data, setData] = useState<LiveEarthquakesResponse | null>(null);
  const [selected, setSelected] = useState<LiveEarthquakeItem | null>(null);
  const [revisions, setRevisions] = useState<LiveObservationRevisionsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [tick, setTick] = useState(0);
  const stableT = useMemo(() => translator(locale), [locale]);

  useEffect(() => {
    const ac = new AbortController();
    fetchLive<LiveEarthquakesResponse>("earthquakes", {
      params: { limit: 25, offset: 0 },
      signal: ac.signal,
      bypassCache: tick > 0,
    })
      .then((res) => {
        if (!ac.signal.aborted) {
          setData(res);
          setError(null);
        }
      })
      .catch((err) => {
        if (!ac.signal.aborted) setError(liveErrorMessage(stableT, err));
      })
      .finally(() => {
        if (!ac.signal.aborted) setLoading(false);
      });
    return () => ac.abort();
  }, [tick, stableT]);

  useEffect(() => {
    if (!selected) return;
    const ac = new AbortController();
    fetchLive<LiveObservationRevisionsResponse>(`observations/${selected.id}/revisions`, {
      params: { limit: 20 },
      signal: ac.signal,
    })
      .then((res) => {
        if (!ac.signal.aborted) setRevisions(res);
      })
      .catch(() => {
        if (!ac.signal.aborted) setRevisions(null);
      });
    return () => ac.abort();
  }, [selected]);

  return (
    <section className="live-embedded" data-testid="earthquake-live-section" aria-label={t("Canlı deprem olay tespiti", "Live earthquake event detection")}>
      <div className="live-embedded-head">
        <h2>
          <Activity size={16} aria-hidden="true" />
          {t("Gerçek Zamanlı Deprem Olay Tespiti (USGS ComCat)", "Live Earthquake Event Detection (USGS ComCat)")}
        </h2>
        <div className="live-banner-badges">
          <button type="button" className="live-btn" onClick={() => setTick((n) => n + 1)}>
            <RefreshCw size={13} aria-hidden="true" />
            {t("Yenile", "Refresh")}
          </button>
          <Link href="/live?tab=earthquakes" className="live-btn">
            {t("Tam Canlı İzleme", "Full Live View")}
            <ArrowUpRight size={13} aria-hidden="true" />
          </Link>
        </div>
      </div>
      <div className="live-notice">
        {t(
          "Ayrı veri sınıfı: Bu kayıtlar tarihsel deprem kataloğu, tehlike araştırması veya artçı analizi değildir. Deprem olayı tespiti deprem tahmini veya resmî erken uyarı değildir (earthquake_prediction_active=false, official_warning=false).",
          "Distinct data class: These records are separate from historical catalogues, hazard research, and aftershock analysis. Event detection is not earthquake prediction or official early warning (earthquake_prediction_active=false, official_warning=false).",
        )}
      </div>
      {loading && <p className="live-subtext">{t("Canlı deprem kayıtları yükleniyor…", "Loading live earthquake events…")}</p>}
      {error && <div className="live-error"><span>{error}</span></div>}
      {data && !loading && (
        data.items.length === 0 ? (
          <p className="live-subtext">
            {t("Bağlı ancak canlı deprem kaydı bulunmuyor (CONNECTED_EMPTY).", "Connected, no live earthquake records available (CONNECTED_EMPTY).")}
          </p>
        ) : (
          <div className="live-table-wrap">
            <table className="live-table">
              <thead>
                <tr>
                  <th>{t("Büyüklük", "Magnitude")}</th>
                  <th>{t("Konum", "Location")}</th>
                  <th>{t("Derinlik", "Depth")}</th>
                  <th>{t("Olay Zamanı (UTC)", "Event Time (UTC)")}</th>
                  <th>{t("Edinim (UTC)", "Retrieved (UTC)")}</th>
                  <th>{t("Revizyon / QC", "Rev / QC")}</th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((eq) => (
                  <tr
                    key={eq.id}
                    data-selected={selected?.id === eq.id}
                    style={{ cursor: "pointer" }}
                    onClick={() => setSelected(eq)}
                  >
                    <td className="mono">
                      <strong>
                        {eq.magnitude != null ? count(locale, eq.magnitude, 1) : "—"} {eq.mag_type ?? ""}
                      </strong>
                    </td>
                    <td>{eq.place ?? eq.provider_event_id}</td>
                    <td className="mono">{eq.depth_km != null ? `${count(locale, eq.depth_km, 1)} km` : "—"}</td>
                    <td className="mono">{eq.event_time_utc ? `${time(locale, eq.event_time_utc)} UTC` : "—"}</td>
                    <td className="mono">{eq.retrieval_time_utc ? `${time(locale, eq.retrieval_time_utc)} UTC` : "—"}</td>
                    <td>
                      <span className="live-badge" data-tone={eq.is_late_arriving ? "limited" : "good"}>
                        r{eq.revision_count} · {eq.qc_status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )
      )}
      {selected && (
        <div className="live-panel" style={{ marginTop: 10 }}>
          <div className="live-panel-head">
            <h3>{selected.place ?? selected.provider_event_id}</h3>
            <button type="button" className="live-btn" onClick={() => setSelected(null)}>
              {t("Kapat", "Close")}
            </button>
          </div>
          <dl className="live-detail-dl">
            <div><dt>{t("Sağlayıcı Olay ID", "Provider Event ID")}</dt><dd className="mono">{selected.provider_event_id}</dd></div>
            <div><dt>{t("Yayın Zamanı", "Publication Time")}</dt><dd className="mono">{selected.publication_time_utc ?? "—"}</dd></div>
            <div><dt>{t("Revizyon Zamanı", "Revision Time")}</dt><dd className="mono">{selected.revision_available_at_utc ?? "—"}</dd></div>
            <div><dt>{t("Sonradan Gelen", "Late Arriving")}</dt><dd>{selected.is_late_arriving ? t("Evet", "Yes") : t("Hayır", "No")}</dd></div>
            <div><dt>{t("Revizyon Geçmişi", "Revision History")}</dt><dd className="mono">{revisions ? `${revisions.count} ${t("kayıt", "records")}` : "…"}</dd></div>
          </dl>
        </div>
      )}
    </section>
  );
}

export function MeteorologyLiveForecastSection({ t, locale }: { t: Translate; locale: Locale }) {
  const [city, setCity] = useState("TR_ISTANBUL_PILOT");
  const [data, setData] = useState<LiveMeteorologyForecastsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const stableT = useMemo(() => translator(locale), [locale]);

  useEffect(() => {
    const ac = new AbortController();
    fetchLive<LiveMeteorologyForecastsResponse>("meteorology/forecasts", {
      params: { location_key: city, limit: 60, offset: 0 },
      signal: ac.signal,
    })
      .then((res) => {
        if (!ac.signal.aborted) {
          setData(res);
          setError(null);
        }
      })
      .catch((err) => {
        if (!ac.signal.aborted) setError(liveErrorMessage(stableT, err));
      })
      .finally(() => {
        if (!ac.signal.aborted) setLoading(false);
      });
    return () => ac.abort();
  }, [city, stableT]);

  return (
    <section className="live-embedded" data-testid="meteorology-live-section" aria-label={t("Open-Meteo canlı sağlayıcı tahminleri", "Open-Meteo live provider forecasts")}>
      <div className="live-embedded-head">
        <h2>
          <CloudSun size={16} aria-hidden="true" />
          {t("Dış Sağlayıcı Tahminleri (Open-Meteo · 5 Pilot Nokta · 48 Saat)", "External Provider Forecasts (Open-Meteo · 5 Pilot Points · 48h)")}
        </h2>
        <div className="live-banner-badges">
          <select
            aria-label={t("Pilot şehir seç", "Select pilot city")}
            value={city}
            onChange={(e) => setCity(e.target.value)}
            style={{ height: 32, padding: "0 8px", borderRadius: 6 }}
          >
            {Object.entries(PILOT_CITIES).map(([key, c]) => (
              <option key={key} value={key}>{t(c.tr, c.en)}</option>
            ))}
          </select>
          <Link href="/live?tab=meteorology" className="live-btn">
            {t("Canlı İzleme", "Live Center")}
            <ArrowUpRight size={13} aria-hidden="true" />
          </Link>
        </div>
      </div>
      <div className="live-notice">
        {t(
          "Dış sağlayıcı tahmini (Open-Meteo, 5 ayrık pilot nokta — Türkiye geneli kesintisiz grid veya AFET360 modeli değildir). strict_as_of_eligible=false · NOT_CALIBRATED · MODEL_NOT_TRAINED.",
          "External provider forecast (Open-Meteo, 5 discrete pilot points — not a continuous national grid or AFET360 model). strict_as_of_eligible=false · NOT_CALIBRATED · MODEL_NOT_TRAINED.",
        )}
      </div>
      {loading && <p className="live-subtext">{t("48 saatlik tahmin verisi yükleniyor…", "Loading 48h forecast data…")}</p>}
      {error && <div className="live-error"><span>{error}</span></div>}
      {data && !loading && <MeteorologyForecastCharts items={data.items} locale={locale} t={t} />}
    </section>
  );
}

export function TsunamiLiveSeaLevelSection({ t, locale }: { t: Translate; locale: Locale }) {
  const [avail, setAvail] = useState<LiveSeaLevelAvailabilityResponse | null>(null);
  const [stationCode, setStationCode] = useState<string>("");
  const [obs, setObs] = useState<LiveObservationsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const stableT = useMemo(() => translator(locale), [locale]);

  useEffect(() => {
    const ac = new AbortController();
    fetchLive<LiveSeaLevelAvailabilityResponse>("sea-level/availability", {
      params: { limit: 100 },
      signal: ac.signal,
    })
      .then((res) => {
        if (!ac.signal.aborted) {
          setAvail(res);
          const firstMeas = res.measurement_stations?.[0]?.station_code ?? "";
          setStationCode((prev) => prev || firstMeas);
          setError(null);
        }
      })
      .catch((err) => {
        if (!ac.signal.aborted) setError(liveErrorMessage(stableT, err));
      })
      .finally(() => {
        if (!ac.signal.aborted) setLoading(false);
      });
    return () => ac.abort();
  }, [stableT]);

  useEffect(() => {
    if (!stationCode) return;
    const ac = new AbortController();
    fetchLive<LiveObservationsResponse>("observations", {
      params: {
        source_id: "ts_ioc_slsmf_stations",
        record_type: "OBSERVATION",
        location_key: stationCode,
        limit: 200,
      },
      signal: ac.signal,
    })
      .then((res) => {
        if (!ac.signal.aborted) setObs(res);
      })
      .catch(() => {
        if (!ac.signal.aborted) setObs(null);
      });
    return () => ac.abort();
  }, [stationCode]);

  return (
    <section className="live-embedded" data-testid="tsunami-live-section" aria-label={t("UNESCO IOC canlı deniz seviyesi", "UNESCO IOC live sea-level")}>
      <div className="live-embedded-head">
        <h2>
          <Waves size={16} aria-hidden="true" />
          {t("UNESCO IOC Gerçek Deniz Seviyesi İstasyonları ve Ölçümleri", "UNESCO IOC Real Sea-Level Stations & Measurements")}
        </h2>
        <Link href="/live?tab=sea-level" className="live-btn">
          {t("Canlı İzleme", "Live Center")}
          <ArrowUpRight size={13} aria-hidden="true" />
        </Link>
      </div>
      {loading && <p className="live-subtext">{t("Deniz seviyesi durumu yükleniyor…", "Loading sea-level availability…")}</p>}
      {error && <div className="live-error"><span>{error}</span></div>}
      {avail && !loading && (
        <>
          <div className="live-banner-badges" style={{ marginBottom: 10 }}>
            <span className="live-badge" data-tone={statusTone(avail.station_catalog_status)}>
              {t("İstasyon Kataloğu", "Station Catalog")}: {avail.station_catalog_count} ({liveStatusLabel(t, avail.station_catalog_status)})
            </span>
            <span className="live-badge" data-tone={statusTone(avail.sea_level_measurements_status)}>
              {t("Gerçek Ölçümler", "Real Measurements")}: {count(locale, avail.sea_level_measurement_count)} ({liveStatusLabel(t, avail.sea_level_measurements_status)})
            </span>
            <span className="live-badge" data-tone="limited">
              official_warning=false · {t("Otomatik tsunami uyarısı yok", "No automated tsunami warning")}
            </span>
          </div>
          {avail.measurement_stations && avail.measurement_stations.length > 0 && (
            <div className="live-controls">
              <label className="live-field">
                <span>{t("Ölçüm İstasyonu", "Measurement Station")}</span>
                <select value={stationCode} onChange={(e) => setStationCode(e.target.value)}>
                  {avail.measurement_stations.map((st) => (
                    <option key={st.station_code} value={st.station_code}>
                      {st.station_code.toUpperCase()} ({st.observation_count} {t("ölçüm", "obs")})
                    </option>
                  ))}
                </select>
              </label>
            </div>
          )}
          {stationCode && obs && (
            <SeaLevelSeriesChart stationCode={stationCode} observations={obs.items} locale={locale} t={t} />
          )}
        </>
      )}
    </section>
  );
}
