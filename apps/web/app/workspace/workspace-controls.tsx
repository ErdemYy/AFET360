import { useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import { CalendarDays, RefreshCw, Search, X } from "lucide-react";
import { ApiError, coordinate, dateRange, get, object, string, uuidPattern, type Collection, type Layer, type Locale, type MapFeature, type Preferences, type Selection } from "./catalog";
import type { Range } from "./data";
import { SelectField } from "./filters";
import { layerName, stateName, time, type Translate } from "./strings";
import { Fields, IconButton, Note, SpatialHelp } from "./ui";

export function Dialog({ title, close, children }: { title: string; close: () => void; children: ReactNode }) {
  const target = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = target.current;
    dialog?.showModal();
    return () => dialog?.close();
  }, []);
  return <dialog aria-labelledby="workspace-dialog-title" className="workspace-dialog" ref={target} onCancel={close} onClick={(event) => { if (event.target === event.currentTarget) close(); }}>
    <div className="dialog-content"><div className="section-heading"><h2 id="workspace-dialog-title">{title}</h2><IconButton label={title + " · ×"} onClick={close}><X size={19}/></IconButton></div>{children}</div>
  </dialog>;
}

export function Timeline({ t, locale, range, apply, entries }: {
  t: Translate; locale: Locale; range?: Range; apply: (value?: Range) => void;
  entries: { layer: Layer; feature: MapFeature }[];
}) {
  const [first, setFirst] = useState("");
  const [last, setLast] = useState("");
  const [invalid, setInvalid] = useState(false);
  const windows = new Map<Layer, { from: string; to: string }>();
  for (const { layer, feature } of entries) {
    const from = string(feature.properties.valid_from);
    const to = string(feature.properties.valid_to) || from;
    if (!Number.isFinite(Date.parse(from)) || !Number.isFinite(Date.parse(to))) continue;
    const previous = windows.get(layer);
    windows.set(layer, {
      from: previous && Date.parse(previous.from) < Date.parse(from) ? previous.from : from,
      to: previous && Date.parse(previous.to) > Date.parse(to) ? previous.to : to,
    });
  }
  const submit = (event: FormEvent) => {
    event.preventDefault();
    const next = dateRange(first,last);
    setInvalid(!next);
    if (next) apply(next);
  };
  return <footer className="timeline">
    <div className="timeline-label"><span className="timeline-symbol"><CalendarDays size={19}/></span><div>
      <strong>{t("Zaman kontrolü","Time control")}</strong>
      <small>{range ? t("Tarih filtresi","Date filter") : t("Kaynak bazlı kapsam","Source-specific windows")} · UTC</small>
    </div></div>
    <details className="time-windows">
      <summary>{t("Kaynak zamanları", "Source times")}</summary>
      <div><ul>{[...windows].map(([layer, window]) => <li key={layer}>
        <strong>{layerName(t, layer)}</strong>
        <small>{layer === "usgs" ? t("Olay zamanı", "Origin time") : layer.startsWith("firms") ? t("Gözlem", "Observation") : t("Geçerlilik", "Validity")}
          {" · "}{time(locale,window.from)}{window.to !== window.from && ` → ${time(locale,window.to)}`} UTC</small>
      </li>)}</ul>{!windows.size && <p>{t("Etkin seçimde zaman kaydı yok.", "No timestamps in the active selection.")}</p>}</div>
    </details>
    <form onSubmit={submit}>
      <input type="date" aria-label={t("Başlangıç tarihi","Start date")} value={first} onChange={(event) => setFirst(event.target.value)}/>
      <span className="time-separator">—</span>
      <input type="date" aria-label={t("Bitiş tarihi","End date")} value={last} onChange={(event) => setLast(event.target.value)}/>
      <button className="primary-button" type="submit">{t("Uygula","Apply")}</button>
      <IconButton label={t("Tarihi sıfırla","Reset dates")} onClick={() => { setFirst(""); setLast(""); setInvalid(false); apply(); }}><RefreshCw size={14}/></IconButton>
      {invalid && <span className="date-error" role="alert">{t("En fazla 366 günlük geçerli bir aralık girin.","Enter a valid range up to 366 days.")}</span>}
    </form>
  </footer>;
}

interface DialogProps {
  kind: "search" | "settings" | "help"; close: () => void; t: Translate; preferences: Preferences; change: (patch: Partial<Preferences>) => void;
  gridId: string; data: Record<Layer,Collection>; reset: () => void;
  choose: (selection: Selection, point?: [number,number], status?: string) => void; errorText: (error: unknown) => string;
}

export function WorkspaceDialog({kind,close,t,preferences,change,gridId,data,reset,choose,errorText}: DialogProps) {
  const [search,setSearch] = useState("");
  const [error,setError] = useState("");
  const [searching,setSearching] = useState(false);
  const request = useRef<AbortController>(null);
  useEffect(() => () => request.current?.abort(), []);
  async function submitSearch(event: FormEvent) {
    event.preventDefault();
    if (!gridId) return;
    request.current?.abort();
    const controller = new AbortController();
    request.current = controller;
    const signal = controller.signal;
    const query = search.trim().toLowerCase();
    setSearching(true); setError("");
    try {
      const position = coordinate(query);
      if (position) {
        const result = await get<{ status: string; cell_id: string | null }>("geospatial/lookup", { grid_id:gridId, longitude:position[0], latitude:position[1] }, signal);
        if (result.status === "OUTSIDE_AOI") { setError("OUTSIDE_AOI · " + stateName(t,"OUTSIDE_AOI")); return; }
        if (result.status === "BOUNDARY_TIE" && !result.cell_id) {
          setError("BOUNDARY_TIE · " + t("Nokta AOI sınırında, atanmış hücre yok.", "The point is on the AOI boundary and has no assigned cell."));
          return;
        }
        if (!result.cell_id) throw new ApiError(404);
        const feature = await get<MapFeature>(`geospatial/grids/${gridId}/cells/${result.cell_id}`,{},signal);
        choose({layer:"grid",feature},position,result.status); close(); return;
      }
      const searchLayers = ["grid","firms-historical","firms-live","weather-live","weather-historical","usgs"] as const;
      for (const layer of searchLayers) {
        const feature = data[layer].features.find((item) => item.id.toLowerCase() === query ||
          ["event_id","location_id","plan_id"].some((key) => object(item.properties.details)[key] === query));
        if (feature) { choose({layer,feature}); close(); return; }
      }
      if (!uuidPattern.test(query)) { setError(t("Geçerli bir kayıt kimliği veya enlem, boylam girin.","Enter a valid record ID or latitude, longitude.")); return; }
      const feature = await get<MapFeature>(`geospatial/grids/${gridId}/cells/${query}`,{},signal);
      choose({layer:"grid",feature}); close();
    } catch (reason) {
      if (!signal.aborted) setError(errorText(reason));
    } finally { if (!signal.aborted) setSearching(false); }
  }
  if (kind === "search") return <Dialog title={t("Konum veya kayıt bul","Find a location or record")} close={close}>
    <form className="search-form" onSubmit={submitSearch}><label><span>{t("Enlem, boylam veya kayıt kimliği","Latitude, longitude or record ID")}</span><input autoFocus value={search} onChange={(event) => setSearch(event.target.value)} maxLength={90} placeholder="37.13, 28.34"/></label>
      <button type="submit" disabled={searching || !gridId || !search.trim()} className="primary-button"><Search size={17}/>{t("Ara","Search")}</button></form>
    {error && <p className="warning-text" role="alert">{error}</p>}
  </Dialog>;
  if (kind === "settings") return <Dialog title={t("Görünüm ayarları","Display settings")} close={close}>
    <SelectField label={t("Tema","Theme")} value={preferences.theme} values={[["dark",t("Koyu","Dark")],["light",t("Açık","Light")],["system",t("Sistem","System")]]}
      onChange={(value) => change({theme:value === "light" || value === "system" ? value : "dark"})}/>
    <SelectField label={t("Dil","Language")} value={preferences.locale} values={[["tr","Türkçe"],["en","English"]]} onChange={(value) => change({locale:value === "en" ? "en" : "tr"})}/>
    <SelectField label={t("Varsayılan grid","Default grid")} value={String(preferences.resolution)} values={[["10000","10 km"],["5000","5 km"]]} onChange={(value) => change({resolution:value === "5000" ? 5000 : 10000})}/>
    {([["reduce",t("Hareketi azalt","Reduce motion")],["basemap",t("Vektör altlığı göster","Show vector basemap")],["left",t("Katman panelini açık tut","Keep layer panel open")],["right",t("İnceleme panelini açık tut","Keep inspector open")]] as const).map(([key,label]) =>
      <label key={key} className="check-field"><input type="checkbox" checked={preferences[key]} onChange={(event) => change({[key]:event.target.checked})}/>{label}</label>)}
    <button className="wide-button" onClick={reset}>{t("Varsayılan görünümü sıfırla","Reset default view")}</button>
  </Dialog>;
  return <Dialog title={t("Araştırma haritası yardımı","Research map help")} close={close}>
    <SpatialHelp t={t}/><Fields rows={[[t("Koordinat sırası","Coordinate order"),t("Enlem, boylam (WGS84)","Latitude, longitude (WGS84)")],[t("Zaman dilimi","Time zone"),"UTC"],[t("Klavye","Keyboard"),t("Tab ile kontrolleri gezin, Enter ile kayıt seçin.","Tab through controls, press Enter to select a record.")]]}/>
    <Note>{t("UNKNOWN, doğrulanmış uydu gözlem kapsamı için yeterli kanıt olmadığını belirtir.","UNKNOWN indicates insufficient evidence for verified satellite observation coverage.")}</Note>
  </Dialog>;
}
