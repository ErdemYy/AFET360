"use client";

import { Activity, Database, Waves } from "lucide-react";
import { useState } from "react";
import { sameSequence, type Sequence } from "../../../lib/earthquake-aftershocks";
import { Boundaries, ScientificStatus, Tag } from "../panels";
import { ResearchHeader, ResearchRail, useResearchView } from "../research-nav";
import { Metrics, Panel, numeric, utc, type View } from "../labs/shared";
import { Declustering, EvaluationPanel, ModelLaboratory } from "./models";
import { SequenceMap } from "./sequence-map";
import { useAftershock, type Remote } from "./use-aftershocks";

export function AftershockState({ read, model, empty }: {
  read: Remote<unknown> & { retry: () => void }; model: View; empty?: string;
}) {
  const { t } = model;
  if (read.status === "loading") return <p className="lab-status" role="status">{t("Araştırma verileri yükleniyor…", "Loading research data…")}</p>;
  if (read.status === "unavailable" || read.status === "invalid") {
    return <div className="lab-status" role="status">
      {read.status === "invalid" ? t("Bilimsel veri sözleşmesi veya kayıt kimliği geçersiz.", "Invalid scientific contract or record identity.") :
        t("Yerel araştırma API’sine erişilemiyor.", "The local research API is unavailable.")}
      <button type="button" onClick={read.retry}>{t("Tekrar dene", "Retry")}</button>
    </div>;
  }
  return <div className="lab-status"><ScientificStatus code="NOT_PERSISTED_IN_DB" t={t}/><p>{empty ?? t("Bu kohort için kayıtlı sonuç bulunamadı.", "No persisted result for this cohort.")}</p>
    <details className="lab-disclosure"><summary>{t("Kayıt durumu", "Record status")}</summary><code>NOT_PERSISTED_IN_DB</code></details></div>;
}

function cohortName(key: string) {
  return key.replace(/^\d{4}_/, "").replace(/_M-?\d+(?:\.\d+)?$/, "").replaceAll("_", " · ");
}

export function AftershockLaboratory() {
  const model = useResearchView();
  const { t, locale, dark } = model;
  const inventory = useAftershock("sequences");
  const capabilities = useAftershock("capabilities");
  const [pick, setPick] = useState<string>();
  const all = inventory.data?.sequences ?? [];
  const options = all.filter((row) => !model.requested || row.snapshot_label === model.requested)
    .sort((a, b) => b.eligible_aftershock_count - a.eligible_aftershock_count);
  const selected = model.ready ? options.find(({ id }) => id === pick) ?? options[0] : undefined;
  const title = t("Artçı Deprem Laboratuvarı", "Aftershock Laboratory");
  return <div className="eq eq-lab eq-aftershock" data-theme={dark ? "dark" : "light"}>
    <ResearchHeader model={model} target="aftershock-main" snapshot={selected?.snapshot_label}/>
    <div className="eq-shell">
      <ResearchRail model={model} page="aftershocks" snapshot={selected?.snapshot_label}/>
      <main className="eq-main" id="aftershock-main" tabIndex={-1}>
        <section className="eq-hero lab-hero">
          <div className="eq-hero-meta"><Waves aria-hidden="true" size={18}/><span>{t("Deprem araştırmaları", "Earthquake research")}</span>
            <Tag tone="research">{t("Tarihsel analiz", "Historical analysis")}</Tag></div>
          <h1>{title}</h1>
          <p>{t("Kayıtlı artçı dizilerini, sönüm modellerini ve tarihsel değerlendirme kapsamını inceleyin.",
            "Explore recorded aftershock sequences, decay models and historical evaluation scope.")}</p>
        </section>
        <div className="lab-run-strip">
          <label>{t("Veri kesiti", "Snapshot")}<select value={model.requested ?? ""} onChange={(event) => {
            model.pickSnapshot(event.target.value);
            setPick(undefined);
          }}>
            <option value="">{t("Tüm veri kesitleri", "All snapshots")}</option>
            {[...new Set([...all.map((row) => row.snapshot_label), ...(model.requested ? [model.requested] : [])])]
              .map((label) => <option key={label}>{label}</option>)}
          </select></label>
          <label>{t("Artçı deprem dizisi ve kohort", "Aftershock sequence and cohort")}<select value={selected?.id ?? ""}
            disabled={!options.length} onChange={(event) => setPick(event.target.value)}>
            {!selected && <option value="">{t("Dizi seçilemedi", "No sequence available")}</option>}
            {options.map((row) => <option key={row.id} value={row.id}>{new Date(row.mainshock_origin_time).getUTCFullYear()} · {cohortName(row.sequence_key)} · M ≥ {numeric(locale, row.mc_threshold)}</option>)}
          </select></label>
        </div>
        <div className="lab-provenance aftershock-selection">
          <Database size={15} aria-hidden="true"/>
          <span>{t(
            `${options.length} kohort · ${new Set(options.map((row) => row.mainshock_event_id)).size} fiziksel dizi`,
            `${options.length} cohorts · ${new Set(options.map((row) => row.mainshock_event_id)).size} physical sequences`,
          )}</span>
          <a href="#aftershock-boundaries">{t("Bilimsel sınırlar ve kaynak hakları", "Scientific boundaries and source rights")}</a>
        </div>
        {selected ? <SequenceWorkspace key={selected.id} selected={selected} model={model} capabilities={capabilities.data}/> :
          <AftershockState read={inventory} model={model} empty={t("Seçili veri kesitinde kayıtlı dizi yok.", "No persisted sequence in the selected snapshot.")}/>}
        <section id="aftershock-boundaries" className="lab-notes">
          <Boundaries t={t}/>
          <div className="aftershock-source-notes">
            {capabilities.data ? <ul>{capabilities.data.mandatory_disclaimers[locale].map((note) => <li key={note}>{note}</li>)}</ul> :
              <AftershockState read={capabilities} model={model}/>}
            <p>{t("ISC katkılı katalog ve türevleri yerel araştırmaya tabidir. ISC bülten gecikmesi 2023–2026 için kapsamı etkiler.",
              "Catalogue data and derivatives with ISC contributions are restricted to local research. ISC bulletin lag affects 2023–2026 coverage.")}</p>
            <ScientificStatus code="LOCAL_RESEARCH_ONLY" t={t} explain/>
            <details className="lab-disclosure"><summary>{t("Yayın kuralı", "Serving rule")}</summary><code>LOCAL_RESEARCH_ONLY · PUBLIC_SERVING_FAIL_CLOSED_REQUIRED</code></details>
          </div>
        </section>
      </main>
    </div>
  </div>;
}

function SequenceWorkspace({ selected, model, capabilities }: {
  selected: Sequence; model: View; capabilities?: ReturnType<typeof useAftershock<"capabilities">>["data"];
}) {
  const { t, locale } = model;
  const detail = useAftershock("sequence", `/${selected.id}`);
  const data = detail.data?.sequence;
  if (!data || !sameSequence(data, selected)) {
    return <AftershockState read={data ? { ...detail, status: "invalid", data: undefined } : detail} model={model}
      empty={t("Seçilen dizi ayrıntısı kayıtlı değil.", "The selected sequence detail is missing.")}/>;
  }
  return <>
    <div className="aftershock-mainshock">
      <div className="aftershock-identity"><Activity aria-hidden="true" size={21}/>
        <div><h2>{cohortName(data.sequence_key)}</h2><p>{utc(locale, data.mainshock_origin_time, true)} UTC · {data.mainshock_provider.toUpperCase()}</p></div>
        <strong>{numeric(locale, data.mainshock_magnitude, 2)} <small>{data.mainshock_magnitude_type}</small></strong>
      </div>
      <Metrics items={[
        [t("Model büyüklük eşiği", "Model magnitude floor"), `M ≥ ${numeric(locale, data.mc_threshold)}`],
        [t("Uygun / aday artçı", "Eligible / candidate aftershocks"), `${numeric(locale, data.eligible_aftershock_count)} / ${numeric(locale, data.candidate_aftershock_count)}`],
        [t("Arama yarıçapı", "Search radius"), `${numeric(locale, data.spatial_radius_km)} km`],
        [t("Dizi penceresi", "Sequence window"), `(0, ${numeric(locale, data.temporal_window_days)}] ${t("gün", "days")}`],
      ]}/>
      <details className="lab-disclosure"><summary>{t("Dizi kimliği, örneklem ve veri kökeni", "Sequence identity, sample and provenance")}</summary>
        <Metrics items={[
          [t("Veri kesiti", "Snapshot"), data.snapshot_label], [t("Araştırma alanı", "Study area"), data.aoi_code],
          [t("Dizi kimliği", "Sequence ID"), <code key="s">{data.id}</code>],
          [t("Ana şok kimliği", "Mainshock ID"), <code key="m">{data.mainshock_event_id}</code>],
          [t("Büyüklük politikası", "Magnitude policy"), data.sequence_payload.magnitude_type_policy],
          [t("Mc politikası", "Mc policy"), data.sequence_payload.mc_policy],
          [t("Kayıt zamanı · UTC", "Recorded · UTC"), utc(locale, data.created_at, true)],
          [t("Girdi SHA-256", "Input SHA-256"), <code key="hash">{data.input_checksum}</code>],
        ]}/>
        <p className="lab-copy" lang="en">{data.sequence_payload.data_quality_note}</p>
      </details>
    </div>
    <div className="lab-grid aftershock-grid">
      <ModelLaboratory selected={data} model={model} spatialStatus={capabilities?.capabilities.spatiotemporal_etas?.status}/>
      <SequenceMap selected={data} model={model}/>
      <Panel title={t("Gözlenen artçı zaman serisi", "Observed aftershock time series")} description={t(
        "Geçen günler için t = 0, UTC ana şok zamanıdır.", "For elapsed days, t = 0 is the UTC mainshock origin.",
      )}>
        <p className="lab-status">{t("Dizi API’si olay üyeliği, zaman damgaları ve kayıtlı histogram sağlamıyor. Gözlenen olay oranı ve büyüklük-zaman grafiği kullanılamıyor.",
          "The sequence API provides no event membership, timestamps or persisted histogram. Observed rate and magnitude–time plots are unavailable.")}</p>
        <ScientificStatus code="NOT_PERSISTED_IN_DB" t={t}/>
        <details className="lab-disclosure"><summary>{t("Gözlem kapsamı", "Observation scope")}</summary><code>NOT_PERSISTED_IN_DB</code></details>
      </Panel>
      <EvaluationPanel selected={data} model={model}/>
      <Declustering selected={data} model={model} reasenberg={capabilities?.capabilities.reasenberg?.status}/>
    </div>
  </>;
}
