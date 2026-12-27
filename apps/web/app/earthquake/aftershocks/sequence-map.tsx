"use client";

import dynamic from "next/dynamic";
import { useEffect, useMemo, useRef, useState } from "react";
import type { Feature, FeatureCollection, LineString, Point } from "geojson";
import type { Sequence } from "../../../lib/earthquake-aftershocks";
import { useIntegration } from "../labs/use-research-read";
import { ResearchState } from "../research/shared";
import { Metrics, Records, Panel, numeric, type View } from "../labs/shared";
import { useAftershock } from "./use-aftershocks";

const LabMap = dynamic(() => import("../labs/lab-map").then((mod) => mod.LabMap), { ssr: false });
const degrees = 180 / Math.PI;
const earthRadiusKm = 6371.0088;

function radiusRing(sequence: Sequence) {
  const latitude = sequence.mainshock_latitude / degrees;
  const longitude = sequence.mainshock_longitude / degrees;
  const distance = sequence.spatial_radius_km / earthRadiusKm;
  return Array.from({ length: 65 }, (_, index) => {
    const angle = (index % 64) * Math.PI / 32;
    const lat = Math.asin(Math.sin(latitude) * Math.cos(distance) + Math.cos(latitude) * Math.sin(distance) * Math.cos(angle));
    const lon = longitude + Math.atan2(Math.sin(angle) * Math.sin(distance) * Math.cos(latitude),
      Math.cos(distance) - Math.sin(latitude) * Math.sin(lat));
    return [lon * degrees, lat * degrees];
  });
}

export function SequenceMap({ selected, model }: { selected: Sequence; model: View }) {
  const { t, locale } = model;
  const [visible, setVisible] = useState(false);
  const [showFaults, setShowFaults] = useState(false);
  const [offset, setOffset] = useState(0);
  const [eligibility, setEligibility] = useState("eligible");
  const [memberId, setMemberId] = useState("");
  const memberRead = useIntegration("afterMembers", visible ? `/${selected.id}?eligibility=${eligibility}&offset=${offset}` : null);
  const record = memberRead.data?.sequence_id === selected.id && memberRead.data.snapshot_label === selected.snapshot_label &&
    memberRead.data.mainshock.canonical_event_id === selected.mainshock_event_id ? memberRead.data : undefined;
  const members = record?.members;
  const current = members?.find(row => row.canonical_event_id === memberId);
  const anchor = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const node = anchor.current;
    if (!node) return;
    const observer = new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) return;
      setVisible(true);
      observer.disconnect();
    }, { rootMargin: "100px" });
    observer.observe(node);
    return () => observer.disconnect();
  }, []);
  const aois = useAftershock("aois", visible ? "" : null);
  const datasets = useAftershock("faultDatasets", showFaults ? "" : null);
  const event = useAftershock("event", `/${selected.mainshock_event_id}`);
  const main = event.data?.item;
  const depth = main && main.canonical_event_id === selected.mainshock_event_id &&
    Date.parse(main.origin_time) === Date.parse(selected.mainshock_origin_time) &&
    main.preferred_provider.toLowerCase() === selected.mainshock_provider.toLowerCase() &&
    Math.abs(main.latitude - selected.mainshock_latitude) < 0.000001 &&
    Math.abs(main.longitude - selected.mainshock_longitude) < 0.000001 ? main.depth_km : null;
  const ring = useMemo(() => radiusRing(selected), [selected]);
  const bounds = useMemo<[number, number, number, number]>(() => [
    Math.min(...ring.map(([x]) => x)), Math.min(...ring.map(([, y]) => y)),
    Math.max(...ring.map(([x]) => x)), Math.max(...ring.map(([, y]) => y)),
  ], [ring]);
  const dataset = datasets.data?.items.find((row) => row.license_spdx === "CC-BY-SA-4.0");
  const faultQuery = showFaults && dataset && bounds[0] >= -180 && bounds[2] <= 180 ? `?${new URLSearchParams({
    dataset_id: dataset.id, west: bounds[0].toFixed(6), south: bounds[1].toFixed(6), east: bounds[2].toFixed(6), north: bounds[3].toFixed(6),
  })}` : null;
  const faultRead = useAftershock("faults", faultQuery);
  const faults = showFaults && faultRead.data?.metadata.dataset_id === dataset?.id &&
    faultRead.data?.metadata.license_spdx === "CC-BY-SA-4.0" ? faultRead.data : undefined;
  const aoi = aois.data?.items.find((row) => row.key === selected.aoi_code);
  const features = useMemo<FeatureCollection>(() => {
    const mainshock: Feature<Point> = {
      type: "Feature", geometry: { type: "Point", coordinates: [selected.mainshock_longitude, selected.mainshock_latitude] },
      properties: { kind: "mainshock", id: selected.mainshock_event_id },
    };
    const radius: Feature<LineString> = { type: "Feature", geometry: { type: "LineString", coordinates: ring }, properties: { kind: "search-radius" } };
    const aoiLine: Feature<LineString>[] = aoi ? [{
      type: "Feature", properties: { kind: "aoi" }, geometry: { type: "LineString", coordinates: [
        [aoi.west, aoi.south], [aoi.east, aoi.south], [aoi.east, aoi.north], [aoi.west, aoi.north], [aoi.west, aoi.south],
      ] },
    }] : [];
    return { type: "FeatureCollection", features: [
      ...aoiLine, ...faults?.features.map(({ geometry }): Feature => ({ type: "Feature", geometry, properties: { kind: "fault" } })) ?? [],
      radius, mainshock, ...(members ?? []).map((row): Feature<Point> => ({
        type: "Feature", geometry: { type: "Point", coordinates: [row.longitude, row.latitude] },
        properties: { kind: row.eligibility_status === "ELIGIBLE" ? "eligible" :
          row.eligibility_status === "EXCLUDED_BELOW_MC" ? "below-mc" : "noise", id: row.canonical_event_id },
      })),
    ] };
  }, [aoi, faults, ring, selected, members]);
  return <Panel wide title={t("Dizi haritası", "Sequence map")}
    description={t("Kayıtlı ana şok episantrı ve kohortun mekânsal arama sınırı.", "Recorded mainshock epicentre and the cohort’s spatial search limit.")}>
    <div className="lab-explorer aftershock-map" ref={anchor}>
      <div>
        {visible ? <LabMap data={features} model={model} fitBounds={bounds} selected={current?.canonical_event_id ?? selected.mainshock_event_id} pick={setMemberId}
          title={t("Ana şok ve arama yarıçapı haritası", "Mainshock and search radius map")}/> :
          <div className="lab-map-frame" aria-hidden="true"/>}
        <ul className="lab-map-legend">
          <li data-grade="point">{t("Ana şok", "Mainshock")}</li>
          <li data-grade="valid">{t("Uyuma uygun olay", "Fit-eligible event")}</li>
          <li data-grade="fault">{t("Mc altı aday", "Below-Mc candidate")}</li>
          {members?.some(row => row.eligibility_status === "EXCLUDED_MISSING_MAGNITUDE") &&
            <li data-grade="noise">{t("Büyüklüğü bilinmeyen", "Unknown magnitude")}</li>}
          <li data-grade="search-radius">{t("Arama yarıçapı", "Search radius")}</li>
          {aoi && <li data-grade="valid">{t("Araştırma alanı sınırı", "Study area bounds")}</li>}
          {!!faults?.features.length && <li data-grade="fault">GEM GAF-DB</li>}
        </ul>
      </div>
      <div>
        <h3>{t("Ana şok konumu", "Mainshock location")}</h3>
        <Metrics items={[
          [t("Enlem", "Latitude"), `${numeric(locale, selected.mainshock_latitude, 5)}°`],
          [t("Boylam", "Longitude"), `${numeric(locale, selected.mainshock_longitude, 5)}°`],
          [t("Derinlik", "Depth"), depth == null ? null : `${numeric(locale, depth, 2)} km`],
          [t("Araştırma alanı", "Study area"), selected.aoi_code],
        ]}/>
        <p className="lab-copy">{t("Kesikli sınır seçime uygulanan jeodezik arama yarıçapıdır. Kırık boyutu ayrı bir geometri gerektirir.",
          "The dashed boundary is the geodesic search radius used for selection. Rupture extent requires separate geometry.")}</p>
        {visible && <>
          <label className="lab-field">{t("Üyelik kapsamı", "Membership scope")}<select value={eligibility} onChange={e => { setEligibility(e.target.value); setOffset(0); setMemberId(""); }}>
            <option value="eligible">{t("Uyuma uygun", "Fit eligible")}</option>
            <option value="excluded">{t("Uyum dışı", "Excluded from fit")}</option><option value="all">{t("Tüm adaylar", "All candidates")}</option>
          </select></label>
          {record ? <>
            <p>{numeric(locale,record.returned_count)} / {numeric(locale,record.total_matched)} {t("eşleşen olay", "matching events")}</p>
            {current && <Metrics items={[[t("Olay kimliği", "Event ID"), current.canonical_event_id],
              [t("Zaman · UTC", "Time · UTC"), current.origin_time], [t("Geçen gün", "Elapsed days"), numeric(locale,current.elapsed_days)],
              [t("Büyüklük", "Magnitude"), numeric(locale,current.magnitude)], [t("Derinlik · km", "Depth · km"), numeric(locale,current.depth_km)],
              [t("Üyelik", "Membership"), current.eligibility_status]]}/>}
            <button disabled={!offset} onClick={() => setOffset(Math.max(0,offset-250))}>{t("Önceki üyeler", "Previous members")}</button>
            <button disabled={record.next_offset === null} onClick={() => record.next_offset !== null && setOffset(record.next_offset)}>{t("Sonraki üyeler", "Next members")}</button>
            <details className="lab-disclosure"><summary>{t("Olay tablosu", "Event table")}</summary>
              <Records caption={t("Yüklenen artçı üyeleri", "Loaded aftershock members")} columns={[t("Olay", "Event"),t("Geçen gün", "Elapsed days"),"M","km",t("Üyelik", "Membership")]}
                rows={(members ?? []).map(row => [<button key={row.canonical_event_id} onClick={() => setMemberId(row.canonical_event_id)}>{row.canonical_event_id.slice(0,8)}</button>,
                  numeric(locale,row.elapsed_days), numeric(locale,row.magnitude), numeric(locale,row.depth_km), row.eligibility_status])}/>
            </details>
          </> : <ResearchState model={model} read={memberRead} empty={t("Üye kaydı yok.", "No member records.")}/>}
        </>}
        <label className="lab-check"><input type="checkbox" checked={showFaults} onChange={(event) => setShowFaults(event.target.checked)}/>
          {t("GEM yüzey fay izleri", "GEM surface fault traces")}</label>
        {showFaults && <p className="lab-source-text" role="status">{datasets.status === "loading" || (faultQuery && faultRead.status === "loading") ?
          t("Fay izleri yükleniyor…", "Loading fault traces…") : faults?.features.length ?
            `${faults.metadata.attribution} · ${faults.metadata.license_spdx} · DOI ${faults.metadata.doi}${faults.metadata.truncated ? t(" · Sınırlı kapsam", " · Bounded coverage") : ""}` :
            t("Bu alan için fay geometrisi kullanılamıyor.", "Fault geometry is unavailable for this area.")}</p>}
      </div>
    </div>
  </Panel>;
}
