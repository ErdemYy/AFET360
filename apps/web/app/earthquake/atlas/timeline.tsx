"use client";

import { CalendarDays, Pause, Play, SkipBack, SkipForward } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import type { AtlasEvent } from "../../../lib/earthquake-atlas";
import type { Locale } from "../../workspace/catalog";
import { count, time, type Translate } from "../../workspace/strings";

export function Timeline({ events, cursor, onCursor, reduced, t, locale }: {
  events: AtlasEvent[]; cursor: number | null; onCursor: (index: number | null) => void;
  reduced: boolean; t: Translate; locale: Locale;
}) {
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(1);
  const timestamps = useMemo(() => [...new Set(events.map((event) => Date.parse(event.origin_time)))].sort((a, b) => a - b), [events]);
  const low = timestamps[0] ?? 0;
  const span = (timestamps.at(-1) ?? 0) - low;
  const bins = useMemo(() => {
    const counts = Array<number>(24).fill(0);
    for (const event of events) {
      const ratio = span ? (Date.parse(event.origin_time) - low) / span : 0;
      counts[Math.min(23, Math.floor(ratio * 24))]++;
    }
    return counts;
  }, [events, span, low]);
  const last = timestamps.length - 1;
  const next = cursor === null ? -1 : timestamps.findIndex((stamp) => stamp > cursor);
  const index = next < 0 ? last : next - 1;
  const maxBin = Math.max(1, ...bins);
  const dateLabel = (stamp: number | undefined) => stamp === undefined ? "—" : time(locale, new Date(stamp).toISOString());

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
      <small>{t("Yüklenen ve yerel filtrelerden geçen olaylar", "Loaded events after local filters")} · {count(locale, events.length)} · UTC</small>
    </div></div>
    <div className="atlas-timeline-plot">
      <div className="atlas-histogram" role="img" aria-label={t("Yüklenen olayların zaman dilimlerine göre dağılımı", "Loaded events by time interval")}>
        {bins.map((value, position) => <i key={position} style={{ height: value ? `${Math.max(8, value / maxBin * 100)}%` : "2px" }}
          data-before={cursor === null || !span || low + span * position / bins.length <= cursor} title={count(locale, value)}/>)}
      </div>
      <input type="range" min="0" max={Math.max(0, last)} value={Math.max(0, index)} disabled={last < 0}
        aria-label={t("Tarihsel zaman konumu", "Historical time cursor")}
        aria-valuetext={dateLabel(timestamps[index])} onChange={(event) => step(Number(event.target.value))}/>
      <div className="atlas-timeline-dates"><span>{dateLabel(timestamps[0])}</span>
        <strong data-testid="atlas-time-cursor">{cursor === null ? t("Tüm yüklenen dönem", "Entire loaded period") : dateLabel(cursor)}</strong><span>{dateLabel(timestamps.at(-1))}</span></div>
    </div>
    <div className="atlas-playback">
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
