"use client";

import { Gauge } from "lucide-react";
import { useState } from "react";
import { payload, plottablePga, type DatasetRow, type ScenarioRow } from "../../../lib/earthquake-research";
import { AreaPreview, ScientificStatus, Tag } from "../panels";
import { useResearchView } from "../research-nav";
import { ScientificChart } from "../labs/chart";
import { Metrics, numeric, Panel, Records, utc, type View } from "../labs/shared";
import { ResearchState, ResearchWorkspace, useResearch } from "../research/shared";
import { NumericalHazard } from "./numerical";

const measureNames: Record<string, string> = { PGA: "PGA", PGV: "PGV", SA_0_2S: "SA (0.2 s)", SA_1_0S: "SA (1.0 s)" };

export function GroundMotionWorkspace() {
  const model = useResearchView();
  const { t } = model;
  const readiness = useResearch("readiness");
  const methodology = useResearch("methodology");
  const datasets = useResearch("datasets");
  const curves = useResearch("curves");
  const scenarios = useResearch("scenarios");
  const [datasetId, setDatasetId] = useState("");
  const [scenarioId, setScenarioId] = useState("");
  const registered = datasets.data?.datasets ?? [];
  const selected = registered.find((row) => payload(row).dataset_id === datasetId) ?? registered[0];
  const scenarioRows = scenarios.data?.scenarios ?? [];
  const currentScenario = scenarioRows.find((row) => row.id === scenarioId) ?? scenarioRows[0];
  const status = readiness.data?.psha_status;
  return <ResearchWorkspace model={model} page="ground-motion" icon={Gauge} title={t("Yer Hareketi Araştırmaları", "Ground Motion Research")}
    description={t("Referans kaya koşullarındaki kayıtlı senaryoları ve Avrupa sismik tehlike veri setinin doğrulanmış kapsamını inceleyin.",
      "Inspect persisted reference-rock scenarios and the verified scope of the European seismic hazard dataset.")}>
    <NumericalHazard model={model}/>
    <Panel title={t("Sismik tehlike veri seti", "Seismic hazard dataset")} id="hazard-dataset" wide
      description={t("Katalog, referans zemin ve kayıtlı aşılma tanımları", "Catalogue, reference site and recorded exceedance definitions")}>
      {!!registered.length && <label className="lab-field"><span id="hazard-dataset-label">{t("Tehlike veri seti", "Hazard dataset")}</span>
        <select aria-labelledby="hazard-dataset-label" value={selected ? payload(selected).dataset_id : ""} onChange={(event) => setDatasetId(event.target.value)}>
          {registered.map((row) => { const item = payload(row); return <option key={item.dataset_id} value={item.dataset_id}>{item.dataset_key}</option>; })}
        </select>
      </label>}
      {selected ? <HazardDataset key={payload(selected).dataset_id} row={selected} curves={curves} model={model} readiness={status}
        version={methodology.data?.hazard_metadata_version} portal={readiness.data?.source_gates.efehr_portal_hazard_efehr_org}/> :
        <ResearchState read={datasets} model={model} empty={t("Tehlike veri seti kaydı yok.", "No hazard dataset record.")}/>}
    </Panel>
    <Panel title={t("Yer hareketi senaryoları", "Ground-motion scenarios")} id="ground-scenarios" wide
      description={t("Kayıtlı GMM çıktılarını model ve referans koşullarıyla birlikte inceleyin.", "Inspect persisted GMM outputs with their model and reference conditions.")}>
      {currentScenario ? <>
        <label className="lab-field"><span id="hazard-scenario-label">{t("Senaryo kaydı", "Scenario record")}</span>
          <select aria-labelledby="hazard-scenario-label" value={currentScenario.id} onChange={(event) => setScenarioId(event.target.value)}>{scenarioRows.map((row) =>
            <option key={row.id} value={row.id}>{row.record_payload.reference_event_label}</option>)}</select>
        </label>
        <ScenarioInspector key={currentScenario.id} row={currentScenario} model={model}/>
      </> : <ResearchState read={scenarios} model={model} empty={t("Kalıcı yer hareketi senaryosu bulunamadı.", "No persisted ground-motion scenario was found.")}/>}
      {scenarios.data?.count === 0 && <div className="research-state"><ScientificStatus code="NOT_PERSISTED_IN_DB" t={t}/>
        <ScientificStatus code="ARCHIVE_SUMMARY_ONLY" t={t}/><p>{t("İlk EQ-6 senaryo özetleri sonraki EQ-7R kayıt kimliği ve parametrik uzaklık işaretini karşılamıyor.",
          "The original EQ-6 scenario summaries lack the later EQ-7R record identity and parametric-distance marker.")}</p>
        <details className="lab-disclosure"><summary>{t("Kayıt denetimi", "Record inspection")}</summary>
          <code>NOT_PERSISTED_IN_DB · ARCHIVE_SUMMARY_ONLY</code></details></div>}
      {(methodology.data ?? readiness.data) && <Metrics items={[
        [t("Kayıtlı model sürümü", "Registered model version"), (methodology.data ?? readiness.data)?.gmm_version],
        [t("Hazırlık", "Readiness"), status],
      ]}/>}
    </Panel>
    <Concepts model={model}/>
  </ResearchWorkspace>;
}

function HazardDataset({ row, curves, model, portal, readiness, version }: {
  row: DatasetRow; curves: ReturnType<typeof useResearch<"curves">>; model: View; portal?: string; readiness?: string; version?: string;
}) {
  const dataset = payload(row);
  const { t, locale } = model;
  const [measure, setMeasure] = useState(dataset.intensity_measure_types[0]);
  const filtered = (curves.data?.curves ?? []).filter((item) => {
    const data = payload(item);
    return data.dataset_key === dataset.dataset_key && data.intensity_measure_type === measure;
  }).map((item) => payload(item));
  const aois = useResearch("aois", filtered.length > 0);
  const areas = aois.data?.items ?? [];
  const aoiCodes = new Set(filtered.map((item) => item.aoi_code));
  const area = aoiCodes.size === 1 ? areas.find((candidate) => aoiCodes.has(candidate.key)) : undefined;
  return <>
    <div className="research-controls">
      <label className="lab-field"><span id="hazard-measure-label">{t("Yer hareketi ölçütü", "Intensity measure")}</span><select aria-labelledby="hazard-measure-label" value={measure} onChange={(event) =>
        setMeasure(dataset.intensity_measure_types.find((candidate) => candidate === event.target.value) ?? dataset.intensity_measure_types[0])}>
        {dataset.intensity_measure_types.map((candidate) => <option key={candidate} value={candidate}>{measureNames[candidate]}</option>)}
      </select></label>
    </div>
    <div className="research-split">
      <div>
        <h3>{dataset.title}</h3>
        <Metrics items={[
          [t("Veri kapsamı", "Data coverage"), <ScientificStatus key="coverage" t={t} code={dataset.raster_downloaded ? dataset.access_verification_status : "METADATA_ONLY"}/>],
          [t("Referans zemin koşulu", "Reference site condition"), dataset.reference_site_condition],
          [t("Coğrafi kapsam", "Geographic coverage"), dataset.spatial_coverage],
          [t("Kaynak ve lisans", "Source and licence"), `${dataset.publisher} · ${dataset.license_spdx}`],
          [t("Sürüm", "Version"), version],
          [t("Portal erişimi", "Portal access"), portal && <ScientificStatus key="portal" code={portal} t={t} explain/>],
        ]}/>
        <div className="research-state"><ScientificStatus code={readiness ?? dataset.access_verification_status} t={t}/>
          <p>{t("Donmuş sözleşme, eşik–aşılma noktaları ve mekânsal raster yerine metadata sağlıyor. Bu nedenle tehlike eğrisi ve tehlike haritası kullanılamıyor.",
            "The frozen contract provides metadata. Hazard curves and hazard maps require recorded threshold–exceedance points or a spatial raster.")}</p></div>
        <p className="lab-copy">{t("Referans kaya bir model koşuludur. Mahalle zemini, bina temeli ve gözlenen sarsıntı için yerel ölçüm gerekir.",
          "Reference rock is a model condition. Neighbourhood soil, foundations and observed shaking require local measurements.")}</p>
        <p className="lab-copy"><a className="eq-text-link" href={`https://doi.org/${dataset.doi}`} rel="noreferrer" target="_blank">DOI {dataset.doi}</a> · {dataset.attribution}</p>
        <details className="lab-disclosure"><summary>{t("Veri kökeni ve erişim", "Data provenance and access")}</summary>
          <Metrics items={[
            [t("Kayıt kaynağı", "Record source"), "record_payload" in row ? t("Kalıcı metadata", "Persisted metadata") : t("Donmuş API metadata sicili", "Frozen API metadata registry")],
            [t("Veri seti kimliği", "Dataset ID"), dataset.dataset_id], [t("Yayın yılı", "Release year"), dataset.release_year],
            [t("Erişim doğrulaması", "Access verification"), dataset.access_verification_status],
            [t("Veri kapsamı kodu", "Data coverage code"), dataset.raster_downloaded ? dataset.access_verification_status : "METADATA_ONLY"],
            [t("Portal kodu", "Portal code"), portal],
            [t("Kayıt zamanı · UTC", "Recorded time · UTC"), "record_payload" in row ? utc(locale, row.created_at, true) : null],
            ["SHA-256", "record_payload" in row ? row.input_checksum : null],
          ]}/>
          <p className="lab-copy" lang="en">{dataset.limitations}</p>
        </details>
      </div>
      <aside>
        {area ? <AreaPreview area={area} all={areas} t={t} locale={locale}/> :
          <p className="lab-status">{t("Bu ölçüte bağlı doğrulanmış tekil AOI görünümü yok.", "No uniquely verified AOI view for this measure.")}</p>}
        {area && <p className="lab-copy">{t("Araştırma alanı sınır kutusu", "Research area bounding box")} · <code>{area.version}</code></p>}
      </aside>
    </div>
    <h3>{t("Kayıtlı aşılma tanımları", "Recorded exceedance definitions")}</h3>
    {filtered.length ? <Records caption={t("Kayıtlı aşılma tanımları", "Recorded exceedance definitions")}
      columns={[t("Ölçüt", "Measure"), t("AOI", "AOI"), t("Dönüş periyodu · yıl", "Return period · years"),
        t("50 yılda aşılma olasılığı", "50-year exceedance probability"), "Vs30 · m/s"]}
      rows={filtered.map((item) => [`${measureNames[item.intensity_measure_type]} · ${item.unit}`, item.aoi_code,
        numeric(locale, item.return_period_years), new Intl.NumberFormat(locale, { style: "percent" }).format(item.exceedance_probability_50yr),
        numeric(locale, item.reference_vs30_m_s)])}/> :
      <ResearchState read={curves} model={model} empty={t("Bu ölçüt için kayıtlı aşılma tanımı yok.", "No recorded exceedance definition for this measure.")}/>}
    <p className="lab-copy">{t("Yıllık olasılık, yıllık aşılma hızı ve dönüş periyodu ayrı ölçülerdir. Buradaki 50 yıllık değerler kaynak metadata’sıdır. Dönüş periyodu bir deprem takvimi vermez.",
      "Annual probability, annual exceedance rate and return period are distinct. The 50-year values come from source metadata. A return period does not schedule earthquakes.")}</p>
  </>;
}

function ScenarioInspector({ row, model }: { row: ScenarioRow; model: View }) {
  const p = row.record_payload;
  const { t, locale } = model;
  const n = (value: number | null) => numeric(locale, value, 6);
  const points = plottablePga(p);
  const plot = points.map((item) => item.distance_km);
  return <>
    <Metrics items={[
      [t("Büyüklük", "Magnitude"), `Mw ${n(p.moment_magnitude_mw)}`], [t("Faylanma", "Faulting"), p.style_of_faulting],
      [t("Referans koşulu", "Reference condition"), `Vs30 ${n(p.reference_vs30_m_s)} m/s`],
      [t("Uzaklık tanımı", "Distance definition"), p.distance_metric_required],
      [t("Bilimsel durum", "Scientific status"), <Tag key={p.scenario_id} tone={points.length ? "research" : "limited"}>{p.scientific_status}</Tag>],
      [t("Uzaklık bağlamı", "Distance context"), p.is_illustrative_parametric_distances ? t("Örnek parametrik uzaklık", "Illustrative parametric distance") : "—"],
      [t("Model sürümü", "Model version"), p.gmm_version], [t("Kaynak kesiti", "Source snapshot"), p.source_provenance],
    ]}/>
    {points.length > 0 && <ScientificChart title={t("Kayıtlı senaryo medyan PGA", "Persisted scenario median PGA")}
      model={model} xLabel={`${p.distance_metric_required} · km`} yLabel="PGA · g" labels={plot.map(n)} xValues={plot}
      series={[{ label: t("Medyan PGA · g", "Median PGA · g"), color: "accent", values: points.map((item) => item.median_pga_g), style: "points" }]}/>}
    {p.estimates.length > 0 && <Records caption={t("Senaryo değerleri ve değişkenlik", "Scenario estimates and variability")}
      columns={[t("Referans", "Reference"), t("Uzaklık", "Distance"), "Vs30 · m/s", t("Medyan PGA · g", "Median PGA · g"),
        "P16 · g", "P84 · g", "τ ln", "φ ln", "σ ln", t("Uygulanabilirlik", "Applicability")]}
      rows={p.estimates.map((item) => [item.site_label, `${n(item.distance_km)} km · ${item.distance_metric}`, n(item.vs30_m_s),
        n(item.median_pga_g), n(item.p16_pga_g), n(item.p84_pga_g), n(item.tau_ln), n(item.phi_ln), n(item.sigma_total_ln), item.applicability_status])}/>}
    <p className="lab-copy">{t("P16/P84 ve σ, modelin kayıtlı aleatory değişkenliğini açıklar. Ayrı epistemik belirsizlik bandı bu sözleşmede bulunmuyor.",
      "P16/P84 and sigma describe recorded aleatory variability. A separate epistemic uncertainty band is unavailable in this contract.")}</p>
    <details className="lab-disclosure"><summary>{t("Senaryo kökeni ve sınırlamalar", "Scenario provenance and limitations")}</summary>
      <Metrics items={[[t("Kayıt kimliği", "Record ID"), row.id], ["SHA-256", row.input_checksum],
        [t("Kayıt zamanı · UTC", "Recorded time · UTC"), utc(locale, row.created_at, true)]]}/>
      <p className="lab-copy" lang="en">{p.disclaimer}</p>
      <ul>{p.estimates.map((item, index) => <li key={index} lang="en">{item.site_label} · {item.site_condition_label} · {item.note}</li>)}</ul>
    </details>
  </>;
}

function Concepts({ model }: { model: View }) {
  const { t } = model;
  return <Panel title={t("Bilimsel kavramların kapsamı", "Scientific concepts and scope")} wide>
    <Metrics items={[
      [t("Yer hareketi modeli", "Ground-motion model"), t("Model koşulları altında sarsıntı ölçütünün dağılımı. PGA ivme, Mw moment büyüklüğüdür.", "Distribution of shaking under model conditions. PGA is acceleration, Mw is moment magnitude.")],
      [t("Olasılıksal sismik tehlike", "Probabilistic seismic hazard"), t("Tanımlı konum ve zaman ufkunda yer hareketi eşiğinin aşılması.", "Exceedance of a ground-motion threshold at a defined location and time horizon.")],
      [t("Gözlenen yer hareketi", "Observed ground motion"), t("Aletsel ölçüm gerektirir. Bu çalışma alanında ölçüm koleksiyonu yok.", "Requires instrumental observations. This workspace has no observation collection.")],
      [t("Örnek senaryo", "Illustrative scenario"), t("Varsayılan kaynak, Rjb uzaklığı ve referans kaya koşulunda bilimsel kestirim.", "Scientific estimate under an assumed source, Rjb distance and reference-rock condition.")],
      [t("Maruziyet", "Exposure"), t("Etkilenebilecek insan, yapı ve altyapı envanteri.", "Inventory of people, buildings and infrastructure that could be affected.")],
      [t("Kırılganlık", "Vulnerability"), t("Belirli sarsıntıda hasar duyarlılığı.", "Susceptibility to damage at a given level of shaking.")],
      [t("Risk", "Risk"), t("Tehlike, maruziyet ve kırılganlık birlikte değerlendirilir.", "Combines hazard, exposure and vulnerability.")],
    ]}/>
  </Panel>;
}
