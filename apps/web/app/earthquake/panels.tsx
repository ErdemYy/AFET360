import { ArrowUpRight, CircleCheck, CircleHelp, Database, FileCheck2, Globe, LockKeyhole, MapPin, ShieldCheck } from "lucide-react";
import type { ReactNode } from "react";
import { selectSnapshot, type Area, type Overview } from "../../lib/earthquake";
import type { Locale } from "../workspace/catalog";
import { count, time, type Translate } from "../workspace/strings";
import { capabilityName, groups, regionName, sources, state, stateExplanation } from "./strings";

export function Tag({ children, tone = "neutral" }: { children: ReactNode; tone?: string }) {
  return <span className="eq-tag" data-tone={tone}>{children}</span>;
}

export function ScientificStatus({ code, t, tone = "limited", explain = false }: {
  code: string; t: Translate; tone?: string; explain?: boolean;
}) {
  const description = explain ? stateExplanation(t, code) : undefined;
  return <span className="eq-scientific-status" data-scientific-status={code}>
    <Tag tone={tone}>{state(t, code)}</Tag>
    {description && <small>{description}</small>}
  </span>;
}

type Snapshot = ReturnType<typeof selectSnapshot>;
type Display = { t: Translate; locale: Locale };

export function AreaPreview({ area, all, t, locale }: Display & { area: Area; all: Area[] }) {
  const parent = all.find((entry) => entry.key === area.parent_aoi_key);
  const frame = parent && parent.west <= area.west && parent.east >= area.east &&
    parent.south <= area.south && parent.north >= area.north ? parent : area;
  const x = (longitude: number) => 56 + 408 * (longitude - frame.west) / (frame.east - frame.west);
  const y = (latitude: number) => 42 + 192 * (frame.north - latitude) / (frame.north - frame.south);
  const label = regionName(t, area.key, area.name);
  const longitudes = Array.from({ length: 5 }, (_, i) => frame.west + i * (frame.east - frame.west) / 4);
  const latitudes = Array.from({ length: 5 }, (_, i) => frame.north - i * (frame.north - frame.south) / 4);
  return <figure className="eq-map">
    <div className="eq-map-label"><Globe size={15} aria-hidden="true"/>{t("AOI koordinat şeması", "AOI coordinate diagram")} <code>{area.crs}</code></div>
    <svg viewBox="0 0 520 280" role="img" aria-label={`${label}, ${area.west}° E, ${area.south}° N, ${area.east}° E, ${area.north}° N`}>
      <rect className="eq-map-frame" x="56" y="42" width="408" height="192"/>
      {longitudes.map((value) => <g key={value}>
        <line x1={x(value)} x2={x(value)} y1="42" y2="234"/>
        <text x={x(value)} y="253" textAnchor="middle">{count(locale, value, 1)}°</text>
      </g>)}
      {latitudes.map((value) => <g key={value}>
        <line x1="56" x2="464" y1={y(value)} y2={y(value)}/>
        <text x="46" y={y(value) + 4} textAnchor="end">{count(locale, value, 1)}°</text>
      </g>)}
      <rect className="eq-map-extent" x={x(area.west)} y={y(area.north)} width={x(area.east) - x(area.west)} height={y(area.south) - y(area.north)}/>
      <text className="eq-map-name" x={x((area.west + area.east) / 2)} y={y((area.south + area.north) / 2) + 4} textAnchor="middle">{label}</text>
      <path className="eq-map-north" d="M483 69V48m-5 6 5-6 5 6"/>
      <text x="483" y="38" textAnchor="middle">{t("K", "N")}</text>
    </svg>
    <figcaption><span><i aria-hidden="true"/>{t("Seçili AOI sınır kutusu", "Selected AOI bounding box")}</span><span>{t("Boylam / Enlem", "Longitude / Latitude")}</span></figcaption>
  </figure>;
}

export function CatalogueFacts({ snapshot, t, locale }: Display & { snapshot: Snapshot }) {
  const { run, analysis, area, cutoff } = snapshot;
  const format = (value: string | null | undefined) => value ? `${time(locale, value)} UTC` : "—";
  return <div className="eq-facts">
    <div className="eq-total">
      <span>{t("Kanonik olaylar", "Canonical events")}</span>
      <strong data-testid="canonical-count">{run ? count(locale, run.canonical_event_count) : "—"}</strong>
      <small>{run ? t("Seçili snapshot üyeliği", "Selected snapshot membership") : t("Snapshot için uzlaştırma kaydı bulunamadı", "No reconciliation record for this snapshot")}</small>
    </div>
    <dl>
      <div><dt><MapPin size={15} aria-hidden="true"/>{t("Araştırma alanı (AOI)", "Area of interest (AOI)")}</dt><dd>{area ? regionName(t, area.key, area.name) : "—"}</dd></div>
      <div><dt>{t("Analiz kapsamı · UTC", "Analysis coverage · UTC")}</dt><dd>{analysis ? `${time(locale, analysis.start_time, true)} – ${time(locale, analysis.end_time, true)}` : "—"}</dd></div>
      <div><dt>{t("AOI arşiv kesimi", "AOI archive cutoff")}</dt><dd>{format(cutoff)}</dd></div>
      <div><dt>{t("Edinim büyüklük eşiği", "Acquisition magnitude floor")}</dt><dd>{analysis ? `M ≥ ${count(locale, analysis.acquisition_magnitude_floor, 2)}` : "—"}</dd></div>
    </dl>
  </div>;
}

export function Boundaries({ t }: { t: Translate }) {
  return <aside className="eq-inspector" aria-labelledby="eq-boundaries">
    <div className="eq-inspector-icon"><ShieldCheck size={20} aria-hidden="true"/></div>
    <h2 id="eq-boundaries">{t("Bilimsel sınırlar", "Scientific boundaries")}</h2>
    <p>{t("Bu çalışma alanı tarihsel arşivleri bilimsel araştırma için sunar.", "This workspace provides historical archives for scientific research.")}</p>
    <dl className="eq-flags">
      <div><dt>{t("Uyarılar", "Warnings")}</dt><dd>{t("Yalnız tarihsel araştırma", "Historical research only")}</dd></div>
      <div><dt>{t("Operasyonel kullanım", "Operational use")}</dt><dd>{t("Bu tarihsel kayıtlar uygun değil", "These historical records are ineligible")}</dd></div>
    </dl>
    <details className="eq-provenance"><summary>{t("Uyarı ve zaman kapsamı", "Warning and time scope")}</summary>
      <ul className="eq-notes">{["official_warning=false", "official_early_warning=false", "as_of_eligible=false"].map((code) =>
        <li key={code}>{stateExplanation(t, code)} <code>{code}</code></li>)}</ul>
    </details>
    <div className="eq-inspector-note">
      <CircleHelp size={17} aria-hidden="true"/>
      <div><strong>{t("ISC bülten gecikmesi", "ISC bulletin lag")}</strong>
        <p>{t("2023–2026 aralığı, incelenmiş bültenin gecikmesi nedeniyle eksik olabilir.", "The 2023–2026 interval may be incomplete due to the reviewed bulletin lag.")}</p></div>
    </div>
    <a className="eq-text-link" href="#scientific-notes">{t("Bilimsel uyarıları oku", "Read scientific caveats")} <ArrowUpRight size={15} aria-hidden="true"/></a>
  </aside>;
}

export function ScientificNotes({ data, t, locale }: Display & { data?: Overview }) {
  return <section className="eq-section" id="scientific-notes" aria-labelledby="eq-notes-title">
    <h2 id="eq-notes-title">{t("Bilimsel uyarılar", "Scientific caveats")}</h2>
    {data ? <ul className="eq-notes">{data.capabilities.mandatory_disclaimers[locale].map((note) => <li key={note}>{note}</li>)}</ul>
      : <p>{t("API uyarı metinleri henüz alınamadı. Bu çalışma alanı yalnızca tarihsel araştırma içindir.", "API caveats are currently unavailable. This workspace is for historical research only.")}</p>}
    <p>{t("KDE birim alan ve zaman başına katalog olay yoğunluğudur. Fiziksel risk olasılığı ayrı bir bilimsel ölçüttür.", "KDE describes catalogue event density per unit area and time. Physical risk probability is a separate scientific measure.")}</p>
  </section>;
}

export function Completeness({ snapshot, t, locale }: Display & { snapshot: Snapshot }) {
  const estimates = snapshot.completeness;
  return <section className="eq-section" aria-labelledby="eq-completeness">
    <div className="eq-section-head"><div><h2 id="eq-completeness">{t("Katalog tamlığı", "Catalogue completeness")}</h2>
      <p>{t("Mc tahminleri · Seçili snapshot analiz kohortu", "Mc estimates · Selected snapshot analysis cohort")}</p></div>
      {snapshot.analysis && <Tag>{snapshot.analysis.magnitude_type_group}</Tag>}</div>
    {estimates?.length ? <div className="eq-methods">{estimates.map((estimate) => {
      const valid = estimate.method_validity === "VALID";
      return <div key={estimate.method}>
        <span className="eq-method">{estimate.method.replace("_", " ")}</span>
        <strong>{estimate.estimated_mc === null ? "—" : count(locale, estimate.estimated_mc, 2)}</strong>
        <Tag tone={valid ? "good" : "limited"}>{state(t, estimate.method_validity)}</Tag>
        <small>{state(t, estimate.censoring_status)}</small>
        <small>{estimate.uncertainty_mc === null ? t("Belirsizlik değeri yayımlanmadı", "Uncertainty value unavailable") :
          `${t("Yöntem belirsizliği", "Method uncertainty")} · ${count(locale, estimate.uncertainty_mc, 2)}`}</small>
        <small>{t("Mc üstü örnek", "Sample above Mc")} · {count(locale, estimate.sample_count_above_mc)}</small>
      </div>;
    })}</div> : <p className="eq-empty">{t("Bu snapshot için tamlık analizi kaydı bulunamadı.", "No completeness analysis is available for this snapshot.")}</p>}
  </section>;
}

const tones = { IMPLEMENTED_AND_VALIDATED: "good", RESEARCH_ONLY: "research", FEASIBILITY_ONLY: "limited", NOT_IMPLEMENTED: "neutral" };
export function CapabilityExplorer({ data, t, locale, delivered }: Display & { data: Overview; delivered?: ReactNode }) {
  const entries = Object.entries(data.capabilities.capabilities);
  const organized = groups.map((group) => ({ key: String(group.key), title: t(group.name[0], group.name[1]),
    items: entries.filter(([key]) => group.ids.some((id) => id === key)) }));
  const other = entries.filter(([key]) => !groups.some((group) => group.ids.some((id) => id === key)));
  if (other.length) organized.push({ key: "other", title: t("Diğer", "Other"), items: other });
  return <section className="eq-section" id="capabilities" aria-labelledby="eq-capabilities">
    <div className="eq-section-head"><div><h2 id="eq-capabilities">{t("Bilimsel yetenekler", "Scientific capabilities")}</h2>
      <p>{t("Salt okunur bilimsel backend kapsamı", "Read-only scientific backend coverage")}
        {data.readOnlyEndpoints !== undefined && ` · ${count(locale, data.readOnlyEndpoints)} GET · EQ-BE4 OpenAPI`}</p></div>
      <Tag>{count(locale, entries.length)} {t("yetenek", "capabilities")}</Tag></div>
    {delivered}
    <div className="eq-folds">{organized.filter((group) => group.items.length).map((group) =>
      <details key={group.key} open={group.key === "catalogue" || undefined}>
        <summary><span>{group.title}</span><small>{count(locale, group.items.length)}</small></summary>
        <ul>{group.items.map(([key, value]) => <li key={key}><span>{capabilityName(t, key)}</span>
          <Tag tone={tones[value.status]}>{state(t, value.status)}</Tag></li>)}</ul>
      </details>)}</div>
  </section>;
}

export function SourceRegistry({ data, t }: { data: Overview; t: Translate }) {
  const gates = Object.entries(data.capabilities.source_gates);
  const blockedCount = gates.filter(([, value]) => value.startsWith("BLOCKED_")).length;
  return <section className="eq-section" id="sources" aria-labelledby="eq-sources">
    <div className="eq-section-head"><div><h2 id="eq-sources">{t("Kaynak merkezi", "Source centre")}</h2>
      <p>{t("Lisans, TLS ve yeniden dağıtım koşulları", "Licensing, TLS and redistribution conditions")}</p></div>
      <Tag tone={blockedCount ? "limited" : "good"}>{blockedCount} {t("engelli kaynak", "blocked sources")}</Tag></div>
    <div className="eq-folds">{gates.map(([key, gate]) => {
      const source = sources[key as keyof typeof sources];
      const provider = data.providers.items.find((item) => item.provider_id === source?.provider);
      const faultSource = data.faults.readiness.sources.find((item) => item.source_code === key);
      const signedMetadata = key === "eshm20_doi" ? data.hazard.source_gates.eshm20_datacite_doi_10_12686 : null;
      const blocked = gate.startsWith("BLOCKED_");
      const academic = gate.startsWith("ACADEMIC_");
      const metadata = gate.startsWith("METADATA_");
      const ready = gate.startsWith("OPEN_");
      const Icon = blocked ? LockKeyhole : ready ? CircleCheck : FileCheck2;
      const attribution = key === "gem_gaf_db" ? "Styron & Pagani (2020), doi:10.1177/8755293020944182"
        : key === "eshm20_doi" ? "ESHM20, doi:10.12686/eshm20-main-datasets" : provider?.attribution;
      return <details key={key}>
        <summary><Icon size={16} aria-hidden="true"/><span>{source?.name ?? key}</span>
          <Tag tone={blocked ? "limited" : ready ? "good" : "research"}>{blocked ? t("Engelli", "Blocked")
            : academic ? t("Akademik atıf", "Academic citation") : metadata ? "Metadata" : ready ? t("Açık", "Open") : t("İnceleme gerekli", "Review required")}</Tag></summary>
        <div className="eq-source-detail">
          <p>{source ? t(source.detail[0], source.detail[1]) : t("Kaynak için açıklama yok.", "No description for this source.")}</p>
          <code>{gate}</code>
          {provider && <small>{provider.product_id} · {state(t, provider.tls_status)}</small>}
          {key === "afad" && data.status.afad_record_access !== gate && <small><code>{data.status.afad_record_access}</code></small>}
          {faultSource?.license_spdx && <small>{faultSource.license_spdx}</small>}
          {signedMetadata && signedMetadata !== gate && <small><code>{signedMetadata}</code></small>}
          {attribution && <small>{t("Atıf", "Attribution")} · {attribution}</small>}
          {provider?.license_ref?.startsWith("https://") && <a className="eq-text-link" href={provider.license_ref} target="_blank" rel="noreferrer">{t("Lisans kaydı", "Licence record")} <ArrowUpRight size={14} aria-hidden="true"/></a>}
        </div>
      </details>;
    })}</div>
    {!gates.length && <p className="eq-empty">{t("Kaynak kapısı kaydı bulunamadı.", "No source gates are available.")}</p>}
    <p className="eq-policy"><LockKeyhole size={16} aria-hidden="true"/><span>
      {t("ISC katkılı kayıtlar ve eşleştirme kanıtları, izole yerel araştırma ortamında sunulur.", "ISC-derived records and reconciliation evidence are served in the isolated local research environment.")} <code>PUBLIC_SERVING_FAIL_CLOSED_REQUIRED</code>
    </span></p>
  </section>;
}

export function Provenance({ snapshot, data, t, locale }: Display & { snapshot: Snapshot; data: Overview }) {
  const { run, area, analysis, acquisitions } = snapshot;
  return <section className="eq-section" aria-labelledby="eq-provenance">
    <details className="eq-provenance">
      <summary id="eq-provenance"><Database size={17} aria-hidden="true"/>{t("Sürüm ve veri kökeni", "Version and provenance")}</summary>
      <dl>
        <div><dt>{t("Snapshot kimliği", "Snapshot key")}</dt><dd><code>{snapshot.label ?? "—"}</code></dd></div>
        <div><dt>{t("Uzlaştırma kaydı", "Reconciliation run")}</dt><dd><code>{run?.id ?? "—"}</code></dd></div>
        <div><dt>{t("Uzlaştırma zamanı · UTC", "Reconciliation time · UTC")}</dt><dd>{time(locale, run?.created_at)}</dd></div>
        <div><dt>{t("Yöntem ve kaynak önceliği", "Method and source preference")}</dt><dd><code>{[run?.algorithm_version, run?.source_preference_version].filter(Boolean).join(" · ") || "—"}</code></dd></div>
        <div><dt>{t("Köken referansı", "Provenance reference")}</dt><dd><code>{run?.provenance_ref ?? "—"}</code></dd></div>
        <div><dt>SHA-256</dt><dd><code>{run?.output_checksum ?? "—"}</code></dd></div>
        <div><dt>{t("AOI sürümü ve kökeni", "AOI version and provenance")}</dt><dd><code>{area ? `${area.key} · ${area.version} · ${area.provenance_ref}` : "—"}</code></dd></div>
        <div><dt>{t("AOI geçerliliği · UTC", "AOI validity · UTC")}</dt><dd>{area ? `${time(locale, area.valid_from)} → ${area.valid_to ? time(locale, area.valid_to) : t("Açık uçlu", "Open-ended")}` : "—"}</dd></div>
        <div><dt>{t("Çok kaynaklı olaylar / belirsiz çiftler", "Multi-source events / ambiguous pairs")}</dt><dd>{run ? `${count(locale, run.multi_source_canonical_count)} / ${count(locale, run.ambiguous_pair_count)}` : "—"}</dd></div>
        <div><dt>{t("Analiz kaydı / uygun örnek", "Analysis run / eligible sample")}</dt><dd>{analysis ? `${analysis.id} / ${count(locale, analysis.eligible_records)}` : "—"}</dd></div>
        <div><dt>{t("Edinim sicili · AOI", "Acquisition registry · AOI")}</dt><dd>{acquisitions.length ? acquisitions.map((item) => <span className="eq-provenance-source" key={item.id}>{item.attribution} · {item.product_id} · {time(locale, item.retrieved_at)} UTC</span>) : "—"}</dd></div>
        <div><dt>{t("Arşiv uzlaştırma çalıştırmaları", "Archive reconciliation runs")}</dt><dd>{count(locale, data.history.reconciliation_runs)}</dd></div>
        <div><dt>{t("Fay veri seti / segment", "Fault datasets / segments")}</dt><dd>{count(locale, data.faults.persisted_datasets)} / {count(locale, data.faults.persisted_segments)}</dd></div>
        <div><dt>{t("Yer hareketi araştırma sürümü", "Ground-motion research version")}</dt><dd><code>{data.hazard.gmm_version}</code> · {state(t, data.hazard.psha_status)}</dd></div>
      </dl>
    </details>
  </section>;
}
