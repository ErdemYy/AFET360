"use client";

import { Activity, ArrowRight, Boxes, Database } from "lucide-react";
import { useEffect, useId, useState, type ReactNode } from "react";
import { labSchemas, type LabData, type LabKey, type LaboratoryRun } from "../../../lib/earthquake-labs";
import { Boundaries, Tag } from "../panels";
import { ResearchHeader, ResearchRail, useResearchView } from "../research-nav";

export type View = ReturnType<typeof useResearchView>;
export type Translate = View["t"];
export type Read<T> = { status: "loading" | "missing" | "error"; data?: undefined } | { status: "ready"; data: T };
export function useLab<K extends LabKey>(key: K, query?: string | null): Read<LabData<K>> & { retry: () => void } {
  const [attempt, setAttempt] = useState(0);
  const path = query === null ? null : `${key}${query ?? ""}`;
  const identity = `${path}|${attempt}`;
  const [state, setState] = useState<{ id: string; value: Read<LabData<K>> }>();
  useEffect(() => {
    if (!path) return;
    const controller = new AbortController();
    const update = (value: Read<LabData<K>>) => {
      if (!controller.signal.aborted) setState({ id: identity, value });
    };
    async function load() {
      const response = await fetch(`/api/earthquake/labs/${path}`, {
        signal: AbortSignal.any([controller.signal, AbortSignal.timeout(8500)]), cache: "no-store", redirect: "error",
      });
      if (response.status === 404) return update({ status: "missing" });
      if (!response.ok) throw new Error(String(response.status));
      const parsed = labSchemas[key].parse(await response.json()) as LabData<K>;
      update({ status: "ready", data: parsed });
    }
    void load().catch(() => update({ status: "error" }));
    return () => controller.abort();
  }, [identity, path, key]);
  const value = path && state?.id === identity ? state.value : { status: "loading" as const };
  return { ...value, retry: () => setAttempt((previous) => previous + 1) };
}

export function scoped<T extends { run_id: string; snapshot_label: string; aoi_code: string }>(
  read: Read<T> & { retry: () => void }, run: LaboratoryRun,
) {
  const v = read.data;
  return v && (v.run_id !== run.id || v.snapshot_label !== run.snapshot_label || v.aoi_code !== run.aoi_code)
    ? { status: "error" as const, retry: read.retry } : read;
}

export const runQuery = (id: string) => `?${new URLSearchParams({ run_id: id })}`;
export const cohortQuery = (run: LaboratoryRun) => `?${new URLSearchParams({ snapshot_label: run.snapshot_label, aoi_code: run.aoi_code })}`;
export const numeric = (locale: View["locale"], value: number | null | undefined, digits = 4) =>
  value == null ? "—" : new Intl.NumberFormat(locale, { maximumFractionDigits: digits }).format(value);
export const utc = (locale: View["locale"], value: string | null | undefined, withTime = false) =>
  value == null ? "—" : new Intl.DateTimeFormat(locale, { dateStyle: "medium", timeZone: "UTC",
    ...(withTime ? { timeStyle: "short" } : {}) }).format(new Date(value));

export function LoadState({ read, t, empty }: { read: Read<unknown> & { retry: () => void }; t: Translate; empty?: string }) {
  if (read.status === "loading") return <p className="lab-status" role="status">{t("Araştırma verileri yükleniyor…", "Loading research data…")}</p>;
  if (read.status === "error") return <div className="lab-status" role="status"><span>{t("Veri veya sözleşme doğrulanamadı.", "Data or contract could not be verified.")}</span> <button onClick={read.retry}>{t("Tekrar dene", "Retry")}</button></div>;
  return <p className="lab-status">{empty ?? t("Bu kapsam için kayıtlı araştırma sonucu yok.", "No persisted research result for this scope.")}</p>;
}

export function Panel({ title, description, children, id, wide }: { title: string; description?: string; children: ReactNode; id?: string; wide?: boolean }) {
  const generated = useId();
  const label = id ? `${id}-heading` : generated;
  return <section id={id} className={`lab-panel${wide ? " lab-wide" : ""}`} aria-labelledby={label}>
    <header><h2 id={label}>{title}</h2>{description && <p>{description}</p>}</header>{children}
  </section>;
}

export function Metrics({ items }: { items: [string, ReactNode][] }) {
  return <dl className="lab-metrics">{items.map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value ?? "—"}</dd></div>)}</dl>;
}

export function Records({ caption, columns, rows }: { caption: string; columns: string[]; rows: ReactNode[][] }) {
  return <div className="lab-table-scroll" role="region" aria-label={caption} tabIndex={0}><table className="lab-table">
    <caption className="lab-visually-hidden">{caption}</caption>
    <thead><tr>{columns.map((column) => <th key={column} scope="col">{column}</th>)}</tr></thead>
    <tbody>{rows.map(([name, ...values], index) => <tr key={index}><th scope="row">{name}</th>
      {values.map((value, cell) => <td key={cell}>{value ?? "—"}</td>)}</tr>)}</tbody>
  </table></div>;
}

export function Parameters({ values, t }: { values: Record<string, unknown>; t: Translate }) {
  return <details className="lab-disclosure"><summary>{t("Yöntem parametreleri", "Method parameters")}</summary>
    <Metrics items={Object.entries(values).map(([key, value]) => [key,
      <code key={key}>{value == null ? "—" : typeof value === "object" ? JSON.stringify(value) : String(value)}</code>])}/>
  </details>;
}

function RunContext({ run, model }: { run: LaboratoryRun; model: View }) {
  const { t, locale } = model;
  const analysis = "cohort_id" in run ? run : undefined;
  const cluster = "provider_cohort" in run ? run : undefined;
  const n = (v: number | null | undefined) => numeric(locale, v);
  return <div className="lab-provenance">
    <div className="lab-run-summary">
      <div><Database size={19}/><span>{t("Etkin veri kesiti", "Active data snapshot")}</span><strong>{run.snapshot_label}</strong></div>
      <Metrics items={[
        [t("Araştırma alanı", "Study area"), run.aoi_code],
        [t("Gözlem dönemi · UTC", "Observation window · UTC"), `${utc(locale, run.start_time)} – ${utc(locale, run.end_time)}`],
        [t("Büyüklük ailesi", "Magnitude family"), run.magnitude_type_group],
        [t("Örneklem", "Sample"), n(analysis?.eligible_records ?? cluster?.event_count)],
      ]}/>
    </div>
    <details className="lab-disclosure"><summary>{t("Kohort, sürüm ve veri kökeni", "Cohort, version and provenance")}</summary>
      <Metrics items={[
        [t("Çalışma kimliği", "Run ID"), <code key="run">{run.id}</code>],
        [t("Kohort", "Cohort"), <code key="cohort">{analysis?.cohort_id ?? cluster?.provider_cohort}</code>],
        [t("Uzlaştırma", "Reconciliation"), run.reconciliation_policy],
        [t("Oluşturulma · UTC", "Created · UTC"), utc(locale, run.created_at, true)],
        [t("Girdi SHA-256", "Input SHA-256"), <code key="input">{run.input_checksum}</code>],
        [t("Çıktı SHA-256", "Output SHA-256"), <code key="output">{run.output_checksum}</code>],
        ...(analysis ? [
          [t("Gözlem süresi · yıl", "Observation exposure · years"), n(analysis.observation_years)],
          [t("Edinim tabanı", "Acquisition floor"), n(analysis.acquisition_magnitude_floor)],
          [t("Hariç tutulan / toplam", "Excluded / total"), `${n(analysis.excluded_records)} / ${n(analysis.total_records)}`],
          [t("Derinlik politikası", "Depth policy"), analysis.depth_policy],
        ] as [string, ReactNode][] : []),
      ]}/>
    </details>
  </div>;
}

export function Laboratory<K extends LaboratoryRun>({ kind, runs, children }: {
  kind: "seismicity" | "clustering";
  runs: (selected: K, model: View) => ReactNode;
  children?: ReactNode;
}) {
  const model = useResearchView();
  const { t, dark, requested } = model;
  const list = useLab(kind === "seismicity" ? "analysisRuns" : "clusterRuns",
    kind === "clustering" ? "?include_approximate=true" : undefined);
  const [pick, setPick] = useState<string>();
  const all = list.data ? "items" in list.data ? list.data.items : list.data.runs : [];
  const matching = model.ready ? all.filter((run) => !requested || run.snapshot_label === requested) : [];
  const defaultRun = kind === "clustering" ?
    [...matching].filter((item) => !("configuration_payload" in item) ||
      item.configuration_payload.approximation_status !== "APPROXIMATE_SPARSE_KNN_MST")
      .sort((a, b) => ("event_count" in b ? b.event_count : 0) - ("event_count" in a ? a.event_count : 0))[0] ?? matching[0] : matching[0];
  const run = (matching.find((candidate) => candidate.id === pick) ?? defaultRun) as K | undefined;
  const title = kind === "seismicity" ? t("Sismisite Laboratuvarı", "Seismicity Laboratory") : t("Mekânsal Kümelendirme", "Spatial Clustering");
  const Icon = kind === "seismicity" ? Activity : Boxes;
  return <div className="eq eq-lab" data-theme={dark ? "dark" : "light"}>
    <ResearchHeader model={model} target="lab-main" snapshot={run?.snapshot_label ?? requested ?? undefined}/>
    <div className="eq-shell"><ResearchRail model={model} page={kind} snapshot={run?.snapshot_label ?? requested ?? undefined}/>
      <main className="eq-main" id="lab-main" tabIndex={-1}>
        <section className="eq-hero lab-hero">
          <div className="eq-hero-meta"><Icon size={18}/><span>{t("Deprem araştırmaları", "Earthquake research")}</span><Tag tone="research">{t("Tarihsel analiz", "Historical analysis")}</Tag></div>
          <h1>{title}</h1>
          <p>{kind === "seismicity" ? t("Katalog tamamlılığı, büyüklük dağılımı ve gözlem dönemindeki sismisite.", "Catalogue completeness, magnitude distribution and seismicity over the observation window.") :
            t("Bilimsel kümeler, yoğunluk ve mekânsal ilişki çalışmalarının izlenebilir incelemesi.", "Traceable exploration of scientific clusters, density and spatial association studies.")}</p>
          <a className="lab-hero-link" href="#lab-results">{t("Analizleri incele", "Explore analyses")} <ArrowRight size={15}/></a>
        </section>
        <div className="lab-run-strip">
          <label>{t("Veri kesiti", "Snapshot")}<select value={requested ?? ""} disabled={!all.length}
            onChange={(event) => { model.pickSnapshot(event.target.value); setPick(undefined); }}>
            <option value="">{t("Tümü", "All")}</option>
            {requested && !all.some((value) => value.snapshot_label === requested) && <option value={requested}>{requested}</option>}
            {[...new Set(all.map((value) => value.snapshot_label))].map((label) => <option key={label}>{label}</option>)}
          </select></label>
          <label>{t("Araştırma çalışması", "Research run")}<select value={run?.id ?? ""} disabled={!matching.length}
            onChange={(event) => setPick(event.target.value)}>
            {!matching.length && <option value="">—</option>}
            {matching.map((value) => <option value={value.id} key={value.id}>{value.snapshot_label} · {"algorithm" in value ?
              value.configuration_payload.approximation_status === "APPROXIMATE_SPARSE_KNN_MST" ? t("Yaklaşık HDBSCAN", "Approximate HDBSCAN") :
              value.configuration_payload.approximation_status === "EXACT_PRIM_MST" ? t("Tam Prim HDBSCAN", "Exact Prim HDBSCAN") :
              value.algorithm : value.magnitude_type_group} · {numeric(model.locale, "eligible_records" in value ? value.eligible_records : value.event_count)} · {value.id.slice(0, 8)}</option>)}
          </select></label>
        </div>
        {run && <RunContext run={run} model={model}/>}
        <div id="lab-results">{run ? <div key={run.id}>{runs(run, model)}</div> :
          <LoadState read={list} t={t} empty={t("Bu veri kesitinde yayımlanabilir kayıtlı çalışma yok.", "No publishable persisted run for this snapshot.")}/>}</div>
        {children}
        <div className="lab-notes"><Boundaries t={t}/><p>{t(
          "ISC katkılı veriler ve türevleri yerel araştırmayla sınırlıdır. 2023–2026 için bülten gecikmesi kapsamı etkiler.",
          "ISC data and derivatives are limited to local research. Bulletin lag affects 2023–2026 coverage.",
        )} <code>PUBLIC_SERVING_FAIL_CLOSED_REQUIRED</code></p></div>
      </main>
    </div>
  </div>;
}
