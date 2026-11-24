"use client";

import { useEffect, useState } from "react";
import { statusSnapshot, type StatusSnapshot } from "../lib/status";

const labels: Record<string, string> = {
  AVAILABLE: "Çalışıyor",
  UNAVAILABLE: "Erişilemiyor",
  DEGRADED: "Kısıtlı",
  NOT_CHECKED: "Kontrol edilemedi",
  NOT_IMPLEMENTED: "Geliştirilmedi",
  DISABLED: "Devre dışı",
};
const featureNames: Record<string, string> = {
  system_diagnostics: "Sistem tanılama",
  live_data_sources: "Canlı veri kaynakları",
  wildfire_forecasting: "Orman yangını öngörüsü",
  earthquake_scenario_analysis: "Deprem senaryosu",
  flood_forecasting: "Sel öngörüsü",
  landslide_analysis: "Heyelan analizi",
  cascading_hazard_intelligence: "Zincirleme tehlikeler",
};

function Indicator({ value }: { value: string }) {
  return <span className="indicator" data-state={value}>{labels[value] ?? value}</span>;
}

export default function StatusPanel() {
  const [snapshot, setSnapshot] = useState<StatusSnapshot>();
  const [revision, setRevision] = useState(0);
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    const controller = new AbortController();
    const signal = AbortSignal.any([controller.signal, AbortSignal.timeout(6500)]);
    async function check() {
      try {
        const response = await fetch("/api/platform", { cache: "no-store", signal });
        if (!response.ok) throw new Error("Status request failed");
        const data = statusSnapshot.parse(await response.json());
        if (!controller.signal.aborted) setSnapshot(data);
      } catch {
        if (!controller.signal.aborted) {
          setSnapshot({ backend: "UNAVAILABLE", checkedAt: new Date().toISOString() });
        }
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    }
    void check();
    return () => controller.abort();
  }, [revision]);

  const backend = snapshot?.backend === "AVAILABLE" ? snapshot : undefined;
  return (
    <>
      <section className="panel" aria-labelledby="status-heading" aria-busy={loading}>
        <div className="toolbar">
          <h2 id="status-heading">Sistem durumu</h2>
          <button type="button" disabled={loading} onClick={() => {
            setLoading(true);
            setRevision((value) => value + 1);
          }}>Yenile</button>
        </div>
        <p className="notice" role="status">
          {loading ? "Bağlantılar kontrol ediliyor." : !backend ? "Backend bağlantısı kurulamadı." :
            backend.readiness.status === "DEGRADED" ? "Veritabanı hizmeti kısıtlı." : "Bağlantılar doğrulandı."}
        </p>
        <dl>
          <div><dt>Frontend</dt><dd><Indicator value="AVAILABLE" /></dd></div>
          <div><dt>Backend</dt><dd><Indicator value={snapshot?.backend ?? "NOT_CHECKED"} /></dd></div>
          <div><dt>PostgreSQL</dt><dd><Indicator value={backend?.readiness.postgres ?? "NOT_CHECKED"} /></dd></div>
          <div><dt>PostGIS</dt><dd><Indicator value={backend?.readiness.postgis ?? "NOT_CHECKED"} /></dd></div>
          <div><dt>API sürümü</dt><dd>{backend?.info.api_version ?? "—"}</dd></div>
          <div><dt>Son kontrol</dt><dd>{snapshot ?
            <time dateTime={snapshot.checkedAt}>{new Date(snapshot.checkedAt).toLocaleString("tr-TR")}</time> : "—"}</dd></div>
        </dl>
      </section>
      <section className="panel" aria-labelledby="capabilities-heading">
        <h2 id="capabilities-heading">Platform yetenekleri</h2>
        {backend ? <dl>{backend.capabilities.map((item) => (
          <div key={item.id}><dt>{featureNames[item.id] ?? item.id}</dt><dd><Indicator value={item.status} /></dd></div>
        ))}</dl> : <p>Yetenek bilgisi alındığında burada görünür.</p>}
      </section>
    </>
  );
}
