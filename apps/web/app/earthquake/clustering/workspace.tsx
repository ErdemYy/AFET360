"use client";

import dynamic from "next/dynamic";
import { useMemo, useState } from "react";
import type { Feature, FeatureCollection } from "geojson";
import type { ClusterRun, LabData } from "../../../lib/earthquake-labs";
import { faultDatasets, faultMap } from "../../../lib/earthquake-atlas";
import { useAtlasRead } from "../atlas/use-atlas";
import { useIntegration } from "../labs/use-research-read";
import { ResearchState } from "../research/shared";
import { Tag } from "../panels";
import type { Bounds } from "../../workspace/map-view";
import { cohortQuery, Laboratory, LoadState, Metrics, numeric, Panel, Parameters, Records, runQuery, useLab, utc, type View } from "../labs/shared";

const LabMap = dynamic(() => import("../labs/lab-map").then((module) => module.LabMap), { ssr: false });
type Cluster = LabData<"clusters">["clusters"][number];
const clusterPageSize = 50;
const memberPageSize = 25;

export function ClusteringLaboratory() {
  return <Laboratory<ClusterRun> kind="clustering" runs={(run, model) => <Results run={run} model={model}/>}/>;
}

function Results({ run, model }: { run: ClusterRun; model: View }) {
  const { t, locale } = model;
  const detail = useLab("clusterRun", `/${run.id}`);
  const current = detail.data?.run.id === run.id && detail.data.run.snapshot_label === run.snapshot_label &&
    detail.data.run.aoi_code === run.aoi_code ? detail.data.run : undefined;
  const n = (v: number | null | undefined) => numeric(locale, v);
  const nRatio = new Intl.NumberFormat(locale, { style: "percent", maximumFractionDigits: 1 }).format(run.noise_ratio);
  const approximation = current?.configuration_payload.approximation_status;
  return <div className="lab-grid">
    <Explorer run={run} model={model}/>
    <Panel id="cluster-method" title={t("Bilimsel çalışma ve yöntem", "Scientific run and method")} wide>
      {current ? <>
        <div className="lab-stat lab-method-stat"><strong>{current.algorithm}</strong><Tag tone={current.scientific_status === "VALID" ? "good" : "limited"}>{current.scientific_status}</Tag></div>
        <Metrics items={[
          [t("Olay", "Events"), n(current.event_count)], [t("Küme", "Clusters"), n(current.cluster_count)],
          [t("Gürültü · olay", "Noise · events"), n(current.noise_count)], [t("Gürültü oranı", "Noise ratio"), nRatio],
          [t("Büyüklük eşiği", "Magnitude threshold"), n(current.magnitude_threshold)], [t("Mc durumu", "Mc status"), current.mc_status],
          [t("Yöntem sürümü", "Method version"), current.algorithm_version],
        ]}/>
        {typeof approximation === "string" && <p className="lab-copy"><code>{approximation}</code> · {
          approximation === "EXACT_PRIM_MST" ? t("Kayıtlı örneklemde tam Prim karşılıklı erişilebilirlik ağacı (N ≤ 2.500).", "Exact Prim mutual-reachability tree for the persisted sample (N ≤ 2,500).") :
            approximation === "APPROXIMATE_SPARSE_KNN_MST" ? t("Seyrek k-en-yakın-komşu grafında yaklaşık ağaç. Tam çözüme eşdeğerliği gösterilmedi.", "Approximate tree from a sparse k-nearest-neighbour graph. Equivalence to the exact solution is unverified.") : ""
        }</p>}
        {approximation === "APPROXIMATE_SPARSE_KNN_MST" && <p className="lab-copy">{t(
          "Ege doğrulama alt örneklemi (N = 2.000), tam ve yaklaşık yöntem karşılaştırması: ARI 0,9850 · AMI 0,9897.",
          "Aegean validation subsample (N = 2,000), exact versus approximate: ARI 0.9850 · AMI 0.9897.")}</p>}
        <Parameters t={t} values={current.configuration_payload}/>
      </> : <LoadState read={detail} t={t}/>}
      <p className="lab-copy">{t("Arşiv özetleri tanımlı olsa bile çalışma seçici yalnızca yerel veritabanında kayıtlı çalışmaları listeler.",
        "The selector lists persisted local database runs. Additional runs may exist as archive summaries.")} <code>ARCHIVE_SUMMARY_ONLY</code></p>
    </Panel>
    <Studies run={run} model={model}/>
  </div>;
}

function Explorer({ run, model }: { run: ClusterRun; model: View }) {
  const { locale, t } = model;
  const [offset, setOffset] = useState(0);
  const [picked, select] = useState<string>();
  const [showFaults, toggleFaults] = useState(false);
  const list = useLab("clusters", `${runQuery(run.id)}&offset=${offset}`);
  const map = useLab("geo", runQuery(run.id));
  const [layer, setLayer] = useState("centroids");
  const [memberOffset, setMemberOffset] = useState(0);
  const memberRead = useIntegration("clusterPoints", layer === "centroids" ? null :
    `/${run.id}?offset=${memberOffset}&include_noise=${layer !== "assigned"}${layer === "noise" ? "&only_noise=true" : ""}`);
  const members = memberRead.data?.clustering_run_id === run.id && memberRead.data.snapshot_label === run.snapshot_label
    ? memberRead.data : undefined;
  const areas = useLab("areas");
  const area = areas.data?.items.find((value) => value.key === run.aoi_code);
  const bounds = useMemo<Bounds | undefined>(() => area ? [area.west, area.south, area.east, area.north] : undefined, [area]);
  const datasets = useAtlasRead(showFaults ? "fault-datasets" : "", faultDatasets);
  const dataset = datasets.data?.items.find((row) => row.license_spdx === "CC-BY-SA-4.0");
  const faultParams = showFaults && dataset && bounds ? new URLSearchParams({
    dataset_id: dataset.id, west: String(bounds[0]), south: String(bounds[1]), east: String(bounds[2]), north: String(bounds[3]),
  }) : undefined;
  const faults = useAtlasRead(faultParams ? `faults?${faultParams}` : "", faultMap);
  const clusters = list.data?.offset === offset ? list.data.clusters.filter((row) => row.clustering_run_id === run.id) : [];
  const candidate = clusters.find((record) => record.id === picked) ?? clusters[0];
  const current = picked ? candidate?.id === picked ? candidate : undefined : candidate;
  const features = useMemo<FeatureCollection>(() => {
    const points: Feature[] = (map.data?.features ?? []).filter((row) =>
      row.properties.clustering_run_id === run.id && row.id === row.properties.cluster_id)
      .map((row) => ({ ...row, properties: { id: row.id, event_count: row.properties.event_count } }));
    if (layer !== "centroids") {
      points.splice(0, points.length, ...(members?.features ?? []).map(row => ({
        ...row, properties: { ...row.properties, id: row.properties.cluster_id, kind: row.properties.cluster_id ? "eligible" : "noise" },
      })));
    }
    if (bounds) {
      const [west, south, east, north] = bounds;
      points.push({ type: "Feature", properties: { kind: "aoi" },
        geometry: { type: "LineString", coordinates: [[west, south], [east, south], [east, north], [west, north], [west, south]] } });
    }
    if (showFaults && faults.data) points.push(...faults.data.features.map(({ geometry }) => ({
      type: "Feature" as const, properties: { kind: "fault" }, geometry,
    })));
    return { type: "FeatureCollection", features: points };
  }, [map.data, run.id, bounds, faults.data, showFaults, layer, members]);
  const n = (v: number | null) => numeric(locale, v);
  function pickMap(id: string) {
    const index = map.data?.features.findIndex((feature) => feature.id === id) ?? -1;
    if (index !== -1) {
      select(id);
      setOffset(Math.floor(index / clusterPageSize) * clusterPageSize);
    }
  }
  function page(value: number) {
    select(undefined);
    setOffset(value);
  }
  const canNext = !!list.data && offset + list.data.count < run.cluster_count && clusters.length === clusterPageSize;
  return <Panel id="scientific-clusters" title={t("Bilimsel küme keşfi", "Scientific cluster explorer")} wide
    description={`${run.algorithm} · ${n(run.cluster_count)} ${t("küme", "clusters")} · ${t(
      "Kayıtlı küme merkezleri, üyeler ve gürültü olayları.",
      "Persisted cluster centroids, members and noise events.")}`}>
    <div className="lab-explorer">
      <div>
        <label className="lab-field"><span id="cluster-map-display">{t("Harita gösterimi", "Map display")}</span><select aria-labelledby="cluster-map-display" value={layer} onChange={e => { setLayer(e.target.value); setMemberOffset(0); }}>
          <option value="centroids">{t("Küme merkezleri", "Cluster centroids")}</option>
          <option value="all">{t("Üyeler ve gürültü", "Members and noise")}</option>
          <option value="assigned">{t("Yalnız üyeler", "Assigned only")}</option>
          <option value="noise">{t("Yalnız gürültü", "Noise only")}</option>
        </select></label>
        {(layer === "centroids" ? map.data : members) ? <>
          <LabMap model={model} data={features} title={layer === "centroids" ? t("Bilimsel küme merkezleri", "Scientific cluster centroids") : t("Küme üyeleri ve gürültü", "Cluster members and noise")} fitBounds={bounds}
            selected={current?.id ?? picked} pick={pickMap}/>
          <ul className="lab-map-legend">{layer === "centroids" ? <li data-grade="point">{t("Küme merkezi", "Cluster centroid")}</li> : <>
            <li data-grade="valid">{t("Atanmış üye", "Assigned member")}</li><li data-grade="noise">{t("Gürültü", "Noise")}</li>
          </>}
            {bounds && <li data-grade="valid">{t("AOI sınırı", "AOI extent")}</li>}
            {!!faults.data?.features.length && <li data-grade="fault">GEM GAF-DB</li>}</ul>
          {layer === "centroids" && <p className="lab-copy">{t("Haritadaki merkez", "Mapped centroids")} {n(map.data?.count ?? null)} / {n(run.cluster_count)}</p>}
          {layer !== "centroids" && members && <>
            <p>{n(members.returned_count)} / {n(members.total_matched)} · {n(members.missing_geometry_count)} {t("eksik geometri", "missing geometries")}</p>
            <button disabled={!memberOffset} onClick={() => setMemberOffset(Math.max(0,memberOffset-250))}>{t("Önceki üyeler", "Previous members")}</button>
            <button disabled={members.next_offset === null} onClick={() => members.next_offset !== null && setMemberOffset(members.next_offset)}>{t("Sonraki üyeler", "Next members")}</button>
          </>}
          {bounds && <label className="lab-check"><input type="checkbox" checked={showFaults} onChange={(event) => toggleFaults(event.target.checked)}/>{t("GEM yüzey fay izleri", "GEM surface fault traces")}</label>}
          {showFaults && <p className="lab-copy">{(datasets.loading || faults.loading) ? t("Fay izleri yükleniyor…", "Loading fault traces…") :
            faults.data?.features.length ? "GEM Global Active Faults Database · CC BY-SA 4.0" : t("Bu alan için fay geometrisi kullanılamıyor.", "Fault geometry is unavailable for this area.")}</p>}
        </> : layer === "centroids" ? <LoadState read={map} t={t}/> : <ResearchState read={memberRead} model={model} empty={t("Üye geometrisi yok.", "No member geometry.")}/> }
      </div>
      <div>
        {clusters.length ? <>
          <label className="lab-field">{t("Küme seç", "Select cluster")}<select value={current?.id ?? ""} onChange={(event) => select(event.target.value)}>
            {!current && <option value="">—</option>}
            {clusters.map((row) => <option value={row.id} key={row.id}>#{row.cluster_label} · {n(row.event_count)} {t("olay", "events")}</option>)}
          </select></label>
          {current && <ClusterInspector cluster={current} run={run} model={model} key={current.id}/>}
        </> : <LoadState read={list} t={t}/>}
        <div className="lab-page-controls">
          {offset > 0 && <button onClick={() => page(offset - clusterPageSize)}>{t("Önceki kümeler", "Previous clusters")}</button>}
          {canNext && <button onClick={() => page(offset + clusterPageSize)}>{t("Sonraki kümeler", "Next clusters")}</button>}
        </div>
      </div>
    </div>
  </Panel>;
}

function ClusterInspector({ cluster, run, model }: { cluster: Cluster; run: ClusterRun; model: View }) {
  const { t, locale } = model;
  const [expanded, setExpanded] = useState(false);
  const [offset, setOffset] = useState(0);
  const details = useIntegration("clusterDetails", `/${cluster.id}`);
  const summary = details.data?.cluster_id === cluster.id && details.data.clustering_run_id === run.id ? details.data : undefined;
  const state = useLab("members", expanded ? `/${cluster.id}?offset=${offset}` : null);
  const members = state.data?.cluster_id === cluster.id && state.data.offset === offset ?
    state.data.members.filter((row) => row.cluster_id === cluster.id && row.clustering_run_id === run.id) : [];
  const n = (v: number | null) => numeric(locale, v);
  const next = offset + members.length < cluster.event_count && members.length === memberPageSize;
  return <>
    <Metrics items={[
      [t("Küme kimliği", "Cluster ID"), <code key="cluster">{cluster.id}</code>],
      [t("Yöntem / çalışma", "Method / run"), <span key="method">{run.algorithm} · <code>{run.id}</code></span>],
      [t("Olay · çekirdek · sınır", "Events · core · border"), `${n(cluster.event_count)} · ${n(cluster.core_count)} · ${n(cluster.border_count)}`],
      [t("Zaman · UTC", "Time · UTC"), `${utc(locale, cluster.temporal_start)} – ${utc(locale, cluster.temporal_end)}`],
      [t("Süre · gün", "Duration · days"), n(cluster.duration_days)],
      [t("Merkez · enlem / boylam", "Centroid · lat / lon"), `${n(cluster.centroid_lat)} / ${n(cluster.centroid_lon)}`],
      [t("Uzamsal yarıçap · km", "Spatial radius · km"), n(cluster.spatial_radius_km)],
      [t("En büyük / ortalama M", "Maximum / mean M"), `${n(cluster.max_magnitude)} / ${n(cluster.mean_magnitude)}`],
      [t("Ort. üyelik", "Mean membership"), n(cluster.mean_membership_strength)],
      [t("Kalıcılık", "Persistence"), n(cluster.persistence)], [t("Kararlılık", "Stability"), cluster.stability_status],
    ]}/>
    {summary && <details className="lab-disclosure"><summary>{t("Üye özetleri ve fay yakınlığı", "Member summaries and fault proximity")}</summary>
      <Metrics items={[
        [t("Büyüklük · min / medyan / maks", "Magnitude · min / median / max"), ["min","median","max"].map(key => String(summary.magnitude_distribution[key] ?? "—")).join(" / ")],
        [t("Derinlik · min / medyan / maks · km", "Depth · min / median / max · km"), ["min","median","max"].map(key => String(summary.depth_distribution_km[key] ?? "—")).join(" / ")],
        [t("Fay mesafesi · medyan · km", "Fault distance · median · km"), String(summary.fault_proximity_2d_surface_km.median ?? "—")],
        [t("Fay mesafesi örneği", "Fault-distance sample"), String(summary.fault_proximity_2d_surface_km.available_count ?? "—")],
      ]}/>
    </details>}
    <details className="lab-disclosure" onToggle={(event) => setExpanded(event.currentTarget.open)}>
      <summary>{t("Küme üyeleri", "Cluster members")}</summary>
      {expanded && (members.length ? <>
        <p className="lab-copy" aria-live="polite">{n(offset + 1)}–{n(offset + members.length)} / {n(cluster.event_count)}</p>
        <Records caption={t("Küme üye kayıtları", "Cluster member records")}
          columns={[t("Olay", "Event"), t("Rol", "Role"), t("Üyelik", "Membership"), t("Çekirdek · km", "Core · km")]}
          rows={members.map((row) => [<code key={row.event_id}>{row.event_id}</code>, row.point_role, n(row.membership_strength), n(row.core_distance_km)])}/>
      </> : <LoadState read={state} t={t}/>)}
      <div className="lab-page-controls">
        {offset > 0 && <button onClick={() => setOffset(offset - memberPageSize)}>{t("Önceki üyeler", "Previous members")}</button>}
        {next && <button onClick={() => setOffset(offset + members.length)}>{t("Sonraki üyeler", "Next members")}</button>}
      </div>
    </details>
  </>;
}

function Studies({ run, model }: { run: ClusterRun; model: View }) {
  const { t, locale } = model;
  const q = cohortQuery(run);
  const stability = useLab("stability", `?${new URLSearchParams({ base_run_id: run.id })}`);
  const density = useLab("density", q);
  const moran = useLab("moran", q);
  const faults = useLab("faults", q);
  const n = (v: number | null | undefined) => numeric(locale, v, 6);
  const cohort = (v: { snapshot_label: string; aoi_code: string }) => v.snapshot_label === run.snapshot_label && v.aoi_code === run.aoi_code;
  const tests = stability.data?.results.filter((row) => row.base_run_id === run.id) ?? [];
  const surfaces = density.data?.density_runs.filter(cohort) ?? [];
  const moranStudies = moran.data?.studies.filter(cohort) ?? [];
  const models = faults.data?.studies.filter((row) => cohort(row) && row.clustering_run_id === run.id) ?? [];
  const missing = t("Bu çalışma için yerel veritabanında sonuç yok.", "No result in the local database for this run.") + " · NOT_PERSISTED_IN_DB";
  return <>
    <Panel id="stability" title={t("Küme kararlılığı", "Cluster stability")} description={t(
      "Parametre değişiklikleri, ortak olaylar ve kayıtlı ARI / AMI değerleri.", "Parameter perturbations, shared events and persisted ARI / AMI values.",
    )} wide>
      {tests.length ? <>
        <Records caption={t("Kararlılık karşılaştırmaları", "Stability comparisons")}
          columns={[t("Değişiklik", "Perturbation"), t("Parametre", "Parameter"), t("Ortak olay", "Shared events"), "ARI", "AMI", t("Küme · önce / sonra", "Clusters · base / changed"), t("Durum", "Status")]}
          rows={tests.map((row) => [row.perturbation_type, typeof row.perturbation_detail === "string" ? row.perturbation_detail : JSON.stringify(row.perturbation_detail), n(row.shared_event_count), n(row.adjusted_rand_index), n(row.adjusted_mutual_info),
            `${n(row.base_cluster_count)} / ${n(row.perturbed_cluster_count)}`, row.stability_status])}/>
      </> : <LoadState read={stability} t={t} empty={missing}/>}
    </Panel>
    <Panel id="density" title={t("KDE olay yoğunluğu", "KDE event density")}
      description={t("Kayıtlı kesit/AOI çalışması · olay/km²/yıl. KDE kohortu ayrıca belirtilir.", "Persisted snapshot/AOI study · events/km²/year. KDE cohort is shown separately.")}>
      {surfaces.length ? surfaces.map((row) => <Density key={row.id} data={row} model={model}/>) : <LoadState read={density} t={t} empty={missing}/>}
    </Panel>
    <Panel id="moran" title="Moran’s I" description={t(
      "Kayıtlı kesit/AOI çalışması · küresel mekânsal otokorelasyon. Yerel anlamlılık haritalanmaz.",
      "Persisted snapshot/AOI study · global spatial autocorrelation. Local significance is unavailable.",
    )}>
      {moranStudies.length ? moranStudies.map((row) => {
        const p = row.study_payload;
        return <div key={row.id} className="lab-study">
          <div className="lab-stat"><span>I</span><strong>{n(p.morans_i)}</strong><Tag tone="research">{row.scientific_status}</Tag></div>
          <Metrics items={[
            [t("Beklenen I", "Expected I"), n(p.expected_i)], [t("Permütasyon p", "Permutation p"), n(p.p_value_permutation)],
            ["z", n(p.z_score_permutation)], [t("Permütasyon / tohum", "Permutations / seed"), `${n(p.permutation_count)} / ${p.random_seed}`],
            [t("Ağırlıklar", "Weights"), `${p.weights_type} · ${p.weights_parameter}`], [t("Mekânsal destek", "Spatial support"), p.spatial_support],
            [t("Sıfır olmayan / toplam hücre", "Nonzero / total cells"), `${n(p.nonzero_cells)} / ${n(p.cell_count)}`],
            [t("Çalışma", "Study ID"), <code key="id">{row.id}</code>],
          ]}/>
          <p className="lab-source-text">{p.limitations}</p>
        </div>;
      }) : <LoadState read={moran} t={t} empty={missing}/>}
    </Panel>
    <Panel id="fault-association" title={t("Fay–küme ilişkisi", "Fault–cluster association")} wide description={t(
      "GEM yüzey izine iki boyutlu mesafe. EQ-H3 kısmi desteklidir. Nedensellik gösterilmemiştir.",
      "Two-dimensional distance to GEM surface traces. EQ-H3 has partial support. Causality is not established.",
    )}>
      {models.length ? models.map((row) => {
        const p = row.study_payload;
        return <div className="lab-study" key={row.id}>
          <div className="lab-stat lab-method-stat"><strong>{p.null_model_type}</strong><Tag tone="limited">{p.eq_h3_status}</Tag></div>
          <Metrics items={[
            [t("Etki büyüklüğü · km", "Effect size · km"), n(p.effect_size_km)],
            [t("Küme / gürültü medyanı · km", "Cluster / noise median · km"), `${n(p.observed_clustered_median_km)} / ${n(p.observed_noise_median_km)}`],
            [t("Null medyan · km", "Null median · km"), n(p.null_median_km)],
            [t("Null %95 GA · km", "Null 95% CI · km"), `${n(p.null_ci95_lower_km)} – ${n(p.null_ci95_upper_km)}`],
            [t("İki yönlü p / permütasyon", "Two-sided p / permutations"), `${n(p.p_value_two_sided)} / ${n(p.permutation_count)}`],
            [t("Rastgelelik tohumu", "Random seed"), n(p.random_seed)],
            [t("Küme üyesi / gürültü örneklemi", "Assigned / noise sample"), `${n(p.clustered_event_count)} / ${n(p.noise_event_count)}`],
            [t("Sınır / eksik kapsama", "Edge / missing coverage"), `${n(p.boundary_limited_count)} / ${n(p.missing_coverage_count)}`],
            [t("Kıyı sınıflaması", "Coast classification"), p.land_offshore_stratification],
            [t("Mesafe geometrisi", "Distance geometry"), p.distance_geometry], [t("Fay kesiti", "Fault snapshot"), p.fault_snapshot_label],
            [t("Çoklu karşılaştırma", "Multiple comparisons"), p.multiple_testing_policy],
          ]}/>
          {p.scientific_limitations && <p className="lab-copy" lang="en">{p.scientific_limitations}</p>}
        </div>;
      }) : <LoadState read={faults} t={t} empty={missing}/>}
      {models.length === 1 && <p className="lab-copy">{t("İkinci null model bu çalışmanın yerel API çıktısında kayıtlı değil.", "The second null model is unavailable in the local API for this run.")}</p>}
    </Panel>
  </>;
}

function Density({ data, model }: { data: LabData<"density">["density_runs"][number]; model: View }) {
  const { t, locale } = model;
  const [show, setShow] = useState(false);
  const { density_payload: p } = data;
  const n = (v: number | null | undefined) => numeric(locale, v, 6);
  const features = useMemo<FeatureCollection>(() => ({
    type: "FeatureCollection",
    features: (p.cells ?? []).map((cell) => ({
      type: "Feature", id: cell.cell_id,
      properties: { id: cell.cell_id, event_count: 1, density: cell.event_density_per_km2_yr,
        intensity: data.max_density > 0 ? Math.min(1, cell.event_density_per_km2_yr / data.max_density) : 0, kind: "density" },
      geometry: { type: "Point", coordinates: [cell.center_lon, cell.center_lat] },
    })),
  }), [p.cells, data.max_density]);
  return <div className="lab-study">
    <Metrics items={[
      [t("KDE kohortu", "KDE cohort"), data.magnitude_cohort], [t("Eşik", "Threshold"), n(data.magnitude_threshold)],
      [t("Olay / gözlem yılı", "Events / observation years"), `${n(data.event_count)} / ${n(data.observation_years)}`],
      [t("Bant genişliği · km", "Bandwidth · km"), n(data.bandwidth_km)], [t("Izgara aralığı · °", "Grid spacing · °"), n(data.spatial_resolution_deg)],
      [t("Maksimum / ortalama", "Maximum / mean"), `${n(data.max_density)} / ${n(data.mean_density)}`],
      [t("Çekirdek / mesafe", "Kernel / distance"), `${data.kernel_type} / ${p.distance_metric}`],
      [t("Kenar düzeltmesi", "Edge correction"), p.edge_correction_method], [t("Hücre", "Cells"), n(p.cells?.length)],
    ]}/>
    {!!p.cells?.length && <details className="lab-disclosure" onToggle={(event) => setShow(event.currentTarget.open)}>
      <summary>{t("Yoğunluk hücreleri", "Density cells")}</summary>
      {show && <>
        <LabMap model={model} data={features} title={t("KDE hücre merkezleri", "KDE cell centres")}/>
        <p className="lab-copy">{t("Nokta tonu kayıtlı hücre yoğunluğu ile artar.", "Point intensity increases with persisted cell density.")}</p>
        <Records caption={t("KDE ızgara değerleri", "KDE grid values")}
          columns={[t("Hücre", "Cell"), t("Enlem", "Latitude"), t("Boylam", "Longitude"), t("Olay/km²/yıl", "Events/km²/year"), t("AOI kenarı", "AOI edge")]}
          rows={p.cells.map((row) => [row.cell_id, n(row.center_lat), n(row.center_lon), n(row.event_density_per_km2_yr), row.is_aoi_edge ? t("Evet", "Yes") : t("Hayır", "No")])}/>
      </>}
    </details>}
    {!p.cells?.length && <p className="lab-copy">{t("Yalnızca özet yayımlanmış. Izgara kaydı yok.", "Only the summary is available. No grid record.")}</p>}
  </div>;
}
