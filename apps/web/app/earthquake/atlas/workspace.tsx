"use client";

import { Activity, Crosshair, Database, Expand, Filter, FlaskConical, Focus, Layers3, LockKeyhole, MapPin, Minus, Mountain, Navigation, Plus, RefreshCw, X } from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState, useSyncExternalStore, type ReactNode } from "react";
import { z } from "zod";
import type { FeatureCollection } from "geojson";
import { atlasDensity, atlasHistogram, granularities, eventQuery, faultDatasets, faultMap, type AtlasEvent, type AtlasFaults } from "../../../lib/earthquake-atlas";
import { selectSnapshot } from "../../../lib/earthquake";
import type { Bounds, MapActions, MapTerrainProps } from "../../workspace/map-view";
import { count, time, type Translate } from "../../workspace/strings";
import { CopernicusAttribution, type TerrainDisplayManifest } from "../../workspace/terrain";
import { Tag } from "../panels";
import { researchHref, ResearchHeader, ResearchRail, useResearchView } from "../research-nav";
import { regionName, snapshotName } from "../strings";
import { useOverview } from "../use-overview";
import { AtlasMap, atlasColors, densityStops, type AtlasMode, type AtlasSelection } from "./atlas-map";
import { Inspector } from "./inspector";
import { Timeline } from "./timeline";
import { useAtlasEvents, useAtlasRead } from "./use-atlas";

const mobileQuery = "(max-width: 1020px)";
const reducedQuery = "(prefers-reduced-motion: reduce)";
const fromMedia = (query: string) => ({
  subscribe: (callback: () => void) => {
    const media = window.matchMedia(query);
    media.addEventListener("change", callback);
    return () => media.removeEventListener("change", callback);
  },
  snapshot: () => window.matchMedia(query).matches,
});
const mobileMedia = fromMedia(mobileQuery);
const reducedMedia = fromMedia(reducedQuery);
const notMatched = () => false;
const terrainManifest = z.object({
  status: z.enum(["DISPLAY_READY", "ASSET_MISSING", "NOT_GENERATED"]),
  bounds_wgs84: z.tuple([z.number(), z.number(), z.number(), z.number()]).optional(),
  min_zoom: z.number().int().optional(), max_zoom: z.number().int().optional(),
  attribution: z.string().optional(),
}).refine((entry) => entry.status !== "DISPLAY_READY" || !!entry.bounds_wgs84);
const layerDefaults = { events: true, faults: true, aoi: true, clusters: true };
const initialFilters = { start: "", end: "", min: "", max: "", minDepth: "", maxDepth: "", provider: "", providerScope: "", magnitudeType: "", quality: "", known: "", viewport: false };
type Filters = typeof initialFilters;
const noEvents: AtlasEvent[] = [];
const noFaults: AtlasFaults["features"] = [];
const modes: AtlasMode[] = ["magnitude", "depth", "time", "provider"];
function modeName(t: Translate, mode: AtlasMode) {
  return { magnitude: t("Büyüklük", "Magnitude"), depth: t("Derinlik", "Depth"),
    time: t("Oluşum zamanı", "Origin time"), provider: t("Öncelikli kaynak", "Preferred source") }[mode];
}

const inBounds = ({ latitude, longitude }: AtlasEvent, extent: Bounds) =>
  longitude >= extent[0] && longitude <= extent[2] && latitude >= extent[1] && latitude <= extent[3];
const intersects = (a: Bounds, b: Bounds) => a[0] <= b[2] && a[2] >= b[0] && a[1] <= b[3] && a[3] >= b[1];
const dateIso = (value: string, days = 0) => {
  const milliseconds = Date.parse(value + "T00:00:00Z");
  return Number.isFinite(milliseconds) ? new Date(milliseconds + days * 86_400_000).toISOString() : undefined;
};
const noop = () => {};

function Sheet({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const element = dialog.current;
    if (element && !element.open) element.showModal();
    return () => { if (element?.open) element.close(); };
  }, []);
  return <dialog className="atlas-sheet" ref={dialog} aria-label={title}
    onCancel={(event) => { event.preventDefault(); onClose(); }}>{children}</dialog>;
}

export function EarthquakeAtlas() {
  const view = useResearchView();
  const { t, dark, locale, preferences, requested, pickSnapshot } = view;
  const mobile = useSyncExternalStore(mobileMedia.subscribe, mobileMedia.snapshot, notMatched);
  const systemReduced = useSyncExternalStore(reducedMedia.subscribe, reducedMedia.snapshot, notMatched);
  const reduced = preferences.reduce || systemReduced;
  const { remote, retry: reloadMeta } = useOverview();
  const overview = "data" in remote ? remote.data : undefined;
  const snapshot = useMemo(() => overview ? selectSnapshot(overview, requested) : undefined, [overview, requested]);
  const area = snapshot?.area;
  const bounds = useMemo<Bounds | undefined>(() => area ? [area.west, area.south, area.east, area.north] : undefined, [area]);
  const [filters, setFilters] = useState(initialFilters);
  const [layers, setLayers] = useState(layerDefaults);
  const [opacity, setOpacity] = useState(90);
  const [mode, setMode] = useState<AtlasMode>("depth");
  const [mapStatus, setMapStatus] = useState<"loading" | "ready" | "fallback" | "unavailable">("loading");
  const vector = preferences.basemap;
  const [mapRevision, setMapRevision] = useState(0);
  const [apiRevision, setApiRevision] = useState(0);
  const [display, setDisplay] = useState<"events" | "density" | "tiles">("events");
  const [cellSize, setCellSize] = useState("0.25");
  const [granularity, setGranularity] = useState<(typeof granularities)[number]>("month");
  const [camera, setCamera] = useState<{ extent: Bounds; zoom: number }>();
  const [selection, setSelection] = useState<{ scope: string; feature: AtlasSelection }>();
  const [inspectorOpen, setInspectorOpen] = useState(false);
  const [filterSheet, setFilterSheet] = useState(false);
  const [expanded, setExpanded] = useState(false);
  const [timeline, setTimeline] = useState<{ scope: string; cursor: number }>();
  const [cluster, setCluster] = useState<number>();
  const [tileCount, setTileCount] = useState<{ url: string; count: number }>();
  const [showCount, setShowCount] = useState(12);
  const [mode3d, setMode3d] = useState(false);
  const mapActions = useRef<MapActions>(null);
  const returnFocus = useRef<HTMLElement | null>(null);
  const filterTrigger = useRef<HTMLButtonElement>(null);
  const activeFilterCount = Object.values(filters).filter(Boolean).length;

  const params = new URLSearchParams();
  if (snapshot?.label && snapshot.run) {
    params.set("snapshot_label", snapshot.label);
    params.set("run_id", snapshot.run.id);
    const supplied = { start: dateIso(filters.start), end: dateIso(filters.end, 1),
      min_magnitude: filters.min, max_magnitude: filters.max, reconciliation_status: filters.quality,
      magnitude_type: filters.magnitudeType.trim(), min_depth_km: filters.minDepth, max_depth_km: filters.maxDepth,
      unknown_depth: filters.known, provider: filters.provider, provider_scope: filters.provider ? filters.providerScope || "preferred" : "",
      bbox: filters.viewport && camera ? camera.extent.map((value, i) =>
        Math.min(i % 2 ? 90 : 180, Math.max(i % 2 ? -90 : -180, value)).toFixed(6)).join(",") : "", };
    for (const [key, value] of Object.entries(supplied)) if (value) params.set(key, value);
  }
  const invalid = params.size > 0 && !eventQuery.safeParse({ ...Object.fromEntries(params), offset: "0" }).success;
  const query = invalid ? "" : params.toString();
  const histogram = useAtlasRead(query ? `histogram?${query}&granularity=${granularity}` : "", atlasHistogram, apiRevision, 300);
  const density = useAtlasRead(query && display === "density" ? `density?${query}&cell_size_deg=${cellSize}` : "", atlasDensity, apiRevision, 300);
  const densityGeo = useMemo<FeatureCollection | undefined>(() => density.data && ({
    type: "FeatureCollection",
    features: density.data.cells.map(({ cell_lon_min: west, cell_lat_min: south, cell_lon_max: east, cell_lat_max: north, event_count }) => ({
      type: "Feature", geometry: { type: "Polygon", coordinates: [[[west,south],[east,south],[east,north],[west,north],[west,south]]] },
      properties: { count: event_count },
    })),
  }), [density.data]);
  const scope = `${snapshot?.label ?? ""}|${query}`;
  const selectionScope = `${snapshot?.label ?? ""}|${JSON.stringify(filters)}`;
  const cursor = timeline?.scope === scope ? timeline.cursor : null;
  const setCursor = useCallback((value: number | null) =>
    setTimeline(value === null ? undefined : { scope, cursor: value }), [scope]);
  const currentSelection = selection?.scope === selectionScope ? selection.feature : undefined;
  const events = useAtlasEvents(query, apiRevision);
  const datasets = useAtlasRead("fault-datasets", faultDatasets, apiRevision, 0);
  const dataset = datasets.data?.items.find((candidate) => candidate.license_spdx === "CC-BY-SA-4.0");
  const faultParams = bounds && dataset ? new URLSearchParams({
    dataset_id: dataset.id, west: String(bounds[0]), south: String(bounds[1]), east: String(bounds[2]), north: String(bounds[3]),
  }) : undefined;
  const faults = useAtlasRead(faultParams ? `faults?${faultParams}` : "", faultMap, apiRevision, 120);
  const terrainState = useAtlasRead("/api/research/terrain/display/manifest", terrainManifest, apiRevision);
  const localManifest: TerrainDisplayManifest | undefined = terrainState.data;
  const terrainReady = !!(localManifest?.status === "DISPLAY_READY" && localManifest.bounds_wgs84 &&
    bounds && intersects(bounds, localManifest.bounds_wgs84));
  const terrain: MapTerrainProps = useMemo(() => ({ mode3d: terrainReady && mode3d, exaggeration: 1,
    manifest: terrainReady ? localManifest : undefined, visibility: { elevation: false, slope: false,
      aspect: false, hillshade: false, contours: false }, opacity: { elevation: 0, slope: 0,
      aspect: 0, hillshade: 0, contours: 0 }, tool: "none", samplePoint: null,
    profileStart: null, profileEnd: null, profileCursorPoint: null, onPick: noop }),
  [terrainReady, mode3d, localManifest]);

  const localEvents = events.items ?? noEvents;
  const displayed = useMemo(() => cursor === null ? localEvents :
    localEvents.filter((event) => Date.parse(event.origin_time) < cursor), [localEvents, cursor]);
  const activeDisplay = cursor === null ? display : "events";
  const pointDisplay = layers.events && activeDisplay === "events";
  const visibleCount = pointDisplay ? displayed.filter((event) => !camera || inBounds(event, camera.extent)).length : 0;
  const vectorTiles = layers.events && activeDisplay === "tiles" && query && !params.has("bbox")
    ? `${window.location.origin}/api/earthquake/atlas/tiles/{z}/{x}/{y}.mvt?${query}` : undefined;
  const updateTileCount = useCallback((count: number) => {
    if (vectorTiles) setTileCount({ url: vectorTiles, count });
  }, [vectorTiles]);
  const segments = faults.data?.features ?? noFaults;
  const onCamera = useCallback((_point: [number, number], zoom: number, _bearing: number, extent: Bounds) => setCamera({ extent, zoom }), []);
  const pick = (feature: AtlasSelection) => {
    const active = document.activeElement;
    if (!inspectorOpen && active instanceof HTMLElement) returnFocus.current = active;
    setCluster(undefined);
    setSelection({ scope: selectionScope, feature });
    setInspectorOpen(true);
  };
  const close = () => { setInspectorOpen(false); window.requestAnimationFrame(() => returnFocus.current?.focus()); };
  const closeFilters = () => {
    setFilterSheet(false);
    window.requestAnimationFrame(() => filterTrigger.current?.focus());
  };
  const resetInteraction = () => { setSelection(undefined); setInspectorOpen(false); setCluster(undefined); setCursor(null); setShowCount(12); };
  const updateFilter = <K extends keyof Filters,>(key: K, value: Filters[K]) => {
    setFilters((previous) => ({ ...previous, [key]: value }));
    resetInteraction();
  };
  const reset = () => { setFilters(initialFilters); resetInteraction(); };
  const focusSelection = () => {
    if (currentSelection?.kind === "event") {
      mapActions.current?.fly([currentSelection.event.longitude, currentSelection.event.latitude]);
    } else if (currentSelection?.kind === "fault") {
      const feature = segments.find((item) => item.id === currentSelection.id);
      if (feature) {
        const vertices = feature.geometry.type === "LineString" ? feature.geometry.coordinates : feature.geometry.coordinates[0];
        const middle = vertices?.[Math.floor(vertices.length / 2)];
        if (middle) mapActions.current?.fly(middle);
      }
    }
    if (mobile) close();
  };
  useEffect(() => {
    const reconnect = () => setApiRevision((value) => value + 1);
    window.addEventListener("online", reconnect);
    return () => window.removeEventListener("online", reconnect);
  }, []);

  const filtersTitle = t("Katmanlar ve filtreler", "Layers and filters");
  const layerLabels = { events: t("Kanonik olaylar", "Canonical events"), faults: t("Aktif fay izleri", "Active fault traces"),
    aoi: t("Araştırma sınır kutusu", "Research bounding box"), clusters: t("Görsel nokta kümeleri", "Display clusters") };
  const numericFilter = (name: "min" | "max" | "minDepth" | "maxDepth", label: string) =>
    <label><span>{label}</span><input type="number" inputMode="decimal" step="0.1" value={filters[name]} onChange={(event) => updateFilter(name, event.target.value)}/></label>;
  const filterPanel = <div className="atlas-filter-panel">
    <div className="atlas-panel-title"><h2><Layers3 size={17} aria-hidden="true"/>{filtersTitle}</h2>
      {activeFilterCount > 0 && <Tag tone="research">{count(locale, activeFilterCount)}</Tag>}
      {mobile && <button onClick={closeFilters} aria-label={t("Filtreleri kapat", "Close filters")}><X size={16}/></button>}</div>
    <div className="atlas-filter-body">
      <fieldset><legend>{t("Araştırma katmanları", "Research layers")}</legend>
        {(Object.keys(layers) as (keyof typeof layers)[]).map((id) => <label className="atlas-checkbox" key={id}>
          <input type="checkbox" checked={layers[id]} onChange={(event) => setLayers({ ...layers, [id]: event.target.checked })}/>{layerLabels[id]}
        </label>)}
        <label><span>{t("Katman opaklığı", "Layer opacity")} · {opacity}%</span><input type="range" min="20" max="100" value={opacity} onChange={(event) => setOpacity(Number(event.target.value))}/></label>
        <label><span>{t("Renklendir", "Colour by")}</span><select value={mode} onChange={(event) => setMode(event.target.value as AtlasMode)}>{modes.map((option) => <option key={option} value={option}>{modeName(t, option)}</option>)}</select></label>
      </fieldset>
      <fieldset><legend>{t("Katalog sorgusu", "Catalogue query")} · API</legend>
        <div className="atlas-fields">
          <label><span>{t("Başlangıç · UTC", "From · UTC")}</span><input type="date" value={filters.start} onChange={(event) => updateFilter("start", event.target.value)}/></label>
          <label><span>{t("Bitiş · UTC", "Through · UTC")}</span><input type="date" value={filters.end} onChange={(event) => updateFilter("end", event.target.value)}/></label>
          {numericFilter("min", t("Min. büyüklük", "Min magnitude"))}{numericFilter("max", t("Maks. büyüklük", "Max magnitude"))}
        </div>
        <label><span>{t("Uzlaştırma", "Reconciliation")}</span><select value={filters.quality} onChange={(event) => updateFilter("quality", event.target.value)}>
          <option value="">{t("Tümü", "All")}</option><option value="SINGLE_SOURCE">{t("Tek kaynak", "Single source")}</option>
          <option value="CONFIRMED_MULTI_SOURCE">{t("Doğrulanmış çok kaynak", "Confirmed multi-source")}</option>
        </select></label>
      </fieldset>
      <fieldset><legend>{t("Kaynak ve derinlik", "Source and depth")}</legend>
        <div className="atlas-fields">{numericFilter("minDepth", t("Min. derinlik · km", "Min depth · km"))}{numericFilter("maxDepth", t("Maks. derinlik · km", "Max depth · km"))}</div>
        <label><span>{t("Sağlayıcı", "Provider")}</span><select value={filters.provider} onChange={(event) => updateFilter("provider", event.target.value)}>
          <option value="">{t("Tümü", "All")}</option>{["usgs", "emsc", "isc"].map((source) => <option key={source} value={source}>{source.toUpperCase()}</option>)}
        </select></label>
        <label><span>{t("Derinlik kaydı", "Depth record")}</span><select value={filters.known} onChange={(event) => updateFilter("known", event.target.value)}>
          <option value="">{t("Tümü", "All")}</option><option value="exclude">{t("Yalnız bilinen", "Known only")}</option><option value="only">{t("Yalnız bilinmeyen", "Unknown only")}</option>
        </select></label>
        {filters.provider && <label><span>{t("Sağlayıcı kapsamı", "Provider scope")}</span><select value={filters.providerScope || "preferred"} onChange={(event) => updateFilter("providerScope", event.target.value)}>
          <option value="preferred">{t("Öncelikli", "Preferred")}</option><option value="any_contributing">{t("Tüm katkılar", "Any contributor")}</option>
        </select></label>}
        <label><span>{t("Büyüklük türü", "Magnitude type")}</span><input maxLength={32} placeholder="ML, Mw, mb" value={filters.magnitudeType} onChange={(event) => updateFilter("magnitudeType", event.target.value)}/></label>
        <label className="atlas-checkbox"><input type="checkbox" checked={filters.viewport} onChange={(event) => updateFilter("viewport", event.target.checked)}/>{t("Yalnızca harita görüş alanı", "Map viewport only")}</label>
      </fieldset>
      <button className="atlas-reset" onClick={reset}><RefreshCw size={14}/>{t("Filtreleri temizle", "Clear filters")}</button>
    </div>
  </div>;

  const selectionPanel = currentSelection && inspectorOpen ?
    <Inspector key={currentSelection.kind === "fault" ? currentSelection.id : currentSelection.event.canonical_event_id}
      selection={currentSelection} close={close} clear={() => { setSelection(undefined); close(); }} focus={focusSelection} t={t} locale={locale}
      canFocus={currentSelection.kind === "event" || segments.some((segment) => segment.id === currentSelection.id)}
      onFault={(id) => pick({ kind: "fault", id })}/> : null;
  const selectedArea = area ? regionName(t, area.key, area.name) : "—";
  return <div className="eq eq-atlas" data-theme={dark ? "dark" : "light"} data-reduced={reduced} lang={locale}>
    <ResearchHeader model={view} target="atlas" snapshot={snapshot?.label}/>
    <div className="eq-shell atlas-shell" data-expanded={expanded}>
      <ResearchRail model={view} page="atlas" snapshot={snapshot?.label}/>
      <main className="atlas-main" id="atlas" tabIndex={-1}>
        <div className="atlas-heading">
          <div><h1>{t("Deprem Atlası", "Earthquake Atlas")}</h1>
            <p><Tag tone="research"><FlaskConical size={13}/>{t("Tarihsel araştırma", "Historical research")}</Tag><span>{selectedArea}</span></p></div>
          <div className="atlas-heading-actions">
            {snapshot?.labels.length ? <label><span>{t("Katalog snapshot’ı", "Catalogue snapshot")}</span>
              <select value={snapshot.label} onChange={(event) => { reset(); pickSnapshot(event.target.value); }}>
                {snapshot.labels.map((label) => <option key={label} value={label}>{snapshotName(t, label)}</option>)}
              </select></label> : null}
            <button onClick={() => setExpanded(!expanded)} aria-pressed={expanded} title={t("Haritayı genişlet", "Expand map")} aria-label={t("Haritayı genişlet", "Expand map")}><Expand size={19}/></button>
          </div>
        </div>
        <div className="atlas-body" data-inspector={!!selectionPanel && !mobile} data-expanded={expanded}>
          {!mobile && !expanded && <aside className="atlas-filter">{filterPanel}</aside>}
          <section className="atlas-stage" data-map-state={mapStatus} aria-label={t("Deprem haritası", "Earthquake map")}>
            <AtlasMap bounds={bounds} cameraBounds={terrain.mode3d ? localManifest?.bounds_wgs84 : undefined}
              fitKey={`${snapshot?.label ?? ""}:${terrain.mode3d}`} events={displayed} faults={faults.data}
              displayAoi={layers.aoi} displayEvents={pointDisplay} density={layers.events && activeDisplay === "density" ? densityGeo : undefined} vectorTiles={vectorTiles} displayFaults={layers.faults} clustered={layers.clusters}
              opacity={opacity / 100} mode={mode} selection={currentSelection} dark={dark} vector={vector} reduced={reduced}
              retry={mapRevision} actions={mapActions} terrain={terrain} onCamera={onCamera} onSelection={pick} onCluster={setCluster} onStatus={setMapStatus}
              onTileCount={updateTileCount}/>
            <div className="atlas-map-controls">
              <button onClick={() => mapActions.current?.zoom(1)} aria-label={t("Yakınlaştır", "Zoom in")} title={t("Yakınlaştır", "Zoom in")}><Plus size={17}/></button>
              <button onClick={() => mapActions.current?.zoom(-1)} aria-label={t("Uzaklaştır", "Zoom out")} title={t("Uzaklaştır", "Zoom out")}><Minus size={17}/></button>
              <button onClick={() => mapActions.current?.fit()} aria-label={t("Araştırma alanına sığdır", "Fit research area")} title={t("Araştırma alanına sığdır", "Fit research area")}><Focus size={17}/></button>
              <button onClick={() => mapActions.current?.north()} aria-label={t("Kuzeye döndür", "Reset north")} title={t("Kuzeye döndür", "Reset north")}><Navigation size={17}/></button>
              <button onClick={() => setMode3d(!mode3d)} disabled={!terrainReady} aria-pressed={terrainReady && mode3d}
                aria-label={t("3B arazi", "3D terrain")} title={terrainReady ? t("3B arazi", "3D terrain") : t("Yerel arazi varlığı yok", "Local terrain asset unavailable")}><Mountain size={17}/></button>
              <button onClick={() => view.setPreferences({ basemap: !vector })} aria-pressed={vector} aria-label={t("Vektör altlık", "Vector basemap")} title={t("Vektör altlık", "Vector basemap")}><Layers3 size={17}/></button>
              {(mobile || expanded) && <button ref={filterTrigger} onClick={() => mobile ? setFilterSheet(true) : setExpanded(false)}
                aria-label={filtersTitle} title={filtersTitle}><Filter size={17}/>{activeFilterCount || null}</button>}
              {currentSelection && <button onClick={() => setInspectorOpen(!inspectorOpen)} aria-pressed={inspectorOpen}
                aria-label={t("İnceleyici", "Inspector")} title={t("İnceleyici", "Inspector")}><Crosshair size={17}/></button>}
            </div>
            <div className="atlas-map-location"><MapPin size={15}/><div><strong>{selectedArea}</strong><small>{t("Araştırma AOI", "Research AOI")}{camera ? ` · z${count(locale, camera.zoom, 1)}` : ""}</small>
              <small>{terrainState.loading ? t("Arazi sorgulanıyor", "Checking terrain") : terrainReady ?
                mode3d ? t("3B arazi · Muğla pilotu", "3D terrain · Muğla pilot") : t("2B harita", "2D map") :
                terrainState.error ? t("Arazi servisi kullanılamıyor", "Terrain service unavailable") : t("2B · Yerel arazi yok", "2D · No local terrain")}</small></div></div>
            <div className="atlas-map-status" aria-live="polite">
              {remote.state === "loading" || events.loading ? t("Katalog yükleniyor…", "Loading catalogue…") : null}
              {mapStatus === "loading" && t("Vektör altlık yükleniyor…", "Loading vector basemap…")}
              {invalid && t("Tarih veya büyüklük aralığını kontrol edin.", "Check the date or magnitude range.")}
              {(remote.state === "error" || events.error) && <>
                <span>{remote.state === "error" && remote.reason === "offline" ? t("Tarayıcı çevrimdışı.", "The browser is offline.") : t("Katalog verisi alınamadı.", "Catalogue data is unavailable.")}</span>
                <button onClick={() => { reloadMeta(); events.retry(); setApiRevision((value) => value + 1); }}>{t("Yeniden dene", "Retry")}</button></>}
              {!events.loading && events.items && !displayed.length && t("Bu kapsamda gösterilecek olay bulunamadı.", "No events match this view.")}
              {mapStatus === "unavailable" && t("Harita görüntüleme kullanılamıyor. Olay listesini kullanın.", "Map rendering is unavailable. Use the event list.")}
              {mapStatus === "fallback" && <><span>{t("Nötr altlık", "Neutral basemap")}</span>{vector && <button onClick={() => setMapRevision(mapRevision + 1)}>{t("Altlığı yeniden yükle", "Reload basemap")}</button>}</>}
              {faults.error && t("Fay geometrisi alınamadı.", "Fault geometry is unavailable.")}
              {cluster !== undefined && <span>{count(locale, cluster)} {t("olay · görsel küme", "events · display cluster")}</span>}
              {terrainReady && mode3d && <span>{t("Muğla DSM · episantrlar yüzeye izdüşürülür · deniz tabanı verisi yok",
                "Muğla DSM · epicentres projected to the surface · bathymetry unavailable")}</span>}
            </div>
            {activeDisplay === "events" && <MapLegend mode={mode} dark={dark} layers={layers} t={t}/>}
            {activeDisplay === "density" && density.data && <div className="atlas-legend">
              <strong>{t("Olay / hücre", "Events / cell")}</strong>
              {densityStops.map(([value, color], index) => <span key={value}><i style={{ background: color }}/>
                {index ? count(locale,value) : "1"}{index < densityStops.length - 1 ? `–${count(locale,densityStops[index + 1][0] - 1)}` : "+"}
              </span>)}
            </div>}
            <div className="atlas-attribution">
              {mapStatus === "ready" && <><a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">© OpenStreetMap</a><span> · </span>
                <a href="https://openfreemap.org/" target="_blank" rel="noreferrer">OpenFreeMap</a><span> · </span><a href="https://openmaptiles.org/" target="_blank" rel="noreferrer">© OpenMapTiles</a></>}
              {layers.faults && faults.data && <><span> · </span><a href="https://doi.org/10.1177/8755293020944182" target="_blank" rel="noreferrer">GEM GAF-DB · {faults.data.metadata.license_spdx}</a></>}
              {terrainReady && mode3d && <CopernicusAttribution t={t} attribution={localManifest?.attribution}/>}
            </div>
          </section>
          {selectionPanel && !mobile && <aside className="atlas-inspector">{selectionPanel}</aside>}
        </div>
        <div className="atlas-scope" aria-live="polite">
          <span><Database size={14}/>{t("Katalog üyeliği", "Catalogue membership")} <b>{snapshot?.run ? count(locale, snapshot.run.canonical_event_count) : "—"}</b></span>
          <span>{t("Yüklenen", "Loaded")} <b data-testid="atlas-loaded">{events.items ? count(locale, events.items.length) : "—"}</b></span>
          <span>{t("Harita görüşündeki yüklü olaylar", "Loaded events in viewport")} <b>{pointDisplay && events.items ? count(locale, visibleCount) : "—"}</b></span>
          {vectorTiles && tileCount?.url === vectorTiles && <span>{t("Karolardan çizilen benzersiz olay", "Unique tile events drawn")} <b>{count(locale,tileCount.count)}</b></span>}
          <span>{t("Yüklenen sayfa", "Pages loaded")} <b>{events.pageCount ?? "—"}</b></span>
          <span>{t("API eşleşme toplamı", "API matching total")} <b>{events.total == null ? "—" : count(locale, events.total)}</b></span>
          {events.partial && <Tag tone="limited">{t("Kısmi katalog", "Partial catalogue")}</Tag>}
          {events.pageLimit && <span>{t("Tarayıcı sınırı · sorguyu daralt", "Browser limit · refine query")}</span>}
          {events.canLoadMore && <button onClick={events.more}>{t("Sonraki 100 olayı yükle", "Load next 100 events")}</button>}
        </div>
        <div className="atlas-scope">
          <label><span id="atlas-display-label">{t("Harita katmanı", "Map layer")}</span> <select aria-labelledby="atlas-display-label" value={display} onChange={(e) => { setDisplay(e.target.value as typeof display); setCursor(null); }}>
            <option value="events">{t("Yüklü katalog olayları", "Loaded catalogue events")}</option>
            <option value="density">{t("Katalog yoğunluğu", "Catalogue density")}</option>
            <option value="tiles" disabled={filters.viewport}>{t("Yerel vektör karoları", "Local vector tiles")}</option>
          </select></label>
          {display === "density" && <label>{t("Hücre boyutu", "Cell size")} <select value={cellSize} onChange={(e) => setCellSize(e.target.value)}>
            {["0.05", "0.1", "0.25", "0.5", "1"].map((size) => <option key={size} value={size}>{size}°</option>)}
          </select></label>}
          {activeDisplay === "density" && density.data && <span>
            {count(locale, density.data.returned_cell_count)} {t("hücre", "cells")} · {density.data.cell_size_deg}° · {t("olay/hücre", "events/cell")} · {snapshot?.label} · {density.data.reconciled ? t("Uzlaştırıldı", "Reconciled") : t("Kısmi", "Partial")}
          </span>}
          {activeDisplay === "density" && <span>{t("Katalog yoğunluğu sismik tehlike ürünü değildir.", "Catalogue density is a display aggregation, separate from seismic hazard.")}</span>}
          {activeDisplay === "density" && density.error && <span role="status">{t("Yoğunluk alınamadı.", "Density unavailable.")}</span>}
          {activeDisplay === "tiles" && <span>{filters.viewport ? t("Vektör karoları için görüş alanı filtresini kaldırın.", "Clear the viewport filter to display vector tiles.") :
            t("Karo başına 500/1500/3000 olay üst sınırı · z4–14", "Per-tile caps of 500/1500/3000 events · z4–14")}</span>}
          {cursor !== null && <span>{t("Oynatma, haritadaki yüklü olayları zamanla süzer.", "Playback filters the loaded map events by time.")}</span>}
        </div>
        <Timeline key={scope} histogram={histogram.data} error={histogram.error} granularity={granularity} onGranularity={setGranularity}
          cursor={cursor} onCursor={setCursor} reduced={reduced} t={t} locale={locale}/>
        {events.items && <details className="atlas-records"><summary>{t("Uygulanan filtreler", "Applied filters")}</summary>
          <p>{[...params.entries()].filter(([key]) => key !== "run_id").map(([key, value]) => `${key}: ${value}`).join(" · ")}</p>
        </details>}
        <div className="atlas-lower">
          <details className="atlas-records"><summary><Activity size={16}/>{t("Olay listesi", "Event list")} · {count(locale, displayed.length)}</summary>
            <ul>{displayed.slice(0, showCount).map((event) => <li key={event.canonical_event_id}>
              <button aria-pressed={currentSelection?.kind === "event" && currentSelection.event.canonical_event_id === event.canonical_event_id}
                onClick={() => { pick({ kind: "event", event }); if (!filters.viewport) mapActions.current?.fly([event.longitude, event.latitude]); }}>
                <b>{event.magnitude === null ? "—" : `${event.magnitude_type ?? "M"} ${count(locale, event.magnitude, 2)}`}</b>
                <span>{time(locale, event.origin_time)} UTC</span><span>{event.depth_km === null ? "—" : `${count(locale, event.depth_km, 1)} km`}</span>
              </button></li>)}</ul>
            {showCount < displayed.length && <button onClick={() => setShowCount(showCount + 20)}>{t("Daha fazla olay göster", "Show more events")}</button>}
          </details>
          <details className="atlas-records"><summary><Layers3 size={16}/>{t("Fay segmentleri", "Fault segments")} · {count(locale, segments.length)}</summary>
            <small>{dataset?.dataset_version ?? "—"} · {dataset?.license_spdx ?? "—"}{faults.data?.metadata.truncated && ` · ${t("Kısmi", "Partial")}`}</small>
            <ul>{segments.slice(0, showCount).map((feature) => <li key={feature.id}><button
              aria-pressed={currentSelection?.kind === "fault" && currentSelection.id === feature.id}
              onClick={() => pick({ kind: "fault", id: feature.id })}>
              <b>{feature.properties.fault_name ?? feature.properties.catalog_id}</b><span>{feature.properties.geodesic_length_km === null ? "—" : `${count(locale, feature.properties.geodesic_length_km, 1)} km`}</span>
            </button></li>)}</ul>
            {showCount < segments.length && <button onClick={() => setShowCount(showCount + 20)}>{t("Daha fazla segment göster", "Show more segments")}</button>}
          </details>
          <details className="atlas-records"><summary><LockKeyhole size={16}/>{t("Bilimsel sınırlar ve veri kökeni", "Scientific boundaries and provenance")}</summary>
            <p>{t("Arşiv kesimi", "Archive cutoff")} · {snapshot?.cutoff ? `${time(locale, snapshot.cutoff)} UTC` : "—"}</p>
            <p>{t("Resmî afet uyarısı ve operasyonel erken uyarı kapalı. Operasyonel zaman uygunluğu doğrulanmamıştır.", "Official alerting and early warning are disabled. Operational temporal eligibility is unverified.")}</p>
            <code>official_warning=false · official_early_warning=false · as_of_eligible=false</code>
            <ul>{overview?.capabilities.mandatory_disclaimers[locale].map((message) => <li key={message}>{message}</li>)}</ul>
            <p>{t("Yüklenen olay kümeleri yalnızca görüntüleme içindir. Büyüklük ve olay yoğunluğu risk olasılığı belirtmez.", "Loaded display clusters are for visual grouping. Magnitude and event density do not express risk probability.")}</p>
            <p>{t("ISC katkılı kayıtlar yerel araştırma kapsamındadır.", "ISC-derived records are restricted to local research.")} <code>PUBLIC_SERVING_FAIL_CLOSED_REQUIRED</code></p>
            <p>{terrainReady ? t("Arazi yüksekliği ile olay derinliği ayrı ölçümlerdir.", "Terrain elevation and event depth are distinct measurements.") :
              terrainState.loading ? t("Arazi durumu sorgulanıyor.", "Checking terrain availability.") : t("Bu oturumda AOI ile kesişen yayınlanabilir yerel arazi varlığı yok.", "No publishable local terrain asset intersects the AOI in this session.")}</p>
            <a className="eq-text-link" href={researchHref("overview", snapshot?.label, "#sources")}>{t("Kaynak sicili", "Source registry")}</a>
          </details>
        </div>
      </main>
    </div>
    <footer className="eq-footer"><span><LockKeyhole size={14}/>{t("İzole yerel araştırma", "Isolated local research")}</span>
      <span>{snapshot?.label ?? "—"}</span><span>{t("Otomatik toplama kapalı", "Automatic collection off")}</span></footer>
    {mobile && filterSheet && <Sheet title={filtersTitle} onClose={closeFilters}>{filterPanel}</Sheet>}
    {mobile && selectionPanel && <Sheet title={t("Bilimsel inceleyici", "Scientific inspector")} onClose={close}>{selectionPanel}</Sheet>}
  </div>;
}

function MapLegend({ mode, dark, layers, t }: { mode: AtlasMode; dark: boolean; layers: typeof layerDefaults; t: Translate }) {
  const colors = dark ? atlasColors.dark : atlasColors.light;
  const values: [string, string][] = mode === "depth" ? [[colors.shallow, "<10 km"], [colors.middle, "10–<35 km"], [colors.deep, "≥35 km"], [colors.unknown, t("Bilinmiyor", "Unknown")]]
    : mode === "time" ? [[colors.old, t("Daha eski", "Earlier")], [colors.recent, t("Daha yeni", "Later")]]
    : mode === "provider" ? [[colors.usgs, "USGS"], [colors.emsc, "EMSC"], [colors.isc, "ISC"], [colors.unknown, t("Diğer", "Other")]]
    : [[colors.magnitude, t("Daire boyutu · büyüklük", "Circle size · magnitude")]];
  return <div className="atlas-legend" aria-label={t("Harita lejandı", "Map legend")}>
    {layers.events && <><strong>{modeName(t, mode)}</strong>{values.map(([color, label]) => <span key={label}><i style={{ background: color }}/>{label}</span>)}
      {mode !== "magnitude" && <span className="atlas-size-legend">{t("Boyut · büyüklük", "Size · magnitude")}</span>}
      <span>{t("Kalın çeper · büyüklük bilinmiyor", "Thick outline · unknown magnitude")}</span>
      {layers.clusters && <span>{t("Görsel küme", "Display cluster")}</span>}</>}
    {layers.faults && <span><i data-line style={{ background: colors.fault }}/>{t("Fay izi", "Fault trace")}</span>}
    {layers.aoi && <span><i data-border/>{t("AOI sınır kutusu", "AOI bounding box")}</span>}
  </div>;
}
