import type { ReactNode } from "react";
import { AlertTriangle, CircleHelp, Layers3, MapPin, Radar, RefreshCw } from "lucide-react";
import { object, string, uuidPattern, type Locale, type Properties } from "./catalog";
import type { Remote } from "./remote";
import { count, stateName, time, type Translate } from "./strings";

export function BrandMark() {
  return <svg viewBox="0 0 42 42" width="40" height="40" fill="none" aria-hidden="true">
    <path d="M37 13a18 18 0 1 0-12 26M31 15a12 12 0 1 0-7 18M25 17a6 6 0 1 0-.5 10M21 21l13-11" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
    <circle cx="21" cy="21" r="2.4" fill="currentColor"/><circle cx="34" cy="10" r="3" fill="currentColor"/>
    <circle cx="31" cy="24" r="1.7" fill="currentColor"/><circle cx="36" cy="31" r="1.7" fill="currentColor"/>
  </svg>;
}
export function IconButton({ label, children, onClick, active, disabled }: { label: string; children: ReactNode; onClick: () => void; active?: boolean; disabled?: boolean }) {
  return <button type="button" className="icon-button" title={label} aria-label={label} aria-pressed={active} disabled={disabled} onClick={onClick}>{children}</button>;
}

export function Fields({ rows }: { rows: [string, ReactNode][] }) {
  return <dl className="data-fields">{rows.map(([label, value]) => <div key={label}><dt>{label}</dt><dd>
    {typeof value === "string" && uuidPattern.test(value)
      ? <span className="mono" title={value} aria-label={value}>{value.slice(0,8)}…{value.slice(-4)}</span> : value ?? "—"}
  </dd></div>)}</dl>;
}

export function Status({ remote, t, retry }: { remote: Remote<unknown>; t: Translate; retry?: () => void }) {
  if (remote.status === "idle" || remote.status === "ready") return null;
  if (remote.status === "loading") return <div className="loading-state" role="status"><span />{t("Veriler yükleniyor", "Loading data")}</div>;
  const explanation = new Map([
    [404, t("Kayıt bulunamadı", "Record not found")], [413, t("Yanıt boyut sınırını aştı", "Response size exceeded")],
    [422, t("Sorgu parametreleri geçersiz", "Invalid query parameters")], [429, t("İstek sınırına ulaşıldı", "Request limit reached")],
  ]).get(remote.error ?? 503) ?? t("API bağlantısı kurulamadı", "API connection unavailable");
  return <div className="notice" role="status"><AlertTriangle size={16}/><span>{remote.status === "stale" ? t("Önceki veri gösteriliyor", "Showing previous data") + " · " : ""}{explanation}</span>
    {retry && <IconButton label={t("Yeniden dene", "Retry")} onClick={retry}><RefreshCw size={15}/></IconButton>}</div>;
}

export function SpatialHelp({ t, national }: { t: Translate; national?: boolean }) {
  return <div className="guide">
    <div className="radar-emblem"><Radar size={34} strokeWidth={1.25} /></div>
    <h2>{national ? t("Türkiye afet araştırmaları", "Türkiye hazard research") : t("Muğla araştırma alanı", "Muğla research area")}</h2>
    {national && <p>{t("Afetler menüsünden araştırma ekranlarına geçin. Buradaki gözlem katmanları Muğla pilotuna aittir.", "Open Hazards for research screens. Observation layers here cover the Muğla pilot.")}</p>}
    <p>{t("Haritada bir hücreyi ya da gözlem noktasını seçerek kaynağını ve geçerlilik zamanını inceleyin.", "Select a cell or observation on the map to inspect its source and validity times.")}</p>
    <div className="guide-row"><Layers3 size={17}/><span>{t("Katmanları karşılaştırın", "Compare layers")}</span></div>
    <div className="guide-row"><MapPin size={17}/><span>{t("Koordinat veya kayıt kimliğiyle arayın", "Search by coordinate or record ID")}</span></div>
  </div>;
}
export function Note({ children }: { children: ReactNode }) { return <div className="notice"><CircleHelp size={16}/><span>{children}</span></div>; }

export function coords(locale: Locale, coordinates: unknown) {
  return Array.isArray(coordinates) && coordinates.length >= 2 && typeof coordinates[0] === "number" && typeof coordinates[1] === "number" ?
    `${count(locale, coordinates[1], 5)}°, ${count(locale, coordinates[0], 5)}°` : "—";
}

export function Lineage({ t, locale, properties }: { t: Translate; locale: Locale; properties: Properties }) {
  const quality = object(properties.quality);
  const evidence = string(properties.availability_evidence) || "UNKNOWN";
  const revision = properties.source_revision_id ?? properties.revision_id ?? properties.boundary_revision_id;
  const license = string(properties.license_ref) || string(object(properties.details).license_url);
  const safeLicense = /^https:\/\/[\w.-]+(?:\/[^\s]*)?$/.test(license);
  return <section className="detail-block">
    <h3>{t("Kaynak ve veri kökeni", "Source and provenance")}</h3>
    <Fields rows={[
      [t("Kaynak revizyonu", "Source revision"), string(revision) || "—"],
      [t("Provenance kimliği", "Provenance ID"), string(properties.provenance_id) || "—"],
      [t("Edinim · UTC", "Retrieved · UTC"), time(locale, properties.retrieved_at ?? object(properties.details).retrieved_at)],
      [t("Yayın · UTC", "Published · UTC"), time(locale, properties.published_at)],
      [t("Araştırma zamanı uygunluğu", "As-of eligibility"), <span key="eligibility" className="warning-text">{t("Uygun değil", "Ineligible")} · {stateName(t, evidence)}</span>],
      [t("Kalite", "Quality"), stateName(t, string(quality.status ?? properties.quality_status ?? object(properties.details).quality) || "UNKNOWN")],
      [t("Sürüm", "Version"), string(quality.version ?? properties.parser_version ?? properties.product_version) || "—"],
      [t("Atıf", "Attribution"), string(properties.attribution) || "—"],
      [t("Lisans", "License"), safeLicense ? <a key="license" href={license} target="_blank" rel="noreferrer">{t("Lisans koşulları", "License terms")}</a> : "—"],
    ]}/>
  </section>;
}
