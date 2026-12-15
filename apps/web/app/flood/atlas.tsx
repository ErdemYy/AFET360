import { Expand, Layers3, MapPin, Minimize, X } from "lucide-react";
import { useCallback, useEffect, useRef, useState, useSyncExternalStore, type ReactNode } from "react";
import { features, floodUrl, row, rows } from "../../lib/flood";
import { type Bounds } from "../workspace/map-view";
import { EventInspection } from "./catalogue";
import { FloodMap, initialVisibility, layerLabels, national, type Hit } from "./map";
import { Detail, Feed, ReadState, Tag, useRead, valueText, type View } from "./ui";

const eventLimit = 100;
export function atlasBbox(extent: Bounds) {
  const padding: Bounds = [national[0] - 2, national[1] - 1, national[2] + 2, national[3] + 1];
  const bounds = [Math.max(padding[0], extent[0]), Math.max(padding[1], extent[1]), Math.min(padding[2], extent[2]), Math.min(padding[3], extent[3])];
  return bounds[2] > bounds[0] && bounds[3] > bounds[1] ? bounds.map((number) => number.toFixed(3)).join(",") : "";
}

const compactQuery = "(max-width: 1020px)";
const subscribeCompact = (listener: () => void) => {
  const media = window.matchMedia(compactQuery);
  media.addEventListener("change", listener);
  return () => media.removeEventListener("change", listener);
};

function AtlasSheet({ title, dismiss, children }: { title: string; dismiss: () => void; children: ReactNode }) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = ref.current;
    const previous = document.activeElement;
    dialog?.showModal();
    return () => {
      dialog?.close();
      if (previous instanceof HTMLElement) previous.focus({ preventScroll: true });
    };
  }, []);
  return <dialog className="atlas-sheet" ref={ref} aria-label={title} onCancel={(event) => { event.preventDefault(); dismiss(); }}
    onClick={(event) => { if (event.target === event.currentTarget) dismiss(); }}>
    <header className="atlas-panel-title"><h2>{title}</h2><button aria-label={title + " · ×"} onClick={dismiss}><X size={16}/></button></header>
    {children}
  </dialog>;
}

export function Atlas({ model }: { model: View }) {
  const { t } = model;
  const [visible, change] = useState(initialVisibility);
  const [opacity, setOpacity] = useState(85);
  const [bbox, setBbox] = useState(atlasBbox(national));
  const [selection, select] = useState<Hit>();
  const [expanded, setExpanded] = useState(false);
  const [filterOpen, showFilter] = useState(false);
  const compact = useSyncExternalStore(subscribeCompact, () => window.matchMedia(compactQuery).matches, () => false);
  const view = useCallback((extent: Bounds) => setBbox(atlasBbox(extent)), []);
  const events = useRead(visible.events && bbox ? floodUrl("events/geojson", { bbox, limit: eventLimit }) : "", features);
  const labels = layerLabels(t);
  const selected = selection?.layer === "events" ? selection.id : undefined;
  const loaded = events.data?.features.length ?? 0;
  const filterTitle = t("Katmanlar ve filtreler", "Layers and filters");
  const inspectorTitle = t("Harita denetçisi", "Map inspector");
  const filters = <div className="atlas-filter-body">
          <fieldset><legend>{t("Araştırma katmanları", "Research layers")}</legend>
            {(Object.keys(labels) as (keyof typeof visible)[]).map((id) => <label className="atlas-checkbox" key={id}>
              <input type="checkbox" checked={visible[id]} onChange={(event) => {
                change({ ...visible, [id]: event.target.checked });
                if (!event.target.checked && selection?.layer === id) select(undefined);
              }}/>{labels[id]}</label>)}
            <label><span>{t("Katman opaklığı", "Layer opacity")} · {opacity}%</span><input type="range" min={15} max={100} value={opacity} onChange={(event) => setOpacity(+event.target.value)}/></label>
          </fieldset>
          <fieldset><legend>{t("Otorite ve kapsam", "Authority and coverage")}</legend>
            <p>{t("SYGM havzaları metadata kapsamındadır. HydroBASINS geometrileri alternatif referanstır.", "SYGM basins have metadata coverage. HydroBASINS geometries are an alternative reference.")}</p>
            <p>{t("Pilot alan sınırları metadata kapsamında sunulur.", "Pilot area extents are available as metadata.")}</p>
          </fieldset>
          <Feed url={floodUrl("map/layers")} schema={row} model={model}>{(data) => {
            const parsed = rows.safeParse(data.layers);
            return parsed.success && <div className="eq-folds">{parsed.data.map((layer) => <details key={String(layer.layer_slug)}>
              <summary>{labels[layer.layer_slug as keyof typeof labels] ?? t("Pilot arazi metadata’sı", "Pilot terrain metadata")}</summary>
              <div className="eq-source-detail"><p>{valueText(layer.source_attribution, t)}</p><p>{valueText(layer.license, t)}</p>
                <p>{t("Saklanan kapsam", "Persisted coverage")} · {valueText(layer.feature_count_db ?? layer.asset_count_db, t)}</p>
                <p>{t("Desteklenen yakınlaştırma", "Supported zoom")} · {valueText(layer.supported_zooms, t)}</p>
                <p>{valueText(layer.limitations, t)}</p></div>
            </details>)}</div>;
          }}</Feed>
        </div>;
  const inspection = selection && <div className="atlas-inspector-block">
          <Tag>{labels[selection.layer]}</Tag>
          {selected ? <EventInspection model={model} id={selected}/> : <Detail data={selection.properties} t={t}/>}
        </div>;
  return <>
    <div className="atlas-body" data-inspector={!compact && Boolean(selection)} data-expanded={!compact && expanded}>
      {!compact && <section hidden={expanded} className="atlas-filter" aria-label={t("Katmanlar ve filtreler", "Layers and filters")}>
        <header className="atlas-panel-title"><h2><Layers3 size={16} aria-hidden="true"/>{t("Katmanlar ve filtreler", "Layers and filters")}</h2></header>
        {filters}
      </section>}
      <div className="atlas-stage">
        {compact ? <button className="flood-map-expand flood-sheet-button" onClick={() => showFilter(true)} aria-label={filterTitle}><Layers3 size={17}/></button>
          : <button className="flood-map-expand" aria-pressed={expanded} onClick={() => setExpanded(!expanded)}
          aria-label={expanded ? t("Katman panelini göster", "Show layer panel") : t("Haritayı genişlet", "Expand map")}>{expanded ? <Minimize size={16}/> : <Expand size={16}/>}</button>}
        <FloodMap model={model} visible={visible} opacity={opacity / 100} events={events.data} selected={selected} onHit={select} onBounds={view}/>
        <div className="atlas-map-location"><MapPin size={16} aria-hidden="true"/><div><strong>Türkiye</strong><small>{t("Ulusal coğrafi kapsam", "National geographic scope")}</small></div></div>
      </div>
      {selection && !compact && <aside className="atlas-inspector" aria-label={t("Harita denetçisi", "Map inspector")}>
        <header className="atlas-panel-title"><h2>{t("Harita denetçisi", "Map inspector")}</h2>
          <button onClick={() => { select(undefined); document.querySelector<HTMLCanvasElement>(".atlas-stage canvas")?.focus(); }} aria-label={t("Denetçiyi kapat", "Close inspector")}><X size={16}/></button></header>
        {inspection}
      </aside>}
    </div>
    {compact && filterOpen && <AtlasSheet title={filterTitle} dismiss={() => showFilter(false)}>{filters}</AtlasSheet>}
    {compact && selection && <AtlasSheet title={inspectorTitle} dismiss={() => select(undefined)}>{inspection}</AtlasSheet>}
    <ReadState read={events} t={t}/>
    {Boolean(events.data?.features.length) && <details className="atlas-records">
      <summary>{t("Yüklenen kayıtlar", "Loaded records")}</summary>
      <ul>{events.data?.features.map((item) => <li key={String(item.id)}><button aria-pressed={selected === String(item.id)}
        onClick={() => select({ layer: "events", id: String(item.id), properties: item.properties })}>
        {valueText(item.properties.event_name ?? item.id, t)} · {valueText(item.properties.spatial_precision, t)}
      </button></li>)}</ul>
    </details>}
    {events.data && <div className="flood-pagination"><span>{t("Görünümde yüklenen tarihsel kayıt", "Historical records loaded in view")} · {loaded} / {valueText(events.data.metadata?.total, t)}</span>
      {Number(events.data.metadata?.total) > loaded && <Tag tone="limited">{t("Kısmi görünüm · yakınlaştırarak daraltın", "Partial view · zoom in to narrow")}</Tag>}</div>}
  </>;
}
