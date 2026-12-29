"use client";
import Link from "next/link";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Activity, CloudSun, Compass, Crosshair, Database, Flame, Globe2, Grid3X3, HelpCircle, Layers3, Map as MapIcon, MapPin, Maximize, Minimize, Minus, Moon, Mountain, PanelLeft, PanelRight, Plus, Radar, Radio, RefreshCw, Route, Search, Settings2, ShieldCheck, Sun, X } from "lucide-react";
import { ApiError, collection, defaults, empty, enabledIn, get, layers, modes, object, parseMode, preferenceStorageKey as storage, readPreferences, string, type Collection, type Layer, type Mode, type Preferences, type Selection } from "./catalog";
import { noFilters, useGeography, useObservations, useSampling, withRequested, type Filters, type Range } from "./data";
import { LayerPanel, hiddenCounts, icons } from "./filters";
import { Inspector } from "./inspector";
import { Inventory, useInventory } from "./inventory";
import { MapView, colors, type Bounds, type MapActions, type MapTerrainProps } from "./map-view";
import { useRemote } from "./remote";
import { count, layerName, modeName, stateName, time, translator } from "./strings";
import {
  CopernicusAttribution,
  ElevationProfilePanel,
  TerrainLayerGroup,
  TerrainLegend,
  TerrainSamplePanel,
  defaultTerrainOpacity,
  defaultTerrainVisibility,
  opaqueTerrainOverlays,
  useTerrainCatalog,
  type ElevationProfileData,
  type TerrainOverlayId,
  type TerrainSampleData,
  type TerrainTool,
} from "./terrain";
import { BrandMark, IconButton, Note, SpatialHelp, Status, coords } from "./ui";
import type { Map as MapInstance } from "maplibre-gl";
import { ProvincePicker, useProvinces } from "./provinces";
import { Hazards, loadSummary } from "./hazards";
import { Dialog, Timeline, WorkspaceDialog } from "./workspace-controls";
import "./workspace.css";

const navIcons = [MapIcon, Flame, CloudSun, Activity, ShieldCheck, Database];

const isNarrow = () => matchMedia("(max-width: 1070px)").matches;
const isInventory = (mode: Mode) => mode === "quality" || mode === "sources";
const records = ["firms-historical", "firms-live", "weather-live", "weather-historical", "usgs"] as const;

export default function Workspace() {
  const [preferences, setPreferences] = useState(defaults);
  const [hydrated, setHydrated] = useState(false);
  const [mode, setMode] = useState<Mode>("map");
  const [systemDark, setSystemDark] = useState(true);
  const [drawer, setDrawer] = useState<"left" | "right" | null>(null);
  const [compact, setCompact] = useState(false);
  const [tab, setTab] = useState("layers");
  const [wildfireMode, setWildfireMode] = useState<"historical" | "live">("historical");
  const [weatherMode, setWeatherMode] = useState<"historical" | "live">("live");
  const [filters, setFilters] = useState<Filters>(noFilters);
  const [range, setRange] = useState<Range>();
  const [filterReset, setFilterReset] = useState(0);
  const [alpha, setAlpha] = useState<Partial<Record<Layer,number>>>({});
  const [selection, setSelection] = useState<Selection | null>(null);
  const [candidates, setCandidates] = useState<Selection[]>([]);
  const candidatePanel = useRef<HTMLElement>(null);
  useEffect(() => {
    if (candidates.length) candidatePanel.current?.focus({ preventScroll:true });
  }, [candidates]);
  const [dialog, setDialog] = useState<"search" | "settings" | "help" | "hazards" | null>(null);
  const [focus, setFocus] = useState(false);
  const [revision, setRevision] = useState(0);
  const [mapRetry, setMapRetry] = useState(0);
  const [mapStatus, setMapStatus] = useState<"loading" | "ready" | "fallback" | "unavailable">("loading");
  const [camera, setCamera] = useState<{ point: [number,number]; zoom: number; bearing: number; extent: Bounds }>();
  const [viewportOnly, setViewportOnly] = useState(false);
  const [listOpen, setListOpen] = useState(false);
  const [listLimit, setListLimit] = useState(12);
  const [lookup, setLookup] = useState("");
  const [mode3d, setMode3d] = useState(false);
  const [exaggeration, setExaggeration] = useState<1 | 1.5 | 2 | 3>(1);
  const [terrainVis, setTerrainVis] = useState<Record<TerrainOverlayId, boolean>>(defaultTerrainVisibility);
  const [terrainAlpha, setTerrainAlpha] = useState<Record<TerrainOverlayId, number>>(defaultTerrainOpacity);
  const [contourInterval, setContourInterval] = useState<100 | 200 | 250>(200);
  const [terrainTool, setTerrainTool] = useState<TerrainTool>("none");
  const [samplePoint, setSamplePoint] = useState<[number, number] | null>(null);
  const [profileStart, setProfileStart] = useState<[number, number] | null>(null);
  const [profileEnd, setProfileEnd] = useState<[number, number] | null>(null);
  const [profileCursor, setProfileCursor] = useState(0);
  const actions = useRef<MapActions>(null);
  const t = translator(preferences.locale);
  const reset = () => { setCandidates([]); setFilters(noFilters); setRange(undefined); setFilterReset((value) => value + 1); setSelection(null); setListLimit(12); setLookup(""); setWildfireMode("historical"); setWeatherMode("live"); setViewportOnly(false); };
  const clear = () => { setSelection(null); setCandidates([]); setLookup(""); };
  const clearTerrainTools = () => { setTerrainTool("none"); setSamplePoint(null); setProfileStart(null); setProfileEnd(null); setProfileCursor(0); };
  useEffect(() => {
    const media = matchMedia("(prefers-color-scheme: dark)");
    const layout = matchMedia("(max-width: 1070px)");
    const applyMedia = () => setSystemDark(media.matches);
    const applyLayout = () => { setCompact(layout.matches); setDrawer(null); };
    const readMode = () => { setMode(parseMode(new URLSearchParams(location.search).get("mode"))); setSelection(null); setCandidates([]); setFilters(noFilters); setRange(undefined); setFilterReset((value) => value + 1); setDrawer(null); setViewportOnly(false); setLookup(""); };
    const onEscape = (event: KeyboardEvent) => { if (event.key === "Escape") { setDrawer(null); setTerrainTool("none"); } };
    const starting = setTimeout(() => {
      try { setPreferences(readPreferences(localStorage.getItem(storage))); } catch { /* Preferences are optional. */ }
      applyMedia(); applyLayout(); readMode(); setHydrated(true);
    });
    window.addEventListener("popstate", readMode);
    window.addEventListener("keydown", onEscape);
    media.addEventListener("change", applyMedia);
    layout.addEventListener("change", applyLayout);
    return () => { clearTimeout(starting); window.removeEventListener("popstate", readMode); window.removeEventListener("keydown",onEscape); media.removeEventListener("change",applyMedia); layout.removeEventListener("change",applyLayout); };
  }, []);
  useEffect(() => {
    if (!hydrated) return;
    document.documentElement.lang = preferences.locale;
    try { localStorage.setItem(storage, JSON.stringify(preferences)); } catch { /* Preferences are optional. */ }
  }, [hydrated, preferences]);
  const dark = preferences.theme === "dark" || (preferences.theme === "system" && systemDark);
  const change = (patch: Partial<Preferences>) => {
    if (patch.resolution && patch.resolution !== preferences.resolution) clear();
    setPreferences((old) => ({ ...old, ...patch }));
  };
  const navigate = (next: Mode) => {
    if (next !== mode) history.pushState(null,"",next === "map" ? "/" : `/?mode=${next}`);
    setMode(next); reset(); setDrawer(null); setListOpen(false);
  };
  const refresh = () => setRevision((old) => old + 1);
  const summary = useRemote("integration-" + revision, loadSummary);
  const [mapInstance, setMapInstance] = useState<MapInstance | null>(null);
  const provinces = useProvinces(mapInstance, mode === "map", revision);
  const national = summary.data?.geography.data?.turkey_wgs84_bbox;
  const geography = useGeography(preferences.resolution, revision);
  const terrainCatalog = useTerrainCatalog(revision);
  const terrainManifest = terrainCatalog.manifest.data;
  const terrainReady = terrainManifest?.status === "DISPLAY_READY";
  const terrainStatusText = terrainCatalog.manifest.status === "loading"
    ? t("Topografya durumu yükleniyor...", "Loading terrain status...")
    : terrainCatalog.manifest.status === "error"
      ? t("Topografya servisi erişilemiyor · 2B mod aktif", "Terrain service unavailable · 2D mode active")
      : stateName(t, terrainManifest?.status ?? terrainCatalog.status.data?.status ?? "NOT_GENERATED");
  const contoursRemote = useRemote(
    `terrain-contours:${contourInterval}:${revision}`,
    (signal) => get<Collection>("terrain/contours", { interval_m: contourInterval }, signal),
    terrainReady && terrainVis.contours && !isInventory(mode),
  );
  const sampleKey = samplePoint ? `terrain-sample:${samplePoint[0].toFixed(5)}:${samplePoint[1].toFixed(5)}` : "terrain-sample:none";
  const sampleRemote = useRemote(
    sampleKey,
    (signal) => get<TerrainSampleData>("terrain/sample", { longitude: samplePoint![0], latitude: samplePoint![1], method: "bilinear" }, signal),
    terrainReady && samplePoint !== null,
  );
  const profileKey = profileStart && profileEnd
    ? `terrain-profile:${profileStart[0].toFixed(5)},${profileStart[1].toFixed(5)}->${profileEnd[0].toFixed(5)},${profileEnd[1].toFixed(5)}`
    : "terrain-profile:none";
  const profileRemote = useRemote(
    profileKey,
    (signal) => get<ElevationProfileData>("terrain/profile", {
      start_lon: profileStart![0], start_lat: profileStart![1],
      end_lon: profileEnd![0], end_lat: profileEnd![1], samples: 64,
    }, signal),
    terrainReady && profileStart !== null && profileEnd !== null,
  );
  const toggleTerrainLayer = (id: TerrainOverlayId, visible: boolean) => {
    setTerrainVis((prev) => {
      const next = { ...prev, [id]: visible };
      if (visible && opaqueTerrainOverlays.has(id)) {
        for (const other of opaqueTerrainOverlays) {
          if (other !== id) next[other] = false;
        }
      }
      return next;
    });
  };
  const activateTerrainTool = (tool: TerrainTool) => {
    const next = terrainTool === tool ? "none" : tool;
    setTerrainTool(next);
    if (next !== "none") {
      clear();
      if (next === "sample") { setProfileStart(null); setProfileEnd(null); setProfileCursor(0); }
      if (next === "profile") { setSamplePoint(null); }
      setPreferences((value) => (value.right ? value : { ...value, right: true }));
      if (isNarrow()) setDrawer("right");
    }
  };
  const onTerrainPick = useCallback((point: [number, number]) => {
    if (terrainTool === "sample") {
      setSamplePoint(point);
      setPreferences((value) => (value.right ? value : { ...value, right: true }));
      if (isNarrow()) setDrawer("right");
    } else if (terrainTool === "profile") {
      if (!profileStart || (profileStart && profileEnd)) {
        setProfileStart(point);
        setProfileEnd(null);
        setProfileCursor(0);
      } else {
        setProfileEnd(point);
        setProfileCursor(0);
      }
      setPreferences((value) => (value.right ? value : { ...value, right: true }));
      if (isNarrow()) setDrawer("right");
    }
  }, [terrainTool, profileStart, profileEnd]);
  const profileCursorPoint: [number, number] | null = useMemo(() => {
    const pts = profileRemote.data?.points;
    if (!pts || !pts.length) return null;
    const pt = pts[Math.min(profileCursor, pts.length - 1)];
    return pt ? [pt.longitude, pt.latitude] : null;
  }, [profileRemote.data, profileCursor]);
  const mapTerrain: MapTerrainProps = useMemo(() => ({
    mode3d: terrainReady && mode3d,
    exaggeration,
    manifest: terrainManifest,
    visibility: terrainVis,
    opacity: terrainAlpha,
    contours: contoursRemote.data,
    tool: terrainReady ? terrainTool : "none",
    samplePoint,
    profileStart,
    profileEnd,
    profileCursorPoint,
    onPick: onTerrainPick,
  }), [terrainReady, mode3d, exaggeration, terrainManifest, terrainVis, terrainAlpha, contoursRemote.data, terrainTool, samplePoint, profileStart, profileEnd, profileCursorPoint, onTerrainPick]);
  const { area, grid, gridId, metadata, cells } = geography;
  const bounds = useMemo(() => {
    const values = object(area?.properties.details).bounds;
    return Array.isArray(values) && values.length === 4 && values.every((value) => typeof value === "number") ? values as Bounds : undefined;
  }, [area]);
  const nationalView = mode === "map" && national;
  const mapBounds = nationalView || bounds || national;
  const viewBox = useMemo(() => {
    if (!viewportOnly || !camera || !bounds) return undefined;
    const [west,south,east,north] = camera.extent;
    const [aWest,aSouth,aEast,aNorth] = bounds;
    if (west <= aWest && south <= aSouth && east >= aEast && north >= aNorth) return undefined;
    if (east < aWest || west > aEast || north < aSouth || south > aNorth) return "outside";
    const clipped = [Math.max(west,aWest),Math.max(south,aSouth),Math.min(east,aEast),Math.min(north,aNorth)];
    return clipped[0] < clipped[2] && clipped[1] < clipped[3] ? clipped.join(",") : "outside";
  }, [camera,bounds,viewportOnly]);
  const inventory = useInventory(mode, revision);
  const show = (layer: Layer) => {
    if (isInventory(mode)) return false;
    if (mode === "wildfire" && layer.startsWith("firms")) return layer === `firms-${wildfireMode}` && preferences.visibility[layer] !== false;
    if (mode === "weather" && layer.startsWith("weather")) return layer === `weather-${weatherMode}` && preferences.visibility[layer] !== false;
    if (mode !== "map" && records.includes(layer as typeof records[number]) && !enabledIn(mode,layer)) return false;
    return preferences.visibility[layer] ?? enabledIn(mode,layer);
  };
  const firmsHistory = useObservations("firms-historical",gridId,metadata.get("firms-historical"),show("firms-historical"),range,filters,mode === "wildfire",revision,viewBox);
  const firmsLive = useObservations("firms-live",gridId,metadata.get("firms-live"),show("firms-live"),range,filters,mode === "wildfire",revision,viewBox);
  const weatherLive = useObservations("weather-live",gridId,metadata.get("weather-live"),show("weather-live"),range,filters,false,revision,viewBox);
  const weatherHistory = useObservations("weather-historical",gridId,metadata.get("weather-historical"),show("weather-historical"),range,filters,false,revision,viewBox);
  const earthquake = useObservations("usgs",gridId,metadata.get("usgs"),show("usgs"),range,filters,mode === "earthquake",revision,viewBox);
  const sources = { "firms-historical": firmsHistory, "firms-live": firmsLive, "weather-live": weatherLive, "weather-historical": weatherHistory, usgs: earthquake };
  const sampling = useSampling(gridId,metadata,show("availability") || mode === "quality",revision);
  const sampledCells = mode === "weather" && weatherMode === "historical" ? sampling.data?.archive : sampling.data?.forecast;
  const availability = useMemo(() => sampledCells && cells.data ? collection(cells.data.data.features.filter((cell) => !sampledCells.has(cell.id))) : empty, [sampledCells, cells.data]);
  const aoiData = useMemo(() => area ? collection([area]) : empty, [area]);
  const liveData = useMemo(() => withRequested(weatherLive.filtered), [weatherLive.filtered]);
  const archiveData = useMemo(() => withRequested(weatherHistory.filtered), [weatherHistory.filtered]);
  const data: Record<Layer, Collection> = { aoi:aoiData, reference:geography.reference.data ?? empty, grid:cells.data?.data ?? empty, availability,
    "firms-historical":firmsHistory.filtered, "firms-live":firmsLive.filtered, "weather-live":liveData, "weather-historical":archiveData, usgs:earthquake.filtered };
  const overlays = Object.fromEntries(layers.map((layer) => [layer, { data: data[layer], visible: show(layer), opacity: (alpha[layer] ?? 100) / 100 }])) as Record<Layer,{ data: Collection; visible: boolean; opacity: number }>;
  const selected = selection && show(selection.layer) && (alpha[selection.layer] ?? 100) > 0 &&
    (selection.layer === "grid" || data[selection.layer].features.some((item) => item.id === selection.feature.id)) ? selection : null;
  const choose = (next: Selection, jump = false) => {
    const id = string(next.feature.properties.original_id);
    const feature = (id && data[next.layer].features.find((item) => item.id === id)) || next.feature;
    setCandidates([]);
    setSelection({ layer: next.layer, feature });
    setPreferences((value) => value.right ? value : { ...value,right:true });
    if (isNarrow()) setDrawer("right");
    if (!jump) return;
    const point = feature.geometry.type === "Point" ? feature.geometry.coordinates : object(feature.properties.representative_point).coordinates;
    if (Array.isArray(point) && point.length === 2 && point.every((v) => typeof v === "number")) actions.current?.fly([point[0],point[1]]);
  };
  const switchSeries = (next: "historical" | "live") => {
    if (mode === "wildfire") setWildfireMode(next);
    if (mode === "weather") setWeatherMode(next);
    const layer = mode === "wildfire" ? `firms-${next}` as const : `weather-${next}` as const;
    change({ visibility: { ...preferences.visibility, [layer]: true } });
    setFilters(noFilters); clear(); setRange(undefined); setListLimit(12);
  };
  const active = records.filter(show);
  const activeItems = active.flatMap((layer) => sources[layer].filtered.features.map((feature) => ({ layer, feature })));
  const preview = active.flatMap((layer) => sources[layer].filtered.features.slice(0,2).map((feature) => ({layer,feature})));
  const list = mode !== "map" ? activeItems : listOpen
    ? data.grid.features.map((feature) => ({ layer:"grid" as const,feature })) : preview;
  const currentCandidates = candidates.flatMap(({layer, feature}) => {
    if (!show(layer) || (alpha[layer] ?? 100) === 0) return [];
    const current = data[layer].features.find((item) => item.id === feature.id);
    return current ? [{layer,feature:current}] : [];
  });
  const counts = { aoi:area ? 1 : undefined, reference:metadata.get("pilot-reference")?.feature_count, grid:grid?.details.cell_count,
    availability:sampledCells && grid ? grid.details.cell_count - sampledCells.size : undefined,
    ...Object.fromEntries(records.map((id) => [id,metadata.get(id)?.feature_count])) } as Record<Layer,number|undefined>;
  const loaded = { ...hiddenCounts, aoi:area ? 1 : null, grid:cells.data?.data.features.length ?? null, reference:geography.reference.data?.features.length ?? null,
    availability:sampling.data && cells.data ? availability.features.length : null,
    ...Object.fromEntries(records.map((id) => [id,sources[id].data ? sources[id].filtered.features.length : null])) };
  const state = (layer: Layer) => {
    if (layer === "grid" && cells.data?.partial) return t("Kısmi","Partial");
    const remote = records.includes(layer as typeof records[number]) ? sources[layer as typeof records[number]] : undefined;
    return remote?.status === "loading" ? t("Yükleniyor","Loading") : remote?.status === "error" ? t("Hata","Error") :
      remote?.data?.partial ? t("Kısmi","Partial") : remote?.status === "stale" ? t("Eski veri","Stale") : "";
  };
  const baseObs = mode === "wildfire" ? sources[`firms-${wildfireMode}`] : mode === "weather" ? sources[`weather-${weatherMode}`] : earthquake;
  const firmsStatus = Array.isArray(inventory.firms.data?.sources) ? inventory.firms.data.sources.map(object) : [];
  const emptyReceipts = firmsStatus.filter((source) => source.product_family === "NRT" && object(source.latest_ingestion).is_empty_valid === true);
  const showLeft = !focus && preferences.left;
  const showRight = !focus && preferences.right;
  const togglePanel = (side: "left" | "right") => {
    if (isNarrow()) setDrawer(drawer === side ? null : side);
    else { setFocus(false); change({ [side]: !preferences[side] }); }
  };
  const toggleTheme = () => change({ theme: dark ? "light" : "dark" });
  const closeDrawer = () => setDrawer(null);
  const setLayer = (layer: Layer, visible: boolean) => {
    if (selection?.layer === layer && !visible) clear();
    if (visible) {
      if (mode === "wildfire" && layer.startsWith("firms")) setWildfireMode(layer === "firms-live" ? "live" : "historical");
      if (mode === "weather" && layer.startsWith("weather")) setWeatherMode(layer === "weather-live" ? "live" : "historical");
    }
    change({ visibility: { ...preferences.visibility,[layer]:visible } });
  };

  return <main className="workspace" data-theme={dark ? "dark" : "light"} data-reduced={preferences.reduce} data-testid="workspace">
    <header className="topbar">
      <Link className="workspace-brand" href="/" onClick={(event) => { event.preventDefault(); navigate("map"); }}><BrandMark/><b>AFET<span>360</span></b></Link>
      <span className="brand-subtitle">{t("Coğrafi Afet İstihbaratı","Geospatial Disaster Intelligence")}</span>
      <nav aria-label={t("Ana menü","Main navigation")}>{modes.map((item,index) => {
        const Icon = navIcons[index];
        return <Link key={item} href={item === "map" ? "/" : `/?mode=${item}`} aria-current={mode === item ? "page" : undefined}
          onClick={(event) => { if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return; event.preventDefault(); navigate(item); }}><Icon size={17}/><span>{modeName(t,item)}</span></Link>;
      })}<button aria-haspopup="dialog" onClick={() => setDialog("hazards")}><Layers3 size={17}/><span>{t("Afetler","Hazards")}</span></button></nav>
      <div className="top-actions">
        <IconButton label={t("Ara","Search")} onClick={() => setDialog("search")}><Search size={18}/></IconButton>
        <Link className="icon-button" href="/live" title={t("Canlı İzleme Merkezi","Live Monitoring Center")} aria-label={t("Canlı İzleme Merkezi","Live Monitoring Center")}><Radio size={17}/></Link>
        <Link className="system-link" href="/system" title={t("Sistem bağlantısı","System connection")} aria-label={t("Sistem bağlantısı","System connection")}><i data-state={inventory.status.status}/></Link>
        <button className="locale-button" aria-label={t("Dili değiştir","Switch language")} onClick={() => change({ locale: preferences.locale === "tr" ? "en" : "tr" })}>{preferences.locale.toUpperCase()}</button>
        <IconButton label={dark ? t("Açık tema","Light theme") : t("Koyu tema","Dark theme")} onClick={toggleTheme}>{dark ? <Sun size={18}/> : <Moon size={18}/>}</IconButton>
        <IconButton label={t("Ayarlar","Settings")} onClick={() => setDialog("settings")}><Settings2 size={18}/></IconButton>
        <IconButton label={t("Yardım","Help")} onClick={() => setDialog("help")}><HelpCircle size={18}/></IconButton>
      </div>
    </header>
    <div className="workspace-body" data-left={showLeft} data-right={showRight} data-inventory={isInventory(mode)}>
      {drawer && !isInventory(mode) && <button className="drawer-shade" aria-label={t("Paneli kapat","Close panel")} onClick={closeDrawer}/>}
      <aside className="side-panel layer-panel" data-open={drawer === "left"} aria-label={t("Katmanlar ve filtreler","Layers and filters")}>
        <div className="drawer-close"><IconButton label={t("Paneli kapat","Close panel")} onClick={closeDrawer}><X size={18}/></IconButton></div>
        <LayerPanel t={t} mode={mode} tab={tab} setTab={setTab} preferences={preferences} change={change} setLayer={setLayer} visible={show} loaded={loaded} counts={counts} state={state}
          opacity={alpha} setOpacity={(layer,value) => { setAlpha((old) => ({...old,[layer]:value})); if (!value && selection?.layer === layer) clear(); }}
          filters={filters} setFilters={(patch) => { setFilters((old) => ({...old,...patch})); clear(); setListLimit(12); }} reset={reset} options={baseObs.data?.data.features ?? []}
          viewportOnly={viewportOnly} toggleViewport={() => { setViewportOnly(!viewportOnly); clear(); }}
          seriesMode={mode === "weather" ? weatherMode : wildfireMode} setSeriesMode={switchSeries}
          terrainGroup={<TerrainLayerGroup t={t} ready={terrainReady} statusText={terrainStatusText} visibility={terrainVis} opacity={terrainAlpha}
            contourInterval={contourInterval} onToggle={toggleTerrainLayer}
            onOpacity={(id, value) => setTerrainAlpha((prev) => ({ ...prev, [id]: value }))}
            onContourInterval={setContourInterval}/>}/>
        <div className="panel-foot"><Radar size={16}/><span>{t("Muğla · Araştırma pilotu","Muğla · Research pilot")}</span><small>TR-48</small></div>
      </aside>
      <section className="map-stage" data-basemap={mapStatus} aria-label={t("Etkileşimli harita","Interactive map")}>
        <MapView onMap={setMapInstance} overlays={overlays} selected={selected} bounds={mapBounds} fitKey={nationalView ? "national" : bounds ? "pilot" : "reference"} dark={dark} vector={preferences.basemap} reduced={preferences.reduce} actions={actions} terrain={mapTerrain}
          onSelect={choose} onCandidates={(items) => {
            clear(); setCandidates(items); setFocus(false);
            setPreferences((value) => ({ ...value, right:true }));
            if (isNarrow()) setDrawer("right");
          }} onStatus={setMapStatus} retry={mapRetry} onCamera={(point,zoom,bearing,extent) => setCamera({point,zoom,bearing,extent})}/>
        <div className="map-tools">
          <div className="tool-group"><IconButton label={t("Yakınlaştır","Zoom in")} onClick={() => actions.current?.zoom(1)}><Plus size={19}/></IconButton>
            <IconButton label={t("Uzaklaştır","Zoom out")} onClick={() => actions.current?.zoom(-1)}><Minus size={19}/></IconButton></div>
          <div className="tool-group" data-testid="terrain-toolbar">
            <button type="button" className="icon-button terrain-3d-btn" data-testid="toggle-3d"
              disabled={!terrainReady} aria-pressed={terrainReady && mode3d}
              title={terrainReady ? t("2B / 3B Arazi görünümü","2D / 3D Terrain view") : terrainStatusText}
              aria-label={t("2B / 3B Arazi görünümü","2D / 3D Terrain view")}
              onClick={() => setMode3d((v) => !v)}>
              <Mountain size={15}/><span>{mode3d ? t("3B","3D") : t("2B","2D")}</span>
            </button>
            {terrainReady && mode3d && (
              <select className="terrain-exag-select" data-testid="exaggeration-select"
                aria-label={t("Dikey abartı","Vertical exaggeration")}
                value={String(exaggeration)}
                onChange={(e) => setExaggeration(Number(e.target.value) as 1 | 1.5 | 2 | 3)}>
                <option value="1">1×</option>
                <option value="1.5">1.5×</option>
                <option value="2">2×</option>
                <option value="3">3×</option>
              </select>
            )}
            <IconButton label={t("Topografik nokta örnekleme","Topographic point sample")}
              disabled={!terrainReady} active={terrainTool === "sample"}
              onClick={() => activateTerrainTool("sample")}><MapPin size={17}/></IconButton>
            <IconButton label={t("Arazi profili çiz","Draw elevation profile")}
              disabled={!terrainReady} active={terrainTool === "profile"}
              onClick={() => activateTerrainTool("profile")}><Route size={17}/></IconButton>
          </div>
          <div className="tool-group"><IconButton label={t("Araştırma alanına sığdır","Fit research AOI")} disabled={!bounds} onClick={() => actions.current?.fit(bounds)}><Crosshair size={18}/></IconButton>
            <IconButton label={t("Kuzeye döndür","Reset bearing")} onClick={() => actions.current?.north()}><Compass size={18} style={{transform:`rotate(${-(camera?.bearing ?? 0)}deg)`}}/></IconButton>
            <IconButton label={t("Vektör altlığı aç veya kapat","Toggle vector basemap")} active={preferences.basemap} onClick={() => change({basemap:!preferences.basemap})}><Layers3 size={17}/></IconButton>
            <IconButton label={t("Odak görünümü","Focus mode")} active={focus} onClick={() => { setFocus(!focus); closeDrawer(); }}>{focus ? <Minimize size={17}/> : <Maximize size={17}/>}</IconButton></div>
          <div className="tool-group"><IconButton label={t("Katman paneli","Layer panel")} active={compact ? drawer === "left" : showLeft} onClick={() => togglePanel("left")}><PanelLeft size={18}/></IconButton>
            <IconButton label={t("İnceleme paneli","Inspector panel")} active={compact ? drawer === "right" : showRight} onClick={() => togglePanel("right")}><PanelRight size={18}/></IconButton></div>
        </div>
        <div className="map-location"><span/><div>{nationalView ? <>
          <strong>Türkiye</strong><small>{summary.data?.geography.data?.national_province_count} {t("il · Referans", "provinces · Reference")}</small>
        </> : <><strong>Muğla</strong><small>TR-48 · {t("Araştırma pilotu","Research pilot")}</small></>}</div><Globe2 size={20}/></div>
        <div className="map-messages" aria-live="polite">
          <Status remote={geography.aoi} t={t} retry={refresh}/>
          {mapStatus === "unavailable" && <Note>{t("WebGL harita görüntülenemiyor. Kayıtlar inceleme panelinden seçilebilir.","The WebGL map is unavailable. Select records from the inspector.")}</Note>}
          {mapStatus === "fallback" && preferences.basemap && <div className="basemap-message">{t("Nötr altlık · Vektör servisi erişilemiyor","Neutral basemap · Vector service unavailable")}
            <IconButton label={t("Altlığı yeniden yükle","Reload basemap")} onClick={() => setMapRetry((value) => value+1)}><RefreshCw size={15}/></IconButton></div>}
        </div>
        <div className="map-bottom">
          <TerrainLegend t={t} visibility={terrainVis} mode3d={terrainReady && mode3d} exaggeration={exaggeration} contourInterval={contourInterval}/>
          <div className="legend" aria-label={t("Harita lejandı","Map legend")}>{layers.filter((layer) => show(layer) && (alpha[layer] ?? 100) > 0).map((layer) => {
            const Icon = icons[layer];
            return <span key={layer}><Icon size={15} style={{color:colors[layer]}}/>{layerName(t,layer)}{layer === "grid" ? ` · ${preferences.resolution/1000} km` : ""}</span>;
          })}</div>
          <div className="map-credit"><span className="mono">{coords(preferences.locale,camera?.point)} · z{camera ? count(preferences.locale,camera.zoom,1) : "—"}</span>
            <span>{provinces.data && "geoBoundaries CC BY-SA 2.0 · "}<a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">© OpenStreetMap contributors</a>{preferences.basemap && mapStatus !== "fallback" && <> · <a href="https://openfreemap.org/" target="_blank" rel="noreferrer">OpenFreeMap</a> · <a href="https://openmaptiles.org/" target="_blank" rel="noreferrer">© OpenMapTiles</a></>}<CopernicusAttribution t={t} attribution={terrainManifest?.attribution}/></span></div>
        </div>
      </section>
      <aside className="side-panel inspector-panel" data-open={drawer === "right"} aria-label={t("Veri inceleme","Data inspector")}>
        <div className="drawer-close"><IconButton label={t("Paneli kapat","Close panel")} onClick={closeDrawer}><X size={18}/></IconButton></div>
        <div className="panel-heading inspector-heading"><Crosshair size={18}/><h2>{t("Veri inceleme","Data inspector")}</h2></div>
        {lookup && <div className="lookup-state" role="status">{lookup} · {stateName(t,lookup)}</div>}
        {currentCandidates.length > 0 && <section ref={candidatePanel} tabIndex={-1} className="candidate-panel" aria-label={t("Üst üste gelen tespitler", "Overlapping detections")}>
          <div className="section-heading"><h3>{t("Üst üste gelen tespitler", "Overlapping detections")} · {currentCandidates.length}</h3>
            <IconButton label={t("Listeyi kapat", "Close list")} onClick={clear}><X size={17}/></IconButton></div>
          <p>{t("Bu alandaki bir uydu gözlemini seçin.", "Select a satellite observation in this area.")}</p>
          <div className="record-list">{currentCandidates.map(({layer,feature}) => <button key={feature.id} onClick={() => choose({layer,feature})}>
            <Flame size={16}/><span><strong>{time(preferences.locale,feature.properties.valid_from)} UTC</strong>
              <small className="mono" title={feature.id}>{feature.id.slice(0,8)}…{feature.id.slice(-4)}</small></span>
          </button>)}</div>
        </section>}
        {!currentCandidates.length && (terrainTool === "sample" || samplePoint) && (
          <TerrainSamplePanel t={t} locale={preferences.locale} point={samplePoint}
            data={sampleRemote.data} loading={sampleRemote.status === "loading"}
            error={sampleRemote.status === "error" ? t("Nokta örneklemesi alınamadı.","Failed to sample point.") : undefined}
            onClear={clearTerrainTools}/>
        )}
        {!currentCandidates.length && (terrainTool === "profile" || profileStart) && (
          <ElevationProfilePanel t={t} locale={preferences.locale} start={profileStart} end={profileEnd}
            data={profileRemote.data} loading={profileRemote.status === "loading"}
            error={profileRemote.status === "error" ? t("Arazi profili hesaplanamadı.","Failed to compute elevation profile.") : undefined}
            cursorIndex={profileCursor} onCursor={setProfileCursor} onClear={clearTerrainTools}/>
        )}
        {!currentCandidates.length && !samplePoint && !profileStart && terrainTool === "none" && (selected ? <Inspector key={selected.feature.id} t={t} locale={preferences.locale} selected={selected} grid={grid} clear={clear} filters={filters} range={range} weatherStatus={inventory.weather.data}/> : <>
          {mode === "map" && <SpatialHelp t={t} national={!!nationalView}/>}
          {mode === "map" && <ProvincePicker t={t} result={provinces} fit={target => actions.current?.fit(target)}/>}
          {mode === "wildfire" && <Note>{t("Pilot gözlemler · Model geliştirme aşamasında. Risk tahmini yok.", "Pilot observations · Model in development. No risk forecast.")}</Note>}
          <Status remote={cells} t={t} retry={refresh}/>
          {cells.data?.partial && <Note>{t("Grid yanıtı kısmi.","Grid response is partial.")}</Note>}
          <div className="metric-row regional-metrics">
            <div><Grid3X3 size={16}/><strong data-testid="grid-count">{cells.data ? count(preferences.locale,cells.data.data.features.length) : "—"}</strong><small>{t("Grid hücresi","Grid cells")}</small></div>
            <div><Layers3 size={16}/><strong data-testid="record-count">{active.some((id) => sources[id].status === "ready") ? count(preferences.locale,activeItems.length) : "—"}</strong><small>{t("Gözlem / örnek","Observations / samples")}</small></div>
          </div>
          <section className="detail-block">
            <div className="section-heading"><h3>{mode === "map" && !listOpen ? t("Kaynak kapsamı","Source coverage") : t("Kayıtlar","Records")}</h3>{mode === "map" && <button className="text-button" aria-pressed={listOpen} onClick={() => { setListOpen(!listOpen); setListLimit(12); }}>{listOpen ? t("Kaynaklara dön","Back to sources") : t("Grid listesi","Grid list")}</button>}</div>
            {active.map((id) => <div key={id} className="source-window"><span>{layerName(t,id)}</span><small>{time(preferences.locale,metadata.get(id)?.latest_valid_at,true)}</small></div>)}
            {active.map((id) => <div key={id}><Status remote={sources[id]} t={t} retry={refresh}/>{sources[id].data?.partial && <Note>{t("Katman kısmi yüklendi.","Layer loaded partially.")}</Note>}</div>)}
            {!list.length && active.every((id) => sources[id].status === "ready") && <Note>{t("Bu seçimde kayıt yok.","No records for this selection.")}{mode === "wildfire" && wildfireMode === "live" && emptyReceipts.length > 0 ? ` · EMPTY_VALID · ${emptyReceipts.length}` : ""}</Note>}
            <div className="record-list">{list.slice(0,listLimit).map(({layer,feature}) => {
              const Icon = icons[layer], details = object(feature.properties.details);
              const record = layer === "grid" ? undefined : sources[layer].data?.catalog.get(feature.id);
              const name = string(record?.place ?? details.location_id ?? details.plan_id) || layerName(t,layer);
              return <button key={`${layer}-${feature.id}`} onClick={() => choose({layer,feature},true)}><Icon size={17} style={{color:colors[layer]}}/><span><strong>{name}</strong><small>{layer === "grid" ? feature.id : time(preferences.locale,feature.properties.valid_from)}</small></span>
                {typeof record?.frp_mw === "number" && <span>{count(preferences.locale,record.frp_mw,1)} MW</span>}{typeof record?.magnitude === "number" && <span>M {count(preferences.locale,record.magnitude,1)}</span>}</button>;
            })}</div>
            {listLimit < list.length && <button className="wide-button" onClick={() => setListLimit((n) => n+48)}>{t("Daha fazla kayıt","More records")} · {listLimit}/{list.length}</button>}
          </section>
        </>)}
      </aside>
      {isInventory(mode) && <Inventory mode={mode as "quality" | "sources"} t={t} locale={preferences.locale} inventory={inventory} grid={grid} resolution={preferences.resolution} onResolution={(resolution) => change({ resolution })} sampling={sampling} retry={refresh}/>}
    </div>
    {!isInventory(mode) && <Timeline key={mode + wildfireMode + weatherMode + filterReset} t={t} locale={preferences.locale} range={range} apply={(next) => { setRange(next); clear(); }} entries={activeItems}/>}
    <div className="workspace-status"><span><Radar size={13}/>{t("Araştırma prototipi · Resmî afet uyarısı yayımlamaz","Research prototype · No official disaster warnings")}</span><span>{t("Gözlem kapsamı","Observation coverage")} <b>UNKNOWN</b></span></div>
    {dialog === "hazards" ? <Dialog title={t("Afet araştırmaları","Hazard research")} close={() => setDialog(null)}><Hazards summary={summary} t={t}/></Dialog> : dialog && <WorkspaceDialog kind={dialog} close={() => setDialog(null)} t={t} preferences={preferences} change={change} gridId={gridId} data={data}
      reset={() => { setPreferences(defaults); setAlpha({}); setFocus(false); reset(); actions.current?.fit(); }}
      choose={(result, point, status) => { if (isInventory(mode)) navigate("map"); change({ visibility:{ ...preferences.visibility,[result.layer]:true } }); choose(result,true); if (point) actions.current?.fly(point); if (status) setLookup(status); }}
      errorText={(error) => error instanceof ApiError && error.status === 404 ? t("Kayıt etkin gridde veya yüklenen katmanlarda bulunamadı.","Record was not found in the active grid or loaded layers.") : t("Arama bağlantısı kurulamadı.","Search connection unavailable.")}/>
    }
  </main>;
}
