"use client";

import { useMemo, useState } from "react";
import { Compass, Table2 } from "lucide-react";
import {
  downsampleMinMax,
  type LiveMeteorologyForecastItem,
  type LiveObservationItem,
  type SeriesPoint,
} from "../../lib/live";
import type { Locale } from "../workspace/catalog";
import { count, time, type Translate } from "../workspace/strings";

interface LineChartProps {
  title: string;
  unit: string;
  color: string;
  points: SeriesPoint[];
  locale: Locale;
  t: Translate;
  maxGapMs?: number;
  kind?: "line" | "bar";
}

function SvgSeriesChart({
  title,
  unit,
  color,
  points,
  locale,
  t,
  maxGapMs,
  kind = "line",
}: LineChartProps) {
  const [showTable, setShowTable] = useState(false);

  const summary = useMemo(() => {
    if (!points.length) return null;
    let min = points[0].value;
    let max = points[0].value;
    for (const pt of points) {
      if (pt.value < min) min = pt.value;
      if (pt.value > max) max = pt.value;
    }
    return {
      min,
      max,
      firstIso: points[0].iso,
      lastIso: points[points.length - 1].iso,
      downsampled: downsampleMinMax(points, 120),
    };
  }, [points]);

  if (!summary) {
    return (
      <div className="live-chart-card">
        <div className="live-chart-head">
          <h4>{title}</h4>
          <small>{t("Veri yok", "No data")}</small>
        </div>
        <p className="live-subtext">
          {t("Bu değişken için gerçek kayıt bulunamadı.", "No real records available for this variable.")}
        </p>
      </div>
    );
  }

  const width = 420;
  const height = 150;
  const padL = 42;
  const padR = 12;
  const padT = 12;
  const padB = 24;
  const plotW = width - padL - padR;
  const plotH = height - padT - padB;

  const minTs = summary.downsampled[0].ts;
  const maxTs = summary.downsampled[summary.downsampled.length - 1].ts;
  const tsSpan = Math.max(1, maxTs - minTs);
  const valMin = kind === "bar" ? Math.min(0, summary.min) : summary.min;
  const valMax = summary.max === valMin ? valMin + 1 : summary.max;
  const valSpan = valMax - valMin;

  const xOf = (ts: number) => padL + ((ts - minTs) / tsSpan) * plotW;
  const yOf = (val: number) => padT + plotH - ((val - valMin) / valSpan) * plotH;

  // Build gap-aware segments so missing periods are NEVER interpolated or zero-filled
  const segments: string[] = [];
  let current: string[] = [];
  for (let i = 0; i < summary.downsampled.length; i++) {
    const pt = summary.downsampled[i];
    if (i > 0 && maxGapMs && pt.ts - summary.downsampled[i - 1].ts > maxGapMs) {
      if (current.length) segments.push(current.join(" "));
      current = [];
    }
    const cmd = current.length === 0 ? "M" : "L";
    current.push(`${cmd}${xOf(pt.ts).toFixed(1)},${yOf(pt.value).toFixed(1)}`);
  }
  if (current.length) segments.push(current.join(" "));

  return (
    <div className="live-chart-card">
      <div className="live-chart-head">
        <h4>{title}</h4>
        <small className="mono">
          min {count(locale, summary.min, 2)} · max {count(locale, summary.max, 2)} {unit}
        </small>
      </div>
      <svg
        className="live-svg"
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label={`${title} (${count(locale, points.length)} ${t("nokta", "points")}, min ${summary.min}, max ${summary.max} ${unit})`}
      >
        <line x1={padL} y1={padT} x2={padL} y2={padT + plotH} stroke="currentColor" strokeOpacity="0.25" />
        <line x1={padL} y1={padT + plotH} x2={padL + plotW} y2={padT + plotH} stroke="currentColor" strokeOpacity="0.25" />
        <text x={padL - 5} y={padT + 9} textAnchor="end" fontSize="9" fill="currentColor" opacity="0.7">
          {count(locale, valMax, 1)}
        </text>
        <text x={padL - 5} y={padT + plotH} textAnchor="end" fontSize="9" fill="currentColor" opacity="0.7">
          {count(locale, valMin, 1)}
        </text>
        <text x={padL} y={height - 6} textAnchor="start" fontSize="9" fill="currentColor" opacity="0.7">
          {time(locale, summary.firstIso)} UTC
        </text>
        <text x={padL + plotW} y={height - 6} textAnchor="end" fontSize="9" fill="currentColor" opacity="0.7">
          {time(locale, summary.lastIso)} UTC
        </text>

        {kind === "bar"
          ? summary.downsampled.map((pt, idx) => {
              const barW = Math.max(2, plotW / Math.max(1, summary.downsampled.length) - 1);
              const bx = xOf(pt.ts) - barW / 2;
              const by = yOf(pt.value);
              const bh = Math.max(0.5, padT + plotH - by);
              return (
                <rect
                  key={`${pt.iso}-${idx}`}
                  x={bx}
                  y={by}
                  width={barW}
                  height={bh}
                  fill={color}
                  fillOpacity="0.82"
                />
              );
            })
          : segments.map((d, idx) => (
              <path
                key={idx}
                d={d}
                fill="none"
                stroke={color}
                strokeWidth="2"
                strokeLinejoin="round"
                strokeLinecap="round"
              />
            ))}
      </svg>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: 6 }}>
        <small className="mono" style={{ opacity: 0.75 }}>
          {count(locale, points.length)} {t("kayıt", "records")}
          {points.length > summary.downsampled.length
            ? ` (${t("min/max korumalı örnekleme", "min/max-preserving downsample")}: ${summary.downsampled.length})`
            : ""}
        </small>
        <button
          type="button"
          className="live-btn"
          style={{ height: 26, fontSize: 11 }}
          aria-expanded={showTable}
          onClick={() => setShowTable((v) => !v)}
        >
          <Table2 size={13} aria-hidden="true" />
          {showTable ? t("Tabloyu gizle", "Hide table") : t("Tablo karşılığı", "Table view")}
        </button>
      </div>
      {showTable && (
        <div className="live-table-wrap" style={{ marginTop: 8, maxHeight: 200 }}>
          <table className="live-table">
            <thead>
              <tr>
                <th>{t("Zaman (UTC)", "Time (UTC)")}</th>
                <th>
                  {title} ({unit})
                </th>
              </tr>
            </thead>
            <tbody>
              {points.slice(0, 60).map((pt, idx) => (
                <tr key={`${pt.iso}-${idx}`}>
                  <td className="mono">{time(locale, pt.iso)} UTC</td>
                  <td className="mono">{count(locale, pt.value, 3)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function extractForecastSeries(
  ordered: LiveMeteorologyForecastItem[],
  pick: (r: LiveMeteorologyForecastItem) => number | null,
): SeriesPoint[] {
  return ordered.flatMap((r) => {
    const val = pick(r);
    const ts = Date.parse(r.valid_time_utc);
    if (val == null || !Number.isFinite(val) || !Number.isFinite(ts)) return [];
    return [{ ts, iso: r.valid_time_utc, value: val }];
  });
}

export function MeteorologyForecastCharts({
  items,
  locale,
  t,
}: {
  items: LiveMeteorologyForecastItem[];
  locale: Locale;
  t: Translate;
}) {
  const ordered = useMemo(
    () => [...items].sort((a, b) => Date.parse(a.valid_time_utc) - Date.parse(b.valid_time_utc)),
    [items],
  );

  const tempSeries = useMemo(() => extractForecastSeries(ordered, (r) => r.temperature_2m_degc), [ordered]);
  const precipSeries = useMemo(() => extractForecastSeries(ordered, (r) => r.precipitation_mm), [ordered]);
  const humSeries = useMemo(() => extractForecastSeries(ordered, (r) => r.relative_humidity_2m_pct), [ordered]);
  const windSeries = useMemo(() => extractForecastSeries(ordered, (r) => r.wind_speed_10m_kmh), [ordered]);
  const windDirItems = useMemo(
    () => ordered.filter((r) => r.wind_direction_10m_deg != null).filter((_, idx) => idx % 4 === 0),
    [ordered],
  );

  if (!ordered.length) {
    return (
      <div className="live-notice">
        {t("Seçili pilot nokta için meteorolojik tahmin verisi bulunmuyor.", "No meteorological forecast records available for the selected pilot point.")}
      </div>
    );
  }

  return (
    <div>
      <div className="live-charts-grid">
        <SvgSeriesChart
          title={t("2m Sıcaklık", "2m Temperature")}
          unit="°C"
          color="#f97316"
          points={tempSeries}
          locale={locale}
          t={t}
          maxGapMs={3 * 3600 * 1000}
        />
        <SvgSeriesChart
          title={t("Saatlik Yağış", "Hourly Precipitation")}
          unit="mm"
          color="#38bdf8"
          points={precipSeries}
          locale={locale}
          t={t}
          kind="bar"
        />
        <SvgSeriesChart
          title={t("Bağıl Nem", "Relative Humidity")}
          unit="%"
          color="#34d399"
          points={humSeries}
          locale={locale}
          t={t}
          maxGapMs={3 * 3600 * 1000}
        />
        <SvgSeriesChart
          title={t("10m Rüzgâr Hızı", "10m Wind Speed")}
          unit="km/h"
          color="#a78bfa"
          points={windSeries}
          locale={locale}
          t={t}
          maxGapMs={3 * 3600 * 1000}
        />
      </div>

      {windDirItems.length > 0 && (
        <div className="live-chart-card" style={{ marginTop: 12 }}>
          <div className="live-chart-head">
            <h4>
              <Compass size={14} aria-hidden="true" style={{ verticalAlign: "middle", marginRight: 5 }} />
              {t("10m Rüzgâr Yönü (4 Saatlik Örnek)", "10m Wind Direction (4-Hour Sample)")}
            </h4>
            <small>{t("Derece (0° = Kuzey)", "Degrees (0° = North)")}</small>
          </div>
          <div className="live-wind-strip">
            {windDirItems.map((item) => {
              const deg = item.wind_direction_10m_deg ?? 0;
              return (
                <div key={item.id} className="live-wind-cell">
                  <div className="mono" style={{ opacity: 0.75 }}>
                    {item.valid_time_utc.slice(11, 16)}
                  </div>
                  <div
                    aria-hidden="true"
                    style={{
                      fontSize: 16,
                      lineHeight: 1.3,
                      transform: `rotate(${deg}deg)`,
                      display: "inline-block",
                    }}
                  >
                    ↑
                  </div>
                  <div className="mono">{Math.round(deg)}°</div>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}

export function SeaLevelSeriesChart({
  stationCode,
  observations,
  locale,
  t,
}: {
  stationCode: string;
  observations: LiveObservationItem[];
  locale: Locale;
  t: Translate;
}) {
  const { points, unit, gapCount } = useMemo(() => {
    const valid = observations
      .filter((o) => o.value != null && Number.isFinite(o.value) && o.observation_time_utc)
      .map((o) => ({
        ts: Date.parse(o.observation_time_utc!),
        iso: o.observation_time_utc!,
        value: o.value!,
        unit: o.unit ?? "m",
      }))
      .filter((p) => Number.isFinite(p.ts))
      .sort((a, b) => a.ts - b.ts);

    let gaps = 0;
    for (let i = 1; i < valid.length; i++) {
      if (valid[i].ts - valid[i - 1].ts > 30 * 60 * 1000) {
        gaps += 1;
      }
    }
    return {
      points: valid.map(({ ts, iso, value }) => ({ ts, iso, value })),
      unit: valid[0]?.unit ?? "m",
      gapCount: gaps,
    };
  }, [observations]);

  if (!points.length) {
    return (
      <div className="live-notice">
        {t(
          "Bu istasyon için gerçek deniz seviyesi ölçümü edinilmemiş (CATALOG_ONLY_NO_MEASUREMENTS). Sahte seri üretilmez.",
          "No real sea-level measurements acquired for this station (CATALOG_ONLY_NO_MEASUREMENTS). No synthetic series is fabricated.",
        )}
      </div>
    );
  }

  return (
    <div>
      <SvgSeriesChart
        title={`${t("Deniz Seviyesi Ölçümü", "Sea-Level Measurement")} · ${stationCode.toUpperCase()}`}
        unit={unit}
        color="#22d3ee"
        points={points}
        locale={locale}
        t={t}
        maxGapMs={30 * 60 * 1000}
      />
      <p className="live-subtext" style={{ marginTop: 6 }}>
        {t(
          `Veri boşluğu (>30 dk): ${gapCount}. Eksik ölçümler arasında interpolasyon veya sıfır doldurma yapılmaz. Dikey datum: UNVERIFIED_STATION_DATUM.`,
          `Data gaps (>30 min): ${gapCount}. No interpolation or zero-filling across missing measurements. Vertical datum: UNVERIFIED_STATION_DATUM.`,
        )}
      </p>
    </div>
  );
}
