"use client";

import { Database, ArrowUpRight } from "lucide-react";
import { useState } from "react";
import { researchHref, useResearchView } from "../research-nav";
import { Metrics, numeric, Panel, Records, utc, type View } from "../labs/shared";
import { ScientificStatus, Tag } from "../panels";
import { sources, snapshotName } from "../strings";
import { ResearchState, ResearchWorkspace, useResearch } from "../research/shared";
import { hypotheses, methods } from "./catalogue";

type Capabilities = ReturnType<typeof useResearch<"capabilities">>;
type Availability = "LIVE_PERSISTED" | "VERIFIED_ARCHIVE" | "METADATA_ONLY" | "NOT_PERSISTED_IN_DB" | "FIXTURE_ONLY" | "BLOCKED" | "FEASIBILITY_ONLY";

const availabilityNames: Record<Availability, [string, string]> = {
  LIVE_PERSISTED: ["Canlı kalıcı kayıt", "Live persisted record"],
  VERIFIED_ARCHIVE: ["Doğrulanmış arşiv kapsamı", "Verified archive scope"],
  METADATA_ONLY: ["Yalnızca metadata", "Metadata only"],
  NOT_PERSISTED_IN_DB: ["Runtime kaydı eksik", "Missing runtime result"],
  FIXTURE_ONLY: ["Yalnızca test fixture’ı", "Fixture validation only"],
  BLOCKED: ["Erişim engelli", "Access blocked"],
  FEASIBILITY_ONLY: ["Yalnızca fizibilite", "Feasibility only"],
};

export function SourceWorkspace() {
  const model = useResearchView();
  const { t } = model;
  const caps = useResearch("capabilities");
  const runs = useResearch("reconciliation");
  return <ResearchWorkspace model={model} page="sources" icon={Database} capabilities={caps}
    title={t("Bilimsel Kaynak Merkezi", "Scientific Source Center")}
    description={t("Kaynak erişimini, yeniden kullanım koşullarını ve araştırma sonuçlarının dayandığı kanıtı inceleyin.",
      "Review source access, reuse conditions and the evidence behind research results.")}>
    <SourceInventory model={model} caps={caps}/>
    <Lineage model={model} runs={runs}/>
    <AvailabilityExplorer model={model} runs={runs}/>
    <Panel title={t("Bilimsel yöntem kütüphanesi", "Research methodology library")} id="method-library" wide
      description={t("Donmuş yöntem sürümleri ve AFET360 literatür kaydı", "Frozen method versions and AFET360 literature registry")}>
      <div className="research-methods">{methods.map((method) => <details key={method.name[1]} className="lab-disclosure">
        <summary>{t(...method.name)}</summary>
        <Metrics items={[
          [t("Amaç, girdi ve çıktı", "Purpose, input and output"), t(...method.scope)],
          [t("Varsayım ve sınırlama", "Assumptions and limitations"), t(...method.limits)],
          [t("Uygulama sürümü", "Implementation version"), method.version],
          [t("Yetenek durumu", "Capability status"), caps.data?.capabilities[method.capability]?.status],
        ]}/>
        {method.reference && <Citation reference={method.reference}/>}
      </details>)}</div>
    </Panel>
    <Panel title={t("Hipotez kanıtları", "Hypothesis evidence")} id="hypothesis-evidence" wide
      description={t("EQ-0–EQ-7 nihai bilimsel inceleme kaydı. Kapsam ve sonuç birlikte okunur.",
        "EQ-0–EQ-7 final scientific review. Interpret each result within its study scope.")}>
      <Records caption={t("Bilimsel hipotez durumu", "Scientific hypothesis status")}
        columns={[t("Hipotez", "Hypothesis"), t("İnceleme durumu", "Review status"), t("Araştırma kapsamı", "Research scope")]}
        rows={hypotheses.map(([id, status, name, summary]) => [`${id} · ${t(...name)}`, <Tag key={id} tone="research">{status}</Tag>, t(...summary)])}/>
    </Panel>
  </ResearchWorkspace>;
}

function Citation({ reference }: { reference: [string, number, string, string?] }) {
  const [authors, year, title, doi] = reference;
  return <p className="lab-copy" lang="en">{authors} ({year}). <cite>{title}</cite>
    {doi && <> · <a className="eq-text-link" href={`https://doi.org/${doi}`} target="_blank" rel="noreferrer">DOI {doi} <ArrowUpRight size={13} aria-hidden="true"/></a></>}</p>;
}

function SourceInventory({ model, caps }: { model: View; caps: Capabilities }) {
  const { t, locale } = model;
  const providers = useResearch("providers");
  const statuses = useResearch("status");
  const faults = useResearch("faults");
  const faultRecords = useResearch("faultDatasets");
  const datasets = useResearch("datasets");
  const [filter, setFilter] = useState("all");
  const gates = Object.entries(caps.data?.source_gates ?? {});
  const options = gates.filter(([key, gate]) => filter === "all" ||
    (filter === "blocked" && gate.startsWith("BLOCKED_")) ||
    (filter === "metadata" && gate.startsWith("METADATA_")) ||
    (filter === "local" && key === "isc") ||
    (filter === "open" && gate.startsWith("OPEN_")));

  return <Panel title={t("Kaynak sicili ve veri hakları", "Source registry and data rights")} id="source-registry" wide>
    <div className="research-controls"><label className="lab-field"><span id="source-filter-label">{t("Hak ve erişim filtresi", "Rights and access filter")}</span>
      <select aria-labelledby="source-filter-label" value={filter} onChange={(event) => setFilter(event.target.value)}>
        <option value="all">{t("Tüm kaynaklar", "All sources")}</option><option value="open">{t("Açık lisans", "Open licence")}</option>
        <option value="local">{t("Yerel araştırma", "Local research")}</option><option value="metadata">{t("Metadata", "Metadata")}</option>
        <option value="blocked">{t("Engelli", "Blocked")}</option>
      </select></label></div>
    {!caps.data ? <ResearchState read={caps} model={model} empty={t("Kaynak kapısı kaydı yok.", "No source gate record.")}/> :
      options.length ? <div className="eq-folds">{options.map(([key, gate]) => {
        const registry = sources[key as keyof typeof sources];
        const provider = providers.data?.items.find((item) => item.provider_id === registry?.provider);
        const fault = faults.data?.readiness.sources.find((item) => item.source_code === key);
        const gem = key === "gem_gaf_db" ? faultRecords.data?.items.find((item) => item.license_spdx === "CC-BY-SA-4.0") : undefined;
        const hazardRow = key === "eshm20_doi" ? datasets.data?.datasets[0] : undefined;
        const hazard = hazardRow && ("record_payload" in hazardRow ? hazardRow.record_payload : hazardRow);
        const blocked = gate.startsWith("BLOCKED_");
        const href = provider?.license_ref?.startsWith("https://") ? provider.license_ref : undefined;
        return <details key={key}>
          <summary><span>{registry?.name ?? provider?.name ?? key}</span><Tag tone={blocked ? "limited" : "research"}>
            {key === "isc" ? t("Yerel araştırma", "Local research") : blocked ? t("Engelli", "Blocked") :
              gate.startsWith("METADATA_") ? "Metadata" : gate.startsWith("OPEN_") ? t("Açık", "Open") : t("İnceleme", "Review")}</Tag></summary>
          <div className="eq-source-detail">
            {provider && <p>{provider.name}</p>}
            {registry && <p>{t(registry.detail[0], registry.detail[1])}</p>}
            <Metrics items={[
              [t("Hak kapısı", "Rights gate"), gate], [t("Erişim", "Access"), provider?.tls_status ?? hazard?.access_verification_status ?? fault?.status],
              [t("Ürün veya revizyon", "Product or revision"), gem?.dataset_version ?? hazard?.dataset_key ?? provider?.product_id],
              [t("Lisans", "Licence"), gem?.license_spdx ?? hazard?.license_spdx ?? fault?.license_spdx ?? provider?.rights_status],
              [t("Atıf", "Attribution"), gem?.attribution ?? hazard?.attribution ?? provider?.attribution],
              [t("Edinim zamanı · UTC", "Retrieval time · UTC"), utc(locale, gem?.retrieved_at, true)],
              [t("Adaptör kapsamı", "Adapter scope"), provider?.adapter_status],
              [t("AFAD kayıt erişimi", "AFAD record access"), key === "afad" ? statuses.data?.afad_record_access : undefined],
            ].filter(([label, value]) => !!value && (label !== t("Edinim zamanı · UTC", "Retrieval time · UTC") || !!gem)) as [string, string][]}/>
            {provider?.blocker_reason && <p className="lab-copy" lang="en">{provider.blocker_reason}</p>}
            {href && <a className="eq-text-link" href={href} target="_blank" rel="noreferrer">{t("Kaynak veya lisans kaydı", "Source or licence record")} <ArrowUpRight size={13} aria-hidden="true"/></a>}
            {key === "isc" && <><ScientificStatus code="LOCAL_RESEARCH_ONLY" t={t} explain/><p><code>LOCAL_RESEARCH_ONLY · PUBLIC_SERVING_FAIL_CLOSED_REQUIRED</code></p></>}
          </div>
        </details>;
      })}</div> : <p className="lab-status">{t("Filtreyle eşleşen kaynak yok.", "No source matches the filter.")}</p>}
    {caps.data && providers.status !== "ready" && <ResearchState read={providers} model={model} empty={t("Sağlayıcı ayrıntısı bulunamadı.", "Provider details are unavailable.")}/>}
    <p className="lab-copy">{t("Otomatik harici veri toplama kapalıdır. ISC katkılı kayıtlar ve eşleştirme kanıtları yerel araştırma kapsamındadır.",
      "Automatic external collection is disabled. ISC-derived records and match evidence remain local research material.")}</p>
  </Panel>;
}

function Lineage({ model, runs }: { model: View; runs: ReturnType<typeof useResearch<"reconciliation">> }) {
  const acquisitions = useResearch("acquisitions");
  const analyses = useResearch("analyses");
  const { t, locale } = model;
  const labels = [...new Set(runs.data?.items.map((item) => item.snapshot_label) ?? [])];
  const active = model.requested && labels.includes(model.requested) ? model.requested : labels[0];
  const run = runs.data?.items.find((item) => item.snapshot_label === active);
  const analysis = analyses.data?.items.find((item) => item.snapshot_label === active);
  const acquisitionRows = acquisitions.data?.items.filter((item) => item.aoi_key === analysis?.aoi_code) ?? [];
  return <Panel title={t("Veri kökeni", "Dataset lineage")} id="research-lineage" wide
    description={t("Sağlayıcı → kaynak veri seti → uzlaştırma → kanonik katalog → analiz → araştırma sonucu",
      "Provider → source dataset → reconciliation → canonical catalogue → analysis → research result")}>
    {run ? <>
      <label className="lab-field"><span id="source-snapshot-label">{t("Katalog veri kesiti", "Catalogue snapshot")}</span>
        <select aria-labelledby="source-snapshot-label" value={active} onChange={(event) => model.pickSnapshot(event.target.value)}>
          {labels.map((label) => <option key={label} value={label}>{snapshotName(t, label)}</option>)}
        </select></label>
      <Metrics items={[
        [t("Sağlayıcı ve kaynak veri ürünü", "Provider and source product"), acquisitionRows.length ?
          acquisitionRows.map((item) => `${item.provider} · ${item.product_id}`).join(" / ") : t("Kesit–edinim bağı doğrulanamadı", "Snapshot-to-acquisition link unavailable")],
        [t("Uzlaştırma çalışması", "Reconciliation run"), run.id],
        [t("Kanonik olay", "Canonical events"), numeric(locale, run.canonical_event_count)],
        [t("Yöntem ve kaynak önceliği", "Method and source priority"), `${run.algorithm_version} · ${run.source_preference_version}`],
        [t("Çalışma zamanı · UTC", "Run time · UTC"), utc(locale, run.created_at, true)],
        [t("Analiz ve sonuç", "Analysis and result"), analysis ? `${analysis.id} · ${analysis.magnitude_type_group}` :
          analyses.status === "ready" ? "NOT_PERSISTED_IN_DB" : analyses.status.toUpperCase()],
      ]}/>
      <details className="lab-disclosure"><summary>{t("Köken referansı ve bütünlük", "Provenance reference and integrity")}</summary>
        <Metrics items={[[t("Köken referansı", "Provenance reference"), run.provenance_ref], ["SHA-256", run.output_checksum]]}/>
      </details>
      <p className="lab-copy">{t("Birden fazla sağlayıcının çözümleri tek fiziksel olaya bağlanabilir. Kanonik sayı, sağlayıcı olay sayılarının toplamından ayrı hesaplanır.",
        "Several provider solutions can resolve to one physical event. The canonical count is computed separately from provider totals.")}</p>
      <a className="eq-text-link" href={researchHref("atlas", active)}>{t("Bu kesiti Atlas’ta aç", "Open this snapshot in Atlas")} <ArrowUpRight size={13} aria-hidden="true"/></a>
    </> : <ResearchState read={runs} model={model} empty={t("Uzlaştırma kaydı yok.", "No reconciliation record.")}/>}
  </Panel>;
}

function AvailabilityExplorer({ model, runs }: { model: View; runs: ReturnType<typeof useResearch<"reconciliation">> }) {
  const { t } = model;
  const hazard = useResearch("readiness");
  const scenarios = useResearch("scenarios");
  const [filter, setFilter] = useState<Availability | "all">("all");
  const entries: [string, Availability, string][] = [
    ...(runs.data?.items.length ? [[t("Kanonik katalog", "Canonical catalogue"), "LIVE_PERSISTED",
      t("Uzlaştırma sicili ve kesit üyeliği", "Reconciliation registry and snapshot membership")]] as [string, Availability, string][] : []),
    ...(hazard.data ? [["ESHM20", "METADATA_ONLY", t("Veri seti, referans kaya ve aşılma tanımları", "Dataset, reference rock and exceedance definitions")],
      [t("Olasılıksal sismik tehlike", "Probabilistic seismic hazard"), "FEASIBILITY_ONLY", hazard.data.psha_status]] as [string, Availability, string][] : []),
    ...(hazard.data?.source_gates.efehr_portal_hazard_efehr_org?.startsWith("BLOCKED_") ?
      [["EFEHR", "BLOCKED", hazard.data.source_gates.efehr_portal_hazard_efehr_org]] as [string, Availability, string][] : []),
    ...(scenarios.data ? [[t("Yer hareketi senaryoları", "Ground-motion scenarios"), scenarios.data.count ? "LIVE_PERSISTED" : "NOT_PERSISTED_IN_DB",
      t("Yalnız doğrulanmış güncel senaryo sözleşmesi", "Current validated scenario contract only")]] as [string, Availability, string][] : []),
    [t("EQ-8B Atlas kapsamı", "EQ-8B atlas coverage"), "VERIFIED_ARCHIVE", t("Muğla pilot DSM ve sınırlı katalog kanıtı", "Muğla pilot DSM and bounded catalogue evidence")],
    [t("EQ-8C sismisite ve kümelendirme", "EQ-8C seismicity and clustering"), "VERIFIED_ARCHIVE", t("Önceki kabul kanıtı var. Tam kalıcı kayıtlar bu oturumda geri yüklenemedi.", "Prior acceptance evidence exists. Complete persisted records could not be restored in this session.")],
    [t("EQ-8D holdout", "EQ-8D holdout"), "NOT_PERSISTED_IN_DB", t("Güncel holdout sözleşmesiyle uyumlu arşiv kaydı bulunamadı.", "No archived record meeting the current holdout contract was found.")],
    [t("EQ-8D model karşılaştırması", "EQ-8D model comparison"), "FIXTURE_ONLY", t("Görselleştirme ve sözleşme testi", "Visualization and contract test")],
  ];
  const matching = filter === "all" ? entries : entries.filter((entry) => entry[1] === filter);
  return <Panel title={t("Bilimsel kullanılabilirlik", "Scientific availability")} id="research-availability" wide>
    <div className="research-controls"><label className="lab-field"><span id="source-evidence-label">{t("Kanıt kapsamı", "Evidence scope")}</span>
      <select aria-labelledby="source-evidence-label" value={filter} onChange={(event) => setFilter(event.target.value as Availability | "all")}>
        <option value="all">{t("Tüm kapsamlar", "All scopes")}</option>
        {Object.entries(availabilityNames).map(([key, label]) => <option key={key} value={key}>{t(...label)}</option>)}
      </select></label></div>
    {matching.length ? <Records caption={t("Araştırma kaydı kapsamı", "Research record scope")}
      columns={[t("Çalışma", "Study"), t("Durum", "Status"), t("Kanıt", "Evidence")]}
      rows={matching.map(([name, status, detail]) => [name, <Tag key={name} tone={status === "LIVE_PERSISTED" ? "good" : "research"}>{t(...availabilityNames[status])}</Tag>, detail])}/> :
      <p className="lab-status">{t("Bu kapsamda gösterilecek kayıt yok.", "No record is available in this scope.")}</p>}
  </Panel>;
}
