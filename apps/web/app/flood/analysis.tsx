import { analysis, floodUrl, row, rows, type Row } from "../../lib/flood";
import { Boundaries, Detail, Feed, Metrics, numeric, Panel, Records, Tag, valueText, type View } from "./ui";
import { ScientificChart } from "./scientific-chart";

export function Analysis({ model }: { model: View }) {
  const { t, locale } = model;
  const chart = (title: string, axis: string, counts: Record<string, number>) => {
    const labels = Object.keys(counts);
    return <ScientificChart title={title} xLabel={axis} yLabel={t("Kayıt", "Records")} labels={labels} series={[
      { label: t("Tarihsel kayıt", "Historical records"), color: "accent", style: "bar", values: labels.map((key) => counts[key]) },
    ]} model={model}/>;
  };
  const object = (value: unknown): Row => { const result = row.safeParse(value); return result.success ? result.data : {}; };
  return <div className="lab-grid">
    <Panel wide title={t("Analiz kapsamı", "Analysis scope")} description={t("Ön kayıtlı DBSCAN parametreleri · 120 km · en az 3 örnek", "Preregistered DBSCAN settings · 120 km · minimum 3 samples")}>
      <Feed url={floodUrl("analysis/spatiotemporal")} model={model} schema={analysis}>{(data) => <>
        {data.is_truncated && <p className="eq-inspector-note" role="status">{t("Kısmi analiz", "Partial analysis")} · {t("Satır sınırı", "Row limit")} {numeric(locale, data.analysis_row_limit)}</p>}
        <Tag>{data.analysis_scope}</Tag>
        <Metrics rows={[
          [t("İstenen kapsam", "Requested scope"), numeric(locale, data.total_records_in_requested_scope)],
          [t("Analiz edilen", "Analyzed"), numeric(locale, data.analyzed_records)],
          [t("Analiz dışında kalan", "Unanalyzed"), numeric(locale, data.unanalyzed_records)],
          [t("Olay zamanı eksik", "Missing event time"), numeric(locale, data.temporal_scope.missing_event_time_count)],
        ]}/>
        <div className="lab-grid flood-spaced">
          <div>{chart(t("Yıllık kayıt dağılımı", "Annual record distribution"), t("Yıl", "Year"), data.annual_counts)}</div>
          <div>{chart(t("Aylık mevsimsellik", "Monthly seasonality"), t("Ay", "Month"), data.monthly_seasonality)}</div>
        </div>
        <div className="lab-grid flood-spaced">{[
          [t("Mekânsal hassasiyet", "Spatial precision"), data.spatial_precision_distribution],
          [t("Geometri dışlama gerekçeleri", "Geometry exclusion reasons"), data.exclusion_reasons],
          [t("Kanonik değerlendirme", "Canonical assessment"), data.canonical_event_status],
        ].map(([label, fields]) => <details className="lab-disclosure" key={String(label)}><summary>{String(label)}</summary><Detail data={object(fields)} t={t}/></details>)}</div>
        <section className="eq-section"><h2>{t("Keşifsel kümelendirme", "Exploratory clustering")}</h2>
          <Tag tone="limited">{data.analysis_status}</Tag><p>{valueText(data.status_reason, t)}</p>
          <p>{t("Yaklaşık merkezler konum belirsizliği taşır. Bu kohort mekânsal keşif içindir.", "Approximate centroids retain location uncertainty. This cohort supports spatial exploration.")}</p>
          {(["exact_point_cohort", "approximate_point_cohort"] as const).map((key, index) => <details className="lab-disclosure" key={key}>
            <summary>{index === 0 ? t("Kesin nokta kohortu", "Exact point cohort") : t("Yaklaşık nokta kohortu", "Approximate point cohort")}</summary>
            <Detail t={t} data={Object.fromEntries(Object.entries(object(object(data.exploratory_clustering)[key])).filter(([name, value]) => !Array.isArray(value) || name === "limitations"))}/>
          </details>)}
        </section>
      </>}</Feed>
    </Panel>
    <Panel title={t("Model yeterlilik kapıları", "Model adequacy gates")}>
      <Feed url={floodUrl("analysis/adequacy")} model={model} schema={row}>{(data) => {
        const parsed = rows.safeParse(data.criteria);
        return parsed.success ? <Records caption={t("Model yeterliliği", "Model adequacy")} columns={[t("Ölçüt", "Criterion"), t("Eşik", "Threshold"), t("Gözlenen", "Observed"), t("Sonuç", "Result")]}
          rows={parsed.data.map((item) => [valueText(item.description, t), valueText(item.required_threshold, t), valueText(item.observed_value, t),
            <Tag key="status" tone={item.passed ? "good" : "limited"}>{item.passed ? t("Geçti", "Passed") : t("Yetersiz", "Insufficient")}</Tag>])}/>
          : <Detail t={t} data={data}/>;
      }}</Feed>
    </Panel>
    <Panel title={t("Model durumu", "Model status")}>
      <Feed url={floodUrl("analysis/model-status")} model={model} schema={row}>{(data) => <>
        <Tag tone="limited">{valueText(data.model_status, t)}</Tag>
        <Detail t={t} data={{ forecast_active: data.forecast_active, blocking_prerequisites: data.blocking_prerequisites }}/>
      </>}</Feed>
    </Panel>
    <div className="lab-wide"><Boundaries t={t}/></div>
  </div>;
}
