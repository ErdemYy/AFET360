import { useState } from "react";
import { floodUrl, page, row, rows } from "../../lib/flood";
import { CatalogueTable, Pagination } from "./catalogue";
import { Boundaries, Detail, Feed, Panel, Records, Tag, valueText, type View } from "./ui";

export function Hydrology({ model }: { model: View }) {
  const { t, locale } = model;
  const [level, setLevel] = useState(6);
  const [strahler, setStrahler] = useState(3);
  const [inside, setInside] = useState(false);
  const basin = t("Resmî havza sicili", "Official basin registry");
  const subbasins = t("Alternatif alt havzalar", "Alternative subbasins");
  const river = t("Nehir segmentleri", "River reaches");
  return <div className="lab-grid">
    <Panel wide title={basin} description={t("SYGM · metadata kapsamı · resmî poligon durumu NOT_AVAILABLE", "SYGM · metadata scope · official polygons NOT_AVAILABLE")}>
      <CatalogueTable endpoint="geography/basins" fields={[["authority_status", t("Otorite", "Authority")], ["geometry_status", t("Geometri", "Geometry")], ["transboundary_status", t("Sınır aşan durum", "Transboundary status")]]} title={basin}
        identify={(item) => item[locale === "tr" ? "basin_name_tr" : "basin_name_en"] ?? item.official_basin_code} model={model}/>
    </Panel>
    <Panel wide title={t("İl referansları", "Province references")}>
      <CatalogueTable endpoint="geography/provinces" fields={[["province_code", t("İl kodu", "Province code")], ["source_version", t("Sürüm", "Version")]]}
        title={t("İl referansları", "Province references")} identify={(item) => item[locale === "tr" ? "province_name_tr" : "province_name_en"] ?? item.province_id} model={model}/>
    </Panel>
    <Panel title={subbasins} description={t("HydroBASINS v1c alternatif araştırma geometrisi", "HydroBASINS v1c alternative research geometry")}>
      <label className="lab-field">{t("Havza seviyesi", "Basin level")}<select value={level} onChange={(event) => setLevel(+event.target.value)}><option value={6}>L6</option><option value={8}>L8</option></select></label>
      <label><input type="checkbox" checked={inside} onChange={(event) => setInside(event.target.checked)}/> {t("Türkiye ile kesişen alt havzalar", "Subbasins intersecting Türkiye")}</label>
      <CatalogueTable key={level + ":" + inside} endpoint="geography/subbasins" query={{ level, turkey_only: String(inside) }} title={subbasins} fields={[
        ["approx_official_basin_code", t("Aday SYGM ilişkisi", "Candidate SYGM relation")], ["sub_area_km2", t("Alan · km²", "Area · km²")],
      ]} identify={(item) => item.hybas_id} model={model}/>
    </Panel>
    <Panel title={river} description="HydroSHEDS HydroRIVERS v10">
      <label className="lab-field">{t("Asgari Strahler sırası", "Minimum Strahler order")}<select value={strahler} onChange={(event) => setStrahler(+event.target.value)}>
        {Array.from({ length: 10 }, (_, n) => <option key={n + 1} value={n + 1}>{n + 1}</option>)}</select></label>
      <CatalogueTable key={strahler} endpoint="geography/river-reaches" query={{ min_strahler: strahler }} title={river} fields={[
        ["strahler_order", "Strahler"], ["length_km", t("Uzunluk · km", "Length · km")],
      ]} identify={(item) => item.hyriv_id} model={model}/>
    </Panel>
    <Panel title={t("Drenaj alanları", "Catchments")}>
      <CatalogueTable endpoint="geography/catchments" title={t("Drenaj alanları", "Catchments")} fields={[["approx_official_basin_code", t("Aday havza kodu", "Candidate basin code")]]} identify={(item) => item.hybas_id} model={model}/>
    </Panel>
    <Panel title={t("İl–havza kesişimleri", "Province–basin intersections")}>
      <CatalogueTable endpoint="geography/crosswalk" title={t("Mekânsal eşleştirme", "Spatial crosswalk")} fields={[
        ["target_feature_id", "HydroBASINS"], ["intersection_area_km2", t("Kesişim · km²", "Overlap · km²")],
      ]} identify={(item) => item.source_feature_id} model={model}/>
    </Panel>
    <Panel title={t("Pilot alanlar", "Pilot areas")}>
      <CatalogueTable endpoint="geography/pilot-areas" title={t("Pilot alanlar", "Pilot areas")} fields={[
        ["research_role", t("Araştırma rolü", "Research role")], ["flood_regime", t("Taşkın rejimi", "Flood regime")],
      ]} identify={(item) => item[locale === "tr" ? "name_tr" : "name_en"] ?? item.pilot_id} model={model}/>
    </Panel>
    <Panel title={t("Pilot arazi ürünleri", "Pilot terrain assets")} description={t("HAND ve TWI arazi göstergeleridir. Raster sunumu NOT_AVAILABLE.", "HAND and TWI are terrain indicators. Raster serving is NOT_AVAILABLE.")}>
      <CatalogueTable endpoint="terrain/assets" title={t("Arazi metadata’sı", "Terrain metadata")} fields={[
        ["asset_role", t("Ürün rolü", "Asset role")], ["quality_status", t("Kalite", "Quality")],
      ]} identify={(item) => item.asset_id} model={model}/>
    </Panel>
    <Panel wide title={t("Hidrolojik model yetenekleri", "Hydrological model capabilities")}>
      <Tag tone="limited">NOT_AVAILABLE</Tag><p className="lab-copy">{t("Akarsu debisi, hidrolojik tahmin ve hidrolik model çıktısı bu API kapsamında sunulmuyor.", "River discharge, hydrological forecasts and hydraulic model output are outside this API scope.")}</p>
    </Panel>
    <div className="lab-wide"><Boundaries t={t}/></div>
  </div>;
}

const statuses = [
  ["METADATA_VERIFIED_ONLY", "Doğrulanmış metadata", "Verified metadata"],
  ["LICENSE_REVIEW_REQUIRED", "Lisans incelemesi", "License review"],
  ["AUTH_REQUIRED", "Yetki gerekli", "Authorization required"],
  ["RESTRICTED", "Kısıtlı", "Restricted"],
  ["READY_FOR_APPROVED_INGESTION", "Onaylı edinime uygun", "Eligible for approved ingestion"],
  ["NOT_ACQUIRED", "Edinilmedi", "Not acquired"],
  ["UNAVAILABLE", "Kullanılamıyor", "Unavailable"],
] as const;
export function Sources({ model }: { model: View }) {
  const { t } = model;
  const [status, setStatus] = useState("");
  const [offset, setOffset] = useState(0);
  return <div className="lab-grid">
    <Panel wide title={t("Kaynak sicili ve veri hakları", "Source registry and data rights")}>
      <label className="lab-field flood-spaced">{t("Hak ve erişim filtresi", "Rights and access filter")}
        <select value={status} onChange={(event) => { setStatus(event.target.value); setOffset(0); }}>
          <option value="">{t("Tüm kaynaklar", "All sources")}</option>
          {statuses.map(([key, tr, en]) => <option key={key} value={key}>{t(tr, en)}</option>)}
        </select>
      </label>
      <Feed url={floodUrl("sources", { limit: 25, offset, ...(status ? { ingestion_status: status } : {}) })} model={model} schema={page}>{(data) => <>
        <div className="eq-folds">{data.items.map((item) => {
          const state = statuses.find(([key]) => key === item.ingestion_status);
          const url = typeof item.reference_url === "string" && /^https:\/\//.test(item.reference_url) ? item.reference_url : null;
          return <details key={String(item.source_id)}>
            <summary>{valueText(item.dataset_name, t)} <Tag tone="research">{state ? t(state[1], state[2]) : valueText(item.ingestion_status, t)}</Tag></summary>
            <div className="eq-source-detail"><Detail data={item} t={t}/>
              {url && <a className="eq-text-link" href={url} target="_blank" rel="noreferrer">{t("Kaynak kaydı", "Source record")}</a>}</div>
          </details>;
        })}</div>
        {!data.items.length && <p role="status">{t("Bu kapsamda kayıtlı kaynak yok.", "No registered source in this scope.")}</p>}
        {data.total > 25 && <Pagination model={model} offset={offset} length={data.items.length} total={data.total} change={setOffset}/>}
      </>}</Feed>
      <p className="lab-copy">{t("DFO Global Flood Records v0.9.0 · LICENSE_REVIEW_REQUIRED. GFD v1 · CC BY-NC 4.0 · AUTH_REQUIRED.", "DFO Global Flood Records v0.9.0 · LICENSE_REVIEW_REQUIRED. GFD v1 · CC BY-NC 4.0 · AUTH_REQUIRED.")}</p>
    </Panel>
    <Panel wide title={t("Kayıt kalite denetimleri", "Record quality checks")}>
      <Feed url={floodUrl("data-quality")} model={model} schema={row}>{(data) => {
        const parsed = rows.safeParse(data.quality_rules);
        return <>
          {parsed.success && parsed.data.length ? <Records caption={t("Kalite kuralları", "Quality rules")} columns={[t("Kural", "Rule"), t("Geçti", "Passed"), t("Kaldı", "Failed")]}
            rows={parsed.data.map((check) => [valueText(check.rule_code, t), valueText(check.passed_count, t), valueText(check.failed_count, t)])}/>
            : <p>{t("Kayıtlı kalite kontrolü yok.", "No persisted quality checks.")}</p>}
          <Detail t={t} data={{ deduplication_decisions: data.deduplication_decisions }}/>
        </>;
      }}</Feed>
      <div className="lab-grid flood-spaced">
        <p><strong>Q09</strong> · {t("Batch ve veritabanı karşılaştırma durumları bu API’de ayrı sunulmuyor.", "Batch and database comparison states are unavailable separately in this API.")}</p>
        <p><strong>Q10</strong> · {t("Çatışma değerlendirme durumu bu API’de ayrı sunulmuyor.", "Conflict assessment state is unavailable separately in this API.")}</p>
      </div>
    </Panel>
    <div className="lab-wide"><Boundaries t={t}/></div>
  </div>;
}
