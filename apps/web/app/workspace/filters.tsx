import type { ReactNode } from "react";
import { Activity, Box, CloudSun, Flame, Grid3X3, Layers3, Scan, SlidersHorizontal } from "lucide-react";
import { layers, object, string, type Layer, type MapFeature, type Mode, type Preferences } from "./catalog";
import type { Filters } from "./data";
import { colors } from "./map-view";
import { layerName, stateName, type Translate } from "./strings";

export const icons = { reference: Scan, aoi: Box, grid: Grid3X3, "firms-historical": Flame, "firms-live": Flame,
  "weather-live": CloudSun, "weather-historical": CloudSun, usgs: Activity, availability: Grid3X3 };
const groups: Layer[][] = [["reference","aoi"], ["firms-historical","firms-live","weather-live","weather-historical","usgs"], ["grid","availability"]];
const allowed = (mode: Mode, layer: Layer) => !layer.includes("-") && layer !== "usgs" || mode === "map" ||
  (mode === "wildfire" && layer.startsWith("firms")) || (mode === "weather" && layer.startsWith("weather")) || (mode === "earthquake" && layer === "usgs");

export function SelectField({ label, value, values, onChange }: { label: string; value: string; values: [string,string][]; onChange: (value: string) => void }) {
  return <label className="filter-field"><span>{label}</span><select value={value} onChange={(e) => onChange(e.target.value)}>
    {values.map(([id,text]) => <option key={id} value={id}>{text}</option>)}
  </select></label>;
}

interface Props {
  t: Translate; mode: Mode; tab: string; setTab: (tab: string) => void; preferences: Preferences;
  change: (patch: Partial<Preferences>) => void; visible: (layer: Layer) => boolean;
  loaded: Record<Layer, number | null>; counts: Record<Layer, number | undefined>; state: (layer: Layer) => string;
  opacity: Partial<Record<Layer, number>>; setOpacity: (layer: Layer, value: number) => void; filters: Filters; setFilters: (patch: Partial<Filters>) => void;
  reset: () => void; options: MapFeature[]; seriesMode: "live" | "historical"; setSeriesMode: (mode: "live" | "historical") => void;
  viewportOnly: boolean; toggleViewport: () => void; setLayer: (layer: Layer, visible: boolean) => void;
  terrainGroup?: ReactNode;
}
export function LayerPanel({t, mode, tab, setTab, preferences, change, visible, loaded, counts, state, opacity, setOpacity, filters, setFilters, reset, options, seriesMode, setSeriesMode, viewportOnly, toggleViewport, setLayer, terrainGroup}: Props) {
  const all = t("Tümü","All");
  const actual = (key: string) => [...new Set(options.map((item) => string(object(item.properties.details)[key])).filter(Boolean))].sort().map((id): [string,string] => [id,id]);
  const names = [t("Temel katmanlar","Base layers"),t("Gözlem ve örnekler","Observations and samples"),t("Araştırma katmanları","Research layers")];
  return <>
    <div className="panel-heading"><Layers3 size={18}/><h2>{t("Katmanlar ve Filtreler","Layers and Filters")}</h2></div>
    <div className="panel-tabs">
      <button aria-pressed={tab === "layers"} onClick={() => setTab("layers")}><Layers3 size={16}/>{t("Katmanlar","Layers")}</button>
      <button aria-pressed={tab === "filters"} onClick={() => setTab("filters")}><SlidersHorizontal size={16}/>{t("Filtreler","Filters")}</button>
    </div>
    {tab === "layers" ? <>
      {groups.map((group,index) => <section className="layer-group" key={names[index]}><h3>{names[index]}</h3>
        {index === 0 && <label className="layer-row"><input type="checkbox" checked={preferences.basemap} onChange={(e) => change({ basemap:e.target.checked })}/><span className="basemap-swatch"/><span>{t("Vektör altlık","Vector basemap")}</span></label>}
        {group.filter((layer) => allowed(mode,layer)).map((layer) => {
          const Icon = icons[layer];
          const name = layerName(t, layer);
          const displayed = loaded[layer] ?? counts[layer];
          return <div key={layer} className="layer-item">
            <label className="layer-row"><input type="checkbox" checked={visible(layer)} onChange={(e) => setLayer(layer, e.target.checked)}/>
              <Icon size={17} style={{color: colors[layer]}}/><span>{name}</span>{displayed !== undefined && <output title={loaded[layer] === null ? t("Katalog sayısı","Catalogue count") : t("Haritaya yüklenen","Loaded on map")}>{displayed}</output>}
            </label>
            {visible(layer) && <div className="layer-detail">
              <input type="range" min="0" max="100" step="5" aria-label={`${name} · ${t("Opaklık","Opacity")}`} value={opacity[layer] ?? 100} onChange={(e) => setOpacity(layer, Number(e.target.value))}/>
              <span>{state(layer) || `${opacity[layer] ?? 100}%`}</span>
            </div>}
          </div>;
        })}
        {index === 2 && <SelectField label={t("Grid çözünürlüğü","Grid resolution")} value={String(preferences.resolution)} values={[["10000","10 km · Primary"],["5000","5 km · Sensitivity"]]} onChange={(value) => change({ resolution: value === "5000" ? 5000 : 10000 })}/>}
      </section>)}
      {terrainGroup}
    </> : <section className="layer-group filter-group">
      <h3>{t("Sorgu kapsamı","Query scope")}</h3>
      <label className="check-field"><input type="checkbox" checked={viewportOnly} onChange={toggleViewport}/>{t("Gözlemleri harita görünümüyle sınırla", "Limit observations to the map viewport")}</label>
      {(mode === "wildfire" || mode === "weather") && <SelectField label={t("Veri ürünü","Data product")} value={seriesMode} values={[["live",t("Canlı ürün","Live product")],["historical",t("Tarihsel","Historical")]]} onChange={(value) => setSeriesMode(value === "live" ? "live" : "historical")}/>}
      {(mode === "map" || mode === "wildfire" || mode === "earthquake") && <SelectField label={t("AOI üyeliği","AOI membership")} value={filters.membership}
        values={[["",all],["inside",t("AOI içinde","Inside AOI")],["outside",t("AOI dışında","Outside AOI")]]} onChange={(membership) => setFilters({ membership })}/>}
      {mode === "wildfire" && <>
        <SelectField label={t("VIIRS ürünü","VIIRS product")} value={filters.product} values={[["",all],...actual("product")]} onChange={(product) => setFilters({ product })}/>
        <SelectField label={t("Uydu","Satellite")} value={filters.satellite} values={[["",all],...actual("satellite")]} onChange={(satellite) => setFilters({ satellite })}/>
        <SelectField label={t("Güven sınıfı","Confidence class")} value={filters.confidence} values={[["",all],...["LOW","NOMINAL","HIGH"].map((id): [string,string] => [id,stateName(t,id)])]} onChange={(confidence) => setFilters({ confidence })}/>
      </>}
      {mode === "weather" && <>
        <SelectField label={t("Örnek konumu","Sample location")} value={filters.location} values={[["",all],...actual("location_id")]} onChange={(location) => setFilters({ location, run:"" })}/>
        <SelectField label={t("Çalıştırma veya edinim","Run or acquisition")} value={filters.run} values={[["",all],...options.filter((item) => !filters.location || object(item.properties.details).location_id === filters.location).map((item): [string,string] => [item.id, string(object(item.properties.details).plan_id) || item.id])]} onChange={(run) => setFilters({ run })}/>
      </>}
      {mode === "earthquake" && <>
        <p className="muted">{t("Sağlayıcı","Provider")} · USGS</p>
        <label className="filter-field"><span>{t("En az büyüklük","Minimum magnitude")}</span><input type="number" min="-2" max="12" step="0.1" value={filters.magnitude} onChange={(e) => setFilters({ magnitude:e.target.value })}/></label>
        <label className="filter-field"><span>{t("Büyüklük türü","Magnitude type")}</span><input value={filters.magnitudeType} placeholder="mww" maxLength={12} onChange={(e) => setFilters({ magnitudeType:e.target.value.trim().toLowerCase() })}/></label>
      </>}
      <p className="muted">{t("UTC tarih aralığını alt zaman çubuğundan uygulayın.","Apply the UTC date range in the bottom time control.")}</p>
      <button className="wide-button" onClick={reset}>{t("Filtreleri sıfırla","Reset filters")}</button>
    </section>}
  </>;
}

export const hiddenCounts = Object.fromEntries(layers.map((layer) => [layer,null])) as Record<Layer, null>;
