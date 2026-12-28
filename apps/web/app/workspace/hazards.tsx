import Link from "next/link";
import type { integrationSummary } from "../../lib/integration";
import type { Remote } from "./remote";
import type { Translate } from "./strings";

type Summary = Awaited<ReturnType<typeof integrationSummary>>;

export async function loadSummary(signal: AbortSignal): Promise<Summary> {
  const response = await fetch("/api/integration", { signal, cache: "no-store" });
  if (!response.ok) throw new Error("Integration unavailable");
  return response.json();
}

export function Hazards({ summary, t }: { summary: Remote<Summary>; t: Translate }) {
  const data = summary.data;
  const registry = data?.geography.data;
  const models = data?.models;
  const audit = data?.audit;
  const contracts = data?.contracts;
  const links = [
    ["earthquake", t("Deprem Araştırmaları", "Earthquake Research")],
    ["flood", t("Sel ve Taşkın", "Flood")],
    ["landslide", t("Heyelan araştırmaları", "Landslide research")],
    ["meteorology", t("Meteoroloji Araştırmaları", "Meteorology Research")],
    ["drought", t("Kuraklık Araştırmaları", "Drought Research")],
    ["avalanche", t("Çığ Araştırmaları", "Avalanche Research")],
    ["tsunami", "Tsunami"],
  ];
  const fallback = summary.status === "loading" ? t("Yükleniyor…", "Loading…") : "NOT_AVAILABLE";
  return <div className="hazard-menu">
    <p role="status">{registry ? `Türkiye · ${registry.national_province_count} ${t("il", "provinces")} · ${registry.data_status}` : data?.geography.error ?? fallback}</p>
    <p>{t("İl referansı veri kapsamını göstermez. Eksik veri sıfır risk anlamına gelmez.", "Province references do not imply coverage. Missing data does not mean zero risk.")}</p>
    {links.map(([id, label]) => {
      const model = models?.data?.hazards.find(row => row.hazard === id);
      const scope = registry?.profiles.find(row => row.module === id);
      return <div key={id}>
        <Link prefetch={false} href={"/" + id}>{label}</Link>
        <small>{model ? model.model_readiness + " · " + model.calibration_status : models?.error ?? fallback}</small>
        {scope && <details><summary>{t("Veri kapsamı", "Data scope")}</summary><span lang="en">{scope.valid_data_scope}</span></details>}
      </div>;
    })}
    <p>{t("Orman yangını · Pilot gözlemler, model geliştirme aşamasında", "Wildfire · Pilot observations, model in development")} · {models?.data?.hazards.find(row => row.hazard === "wildfire")?.model_readiness ?? fallback}</p>
    <p>{t("Afetler arası sözleşmeler", "Cross-hazard contracts")} · {contracts?.data ? contracts.data.count + " · " + contracts.data.data_status : contracts?.error ?? fallback}</p>
    <p>{t("Nedensellik, aktif tahmin veya resmî uyarı içermez.", "No causal claims, active forecasts or official warnings.")}</p>
    <small>{t("İçe aktarım günlüğü", "Import journal")} · {audit?.data?.total_audit_records ?? "—"} · {audit?.data?.database_status ?? audit?.error ?? fallback}</small>
    <small>FastAPI v1 · {data?.status.data?.phase ?? data?.status.error ?? fallback} · {data?.status.data?.database_status}</small>
    {data && <small>{t("Kontrol zamanı", "Checked at")} · {data.checked}</small>}
  </div>;
}
