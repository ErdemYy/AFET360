"use client";

import { Crosshair, ExternalLink, MapPin, X } from "lucide-react";
import { eventDetail, eventProviders, faultDetail, faultProvenance, providerRecord, proximity, type AtlasEvent } from "../../../lib/earthquake-atlas";
import type { Locale } from "../../workspace/catalog";
import { count, time, type Translate } from "../../workspace/strings";
import { Fields } from "../../workspace/ui";
import type { AtlasSelection } from "./atlas-map";
import { useAtlasRead } from "./use-atlas";

type Display = { t: Translate; locale: Locale };
const km = (value: number | null, locale: Locale) => value === null ? "—" : `${count(locale, value, 2)} km`;

function Provider({ provider, detail, t, locale }: Display & { provider: "usgs" | "emsc"; detail?: string }) {
  const record = useAtlasRead(detail ? `provider/${provider}/${encodeURIComponent(detail)}` : "", providerRecord);
  if (!detail) return null;
  const item = record.data?.item;
  return <section className="atlas-inspector-block">
    <h3>{provider.toUpperCase()}</h3>
    {record.loading ? <p role="status">{t("Kaynak revizyonu yükleniyor.", "Loading source revision.")}</p>
      : item ? <Fields rows={[
        [t("Büyüklük ve ölçek", "Magnitude and scale"), item.magnitude === null ? "—" : `${count(locale, item.magnitude, 2)} ${item.magnitude_type ?? "—"}`],
        [t("Oluşum · UTC", "Origin · UTC"), time(locale, item.origin_time)],
        [t("Derinlik", "Depth"), km(item.depth_km, locale)],
        [t("Konum", "Location"), `${count(locale, item.latitude, 4)}°, ${count(locale, item.longitude, 4)}°`],
        [t("Yatay / düşey belirsizlik", "Horizontal / vertical uncertainty"), `${km(item.horizontal_uncertainty_km, locale)} / ${km(item.vertical_uncertainty_km, locale)}`],
        [t("Revizyon", "Revision"), `${count(locale, item.revision)} · ${item.review_status}`],
        [t("Edinim · UTC", "Retrieval · UTC"), time(locale, item.retrieved_at)],
        [t("Atıf", "Attribution"), item.attribution],
      ]}/> : <p>{t("Saklanan sağlayıcı revizyonuna erişilemiyor.", "The persisted provider revision is unavailable.")}</p>}
  </section>;
}

function EventInspector({ event, t, locale, onFault }: Display & { event: AtlasEvent; onFault: (id: string) => void }) {
  const path = `event/${event.canonical_event_id}`;
  const detail = useAtlasRead(path, eventDetail);
  const valid = detail.data?.item.canonical_event_id === event.canonical_event_id &&
    detail.data.item.reconciliation_run_id === event.reconciliation_run_id;
  const providerResponse = useAtlasRead(valid ? path + "/providers" : "", eventProviders);
  const provider = providerResponse.data?.item.reconciliation_run_id === event.reconciliation_run_id ?
    providerResponse.data.item : undefined;
  const distance = useAtlasRead(valid ? path + "/proximity" : "", proximity);
  const near = distance.data?.proximity;
  const member = (value: string) => provider?.member_identities.find((entry) => entry.startsWith(value + ":"))?.slice(value.length + 1);
  return <>
    <div className="atlas-inspector-hero"><MapPin size={22} aria-hidden="true"/>
      <strong>{event.magnitude === null ? "—" : count(locale, event.magnitude, 2)} <small>{event.magnitude_type ?? t("Ölçek bilinmiyor", "Unknown scale")}</small></strong>
      <span>{time(locale, event.origin_time)} UTC</span>
    </div>
    <Fields rows={[
      [t("Kanonik kimlik", "Canonical identity"), event.canonical_event_id],
      [t("Uzlaştırma çalıştırması", "Reconciliation run"), event.reconciliation_run_id],
      [t("Konum", "Location"), `${count(locale, event.latitude, 4)}°, ${count(locale, event.longitude, 4)}°`],
      [t("Derinlik", "Depth"), km(event.depth_km, locale)],
      [t("Sabit derinlik", "Fixed depth"), event.depth_fixed === null ? t("Bilinmiyor", "Unknown") : event.depth_fixed ? t("Sabit atanmış", "Fixed assignment") : t("Sabit atanmadı", "Unfixed")],
      [t("Öncelikli kaynak", "Preferred source"), event.preferred_provider.toUpperCase()],
      [t("Kaynak sayısı", "Source count"), count(locale, event.provider_count)],
      [t("Kalite ve uzlaştırma", "Review and reconciliation"), `${event.review_status} · ${event.reconciliation_status}`],
      [t("Kaynaklar arası konum farkı", "Inter-source location spread"), km(event.max_distance_km, locale)],
      [t("Kaynaklar arası derinlik farkı", "Inter-source depth spread"), km(event.depth_range_km, locale)],
      [t("Yöntem sürümü", "Method version"), event.reconciliation_algorithm_version],
      [t("Kaynak önceliği sürümü", "Source preference version"), event.source_preference_version],
      [t("Köken · SHA-256", "Provenance · SHA-256"), event.canonical_revision_checksum],
    ]}/>
    {event.depth_fixed && <p className="atlas-caveat">{t("Sabit atanmış derinlik belirsizlik içerir.", "A fixed depth assignment carries uncertainty.")}</p>}
    {detail.loading && <p role="status">{t("Olay ayrıntıları yükleniyor.", "Loading event details.")}</p>}
    {(detail.error || detail.data && !valid) && <p className="atlas-caveat">{t("Bu katalog sürümüne bağlı ek ayrıntılar alınamadı.", "Additional details for this catalogue run are unavailable.")}</p>}
    <details className="atlas-inspector-block" open>
      <summary>{t("Çok kaynaklı kayıtlar", "Multi-source records")}</summary>
      <p>{t("Büyüklük ölçekleri kaynaklara göre korunur. Kaynak farkları ölçüm belirsizliği için bağlam sağlar.", "Magnitude scales remain source-specific. Differences between sources provide uncertainty context.")}</p>
      {provider ? <>
        <p>{t("Kaynaklar", "Sources")} · {event.providers_present.map((value) => value.toUpperCase()).join(", ")}</p>
        <Provider provider="usgs" detail={member("usgs")} t={t} locale={locale}/>
        <Provider provider="emsc" detail={member("emsc")} t={t} locale={locale}/>
        {event.providers_present.includes("isc") && <p>{t("ISC katkısı · Yalnızca yerel araştırma", "ISC contribution · Local research only")}</p>}
      </> : <p>{providerResponse.loading ? t("Kaynak bilgisi yükleniyor.", "Loading source information.") : t("Kaynak ayrıntıları alınamadı.", "Source details are unavailable.")}</p>}
    </details>
    <details className="atlas-inspector-block" open>
      <summary>{t("2B yüzey fay izi yakınlığı", "2D surface fault-trace proximity")}</summary>
      <p>{t("Fay yakınlığı tektonik nedensellik kanıtı değildir.", "Fault proximity is not evidence of tectonic causation.")}</p>
      {near ? <><Fields rows={[
        [t("En yakın mesafe", "Nearest distance"), km(near.distance_km, locale)],
        [t("Kapsam", "Coverage"), near.coverage_status],
        [t("Hesap kaynağı", "Calculation source"), distance.data?.source === "COMPUTED_ON_DEMAND" ?
          t("İstek anında hesaplandı", "Computed on demand") : distance.data?.source],
        [t("Kapsam sınırına mesafe", "Distance to coverage boundary"), km(near.distance_to_coverage_boundary_km, locale)],
        [t("Yöntem", "Method"), near.method_version],
      ]}/>{near.boundary_warning && <p className="atlas-caveat">{t("Araştırma kapsamı sınırı mesafe yorumunu kısıtlıyor.", "The research coverage boundary limits interpretation of the distance.")}</p>}
        {near.nearest_segment_id && <button onClick={() => onFault(near.nearest_segment_id!)}>{t("En yakın fayı incele", "Inspect nearest fault")}</button>}</> :
        <p>{distance.loading ? t("Yakınlık yükleniyor.", "Loading proximity.") : t("Yakınlık kaydı alınamadı.", "Proximity data is unavailable.")}</p>}
    </details>
  </>;
}

function FaultInspector({ id, t, locale }: Display & { id: string }) {
  const segment = useAtlasRead(`fault/${id}`, faultDetail);
  const origin = useAtlasRead(`fault/${id}/provenance`, faultProvenance);
  const data = segment.data?.segment.id === id ? segment.data.segment : undefined;
  const proof = origin.data?.provenance.id === id ? origin.data : undefined;
  return <>
    <div className="atlas-inspector-hero"><Crosshair size={20}/><strong>{data?.fault_name || t("Aktif fay izi", "Active fault trace")}</strong>
      <span>GEM GAF-DB · {data?.catalog_id ?? "—"}</span></div>
    {data ? <Fields rows={[
      [t("Segment kimliği", "Segment identity"), data.id],
      [t("Veri seti kimliği", "Dataset identity"), data.dataset_id],
      [t("Jeodezik uzunluk", "Geodesic length"), km(data.geodesic_length_km, locale)],
      [t("Kayma tipi", "Slip type"), data.slip_type ?? "—"],
      [t("Geometri doğrulaması", "Geometry validation"), data.validation_status],
      [t("Geometri onarımı", "Geometry repair"), data.was_repaired ? t("Onarıldı", "Repaired") : t("Gerekmedi", "Not required")],
    ]}/> : <p role="status">{segment.loading ? t("Fay ayrıntısı yükleniyor.", "Loading fault details.") : t("Fay ayrıntısı alınamadı.", "Fault details are unavailable.")}</p>}
    {proof ? <details className="atlas-inspector-block" open><summary>{t("Kaynak ve geometri kökeni", "Source and geometry provenance")}</summary>
      <Fields rows={[
        [t("Veri seti", "Dataset"), proof.provenance.dataset_code],
        [t("Lisans", "Licence"), proof.provenance.license_spdx],
        [t("Atıf", "Attribution"), proof.provenance.attribution],
        [t("Kaynak sürümü", "Source version"), proof.provenance.pinned_commit_sha],
        ["DOI", proof.provenance.doi],
        ...proof.geometry_revisions.map((item): [string, string] => [
          item.geometry_role, `${item.geometry_type} · ${item.crs} · ${count(locale, item.vertex_count)} · ${time(locale, item.created_at)} UTC`,
        ]),
      ]}/></details> : <p>{origin.loading ? t("Köken bilgisi yükleniyor.", "Loading provenance.") : t("Köken bilgisi alınamadı.", "Provenance is unavailable.")}</p>}
    <a className="eq-text-link" href="https://doi.org/10.1177/8755293020944182" target="_blank" rel="noreferrer">GEM GAF-DB <ExternalLink size={14} aria-hidden="true"/></a>
    <p className="atlas-caveat">{t("Fay izi yüzey geometrisini gösterir. Yakınlık tektonik nedensellik kanıtı değildir.", "Fault traces describe surface geometry. Proximity is not evidence of tectonic causation.")}</p>
  </>;
}

export function Inspector({ selection, t, locale, close, clear, focus, onFault, canFocus }: Display & {
  selection: AtlasSelection; close: () => void; clear: () => void; focus: () => void; onFault: (id: string) => void; canFocus: boolean;
}) {
  return <div className="atlas-inspector-content" data-testid="atlas-inspector">
    <div className="atlas-panel-title"><h2>{selection.kind === "event" ? t("Olay inceleme", "Event inspection") : t("Fay inceleme", "Fault inspection")}</h2>
      <button onClick={close} aria-label={t("İnceleyiciyi kapat", "Close inspector")}><X size={16}/></button></div>
    <div className="atlas-inspector-actions">
      {canFocus && <button className="atlas-focus" onClick={focus}><Crosshair size={16}/>{t("Haritada odakla", "Focus on map")}</button>}
      <button className="atlas-focus" onClick={clear}>{t("Seçimi temizle", "Clear selection")}</button>
    </div>
    {selection.kind === "event" ? <EventInspector event={selection.event} t={t} locale={locale} onFault={onFault}/>
      : <FaultInspector id={selection.id} t={t} locale={locale}/>}
  </div>;
}
