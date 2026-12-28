import type { Map as MapInstance } from "maplibre-gl";
import { useEffect, useState } from "react";
import { z } from "zod";
import { parse } from "../../lib/landslide";
import { SelectField } from "./filters";
import type { Bounds } from "./map-view";
import { useRemote } from "./remote";
import type { Translate } from "./strings";

const longitude = z.number().min(-180).max(180);
const latitude = z.number().min(-90).max(90);
const reference = z.object({
  source_sha256: z.string().regex(/^[a-f0-9]{64}$/),
  provinces: z.array(z.object({
    province_id: z.string().regex(/^TR-(0[1-9]|[1-7][0-9]|8[01])$/),
    name_tr: z.string(), name_en: z.string(),
    centroid_wgs84: z.tuple([longitude, latitude]),
    bbox_wgs84: z.tuple([longitude, latitude, longitude, latitude]),
  })),
});

async function loadProvinces(signal: AbortSignal) {
  const path = "geography/provinces";
  const response = await fetch("/api/landslide/" + path, { signal, cache: "no-store" });
  if (!response.ok) throw new Error("Province registry unavailable");
  const envelope = parse(path, await response.json());
  const data = reference.parse(envelope.data);
  return { ...data, generated: envelope.generated_at };
}

export function useProvinces(map: MapInstance | null, enabled: boolean, revision: number) {
  const result = useRemote("provinces-" + revision, loadProvinces, enabled);
  const rows = result.data?.provinces;
  useEffect(() => {
    if (!map || !rows?.length) return;
    const id = "af-province-centroids";
    function sync() {
      if (!map || !rows || map.getSource(id)) return;
      map.addSource(id, { type: "geojson", data: { type: "FeatureCollection",
        features: rows.map(row => ({ type: "Feature", properties: { id: row.province_id },
          geometry: { type: "Point", coordinates: row.centroid_wgs84 } })) } });
      map.addLayer({ id, source: id, type: "circle", paint: { "circle-radius": 3.5,
        "circle-color": "#529bc3", "circle-stroke-width": 1, "circle-stroke-color": "#11334a" } },
        map.getLayer("af-firms-historical") ? "af-firms-historical" : undefined);
    }
    if (map.isStyleLoaded() || map.getSource("af-selection")) sync();
    let removed = false;
    const dispose = () => { removed = true; };
    map.on("remove", dispose);
    map.on("style.load", sync);
    return () => {
      map.off("style.load", sync);
      map.off("remove", dispose);
      if (removed) return;
      if (map.getLayer(id)) map.removeLayer(id);
      if (map.getSource(id)) map.removeSource(id);
    };
  }, [map, rows]);
  return result;
}

export function ProvincePicker({ result, fit, t }: {
  result: ReturnType<typeof useProvinces>; fit: (bounds?: Bounds) => void; t: Translate;
}) {
  const [selected, select] = useState("");
  const data = result.data;
  if (!data) return <p role="status">{result.status === "loading" ? t("İller yükleniyor…", "Loading provinces…") : "NOT_AVAILABLE"}</p>;
  return <div className="province-picker">
    <SelectField label={t("İl referansı", "Province reference")} value={selected}
      values={[["", "Türkiye"], ...data.provinces.map((row): [string,string] =>
        [row.province_id, t(row.name_tr, row.name_en)])]}
      onChange={value => { select(value); fit(data.provinces.find(row => row.province_id === value)?.bbox_wgs84); }}/>
    <p>{data.provinces.length} · {t("Geometrik merkezler gözlem değildir.", "Geometric centroids are not observations.")}</p>
    <details><summary>geoBoundaries · CC BY-SA 2.0</summary>
      <p>ADM1 · {data.source_sha256}</p>
      <p>{t("Yanıt zamanı", "Response time")} · {data.generated}</p>
    </details>
  </div>;
}
