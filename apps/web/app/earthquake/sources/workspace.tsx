"use client";

import { Database, ArrowUpRight } from "lucide-react";
import { useState } from "react";
import { researchHref, useResearchView } from "../research-nav";
import { Metrics, numeric, Panel, Records, utc, type View } from "../labs/shared";
import { useIntegration } from "../labs/use-research-read";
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
  const numerical = useIntegration("products");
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
    {numerical.data && (filter === "all" || filter === "open") && <details className="lab-disclosure">
      <summary>ESHM20 · {t("Doğrulanmış sayısal kaynak", "Verified numerical source")}</summary>
      <Metrics items={[[t("Kaynak", "Source"), "ETH Zürich · efehr-services.ethz.ch"], [t("Sürüm", "Revision"), numerical.data.source_revision],
        [t("Lisans ve atıf", "Licence and attribution"), `${numerical.data.source_license} · ${numerical.data.attribution}`],
        [t("Eski EFEHR erişimi", "Legacy EFEHR access"), "BLOCKED_TLS_CHAIN"]]}/>
      <a className="eq-text-link" href="https://doi.org/10.12686/a15">DOI 10.12686/a15</a>
    </details>}
    <p className="lab-copy">{t("Otomatik harici veri toplama kapalıdır. ISC katkılı kayıtlar ve eşleştirme kanıtları yerel araştırma kapsamındadır.",
      "Automatic external collection is disabled. ISC-derived records and match evidence remain local research material.")}</p>
  </Panel>;
}

function Lineage({ model, runs }: { model: View; runs: ReturnType<typeof useResearch<"reconciliation">> }) {
  const { t, locale } = model;
  const labels = [...new Set(runs.data?.items.map(item => item.snapshot_label) ?? [])];
  const active = model.requested && labels.includes(model.requested) ? model.requested : labels[0];
  const read = useIntegration("lineage", active ? `?${new URLSearchParams({ snapshot_label: active })}` : null);
  const lineage = read.data?.lineage.find(row => row.snapshot_label === active &&
    runs.data?.items.some(run => run.id === row.reconciliation_run_id && run.snapshot_label === row.snapshot_label));
  return <Panel title={t("Veri kökeni", "Dataset lineage")} id="research-lineage" wide
    description={t("Kesit, edinim ve bilimsel çalışma bağları veri tabanı anahtarları ve doğrulanmış manifest kimliğiyle gösterilir.",
      "Snapshot, acquisition and scientific run links come from foreign keys and verified manifest identities.")}>
    {active && <label className="lab-field"><span id="source-snapshot-label">{t("Katalog veri kesiti", "Catalogue snapshot")}</span>
      <select aria-labelledby="source-snapshot-label" value={active} onChange={event => model.pickSnapshot(event.target.value)}>
        {labels.map(label => <option key={label} value={label}>{snapshotName(t,label)}</option>)}
      </select></label>}
    {lineage ? <>
      <Metrics items={[[t("Uzlaştırma çalışması", "Reconciliation run"), lineage.reconciliation_run_id],
        [t("Kanonik olay", "Canonical events"), numeric(locale,lineage.canonical_event_count)],
        [t("Uzlaştırma sürümü", "Reconciliation version"), lineage.reconciliation_algorithm_version],
        [t("Bağ doğrulaması", "Link verification"), lineage.lineage_status]]}/>
      <Records caption={t("Doğrulanmış edinim bağları", "Verified acquisition links")}
        columns={[t("Sağlayıcı", "Provider"), t("Kaynak ürün", "Source product"), t("Bağ", "Link"), t("Haklar", "Rights")]}
        rows={[...lineage.acquisition_runs, ...lineage.restricted_sources].map(row =>
          [String(row.provider ?? "—"), String(row.product_id ?? "—"), String(row.link_status ?? "—"), String(row.redistribution_scope ?? "—")])}/>
      <details className="lab-disclosure"><summary>{t("Edinim kimlikleri, revizyon ve bilimsel çalışma bağları", "Acquisition identities, revisions and scientific run links")}</summary>
        <Metrics items={lineage.acquisition_runs.map(row => [String(row.provider), `${row.acquisition_run_id} · ${row.raw_sha256} · ${row.verified_at} · ${row.attribution}`])}/>
        {Object.entries(lineage.downstream_scientific_runs).map(([kind, ids]) => <div key={kind}><h3>{kind}</h3>
          {ids.length ? <ul>{ids.map(id => <li key={id}><code>{id}</code></li>)}</ul> : <p>—</p>}</div>)}
        <code>{read.data?.link_policy} · LOCAL_RESEARCH_ONLY · PUBLIC_SERVING_FAIL_CLOSED_REQUIRED</code>
      </details>
      <a className="eq-text-link" href={researchHref("atlas", active)}>{t("Bu kesiti Atlas’ta aç", "Open this snapshot in Atlas")} <ArrowUpRight size={13} aria-hidden="true"/></a>
    </> : <ResearchState read={active ? read : runs} model={model} empty={t("Doğrulanmış köken bağı yok.", "No verified lineage link.")}/>}
  </Panel>;
}

function AvailabilityExplorer({ model, runs }: { model: View; runs: ReturnType<typeof useResearch<"reconciliation">> }) {
  const { t } = model;
  const hazard = useResearch("readiness");
  const scenarios = useResearch("scenarios");
  const curves = useIntegration("curves");
  const rasters = useIntegration("rasters");
  const [filter, setFilter] = useState<Availability | "all">("all");
  const entries: [string, Availability, string][] = [
    ...(runs.data?.items.length ? [[t("Kanonik katalog", "Canonical catalogue"), "LIVE_PERSISTED",
      t("Uzlaştırma sicili ve kesit üyeliği", "Reconciliation registry and snapshot membership")]] as [string, Availability, string][] : []),
    ...(curves.data?.total_count ? [[t("ESHM20 sayısal eğriler", "ESHM20 numerical curves"), "LIVE_PERSISTED", String(curves.data.total_count)]] as [string, Availability, string][] : []),
    ...(rasters.data?.count ? [[t("ESHM20 haritalar", "ESHM20 maps"), "LIVE_PERSISTED", String(rasters.data.count)],
      ["SA[1.00s]", "BLOCKED", t("Harita engelli, eğriler kullanılabilir.", "Map blocked, curves available.")]] as [string, Availability, string][] : []),
    ...(hazard.data?.source_gates.efehr_portal_hazard_efehr_org?.startsWith("BLOCKED_") ?
      [["EFEHR", "BLOCKED", hazard.data.source_gates.efehr_portal_hazard_efehr_org]] as [string, Availability, string][] : []),
    ...(scenarios.data ? [[t("Yer hareketi senaryoları", "Ground-motion scenarios"), scenarios.data.count ? "LIVE_PERSISTED" : "NOT_PERSISTED_IN_DB",
      t("Yalnız doğrulanmış güncel senaryo sözleşmesi", "Current validated scenario contract only")]] as [string, Availability, string][] : []),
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
