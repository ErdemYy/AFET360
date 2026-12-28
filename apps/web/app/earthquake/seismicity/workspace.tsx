"use client";

import dynamic from "next/dynamic";
import { useMemo, useState } from "react";
import type { FeatureCollection } from "geojson";
import type { AnalysisRun } from "../../../lib/earthquake-labs";
import { ScientificChart } from "../labs/chart";
import { Laboratory, LoadState, Metrics, Panel, Parameters, Records, runQuery, scoped, useLab, numeric, utc, type View } from "../labs/shared";
import { useIntegration } from "../labs/use-research-read";
import { ResearchState } from "../research/shared";
import { Tag } from "../panels";

const LabMap = dynamic(() => import("../labs/lab-map").then((module) => module.LabMap), { ssr: false });

export function SeismicityLaboratory() {
  return <Laboratory<AnalysisRun> kind="seismicity" runs={(run, model) => <Results run={run} model={model}/>}/>;
}

function Results({ run, model }: { run: AnalysisRun; model: View }) {
  const { t, locale } = model;
  const q = runQuery(run.id);
  const mfd = scoped(useLab("mfd", q), run);
  const gr = scoped(useLab("gr", q), run);
  const mc = scoped(useLab("mc", q), run);
  const depth = scoped(useLab("depth", q), run);
  const rate = scoped(useLab("rate", q), run);
  const inter = scoped(useLab("intervals", q), run);
  const n = (v: number | null | undefined) => numeric(locale, v);
  const dist = mfd.data?.mfd?.snapshot_label === run.snapshot_label &&
    mfd.data.mfd.magnitude_type_group === run.magnitude_type_group ? mfd.data.mfd : null;
  const fit = gr.data?.estimate.analysis_run_id === run.id &&
    gr.data.estimate.magnitude_type_group === run.magnitude_type_group ? gr.data.estimate : undefined;
  const tintiRead = useIntegration("tinti", `?${new URLSearchParams({ analysis_run_id: run.id, snapshot_label: run.snapshot_label })}`);
  const tinti = tintiRead.data?.estimates.find(row => row.analysis_run_id === run.id && row.snapshot_label === run.snapshot_label &&
    row.magnitude_type_group === run.magnitude_type_group);
  const matched = fit && tinti && fit.sample_count === tinti.sample_count && fit.mc_used === tinti.mc_used &&
    Math.abs(fit.bin_width - tinti.bin_width) < 1e-8 && tinti.uncertainty.aki_utsu_b_value_reference != null &&
    fit.b_value != null && Math.abs(fit.b_value - tinti.uncertainty.aki_utsu_b_value_reference) < 1e-6;
  const methods = mc.data?.magnitude_type_group === run.magnitude_type_group ?
    mc.data.estimates.filter((row) => row.analysis_run_id === run.id) : undefined;
  const depths = depth.data?.depth_distribution;
  const historical = rate.data?.seismicity_rate;
  const annual = historical?.snapshot_label === run.snapshot_label && historical.aoi_code === run.aoi_code &&
    historical.magnitude_type_group === run.magnitude_type_group ? historical : undefined;
  const intervals = inter.data?.inter_event_time;
  const estimate = fit?.scientific_status === "VALID" || fit?.scientific_status === "CENSORED_THRESHOLD_ONLY" ? fit : undefined;
  const fitValues = estimate && estimate.a_value_cumulative != null && estimate.b_value != null && estimate.mc_used != null ?
    dist?.bins.map(({ bin_center: x }) => x >= estimate.mc_used! ? 10 ** (estimate.a_value_cumulative! - estimate.b_value! * x) : null) : undefined;
  return <div className="lab-grid">
    <Panel id="magnitude-frequency" title={t("Büyüklük–frekans dağılımı", "Magnitude–frequency distribution")}
      description={t("Pozitif olay sayıları logaritmik ölçekte. Sıfır değerler tabloda korunur.", "Positive event counts use a logarithmic scale. Zero counts remain in the table.")}>
      {dist ? <>
        <ScientificChart title={t("Büyüklüğe göre olay sayısı", "Event count by magnitude")} labels={dist.bins.map((bin) => n(bin.bin_center))}
          xLabel={run.magnitude_type_group} yLabel={t("Olay sayısı · log₁₀", "Events · log₁₀")} log model={model}
          xValues={dist.bins.map((bin) => bin.bin_center)}
          markers={estimate?.mc_used != null ? [{ label: t("GR eşiği", "GR threshold"), value: estimate.mc_used }] : []}
          series={[
            { label: t("Artımlı", "Incremental"), color: "depth", style: "bar", values: dist.bins.map((bin) => bin.incremental_count) },
            { label: t("Birikimli", "Cumulative"), color: "accent", values: dist.bins.map((bin) => bin.cumulative_count) },
            ...(fitValues ? [{ label: estimate?.scientific_status === "CENSORED_THRESHOLD_ONLY" ?
              t("Koşullu GR uyumu", "Conditional GR fit") : t("GR uyumu", "GR fit"), color: "magnitude" as const, style: "fit" as const, values: fitValues }] : []),
          ]}/>
        <Metrics items={[
          [t("Örneklem", "Sample"), n(dist.sample_count)],
          [t("Büyüklük dilimi", "Magnitude bin width"), n(dist.bin_width)],
          [t("Çıkarılan yuvarlama adımı", "Inferred rounding increment"), n(dist.inferred_rounding_increment)],
        ]}/>
      </> : <LoadState read={mfd} t={t}/>}
    </Panel>
    <Panel id="gutenberg-richter" title="Gutenberg–Richter" description={t(
      "Aki–Utsu b tahmini ve kayıtlı güven aralıkları.", "Aki–Utsu b estimate and persisted confidence intervals.",
    )}>
      {fit ? <>
        <div className="lab-stat"><span>b</span><strong>{n(fit.b_value)}</strong><Tag tone={fit.scientific_status === "VALID" ? "good" : "limited"}>{fit.scientific_status}</Tag></div>
        <Metrics items={[
          [t("%95 GA · olay bootstrap", "95% CI · event bootstrap"), `${n(fit.uncertainty?.ci95_lower)} – ${n(fit.uncertainty?.ci95_upper)}`],
          [t("%95 GA · blok bootstrap", "95% CI · block bootstrap"), `${n(fit.uncertainty?.block_bootstrap_ci95_lower)} – ${n(fit.uncertainty?.block_bootstrap_ci95_upper)}`],
          [t("Mc eşiği", "Mc threshold"), n(fit.mc_used)],
          [t("Birikimli / yıllık a", "Cumulative / annual a"), `${n(fit.a_value_cumulative)} / ${n(fit.a_value_annualized)}`],
          [t("Eşik üstü örneklem", "Sample above threshold"), n(fit.sample_count)],
          [t("Gözlem süresi · yıl", "Exposure · years"), n(fit.observation_years)],
          [t("Sansür durumu", "Censoring"), fit.censoring_status],
          [t("Yöntem sürümü", "Method version"), fit.algorithm_version],
          [t("Büyüklük / dilim", "Magnitude / bin width"), `${fit.magnitude_type_group} / ${n(fit.bin_width)}`],
          [t("Bootstrap geçerli / toplam", "Bootstrap valid / total"), `${n(fit.uncertainty?.valid_replicates)} / ${n(fit.uncertainty?.bootstrap_replicates)}`],
          [t("Mc duyarlılığı · b", "Mc sensitivity · b"), `${n(fit.uncertainty?.mc_sensitivity_b_min)} – ${n(fit.uncertainty?.mc_sensitivity_b_max)}`],
        ]}/>
        {fit.failure_reason && <p className="lab-source-text">{fit.failure_reason}</p>}
        <p className="lab-copy">{t("Olay bootstrap’ı bağımsız örnek varsayar. Artçı dizileri gerçek belirsizliği artırabilir. EQ-H2 kısmi desteklidir.",
          "Event bootstrap assumes independent samples. Aftershock sequences may widen uncertainty. EQ-H2 has partial support.")}</p>
      </> : <LoadState read={gr} t={t}/>}
      {tinti ? <details className="lab-disclosure" open><summary>{t("Tinti–Mulargia ayrık MLE", "Tinti–Mulargia discrete MLE")}</summary>
        <Metrics items={[
          [t("Veri kesiti / büyüklük ailesi", "Snapshot / magnitude family"), `${tinti.snapshot_label} · ${tinti.magnitude_type_group}`],
          ["N · Mc · ΔM", `${n(tinti.sample_count)} · ${n(tinti.mc_used)} · ${n(tinti.bin_width)}`],
          ["Tinti–Mulargia b", n(tinti.b_value)],
          [t("b %95 GA", "b 95% CI"), `${n(tinti.uncertainty.b_value_ci95_lower)} – ${n(tinti.uncertainty.b_value_ci95_upper)}`],
          ...(matched ? [["Aki–Utsu b", n(fit.b_value)] as [string,string]] : []),
          [t("Geçerlilik / sürüm", "Validity / version"), `${tinti.scientific_status} · ${tinti.algorithm_version}`],
        ]}/>
        {!matched && <p>{t("Eş kapsam karşılaştırması için Mc, örneklem, büyüklük ailesi ve dilim genişliği eşleşmelidir.", "A matched comparison requires identical Mc, sample, magnitude family and bin width.")}</p>}
      </details> : <ResearchState read={tintiRead} model={model} empty={t("Tinti–Mulargia kaydı yok.", "No Tinti–Mulargia record.")}/>}
    </Panel>
    <Panel id="completeness" title={t("Katalog tamamlılığı · Mc", "Catalogue completeness · Mc")}
      description={t("Edinim tabanı, tahmini Mc ve etkin analiz eşiği ayrı sütunlardadır.",
        "Acquisition floor, estimated Mc and effective analysis threshold are shown separately.")} wide>
      {methods?.length ? <>
        <Records caption={t("Mc yöntem karşılaştırması", "Mc method comparison")}
          columns={[t("Yöntem", "Method"), t("Edinim tabanı", "Acquisition floor"), t("Tahmini Mc", "Estimated Mc"),
            t("Etkin eşik", "Effective threshold"), t("Mc belirsizliği", "Mc uncertainty"),
            t("Eşik üstü N", "N above Mc"), t("Sansür", "Censoring"), t("Geçerlilik", "Validity")]}
          rows={methods.map((row) => [row.method, n(row.acquisition_magnitude_floor), n(row.estimated_mc), n(row.effective_analysis_threshold),
            n(row.uncertainty_mc), n(row.sample_count_above_mc), row.censoring_status, row.method_validity])}/>
        <div className="lab-methods">{methods.map((row) => <details key={row.method} className="lab-disclosure">
          <summary>{row.method} · {t("Yöntem kaydı", "Method record")}</summary>
          <p><code>{row.algorithm_version}</code></p>
          {row.selection_reason && <p className="lab-source-text">{row.selection_reason}</p>}
          {row.failure_reason && <p className="lab-source-text">{row.failure_reason}</p>}
          <Parameters values={row.parameters} t={t}/>
        </details>)}</div>
      </> : <LoadState read={mc} t={t}/>}
    </Panel>
    <SpatialMc run={run} model={model}/>
    <TemporalMc run={run} model={model}/>
    <Panel id="depth" title={t("Derinlik dağılımı", "Depth distribution")} description={t(
      "Sabit ve eksik derinlikler ölçüm istatistiklerinden ayrılır. Negatif derinlikler kaynakta bildirildiği gibi korunur.",
      "Fixed and missing depths are separated from measured statistics. Negative depths are retained as reported.",
    )}>
      {depths ? <>
        <ScientificChart model={model} title={t("Derinlik dilimlerine göre olay", "Events by depth interval")}
          xLabel={t("Derinlik · km", "Depth · km")} yLabel={t("Olay sayısı", "Events")}
          labels={depths.histogram_bins.map((b) => `${n(b.depth_min_km)}–${n(b.depth_max_km)}`)}
          series={[{ label: t("Olaylar", "Events"), color: "depth", style: "bar", values: depths.histogram_bins.map((b) => b.count) }]}/>
        <Metrics items={[
          [t("Derinliği ölçülen", "Measured depth"), n(depths.measured_depth_count)],
          [t("Sabit derinlik", "Fixed depth"), n(depths.fixed_depth_count)],
          [t("Derinliği eksik", "Depth missing"), n(depths.null_depth_count)],
          [t("Sabitleme durumu bilinmeyen", "Fixed status unknown"), n(depths.unknown_fixed_status_count)],
          [t("Negatif", "Negative"), n(depths.negative_depth_count)],
          [t("Medyan · km", "Median · km"), n(depths.measured_median_km)],
          [t("P10–P90 · km", "P10–P90 · km"), `${n(depths.measured_p10_km)} – ${n(depths.measured_p90_km)}`],
        ]}/>
      </> : <LoadState read={depth} t={t}/>}
    </Panel>
    <Panel id="rate" title={t("Sismisite oranı", "Seismicity rate")} description={t(
      "Dönem maruziyetine göre yıllıklandırılır. Artçı dizileri örnekleme dahildir.",
      "Annualized by period exposure. The sample includes aftershock sequences.",
    )}>
      {annual?.annual_series.length ? <>
        <ScientificChart model={model} title={t("Yıllık dönemlere göre oran", "Rate by annual period")}
          xLabel={t("Dönem · UTC", "Period · UTC")} yLabel={t("Olay / yıl", "Events / year")}
          labels={annual.annual_series.map((year) => year.period_label + (year.is_partial_period ? "*" : ""))}
          series={[{ label: t("Yıllık oran", "Annualized rate"), color: "accent", values: annual.annual_series.map((year) => year.events_per_year) }]}/>
        <p className="lab-copy">* {t("Kısmi dönem", "Partial period")} · {t("Büyüklük eşiği", "Magnitude threshold")} {n(annual.magnitude_threshold)}</p>
        <details className="lab-disclosure"><summary>{t("Dönem maruziyeti", "Period exposure")}</summary>
          <Records caption={t("Oran maruziyeti", "Rate exposure")} columns={[t("Dönem", "Period"), t("Başlangıç · UTC", "Start · UTC"), t("Bitiş · UTC", "End · UTC"), t("Yıl", "Years"), t("Olay", "Events")]}
            rows={annual.annual_series.map((row) => [row.period_label, utc(locale, row.period_start), utc(locale, row.period_end), n(row.duration_years), n(row.event_count)])}/>
        </details>
      </> : <LoadState read={rate} t={t}/>}
    </Panel>
    <Panel id="intervals" title={t("Olaylar arası süre", "Inter-event time")} description={t(
      "Tarihsel olaylar arasındaki kayıtlı süre özeti. Gelecekteki olayın zamanına ilişkin tahmin üretmez.",
      "Persisted summary of time between historical events. It provides no timing forecast for a future event.",
    )} wide>
      {intervals ? <Metrics items={[
        [t("Olay / aralık", "Events / intervals"), `${n(intervals.event_count)} / ${n(intervals.interval_count)}`],
        [t("Ortalama · sn", "Mean · s"), n(intervals.mean_seconds)],
        [t("Medyan · sn", "Median · s"), n(intervals.median_seconds)],
        [t("P90 · sn", "P90 · s"), n(intervals.p90_seconds)],
        [t("Min–maks · sn", "Min–max · s"), `${n(intervals.min_seconds)} – ${n(intervals.max_seconds)}`],
        [t("Sıfır veya bir saniyenin altında", "Zero or subsecond"), n(intervals.zero_or_subsecond_intervals)],
        [t("Büyüklük eşiği", "Magnitude threshold"), n(intervals.magnitude_threshold)],
      ]}/> : <LoadState read={inter} t={t}/>}
    </Panel>
  </div>;
}

function SpatialMc({ run, model }: { run: AnalysisRun; model: View }) {
  const { t, locale } = model;
  const [offset, setOffset] = useState(0);
  const [selected, select] = useState<string>();
  const state = useLab("spatial", `${runQuery(run.id)}&offset=${offset}`);
  const cells = state.data?.items;
  const geometry = useMemo<FeatureCollection>(() => ({
    type: "FeatureCollection",
    features: (cells ?? []).filter((row) => row.analysis_run_id === run.id && row.aoi_code === run.aoi_code && row.provenance_ref === run.snapshot_label)
      .map(({ cell_id, west, east, south, north, mc_estimate, censoring_status, mc_status }) => ({
        type: "Feature", id: cell_id, properties: { id: cell_id, grade: mc_estimate === null ? "missing" :
          censoring_status === "UNCENSORED" && mc_status === "VALID" ? "valid" : "limited",
          intensity: mc_estimate === null ? 0 : Math.max(0, Math.min(1, mc_estimate / 5)) },
        geometry: { type: "Polygon", coordinates: [[[west, south], [east, south], [east, north], [west, north], [west, south]]] },
      })),
  }), [cells, run]);
  const visible = cells?.filter((v) => v.analysis_run_id === run.id && v.aoi_code === run.aoi_code && v.provenance_ref === run.snapshot_label) ?? [];
  const cell = visible.find((value) => value.cell_id === selected) ?? visible[0];
  const n = (v: number | null) => numeric(locale, v);
  return <Panel id="spatial-mc" title={t("Mekânsal Mc", "Spatial Mc")} description={t(
    "Sunucudaki WGS84 hücre sınırları · 0,75°. Kara/açık deniz sınıflaması için doğrulanmış kıyı çizgisi yok.",
    "Persisted WGS84 cell bounds · 0.75°. Verified coastline classification is unavailable.",
  )} wide>
    {cell ? <>
      <LabMap model={model} data={geometry} title={t("Mekânsal tamamlılık haritası", "Spatial completeness map")} pick={select} selected={cell.cell_id}/>
      <ul className="lab-map-legend"><li data-grade="valid">{t("Geçerli Mc", "Valid Mc")}</li><li data-grade="limited">{t("Sınırlı / sansürlü", "Limited / censored")}</li>
        <li data-grade="missing">{t("Mc verisi yok", "No Mc data")}</li></ul>
      <label className="lab-field">{t("Hücre", "Cell")}<select value={cell.cell_id} onChange={(event) => select(event.target.value)}>
        {visible.map((row) => <option key={row.cell_id}>{row.cell_id}</option>)}
      </select></label>
      <Metrics items={[
        ["Mc", n(cell.mc_estimate)], [t("Örneklem", "Sample"), n(cell.sample_count)], [t("Durum", "Status"), cell.mc_status],
        [t("Sansür", "Censoring"), cell.censoring_status], ["b", n(cell.b_value)],
        [t("b · %95 GA", "b · 95% CI"), `${n(cell.b_ci95_lower)} – ${n(cell.b_ci95_upper)}`],
        [t("b durumu", "b status"), cell.b_status], [t("Yöntem", "Method"), cell.analysis_method], [t("Kıyı sınıfı", "Coast class"), cell.land_offshore_class],
        [t("Sınır etkisi", "Boundary effect"), cell.boundary_effect], [t("Izgara sürümü", "Grid version"), cell.grid_version],
        [t("Hücre sınırı · B/G/D/K", "Cell bounds · W/S/E/N"), [cell.west, cell.south, cell.east, cell.north].map(n).join(" / ")],
      ]}/>
    </> : <LoadState read={state} t={t}/>}
    <PageButtons t={t} offset={offset} next={state.data?.next_offset} setOffset={setOffset}/>
  </Panel>;
}

function TemporalMc({ run, model }: { run: AnalysisRun; model: View }) {
  const { t, locale } = model;
  const read = useIntegration("temporalMc", `?${new URLSearchParams({ analysis_run_id: run.id, snapshot_label: run.snapshot_label })}`);
  const rows = read.data?.windows.filter(row => row.analysis_run_id === run.id && row.snapshot_label === run.snapshot_label) ?? [];
  const methods = [...new Set(rows.map(row => row.estimator))];
  const windows = [...new Set(rows.map(row => row.window_start))].sort();
  return <Panel id="temporal-mc" title={t("Zamansal Mc", "Temporal Mc")} wide description={t(
    "Örtüşmesiz UTC pencereleri [başlangıç, bitiş). ISC bülten gecikmesi ve ağ kapsamı Mc’yi etkileyebilir.", "Non-overlapping UTC windows [start, end). ISC bulletin lag and network coverage can affect Mc.")}>
    {rows.length ? <>
      <ScientificChart title={t("Katalog tamamlılığı · UTC", "Catalogue completeness · UTC")} model={model}
        xLabel="UTC" yLabel="Mc" labels={windows.map(date => utc(locale,date))} xValues={windows.map(date => Date.parse(date))}
        series={methods.map((method, i) => ({ label: method, style: "points" as const,
          color: (["accent","depth","magnitude","limited"] as const)[i % 4],
          values: windows.map(date => rows.find(row => row.estimator === method && row.window_start === date)?.estimated_mc ?? null) }))}/>
      <Records caption={t("Pencere bazında katalog tamamlılığı", "Catalogue completeness by window")}
        columns={[t("Yöntem", "Method"), t("Başlangıç", "Start"), t("Bitiş", "End"), "N", "Mc", t("Belirsizlik", "Uncertainty"), t("Geçerlilik", "Validity")]}
        rows={rows.map(row => [row.estimator, utc(locale,row.window_start), utc(locale,row.window_end), row.sample_count,
          numeric(locale,row.estimated_mc), numeric(locale,row.uncertainty_mc), row.validity_status])}/>
      <p className="lab-copy">{t("Mc, katalog algılama kapsamını tanımlar. Fiziksel sismisite için olay oranı ayrı değerlendirilir.", "Mc describes catalogue detection coverage. Assess physical seismicity separately using event rates.")}</p>
    </> : <ResearchState read={read} model={model} empty={t("Bu çalışma için zamansal Mc kaydı yok.", "No temporal Mc record for this run.")}/>}
  </Panel>;
}

function PageButtons({ t, offset, next, setOffset }: { t: View["t"]; offset: number; next?: number | null; setOffset: (offset: number) => void }) {
  return <div className="lab-page-controls">
    {offset > 0 && <button onClick={() => setOffset(Math.max(0, offset - 100))}>{t("Önceki sayfa", "Previous page")}</button>}
    {next != null && next > offset && <button onClick={() => setOffset(next)}>{t("Sonraki sayfa", "Next page")}</button>}
  </div>;
}
