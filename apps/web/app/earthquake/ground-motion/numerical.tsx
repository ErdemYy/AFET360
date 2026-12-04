"use client";

import { useCallback, useMemo, useState, type FormEvent } from "react";
import type { FeatureCollection } from "geojson";
import { imts, type IntegrationData } from "../../../lib/earthquake-integration";
import { ScientificChart } from "../labs/chart";
import { LabMap } from "../labs/lab-map";
import { Metrics, numeric, Panel, Records, utc, type View } from "../labs/shared";
import { useIntegration } from "../labs/use-research-read";
import { ScientificStatus } from "../panels";
import { ResearchState } from "../research/shared";

const empty: FeatureCollection = { type: "FeatureCollection", features: [] };
const measures = { PGA: "PGA", SA_0_2S: "SA[0.20s]", SA_1_0S: "SA[1.00s]" };

export function NumericalHazard({ model }: { model: View }) {
  const { t, locale } = model;
  const products = useIntegration("products");
  const rasters = useIntegration("rasters");
  const rows = products.data?.products ?? [];
  const [imt, setImt] = useState<(typeof imts)[number]>("PGA");
  return <>
    <Panel wide id="eshm20-products" title={t("ESHM20 · Olasılıksal sismik tehlike", "ESHM20 · Probabilistic seismic hazard")}
      description={t("Referans kaya · Vs30 = 800 m/s. Dönüş periyodu bir yer hareketi aşılma ölçüsüdür.", "Reference rock · Vs30 = 800 m/s. Return period describes ground-motion exceedance.")}>
      {products.data ? <>
        <Records caption={t("Sayısal ürün matrisi", "Numerical product matrix")}
          columns={["IMT", t("Nominal / kaynak periyodu · yıl", "Nominal / source period · years"), t("Yıllık olasılık", "Annual probability"), t("Eğri", "Curve"), t("Harita", "Map")]}
          rows={rows.map((row) => [
            row.api_imt, `${row.return_period_years_nominal}${row.return_period_years_nominal === 2475 ? "/2500" : ""} · ${numeric(locale, row.return_period_years_exact, 2)}`,
            numeric(locale, row.annual_exceedance_probability, 9),
            <ScientificStatus key="curve" t={t} tone={row.persisted_curve_count_for_imt ? "good" : "limited"} code={row.persisted_curve_count_for_imt ? "VERIFIED_AVAILABLE" : "NOT_AVAILABLE"}/>,
            <ScientificStatus key="map" t={t} tone={row.persisted_rasters.length ? "good" : "limited"} code={row.persisted_rasters.length ? "VERIFIED_AVAILABLE" : row.intensity_measure_type === "SA_1_0S" ? "BLOCKED_UPSTREAM" : row.availability_status}/>,
          ])}/>
        <p className="lab-copy">{products.data.attribution} · {products.data.source_license} · {products.data.source_revision} · <a href="https://doi.org/10.12686/a15">DOI 10.12686/a15</a></p>
      </> : <ResearchState model={model} read={products} empty={t("Ürün kaydı yok.", "No product records.")}/>}
      <label className="lab-field"><span id="eshm20-imt-label">{t("Yer hareketi ölçüsü", "Intensity measure")}</span><select aria-labelledby="eshm20-imt-label" value={imt} onChange={e => setImt(e.target.value as typeof imt)}>
        {imts.map(value => <option key={value} value={value}>{measures[value]}</option>)}
      </select></label>
      <CurveExplorer key={imt} imt={imt} model={model}/>
    </Panel>
    <Panel wide id="eshm20-map" title={t("ESHM20 · Tehlike haritaları", "ESHM20 · Hazard maps")}
      description={t("Kaynak çözünürlüğü 0,1° × 0,1° WGS84. Web Mercator karoları bu çözünürlüğü korur. Renkler referans kaya yer hareketini g cinsinden gösterir.", "Native grid 0.1° × 0.1° WGS84. Web Mercator tiles retain this resolution. Colours show reference-rock ground motion in g.")}>
      {imt === "SA_1_0S" ? <p role="status">{t("SA[1.00s] haritası kaynakta engelli. Sayısal eğriler kullanılabilir.", "The SA[1.00s] map is blocked upstream. Numerical curves remain available.")}</p> :
        rasters.data ? <RasterExplorer key={imt} entries={rasters.data.rasters.filter(row => row.intensity_measure_type === imt)} model={model}/> :
          <ResearchState read={rasters} model={model} empty={t("Raster kaydı yok.", "No raster records.")}/>}
    </Panel>
  </>;
}

function CurveExplorer({ imt, model }: { imt: (typeof imts)[number]; model: View }) {
  const { t, locale } = model;
  const [offset, setOffset] = useState(0);
  const [id, setId] = useState("");
  const [aoi, setAoi] = useState("");
  const [aggregation, setAggregation] = useState("");
  const [quantity, setQuantity] = useState<"poe_50yr" | "annual_exceedance_probability" | "annual_exceedance_rate" | "return_period_years">("poe_50yr");
  const params = new URLSearchParams({ imt, offset: String(offset) });
  if (aoi) params.set("aoi", aoi);
  if (aggregation) params.set("aggregation_type", aggregation);
  const list = useIntegration("curves", `?${params}`);
  const rows = list.data?.curves ?? [];
  const selected = rows.find(row => row.id === id) ?? rows[0];
  const detail = useIntegration("curve", selected ? `/${selected.id}` : null);
  const row = detail.data?.curve.id === selected?.id ? detail.data?.curve : undefined;
  const quantities = {
    poe_50yr: t("50 yıllık aşılma olasılığı", "50-year exceedance probability"),
    annual_exceedance_probability: t("Yıllık aşılma olasılığı", "Annual exceedance probability"),
    annual_exceedance_rate: t("Yıllık aşılma oranı · 1/yıl", "Annual exceedance rate · 1/year"),
    return_period_years: t("Dönüş periyodu · yıl", "Return period · years"),
  };
  const positive = row?.curve_points.filter(p => p.iml > 0) ?? [];
  const values = positive.map((p) => quantity === "poe_50yr" ? p.poe_50yr : row?.derived_poisson_points.find(d => d.iml === p.iml)?.[quantity] ?? null);
  return <>
    <div className="research-controls">
      <label className="lab-field">{t("Araştırma alanı", "Study area")}<select value={aoi} onChange={e => { setAoi(e.target.value); setOffset(0); }}>
        <option value="">{t("Tümü", "All")}</option><option value="eq-aoi-aegean-v1">{t("Ege", "Aegean")}</option>
        <option value="eq-aoi-mugla-offshore-v1">{t("Muğla açıkları", "Muğla offshore")}</option>
      </select></label>
      <label className="lab-field">{t("Epistemik özet", "Epistemic summary")}<select value={aggregation} onChange={e => { setAggregation(e.target.value); setOffset(0); }}>
        <option value="">{t("Tümü", "All")}</option><option value="arithmetic">{t("Ortalama", "Mean")}</option><option value="ordinal">{t("Kantiller", "Quantiles")}</option>
      </select></label>
    </div>
    {list.data ? <div className="research-controls">
      <label className="lab-field">{t("Konum · yerli düğüm · eğri", "Location · native node · curve")}<select value={selected?.id ?? ""} onChange={e => setId(e.target.value)}>
        {rows.map(c => <option key={c.id} value={c.id}>{c.location_label} · {c.grid_node_latitude}, {c.grid_node_longitude} · {c.aggregation_type === "ordinal" ? "q" + Math.round(c.aggregation_level * 100) : t("Ortalama", "Mean")}</option>)}
      </select></label>
      <span>{numeric(locale, list.data.total_count)} {t("eşleşen eğri", "matching curves")} · {offset + 1}–{offset + rows.length}</span>
      <button disabled={!offset} onClick={() => setOffset(offset - 24)}>{t("Önceki sayfa", "Previous page")}</button>
      <button disabled={offset + rows.length >= list.data.total_count} onClick={() => setOffset(offset + 24)}>{t("Sonraki sayfa", "Next page")}</button>
    </div> : <ResearchState read={list} model={model} empty={t("Eğri kaydı yok.", "No curve records.")}/>}
    {row ? <>
      <label className="lab-field">{t("Aşılma niceliği", "Exceedance quantity")}<select value={quantity} onChange={e => setQuantity(e.target.value as typeof quantity)}>
        {Object.entries(quantities).map(([key, value]) => <option key={key} value={key}>{value}</option>)}
      </select></label>
      <ScientificChart model={model} title={`${measures[imt]} · ${row.location_label}`} xLabel={`${measures[imt]} · g (log)`}
        yLabel={`${quantities[quantity]} (log)`} log xLog xValues={positive.map(p => p.iml)}
        labels={positive.map(p => numeric(locale, p.iml, 6))} series={[{ label: quantities[quantity], color: "accent", values }]}/>
      <details className="lab-disclosure"><summary>{t("Kaynak değerleri ve yöntem", "Source values and method")}</summary>
        <Metrics items={[[t("Kaynak/sürüm", "Source/revision"), `${row.dataset_key} · ${row.source_revision}`],
          [t("Model / düğüm", "Model / node"), `${row.source_model_id} · ${row.grid_node_latitude}, ${row.grid_node_longitude}`],
          [t("Edinim · UTC", "Acquired · UTC"), utc(locale, row.acquired_at, true)], [t("Geçerlilik", "Validity"), row.validation_status],
          ["Vs30", `${row.reference_vs30_m_s} m/s`], [t("Atıf", "Attribution"), `${row.attribution} · ${row.source_license}`]]}/>
        <p>{t("Arayüz kayıtlı Poisson türevlerini kullanır. Log eksenleri pozitif değerleri gösterir. Epistemik kantiller kaynak model topluluğunu özetler.", "The view uses persisted Poisson-derived values. Log axes show positive values. Epistemic quantiles summarize the source model ensemble.")}</p>
        <Records caption={t("Kaynak ve türetilmiş değerler", "Source and derived values")} columns={["g", quantities.poe_50yr, quantities[quantity] + " · " + t("seçili", "selected")]}
          rows={row.curve_points.map(p => [p.iml, p.poe_50yr, quantity === "poe_50yr" ? p.poe_50yr : row.derived_poisson_points.find(d => d.iml === p.iml)?.[quantity]])}/>
      </details>
    </> : selected && <ResearchState read={detail} model={model} empty={t("Eğri ayrıntısı yok.", "No curve detail.")}/>}
  </>;
}

type Raster = IntegrationData<"rasters">["rasters"][number];
function RasterExplorer({ entries, model }: { entries: Raster[]; model: View }) {
  const [id, setId] = useState("");
  const { t } = model;
  const row = entries.find(item => item.id === id) ?? entries[0];
  return row ? <>
    <label className="lab-field"><span id="eshm20-raster-label">{t("Harita ürünü", "Raster product")}</span><select aria-labelledby="eshm20-raster-label" value={row.id} onChange={e => setId(e.target.value)}>
      {entries.map(item => <option key={item.id} value={item.id}>{item.aoi_code} · {item.return_period_years_nominal} {t("yıl", "years")}</option>)}
    </select></label>
    <HazardMap key={row.id} row={row} model={model}/>
  </> : <p>{t("Bu ölçü için harita kaydı yok.", "No raster records for this measure.")}</p>;
}

function HazardMap({ row, model }: { row: Raster; model: View }) {
  const { t, locale } = model;
  const metadata = useIntegration("tilejson", `/${row.id}`);
  const [point, setPoint] = useState<{ lon: number; lat: number }>();
  const pick = useCallback((lon: number, lat: number) => setPoint({ lon, lat }), []);
  const data = metadata.data?.id === row.id ? metadata.data : undefined;
  const raster = useMemo(() => data && ({
    tiles: `${window.location.origin}/api/earthquake/labs/integration/hazard-tile/${row.id}/{z}/{x}/{y}.png`,
    bounds: data.bounds, minzoom: data.minzoom, maxzoom: data.maxzoom,
  }), [data, row.id]);
  const sample = useIntegration("sample", point ? `/${row.id}?lon=${point.lon.toFixed(6)}&lat=${point.lat.toFixed(6)}` : null);
  const inspected = sample.data?.raster_id === row.id ? sample.data : undefined;
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    pick(Number(values.get("lon")), Number(values.get("lat")));
  }
  return <>
    {raster && data ? <>
      <LabMap model={model} data={empty} title={t("ESHM20 raster haritası", "ESHM20 raster map")} fitBounds={raster.bounds} raster={raster} sample={pick}/>
      <ul className="lab-chart-legend" aria-label={t("Yer hareketi lejandı · g", "Ground-motion legend · g")}>
        {data.legend.stops.map(s => <li key={s.value_g}><i style={{ background: `rgb(${s.rgb.join(" ")})` }}/>{numeric(locale, s.value_g, 5)} g</li>)}
        <li>{t("NoData · şeffaf", "NoData · transparent")}</li>
      </ul>
      <form className="research-controls" onSubmit={submit}>
        <label className="lab-field">{t("Boylam", "Longitude")}<input name="lon" type="number" step="any" min="-180" max="180" required/></label>
        <label className="lab-field">{t("Enlem", "Latitude")}<input name="lat" type="number" step="any" min="-90" max="90" required/></label>
        <button>{t("Kaynak hücreyi örnekle", "Sample source cell")}</button>
      </form>
      {point && (inspected ? <Metrics items={[
        [t("İstenen konum", "Requested location"), `${inspected.requested_lon}, ${inspected.requested_lat}`],
        [t("Hücre merkezi", "Grid cell centre"), inspected.sample.grid_cell_center_lon == null ? "—" : `${inspected.sample.grid_cell_center_lon}, ${inspected.sample.grid_cell_center_lat}`],
        [t("Kaynak değer", "Source value"), inspected.sample.is_nodata ? "NoData" : typeof inspected.sample.value === "number" ? `${inspected.sample.value} g` : "—"],
      ]}/> : <ResearchState read={sample} model={model} empty="NoData"/>)}
    </> : <ResearchState read={metadata} model={model} empty={t("Karo tanımı yok.", "No tile description.")}/>}
    <Metrics items={[[t("Kaynak ürün", "Source product"), row.product_key], [t("Çözünürlük", "Resolution"), `${row.native_resolution_deg}° · ${row.crs}`],
      [t("Nominal / matematiksel dönem · yıl", "Nominal / mathematical period · years"), `${row.return_period_years_nominal} / ${numeric(locale, row.return_period_years_exact, 2)}`],
      ["Vs30", `${row.reference_vs30_m_s} m/s`], [t("Atıf", "Attribution"), `${row.attribution} · ${row.source_license}`]]}/>
  </>;
}
