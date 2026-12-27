"use client";

import { useState, type ReactNode } from "react";
import { comparison, omoriRate, scopedEvaluations, scopedRows, type Etas, type Evaluation, type Omori, type Parameter, type Sequence } from "../../../lib/earthquake-aftershocks";
import { ScientificChart } from "../labs/chart";
import { Metrics, Panel, Parameters, Records, numeric, utc, type View } from "../labs/shared";
import { ScientificStatus } from "../panels";
import { state } from "../strings";
import { useAftershock, type Remote } from "./use-aftershocks";
import { AftershockState } from "./workspace";

const names = { omori: "Omori–Utsu", etas: "ETAS", poisson: "Poisson", bath: "Båth" } as const;
const queryFor = (selected: Sequence) => `?${new URLSearchParams({ sequence_key: selected.sequence_key })}`;
const scopedRead = (read: Remote<unknown> & { retry: () => void }, valid: unknown) => read.data && !valid
  ? { status: "invalid" as const, retry: read.retry } : read;
const dayInterval = (model: View, start: number, end: number, left = "[") =>
  `${left}${numeric(model.locale, start)}; ${numeric(model.locale, end)}] ${model.t("gün", "days")}`;
const statusTone = (status: string) => ["VALID", "VALID_SUBCRITICAL", "DESCRIPTIVE_ONLY"].includes(status) ? "research" : "limited";

export function ModelLaboratory({ selected, model, omori, spatialStatus }: {
  selected: Sequence; model: View; omori: ReturnType<typeof useAftershock<"omori">>; spatialStatus?: string;
}) {
  const { t, locale } = model;
  const [mode, setMode] = useState<keyof typeof names>("omori");
  const q = queryFor(selected);
  const etas = useAftershock("etas", q);
  const poisson = useAftershock("poisson", q);
  const bath = useAftershock("bath", q);
  const o = omori.data && scopedRows(omori.data.estimates, selected);
  const e = etas.data && scopedRows(etas.data.runs, selected);
  const p = poisson.data && scopedRows(poisson.data.runs, selected);
  const b = bath.data && scopedRows(bath.data.results, selected);
  const counts = { omori: o?.length, etas: e?.length, poisson: p?.length, bath: b?.length };
  const n = (v: number | null | undefined) => numeric(locale, v, 5);
  return <Panel wide id="aftershock-models" title={t("Artçı sönümü ve model inceleyicisi", "Aftershock decay and model inspector")}
    description={t("Seçili ana şok ve büyüklük kohortuna bağlı kayıtlı çalışmalar.", "Persisted runs for the selected mainshock and magnitude cohort.")}>
    <div className="aftershock-model-nav" role="group" aria-label={t("Model seçimi", "Model selection")}>
      {(Object.keys(names) as (keyof typeof names)[]).map((key) => <button key={key} type="button" aria-pressed={mode === key}
        onClick={() => setMode(key)}>{names[key]} {counts[key] !== undefined && <small aria-label={t("Kayıt sayısı", "Record count")}>{n(counts[key])}</small>}</button>)}
    </div>
    <div className="aftershock-model-body" key={mode}>
      {mode === "omori" && (o?.length ? <ModelRuns rows={o} model={model} render={(row) => <OmoriRun run={row.model_payload} model={model}/>}/> :
        <AftershockState read={scopedRead(omori, o)} model={model}/>)}
      {mode === "etas" && <>
        {e?.length ? <ModelRuns rows={e} model={model} render={(row) => <EtasRun run={row.model_payload} model={model}/>}/> :
          <AftershockState read={scopedRead(etas, e)} model={model}/>}
        <p className="lab-copy">{t("Mekân-zaman ETAS", "Spatiotemporal ETAS")} · {spatialStatus ? <ScientificStatus code={spatialStatus} t={t} explain/> : "—"}</p>
      </>}
      {mode === "poisson" && (p?.length ? <ModelRuns rows={p} model={model} render={({ model_payload: run }) => <>
        <h3>{t("Homojen Poisson tabanı", "Homogeneous Poisson baseline")}</h3>
        <p className="lab-copy">{t("Eğitim penceresinden elde edilen tarihsel sabit olay oranı.", "Historical constant event rate from the training window.")}</p>
        <Metrics items={[
          [t("Olay/gün", "Events/day"), n(run.rate_per_day)],
          [t("Eğitim penceresi", "Training window"), dayInterval(model, run.train_start_days, run.train_end_days)],
          [t("Eğitim örneklemi", "Training sample"), n(run.train_event_count)],
          [t("Eğitim log-olabilirliği", "Training log-likelihood"), n(run.train_log_likelihood)],
        ]}/>
      </>}/> : <AftershockState read={scopedRead(poisson, p)} model={model}/>)}
      {mode === "bath" && (b?.length ? <ModelRuns rows={b} model={model} render={({ model_payload: run }) => <>
        <h3>{t("Båth yasası · betimsel", "Båth’s law · descriptive")}</h3>
        <Metrics items={[
          [t("Ana şok büyüklüğü", "Mainshock magnitude"), `${n(run.mainshock_magnitude)} · ${run.mainshock_magnitude_type}`],
          [t("En büyük artçı", "Largest aftershock"), run.largest_aftershock_magnitude === null ? null :
            `${n(run.largest_aftershock_magnitude)} · ${run.largest_aftershock_magnitude_type ?? "—"}`],
          [t("Büyüklük farkı ΔM", "Magnitude difference ΔM"), run.magnitude_types_compatible ? n(run.delta_m) : "—"],
          [t("Örneklem", "Sample"), n(run.aftershock_count)],
          [t("Gözlem penceresi", "Observation window"), dayInterval(model, 0, run.observation_days, "(")],
        ]}/>
        <p className="lab-copy">{run.magnitude_types_compatible ?
          t("Fark, uyumlu büyüklük ailesinde gözlenen tarihsel bir istatistiktir.", "This difference is a descriptive statistic from a compatible magnitude family.") :
          t("Uyumlu büyüklük ölçekleriyle doğrulanmış fark kullanılamıyor.", "A verified difference on compatible magnitude scales is unavailable.")}</p>
        <p className="lab-copy" lang="en">{run.disclaimer}</p>
      </>}/> : <AftershockState read={scopedRead(bath, b)} model={model}/>)}
    </div>
  </Panel>;
}

function ModelRuns<T extends { id: string; scientific_status: string; algorithm_version: string; input_checksum: string; created_at: string }>(
  { rows, render, model }: { rows: T[]; render: (row: T) => ReactNode; model: View },
) {
  const [id, setId] = useState<string>();
  const row = rows.find((item) => item.id === id) ?? rows[0];
  const { t, locale } = model;
  return <>
    <div className="aftershock-run-heading">
      <ScientificStatus code={row.scientific_status} t={t} tone={statusTone(row.scientific_status)}/>
      <code>{row.algorithm_version}</code>
      {rows.length > 1 && <label className="lab-field">{t("Model kaydı", "Model run")}<select value={row.id} onChange={(event) => setId(event.target.value)}>
        {rows.map((item) => <option key={item.id} value={item.id}>{state(t, item.scientific_status)} · {utc(locale, item.created_at, true)} UTC · {item.id.slice(0, 8)}</option>)}
      </select></label>}
    </div>
    <div key={row.id}>{render(row)}</div>
    <details className="lab-disclosure"><summary>{t("Model sürümü ve kayıt kökeni", "Model version and record provenance")}</summary>
      <Metrics items={[
        [t("Kayıt kimliği", "Record ID"), <code key="id">{row.id}</code>],
        [t("Bilimsel durum kodu", "Scientific status code"), row.scientific_status],
        [t("Kayıt zamanı · UTC", "Recorded · UTC"), utc(locale, row.created_at, true)],
        [t("Girdi SHA-256", "Input SHA-256"), <code key="hash">{row.input_checksum}</code>],
      ]}/>
    </details>
  </>;
}

function ParameterTable({ values, model }: { values: (Parameter | null)[]; model: View }) {
  const { t, locale } = model;
  const params = values.filter((value) => value !== null);
  if (!params.length) return <p className="lab-status">{t("Kayıtlı parametre yok.", "No persisted parameters.")}</p>;
  return <Records caption={t("Model parametreleri", "Model parameters")}
    columns={[t("Parametre", "Parameter"), t("Değer", "Value"), t("Birim", "Unit"), t("%95 GA", "95% CI"), t("Optimizasyon sınırı", "Fit boundary")]}
    rows={params.map((p) => [p.name, numeric(locale, p.value, 6), p.unit,
      p.ci95_lower !== null && p.ci95_upper !== null && p.ci95_lower <= p.ci95_upper ?
        `${numeric(locale, p.ci95_lower, 6)} – ${numeric(locale, p.ci95_upper, 6)}` : "—",
      p.at_boundary ? t("Sınırda", "At boundary") : t("İç bölgede", "Interior")])}/>;
}

function OmoriRun({ run, model }: { run: Omori; model: View }) {
  const { t, locale } = model;
  const days = Array.from({ length: 41 }, (_, i) => i === 40 ? run.t_end_days :
    run.t_start_days + (run.t_end_days - run.t_start_days) * i / 40);
  const rates = days.map((day) => omoriRate(run, day));
  return <div className="aftershock-chart-inspector">
    <div>
      <ScientificChart title={t("Tarihsel Omori–Utsu uyumu", "Historical Omori–Utsu fit")}
        model={model} xLabel={t("Ana şoktan sonra · gün", "Since mainshock · days")} yLabel={t("Model oranı · olay/gün", "Modeled rate · events/day")}
        labels={days.map((day) => numeric(locale, day, 3))} xValues={days} log
        series={[{ label: t("Kayıtlı parametrelerle uyum", "Fit from persisted parameters"), values: rates, color: "accent", style: "fit" }]}/>
      <p className="lab-copy"><code>n(t) = K / (t + c)ᵖ</code> · {t("Düşey eksen logaritmiktir. Eğri, modelin kayıtlı tarihsel uyum penceresiyle sınırlıdır.",
        "The vertical axis is logarithmic. The curve is bounded to the model’s persisted historical fit window.")}</p>
    </div>
    <aside aria-label={t("Omori–Utsu yöntem inceleyicisi", "Omori–Utsu method inspector")}>
      <h3>{t("Yöntem inceleyicisi", "Method inspector")}</h3>
      <Metrics items={[
        [t("Uyum penceresi", "Fit window"), dayInterval(model, run.t_start_days, run.t_end_days)],
        [t("Örneklem", "Sample"), numeric(locale, run.event_count)],
        [t("Yakınsama", "Convergence"), run.converged ? t("Yakınsadı", "Converged") : t("Yakınsama yok", "Did not converge")],
        [t("Zaman birimi", "Time unit"), t("Gün", "Days")],
      ]}/>
      <ParameterTable values={[run.k_param, run.c_param, run.p_param]} model={model}/>
      <p className="lab-copy">{t("Parametre güven aralıkları kayıtlı olduklarında görünür. Eğri için ortak belirsizlik bandı kaydı yok.",
        "Parameter confidence intervals are shown where recorded. A joint curve uncertainty band is unavailable.")}</p>
      <p className="lab-source-text">{t("Erken artçı eksikliği (STAI), eşik ve pencere seçimi küçük c değerini etkileyebilir. Duyarlılık bulgusu STAI ile uyumlu olabilir. Sağlayıcı bileşimi ve ölçek farkları da değerlendirilmelidir.",
        "Early catalogue incompleteness (STAI), magnitude floors and fit windows can affect small c values. Sensitivity findings can be consistent with STAI. Provider mix and magnitude scales also matter.")}</p>
      <details className="lab-disclosure"><summary>{t("Kayıtlı yöntem notu", "Recorded method note")}</summary><p className="lab-copy" lang="en">{run.stai_note}</p></details>
    </aside>
  </div>;
}

function EtasRun({ run, model }: { run: Etas; model: View }) {
  const { t, locale } = model;
  const n = (v: number | null) => numeric(locale, v, 6);
  return <div className="aftershock-chart-inspector">
    <div>
      <h3>{t("Zamansal ETAS · model geçerliliği", "Temporal ETAS · model validity")}</h3>
      {run.scientific_status === "REJECTED_SUPERCRITICAL" && <p className="lab-source-text" role="status">{t(
        "Süperkritik uyum reddedildi. Bu çalışma ETAS model karşılaştırmasında geçerli puan alamaz.",
        "The supercritical fit was rejected. This run cannot receive a valid ETAS comparison score.",
      )}</p>}
      <Metrics items={[
        [t("Asimptotik dallanma oranı", "Asymptotic branching ratio"), n(run.branching_ratio_asymptotic)],
        [t("Sonlu pencere dallanma oranı", "Finite-window branching ratio"), n(run.branching_ratio_finite_window)],
        [t("Yakınsama", "Convergence"), `${run.converged ? t("Evet", "Yes") : t("Hayır", "No")} · ${n(run.iterations)}`],
        [t("Alt-kritik", "Subcritical"), run.is_subcritical ? t("Evet", "Yes") : t("Hayır", "No")],
        [t("Eğitim penceresi", "Training window"), dayInterval(model, run.train_start_days, run.train_end_days)],
        [t("Eğitim örneklemi", "Training sample"), n(run.train_event_count)],
        ["M₀", n(run.reference_magnitude_m0)], [t("Varsayılan b", "Assumed b"), n(run.b_value_assumed)],
        [t("Ön geçmiş politikası", "Prehistory policy"), run.prehistory_policy],
      ]}/>
      <p className="lab-copy">{t("Dallanma oranı model varsayımları altında olay başına beklenen tetiklenmedir. Alt-kritik koşul, sonlu asimptotik oranın 1’den küçük olmasını gerektirir.",
        "The branching ratio is expected triggering per event under model assumptions. Subcriticality requires a finite asymptotic ratio below 1.")}</p>
    </div>
    <aside aria-label={t("ETAS yöntem parametreleri", "ETAS method parameters")}>
      <ParameterTable values={[run.mu_param, run.k_param, run.alpha_param, run.c_param, run.p_param]} model={model}/>
    </aside>
  </div>;
}

export function EvaluationPanel({ selected, model }: { selected: Sequence; model: View }) {
  const { t, locale } = model;
  const read = useAftershock("evaluations", queryFor(selected));
  const rows = read.data && scopedEvaluations(read.data.evaluations, selected);
  const [id, setId] = useState<string>();
  const chosen = rows?.find((row) => row.id === id) ?? rows?.[0];
  return <Panel wide id="aftershock-evaluation" title={t("Retrospektif model karşılaştırması", "Retrospective model comparison")}
    description={t("Aynı değerlendirme kohortu ve zaman penceresinde Poisson, Omori–Utsu ve ETAS.", "Poisson, Omori–Utsu and ETAS on the same evaluation cohort and window.")}>
    {chosen ? <>
      {rows && rows.length > 1 && <label className="lab-field">{t("Değerlendirme kaydı", "Evaluation record")}<select value={chosen.id} onChange={(event) => setId(event.target.value)}>
        {rows.map((row) => <option key={row.id} value={row.id}>{row.id} · {utc(locale, row.created_at, true)} UTC</option>)}
      </select></label>}
      <EvaluationCharts key={chosen.id} data={chosen.evaluation_payload} model={model}/>
    </> : <>
      <AftershockState read={scopedRead(read, rows)} model={model}/>
      {rows?.length === 0 && <p className="lab-copy"><code>ARCHIVE_SUMMARY_ONLY</code> · {t(
        "Tarihsel arşiv özeti, güncel pencere sözleşmesiyle doğrulanmış bir API değerlendirmesi sağlamaz.",
        "The historical archive summary does not supply an API evaluation verified against the current window contract.",
      )}</p>}
    </>}
    <p className="lab-source-text">{t("ETAS değerlendirmesi, elde tutulan dönemde ilerledikçe önceki gözlemleri kullanan ardışık koşullu tek adım olabilirliğidir. Sabit başlangıçlı çok adımlı ileriye dönük başarı ölçülmemiştir.",
      "ETAS evaluation uses sequential conditional one-step likelihood, incorporating prior observations as the holdout advances. Fixed-origin multi-step prospective skill was not measured.")}</p>
    <p className="lab-copy">EQ-H4 · {state(t, "PARTIALLY_SUPPORTED")} · {t("Aynı ana şokun eşik kohortları bir fiziksel dizi sayılır.",
      "Threshold cohorts sharing one mainshock count as one physical sequence.")}</p>
  </Panel>;
}

function EvaluationCharts({ data, model }: { data: Evaluation; model: View }) {
  const { t, locale } = model;
  const values = comparison(data);
  const labels = values.map((value) => value.label);
  const likelihood = t("Log-olabilirlik", "Log-likelihood");
  const gain = t("Poisson’a göre kazanç · nat/olay", "Gain vs Poisson · nats/event");
  const x = t("Model", "Model");
  return <>
    <Metrics items={[
      [t("Eğitim", "Training"), dayInterval(model, ...data.train_window_days)],
      [t("Değerlendirme", "Evaluation"), dayInterval(model, ...data.eval_window_days, data.train_window_days[1] === data.eval_window_days[0] ? "(" : "[")],
      [t("Değerlendirme süresi", "Evaluation duration"), `${numeric(locale, data.eval_window_days[1] - data.eval_window_days[0])} ${t("gün", "days")}`],
      [t("Eğitim / değerlendirme örneklemi", "Train / evaluation sample"), `${numeric(locale, data.train_event_count)} / ${numeric(locale, data.eval_event_count)}`],
      [t("Sürüm", "Version"), data.algorithm_version], [t("Kohort eşiği", "Cohort floor"), numeric(locale, data.mc_threshold)],
    ]}/>
    <div className="aftershock-comparison">
      <ScientificChart title={likelihood} model={model} xLabel={x} yLabel={t("Log-olabilirlik · nat", "Log-likelihood · nats")}
        labels={labels} series={[{ label: likelihood, values: values.map((value) => value.likelihood), color: "accent", style: "points" }]}/>
      <ScientificChart title={gain} model={model} xLabel={x} yLabel={t("Bilgi kazancı · nat/olay", "Information gain · nats/event")}
        labels={labels} series={[{ label: gain, values: values.map((value) => value.gain), color: "depth", style: "points" }]}/>
    </div>
    <Records caption={t("Değerlendirme uygunluğu", "Evaluation eligibility")} columns={[x, likelihood, gain, t("Kapsam", "Scope")]}
      rows={values.map((value) => [value.label, numeric(locale, value.likelihood), numeric(locale, value.gain),
        value.likelihood === null ? t("Geçerli değerlendirme puanı yok", "No valid evaluation score") : t("Kayıtlı değerlendirme puanı", "Persisted evaluation score")])}/>
    <p className="lab-copy" lang="en">{data.limitations}</p>
    <details className="lab-disclosure"><summary>{t("Değerlendirme kayıt kökeni", "Evaluation provenance")}</summary>
      <Metrics items={[[t("Kayıt kimliği", "Record ID"), data.evaluation_id], [t("Girdi SHA-256", "Input SHA-256"), data.input_checksum]]}/>
    </details>
  </>;
}

export function Declustering({ selected, model, reasenberg }: { selected: Sequence; model: View; reasenberg?: string }) {
  const read = useAftershock("declustering", `?${new URLSearchParams({ snapshot_label: selected.snapshot_label })}`);
  const rows = read.data?.runs.filter((row) => row.snapshot_label === selected.snapshot_label && row.aoi_code === selected.aoi_code);
  const { t, locale } = model;
  const n = (v: number) => numeric(locale, v);
  return <Panel wide title={t("Katalog ayrıştırma", "Catalogue declustering")}
    description={t("Seçili veri kesiti ve AOI için istatistiksel yöntem sonuçları. Artçı dizi kohortundan daha geniş bir katalog kapsamıdır.",
      "Statistical method results for the selected snapshot and AOI. This catalogue scope is broader than the sequence cohort.")}>
    {rows?.length ? <>
      <Records caption={t("Ayrıştırma çalışmaları", "Declustering runs")} columns={[t("Yöntem", "Method"), t("Durum", "Status"),
        t("Olay", "Events"), t("Arka plan", "Background"), t("Kümelenen", "Clustered"), t("Sürüm", "Version")]}
        rows={rows.map((row) => [row.method, row.scientific_status, n(row.event_count), n(row.background_count), n(row.clustered_count), row.algorithm_version])}/>
      {rows.map((row) => <div className="lab-study" key={row.id}>
        <Parameters t={t} values={{ method: row.method, run_id: row.id, input_sha256: row.input_checksum, output_sha256: row.output_checksum,
          recorded_at_utc: utc(locale, row.created_at, true), ...row.run_payload.parameters }}/>
      </div>)}
    </> : <AftershockState read={read} model={model}/>}
    <p className="lab-source-text">{t("Sınıflar seçilen yönteme bağlıdır. Fiziksel bağımsızlık ve nedensellik ayrıca araştırılır.",
      "Classes depend on the selected method. Physical independence and causality require separate evidence.")} · Reasenberg · <code>{reasenberg ?? "—"}</code></p>
  </Panel>;
}
