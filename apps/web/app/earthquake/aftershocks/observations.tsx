"use client";

import { useState } from "react";
import { z } from "zod";
import { aftershockBins, type IntegrationData } from "../../../lib/earthquake-integration";
import { omoriRate, scopedRows, type AftershockData, type Sequence } from "../../../lib/earthquake-aftershocks";
import { ScientificChart } from "../labs/chart";
import { Metrics, numeric, Panel, Records, utc, type View } from "../labs/shared";
import { useIntegration } from "../labs/use-research-read";
import { ScientificStatus } from "../panels";
import { ResearchState } from "../research/shared";

const number = z.number();
const bandSchema = z.object({
  mc_threshold: number, t_start_days: number, t_end_days: number, replicates_requested: number, valid_fit_count: number,
  uncertainty_semantics: z.literal("PARAMETER_UNCERTAINTY_BAND_NOT_FUTURE_PREDICTION_INTERVAL"),
  curve_band: z.array(z.object({ elapsed_days: number, mle_rate_per_day: number, p05_rate_per_day: number, p95_rate_per_day: number })),
});
const sensitivitySchema = z.object({
  total_cases: number, valid_fit_cases: number,
  cases: z.array(z.object({ t_start_days: number, t_end_days: number, mc_used: number, event_count: number,
    scientific_status: z.string(), log_likelihood: number.nullable(), p_param: number.nullable() })),
});
type Study = IntegrationData<"uncertainty">["studies"][number];

export function Observations({ selected, model, omori }: { selected: Sequence; model: View; omori?: AftershockData<"omori"> }) {
  const { t, locale } = model;
  const [mode, setMode] = useState<(typeof aftershockBins)[number]>("DAILY_1D");
  const suffix = `/${selected.id}`;
  const observed = useIntegration("observed", `${suffix}?bin_granularity=${mode}`);
  const stai = useIntegration("stai", suffix);
  const uncertainty = useIntegration("uncertainty", suffix);
  const scoped = (row: { sequence_id: string; snapshot_label: string }) => row.sequence_id === selected.id && row.snapshot_label === selected.snapshot_label;
  const series = observed.data && scoped(observed.data) && observed.data.magnitude_threshold === selected.mc_threshold ? observed.data : undefined;
  const studies = uncertainty.data?.studies.filter(scoped) ?? [];
  const diagnostic = stai.data?.study && scoped(stai.data.study) ? stai.data.study : undefined;
  const joint = studies.find(row => row.study_type === "OMORI_JOINT_UNCERTAINTY");
  const sensitivity = studies.find(row => row.study_type === "AFTERSHOCK_SENSITIVITY_GRID");
  const uncertaintyValues = bandSchema.safeParse(joint?.result_payload).data;
  const fit = omori && scopedRows(omori.estimates, selected)?.map(row => row.model_payload).find(row =>
    row.mc_threshold === series?.magnitude_threshold && row.t_start_days === .1 && row.t_end_days === 30 &&
    omoriRate(row, row.t_start_days) !== null);
  const cases = sensitivitySchema.safeParse(sensitivity?.result_payload).data;
  const bins = series?.bins ?? [];
  const days = bins.map(bin => (bin.bin_start_days + bin.bin_end_days) / 2);
  const n = (value: number | null | undefined) => numeric(locale,value,6);
  return <>
    <Panel wide id="aftershock-observed" title={t("Gözlenen artçı zaman serisi", "Observed aftershock time series")} description={t(
      "t = 0 ana şokun UTC zamanıdır. Her gözlem oranı kendi kayıtlı süre paydasını kullanır.", "t = 0 is the mainshock origin in UTC. Each observed rate uses the recorded bin exposure.")}>
      <label className="lab-field">{t("Zaman dilimi", "Time bin")}<select value={mode} onChange={event => setMode(event.target.value as typeof mode)}>
        {aftershockBins.map((bin,i) => <option key={bin} value={bin}>{[t("1 gün","1 day"),t("3 gün","3 days"),t("6 saat","6 hours")][i]}</option>)}
      </select></label>
      {series ? <>
        <ScientificChart model={model} title={t("Gözlenen oran ve Omori–Utsu uyumu", "Observed rate and Omori–Utsu fit")}
          xLabel={t("Geçen gün", "Elapsed days")} yLabel={t("Olay/gün", "Events/day")} xValues={days} labels={days.map(n)}
          markers={fit ? [{ label: t("Eğitim başlangıcı", "Training starts"), value:fit.t_start_days },
            { label:t("Holdout başlangıcı", "Holdout starts"), value: fit.t_end_days }] : []}
          series={[
            { label:t("Gözlenen", "Observed"), color:"accent", style:"points", values: bins.map(bin => bin.observed_rate_per_day) },
            ...(fit ? [{ label:t("Omori–Utsu eğitim uyumu", "Omori–Utsu training fit"), color:"magnitude" as const,
              style:"fit" as const, values: days.map(day => omoriRate(fit,day)) }] : []),
          ]}/>
        <Metrics items={[[t("Bu penceredeki uygun olaylar", "Eligible events in this window"), series.total_eligible_events], ["Mc", series.magnitude_threshold],
          [t("Seri kapsamı · gün", "Series extent · days"), `${series.window_start_days}–${series.window_end_days}`]]}/>
        <details className="lab-disclosure"><summary>{t("Gözlenen sayı ve oran tablosu", "Observed count and rate table")}</summary>
          <Records caption={t("Gözlenen zaman aralıkları", "Observed bins")}
            columns={[t("Başlangıç · UTC", "Start · UTC"), t("Bitiş · UTC", "End · UTC"), t("Sayı", "Count"), t("Süre · gün", "Exposure · days"), t("Olay/gün", "Events/day")]}
            rows={series.bins.map(bin => [utc(locale,bin.bin_start_utc,true), utc(locale,bin.bin_end_utc,true), bin.event_count,
              n(bin.exposure_duration_days), n(bin.observed_rate_per_day)])}/>
        </details>
      </> : <ResearchState read={observed} model={model} empty={t("Uyumlu seri bulunamadı.", "No compatible series.")}/>}
    </Panel>
    <Panel wide id="aftershock-joint-uncertainty" title={t("Omori–Utsu ortak parametre belirsizliği", "Omori–Utsu joint parameter uncertainty")}>
      {joint ? <StudyContext row={joint} model={model}/> : <ResearchState model={model} read={uncertainty}
        empty={t("Ortak belirsizlik kaydı yok.", "No joint uncertainty record.")}/>}
      {uncertaintyValues && uncertaintyValues.mc_threshold === selected.mc_threshold && (() => {
        const points = uncertaintyValues.curve_band;
        const low = points.map(point => point.p05_rate_per_day), high = points.map(point => point.p95_rate_per_day);
        return <>
          <p>{t("Bu ayrı uyum, kayıtlı ortak NHPP bootstrap penceresini kullanır. Bant parametre belirsizliğini gösterir.",
            "This separate fit uses the persisted joint NHPP bootstrap window. The band describes parameter uncertainty.")}</p>
          <Metrics items={[[t("Uyum penceresi · gün", "Fit window · days"), `${uncertaintyValues.t_start_days}–${uncertaintyValues.t_end_days}`],
            [t("Geçerli bootstrap / istenen", "Valid bootstrap / requested"), `${uncertaintyValues.valid_fit_count}/${uncertaintyValues.replicates_requested}`]]}/>
          <ScientificChart model={model} title={t("Kayıtlı p05–p95 oran bandı", "Persisted p05–p95 rate band")}
            xLabel={t("Geçen gün", "Elapsed days")} yLabel={t("Olay/gün", "Events/day")} xLog log
            xValues={points.map(point => point.elapsed_days)} labels={points.map(point => n(point.elapsed_days))}
            band={{ label:t("p05–p95 parametre bandı", "p05–p95 parameter band"), lower:low, upper:high }}
            series={[{ label:"Omori–Utsu MLE", color:"accent", style:"fit", values: points.map(point => point.mle_rate_per_day) },
              { label:"p05", color:"limited", style:"fit", values:low }, { label:"p95", color:"depth", style:"fit", values:high }]}/>
          <details className="lab-disclosure"><summary>{t("Belirsizlik semantiği", "Uncertainty semantics")}</summary><code>{uncertaintyValues.uncertainty_semantics}</code></details>
        </>;
      })()}
    </Panel>
    <Panel title={t("Kısa dönem katalog eksikliği · STAI", "Short-term catalogue incompleteness · STAI")}
      description={t("Ana şoka yakın zaman aralıklarında algılama kapsamı için ampirik tanı.", "Empirical diagnosis of detection coverage soon after the mainshock.")}>
      {diagnostic ? <>
        <StudyContext row={diagnostic} model={model}/>
        <Metrics items={[[t("İlk 24 saatte uygun olaylar", "Eligible events in first 24 hours"), String(diagnostic.result_payload.first_24h_eligible_count ?? "—")],
          [t("Erken/geç medyan büyüklük farkı", "Early/late median magnitude shift"), String(diagnostic.result_payload.early_minus_late_median_mag_shift ?? "—")]]}/>
        <p>{t("Parametrik düzeltme fizibilite aşamasında.", "Parametric correction remains at feasibility stage.")} <code>{String(diagnostic.result_payload.stai_correction_status ?? "")}</code></p>
      </> : <ResearchState read={stai} model={model} empty={t("STAI kaydı yok.", "No STAI record.")}/>}
    </Panel>
    <Panel title={t("Model duyarlılığı", "Model sensitivity")} description={t("Önceden tanımlanan eşik ve zaman penceresi bileşimleri.", "Predefined magnitude and window combinations.")}>
      {sensitivity ? <>
        <StudyContext row={sensitivity} model={model}/>
        {cases && <>
          <p>{cases.valid_fit_cases}/{cases.total_cases} {t("geçerli uyum", "valid fits")}</p>
          <Records caption={t("Duyarlılık durumları", "Sensitivity cases")}
            columns={[t("Pencere · gün", "Window · days"), "Mc", "N", "p", "log L", t("Durum", "Status")]}
            rows={cases.cases.map(row => [`${n(row.t_start_days)}–${n(row.t_end_days)}`, n(row.mc_used), row.event_count,
              n(row.p_param), n(row.log_likelihood), row.scientific_status])}/>
        </>}
      </> : <ResearchState read={uncertainty} model={model} empty={t("Duyarlılık kaydı yok.", "No sensitivity study.")}/>}
    </Panel>
  </>;
}

function StudyContext({ row, model }: { row: Study; model: View }) {
  const { t, locale } = model;
  return <div className="lab-copy">
    <ScientificStatus code={row.validity_status} t={t}/>
    <details className="lab-disclosure"><summary>{t("Yöntem ve kayıt kökeni", "Method and record provenance")}</summary>
      <Metrics items={[[t("Yöntem", "Method"), row.method_version], [t("Kayıt · UTC", "Recorded · UTC"), utc(locale,row.created_at,true)],
        [t("Veri kesiti", "Snapshot"), row.snapshot_label], [t("Kayıt bütünlüğü", "Record integrity"), row.output_checksum]]}/>
    </details>
  </div>;
}
