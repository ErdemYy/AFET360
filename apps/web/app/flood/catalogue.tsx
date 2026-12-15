import { useState, type FormEvent } from "react";
import { z } from "zod";
import { feature, floodUrl, page, row, rows, type Row } from "../../lib/flood";
import { Fields } from "../workspace/ui";
import { FloodMap, initialVisibility } from "./map";
import { Boundaries, Detail, Feed, numeric, Panel, ReadState, Records, Tag, useRead, valueText, when, type View } from "./ui";

const limit = 25;
const eventTypes = [
  ["RIVERINE_FLOOD", "Nehir taşkını", "Riverine flood"], ["FLASH_FLOOD", "Ani sel", "Flash flood"],
  ["PLUVIAL_FLOOD", "Yağış kaynaklı sel", "Pluvial flood"], ["COASTAL_FLOOD", "Kıyı taşkını", "Coastal flood"],
  ["DAM_OR_RESERVOIR_RELATED", "Baraj veya rezervuar", "Dam or reservoir related"], ["UNKNOWN", "Bilinmiyor", "Unknown"],
] as const;
const verification = [
  ["UNVERIFIED", "Doğrulanmamış", "Unverified"], ["SOURCE_VERIFIED", "Kaynakça doğrulanmış", "Source verified"],
  ["CROSS_SOURCE_VERIFIED", "Çapraz kaynak doğrulamalı", "Cross-source verified"], ["CONFLICTING", "Çelişkili", "Conflicting"],
  ["REJECTED", "Reddedilmiş", "Rejected"], ["NEEDS_REVIEW", "İnceleme gerekli", "Needs review"],
] as const;

export function Pagination({ offset, length, total, change, model }: {
  offset: number; length: number; total: number; change: (offset: number) => void; model: View;
}) {
  const { t, locale } = model;
  return <div className="flood-pagination"><span role="status">{length ? numeric(locale, offset + 1) + "–" + numeric(locale, offset + length) : "0"} / {numeric(locale, total)}</span>
    <button onClick={() => change(Math.max(0, offset - limit))} disabled={offset === 0}>{t("Önceki", "Previous")}</button>
    <button onClick={() => change(offset + limit)} disabled={offset + limit >= total}>{t("Sonraki", "Next")}</button></div>;
}
const listContract = z.object({ total: z.number(), items: rows });
export function CatalogueTable({ endpoint, model, query = {}, fields, title, identify }: {
  endpoint: string; model: View; query?: Record<string, string | number>; fields: [string, string][];
  title: string; identify: (row: Row) => unknown;
}) {
  const [offset, setOffset] = useState(0);
  const { t } = model;
  const params = endpoint === "geography/pilot-areas" ? {} : { ...query, limit, offset };
  return <Feed url={floodUrl(endpoint, params)} schema={listContract} model={model}>{(data) => <>
    {!data.items.length ? <p role="status">{t("Bu kapsamda kayıt yok.", "No records in this scope.")}</p> :
      <Records caption={title} columns={[t("Kayıt", "Record"), ...fields.map(([, label]) => label)]}
        rows={data.items.map((item) => [<details key="row" className="lab-disclosure"><summary>{valueText(identify(item), t)}</summary><Detail t={t} data={item}/></details>,
          ...fields.map(([key]) => typeof item[key] === "number" ? numeric(model.locale, item[key], 2) : valueText(item[key], t))])}/>}
    {data.total > limit && <Pagination model={model} offset={offset} length={data.items.length} total={data.total} change={setOffset}/>}
  </>}</Feed>;
}

export function EventInspection({ id, model }: { id: string; model: View }) {
  const { t } = model;
  const path = "events/" + encodeURIComponent(id);
  return <>
    <Feed model={model} schema={row} url={floodUrl(path)}>{(data) => <>
      <div className="atlas-inspector-hero"><strong>{valueText(data.event_name ?? data.event_uid, t)}</strong><Tag>{valueText(data.verification_status, t)}</Tag></div>
      <Fields rows={[
        [t("Kayıt kimliği", "Record ID"), valueText(data.event_uid, t)],
        [t("Kaynak olay kimliği", "Source event ID"), valueText(data.source_event_id, t)],
        [t("Olay zamanı", "Event time"), when(model, data.start_time)],
        [t("Bitiş zamanı", "End time"), when(model, data.end_time)],
        [t("Aktivasyon zamanı", "Activation time"), when(model, data.activation_time)],
        [t("Son kaynak güncellemesi", "Source last update"), when(model, data.source_last_updated_at)],
        [t("Zaman hassasiyeti", "Time precision"), valueText(data.time_precision, t)],
        [t("Mekânsal hassasiyet", "Spatial precision"), valueText(data.spatial_precision, t)],
        [t("Geometri rolü", "Geometry role"), valueText(data.geometry_role, t)],
        [t("Konum belirsizliği · m", "Location uncertainty · m"), valueText(data.location_uncertainty_m, t)],
        [t("Tetikleyici neden", "Trigger cause"), valueText(data.trigger_cause_raw, t)],
        [t("Olay alt türü", "Event subtype"), valueText(data.event_subtype, t)],
        [t("Sınıflandırma dayanağı", "Classification basis"), valueText(data.classification_basis, t)],
      ]}/>
      <details className="lab-disclosure"><summary>{t("İl, havza ve nehir ilişkileri", "Province, basin and river relations")}</summary>
        <Detail t={t} data={{ provinces: data.provinces, basins: data.basins, rivers: data.rivers }}/></details>
    </>}</Feed>
    <details className="lab-disclosure"><summary>{t("Kaynak kanıtı", "Source evidence")}</summary>
      <Feed model={model} schema={row} url={floodUrl(path + "/sources")}>{(data) => <Detail t={t} data={data}/>}</Feed>
    </details>
    <details className="lab-disclosure"><summary>{t("Bildirilen etkiler", "Reported impacts")}</summary>
      <Feed model={model} schema={row} url={floodUrl(path + "/impacts")}>{(data) => {
        const parsed = rows.safeParse(data.impacts);
        return parsed.success && parsed.data.length ? <Records caption={t("Bildirilen etkiler", "Reported impacts")} columns={[
          t("Ölçüt", "Metric"), t("Değer", "Value"), t("Birim", "Unit"), t("Belirsizlik", "Uncertainty"),
        ]} rows={parsed.data.map((impact) => [valueText(impact.metric_type, t), valueText(impact.metric_value, t), valueText(impact.unit, t), valueText(impact.uncertainty_note, t)])}/>
          : <p>{t("Bildirilen etki verisi yok.", "No reported impact data.")}</p>;
      }}</Feed>
    </details>
  </>;
}

const catalogueVisibility = { ...initialVisibility, hydrobasins_l6: false };
export function History({ model }: { model: View }) {
  const { t } = model;
  const [query, setQuery] = useState<Record<string, string>>({});
  const [offset, setOffset] = useState(0);
  const [record, select] = useState<{ id: string; geometry: boolean }>();
  const geometry = useRead(record?.geometry ? floodUrl("events/" + encodeURIComponent(record.id) + "/geometry") : "", feature);
  const apply = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const data = Object.fromEntries([...new FormData(event.currentTarget)].filter(([, value]) => String(value).trim()).map(([key, value]) => [
      key, String(value).trim() + (key === "start_date" ? "T00:00:00Z" : key === "end_date" ? "T23:59:59.999Z" : ""),
    ]));
    setOffset(0); select(undefined); setQuery(data);
  };
  return <div className="lab-grid">
    <Panel wide title={t("Katalog sorgusu", "Catalogue query")}>
      <form className="flood-form" onSubmit={apply} onReset={() => { setQuery({}); setOffset(0); select(undefined); }}>
        <label className="lab-field"><span>{t("Olay başlangıcı · UTC", "Event start · UTC")}</span><input name="start_date" type="date"/></label>
        <label className="lab-field"><span>{t("Olay bitişi · UTC", "Event end · UTC")}</span><input name="end_date" type="date"/></label>
        <label className="lab-field"><span>{t("Olay türü", "Event type")}</span><select name="event_type"><option value="">{t("Tümü", "All")}</option>{eventTypes.map(([value, tr, en]) => <option key={value} value={value}>{t(tr, en)}</option>)}</select></label>
        <label className="lab-field"><span>{t("Doğrulama", "Verification")}</span><select name="verification_status"><option value="">{t("Tümü", "All")}</option>{verification.map(([value, tr, en]) => <option key={value} value={value}>{t(tr, en)}</option>)}</select></label>
        <label className="lab-field"><span>{t("Kaynak kimliği", "Source ID")}</span><input name="source_id" maxLength={100}/></label>
        {([["province_id", t("İl kimliği / kodu", "Province ID / code")], ["basin_id", t("Havza kodu", "Basin code")], ["bbox", t("Sınır kutusu · B,G,D,K", "Bounding box · W,S,E,N")]] as const).map(([key, label]) => <label key={key} className="lab-field"><span>{label}</span><input name={key} maxLength={100}/></label>)}
        <div className="flood-pagination"><button type="submit">{t("Uygula", "Apply")}</button><button type="reset">{t("Sıfırla", "Reset")}</button></div>
      </form>
      <p className="lab-copy">{t("Tarih filtreleri olay zamanını kullanır. Aktivasyon zamanı denetçide ayrı gösterilir.", "Date filters use event time. Activation time is displayed separately in the inspector.")}</p>
    </Panel>
    <Panel wide title={t("Tarihsel üretim kataloğu", "Historical production catalogue")}>
      <Feed url={floodUrl("events", { ...query, offset, limit })} model={model} schema={page}>{(data) => <>
        {data.items.length ? <Records caption={t("Tarihsel kayıtlar", "Historical records")} columns={[
          t("Kayıt", "Record"), t("Olay zamanı", "Event time"), t("Tür", "Type"), t("Mekânsal hassasiyet", "Spatial precision"), t("Doğrulama", "Verification"),
        ]} rows={data.items.map((item) => [<button key="event" aria-pressed={record?.id === item.event_uid} onClick={() => select({ id: String(item.event_uid), geometry: item.has_geometry === true })}>{valueText(item.event_name ?? item.event_uid, t)}</button>,
          when(model, item.start_time), valueText(item.event_type, t), valueText(item.spatial_precision, t), valueText(item.verification_status, t)])}/>
          : <p role="status">{t("Bu kapsamda kayıtlı üretim olayı yok.", "No persisted production events in this scope.")}</p>}
        {data.total > limit && <Pagination model={model} offset={offset} length={data.items.length} total={data.total} change={(value) => { select(undefined); setOffset(value); }}/>}
      </>}</Feed>
    </Panel>
    {record && <>
      <Panel title={t("Seçili kayıt haritası", "Selected record map")}>
        <ReadState read={geometry} t={t}/>
        {geometry.data?.geometry ? <div className="atlas-stage flood-detail-map"><FloodMap model={model} visible={catalogueVisibility} opacity={0.85}
          events={{ type: "FeatureCollection", features: [geometry.data] }} onHit={() => document.getElementById("flood-record-heading")?.focus()} selected={record.id}/></div>
          : !record.geometry && <p>{t("Seçili kaydın yayımlanabilir geometrisi yok.", "The selected record has no publishable geometry.")}</p>}
      </Panel>
      <Panel title={t("Kayıt denetçisi", "Record inspector")}><div id="flood-record-heading" tabIndex={-1}><EventInspection id={record.id} model={model}/></div></Panel>
    </>}
    <div className="lab-wide"><Boundaries t={t}/></div>
  </div>;
}
