"use client";

import { CalendarDays, Pause, Play, SkipBack, SkipForward } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { granularities, atlasHistogram } from "../../../lib/earthquake-atlas";
import type { z } from "zod";
import type { Locale } from "../../workspace/catalog";
import { count, time, type Translate } from "../../workspace/strings";

export function Timeline({ histogram, error, granularity, onGranularity, cursor, onCursor, reduced, t, locale }: {
  histogram?: z.infer<typeof atlasHistogram>; error?: boolean;
  granularity: (typeof granularities)[number]; onGranularity: (value: (typeof granularities)[number]) => void;
  cursor: number | null; onCursor: (index: number | null) => void;
  reduced: boolean; t: Translate; locale: Locale;
}) {
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(1);
  const timestamps = useMemo(() => histogram?.buckets.map((bucket) => Date.parse(bucket.bucket_end)) ?? [], [histogram]);
  const bins = histogram?.buckets ?? [];
  const last = timestamps.length - 1;
  const next = cursor === null ? -1 : timestamps.findIndex((stamp) => stamp > cursor);
  const index = next < 0 ? last : next - 1;
  const maxBin = Math.max(1, ...bins.map(({ event_count }) => event_count));
  const start = bins.length ? Date.parse(bins[0].bucket_start) : 0;
  const duration = Math.max(1, (timestamps.at(-1) ?? start) - start);
  const selected = bins[index];
  const dateLabel = (stamp: number | undefined) => stamp === undefined ? "—" : time(locale, new Date(stamp).toISOString());
  const binLabel = selected && `[${dateLabel(Date.parse(selected.bucket_start))}, ${dateLabel(Date.parse(selected.bucket_end))}) UTC · ${count(locale, selected.event_count)}`;

  useEffect(() => {
    if (!playing || reduced || last < 1) return;
    const stop = () => { if (document.hidden) setPlaying(false); };
    const interval = window.setInterval(() => {
      if (document.hidden) return;
      if (index >= last) setPlaying(false);
      else onCursor(timestamps[Math.min(last, index + 1)]);
    }, 500 / speed);
    document.addEventListener("visibilitychange", stop);
    return () => { window.clearInterval(interval); document.removeEventListener("visibilitychange", stop); };
  }, [last, onCursor, playing, index, reduced, speed, timestamps]);

  // Store origin time in the parent so map filtering never depends on the histogram bucket layout.
  function step(value: number) {
    setPlaying(false);
    if (last >= 0) onCursor(timestamps[Math.max(0, Math.min(last, value))]);
  }

  return <section className="atlas-timeline" aria-labelledby="atlas-time">
    <div className="atlas-timeline-heading"><CalendarDays size={18} aria-hidden="true"/><div>
      <h2 id="atlas-time">{t("Tarihsel zaman çizelgesi", "Historical timeline")}</h2>
      <small>{t("Filtrelenmiş tam katalog", "Full filtered catalogue")} · {histogram ? count(locale, histogram.total_filtered_count) : "—"} · UTC</small>
      <small>{histogram && `${count(locale, histogram.bucket_count)} ${t("aralık", "bins")} · [start, end) · ${histogram.reconciled ? t("Sayılar uzlaştırıldı", "Counts reconciled") : t("Sayılar uzlaştırılmadı", "Counts not reconciled")}`}</small>
    </div></div>
    <div className="atlas-timeline-plot">
      <div className="atlas-histogram" role="img" aria-label={t("Filtrelenmiş katalog olaylarının UTC dağılımı", "Filtered catalogue events by UTC interval")}>
        {bins.map((bin, position) => <i key={bin.bucket_start} style={{
          left: `${(Date.parse(bin.bucket_start) - start) / duration * 100}%`,
          width: `${(timestamps[position] - Date.parse(bin.bucket_start)) / duration * 100}%`,
          height: `${Math.max(3, bin.event_count / maxBin * 100)}%` }}
          data-before={cursor === null || timestamps[position] <= cursor} title={`${bin.bucket_start} · ${count(locale, bin.event_count)}`}/>)}
      </div>
      {error && <p role="status">{t("Zaman dağılımı alınamadı. Daha geniş aralık veya daha kısa tarih kapsamı seçin.", "Timeline unavailable. Choose a coarser bin or shorter date range.")}</p>}
      <input type="range" min="0" max={Math.max(0, last)} value={Math.max(0, index)} disabled={last < 0}
        aria-label={t("Tarihsel zaman konumu", "Historical time cursor")}
        aria-valuetext={binLabel ?? "—"} onChange={(event) => step(Number(event.target.value))}/>
      <div className="atlas-timeline-dates"><span>{dateLabel(bins.length ? start : undefined)}</span>
        <strong data-testid="atlas-time-cursor">{cursor === null ? t("Tüm dönem", "Entire period") : dateLabel(cursor)}</strong><span>{dateLabel(timestamps.at(-1))}</span></div>
      <small>{t("Grafik dolu UTC aralıklarını gösterir. Sıfır katalog kaydı fiziksel sismisiteyi dışlamaz. ISC bültenleri gecikmeli olabilir.", "The chart shows populated UTC bins. Zero catalogue records do not rule out physical seismicity. ISC bulletins may lag.")}</small>
      {cursor !== null && <small>{binLabel}</small>}
    </div>
    <div className="atlas-playback">
      <select value={granularity} onChange={(event) => { setPlaying(false); onCursor(null); onGranularity(event.target.value as typeof granularity); }}
        aria-label={t("Zaman aralığı", "Time granularity")}>
        {granularities.map((value, i) => <option key={value} value={value}>{[t("Saat","Hour"), t("Gün","Day"), t("Hafta","Week"), t("Ay","Month"), t("Yıl","Year")][i]}</option>)}
      </select>
      <button onClick={() => step(index - 1)} disabled={index < 1} aria-label={t("Önceki zaman", "Previous time")}><SkipBack size={16}/></button>
      <button onClick={() => { if (playing) setPlaying(false); else { if (cursor === null || index >= last) onCursor(timestamps[0]); setPlaying(true); } }}
        disabled={last < 1 || reduced} aria-label={playing ? t("Duraklat", "Pause") : t("Tarihsel oynat", "Play history")}>
        {playing ? <Pause size={16}/> : <Play size={16}/>}</button>
      <button onClick={() => step(index + 1)} disabled={index >= last} aria-label={t("Sonraki zaman", "Next time")}><SkipForward size={16}/></button>
      <select value={speed} onChange={(event) => setSpeed(Number(event.target.value))} aria-label={t("Oynatma hızı", "Playback speed")}>
        {[1, 2, 4].map((value) => <option key={value} value={value}>{value}×</option>)}</select>
      <button onClick={() => { setPlaying(false); onCursor(null); }}>{t("Sıfırla", "Reset")}</button>
    </div>
  </section>;
}
