import { Database, ShieldCheck } from "lucide-react";
import { get, object, string, type Grid, type Locale, type Properties } from "./catalog";
import { items } from "./data";
import { useRemote } from "./remote";
import { count, sourceName, stateName, time, type Translate } from "./strings";
import { Fields, Lineage, Note, Status } from "./ui";

export function useInventory(mode: string, revision: number) {
  const status = useRemote("geo-status-" + revision, (signal) => get<Properties>("geospatial/status", {}, signal));
  const readiness = useRemote("readiness-" + revision, (signal) => get<Properties>("data/readiness", {}, signal), mode === "quality" || mode === "sources");
  const quality = useRemote("quality-" + revision, (signal) => get<Properties>("data/quality", {}, signal), mode === "quality" || mode === "sources");
  const manifests = useRemote("manifests-" + revision, (signal) => items<Properties>("data/manifests", {}, signal), mode === "quality" || mode === "sources");
  const providers = useRemote("providers-" + revision, (signal) => get<Properties[]>("operations/providers/readiness", {}, signal), mode === "sources");
  const firms = useRemote("firms-status-" + revision, (signal) => get<Properties>("wildfire/observations/status", {}, signal), mode === "wildfire" || mode === "quality" || mode === "sources");
  const weather = useRemote("weather-status-" + revision, (signal) => get<Properties>("weather/status", {}, signal), mode === "weather" || mode === "sources");
  return { status, readiness, quality, manifests, providers, firms, weather };
}

interface Props { mode: "quality" | "sources"; t: Translate; locale: Locale; inventory: ReturnType<typeof useInventory>;
  grid?: Grid; sampled?: number; archive?: number; retry: () => void }

export function Inventory({ mode, t, locale, inventory, grid, sampled, archive, retry }: Props) {
  const { status, readiness, quality, manifests, providers, firms, weather } = inventory;
  const isQuality = mode === "quality";
  const records = (value: unknown) => Array.isArray(value) ? value.map(object) : [];
  const display = (value: unknown) => typeof value === "number" ? count(locale,value) : "—";
  const bool = (value: unknown) => typeof value !== "boolean" ? "—" : value ? t("Evet", "Yes") : t("Hayır", "No");
  const stored = manifests.data?.map((record) => object(record.manifest)) ?? [];
  const receipts = records(quality.data?.provider_receipts);
  const items = providers.data ?? [];
  return <div className="inventory">
    <header><span className="section-icon">{isQuality ? <ShieldCheck size={24}/> : <Database size={24}/>}</span><div>
      <h1>{isQuality ? t("Veri Kalitesi", "Data Quality") : t("Veri Kaynakları", "Data Sources")}</h1>
      <p>{isQuality ? t("Muğla pilotunun geometrik kapsamı, saklanan gözlemleri ve bilimsel uygunluğu.", "Spatial coverage, stored observations and scientific eligibility for the Muğla pilot.") :
        t("Sağlayıcı erişimi, lisanslar ve saklanan ürünler.", "Provider access, licences and stored products.")}</p>
    </div></header>
    {[readiness, quality, manifests, isQuality ? status : providers].map((remote, index) => <Status key={index} remote={remote} t={t} retry={retry}/>)}
    {isQuality ? <>
      <div className="inventory-metrics">
        {[[t("Araştırma AOI","Research AOIs"),status.data?.aois],[t("Grid tanımı","Grid definitions"),status.data?.grids],[t("Mekânsal ilişki","Spatial associations"),status.data?.associations],[t("Kapsam","Coverage"),stateName(t,string(status.data?.observation_coverage))]].map(([name,value]) =>
          <div key={String(name)}><span>{String(name)}</span><strong>{typeof value === "number" ? display(value) : string(value) || "—"}</strong></div>)}
      </div>
      <section className="inventory-card"><h2>{t("Örnekleme ve araştırma hazırlığı","Sampling and research readiness")}</h2><Fields rows={[
        [t("Grid hücreleri","Grid cells"),display(grid?.details.cell_count)],
        [t("Canlı tahmin örnekli hücre","Forecast-sampled cells"),display(sampled)],
        [t("Canlı tahmin örneklenmemiş","No forecast sample"),grid && sampled !== undefined ? display(grid.details.cell_count - sampled) : "—"],
        [t("Arşiv örnekli hücre","Archive-sampled cells"),display(archive)],
        [t("Eğitim hazır","Training ready"),bool(readiness.data?.training_ready)],
        [t("As-of uygun","As-of eligible"),bool(readiness.data?.as_of_eligible)],
        [t("Negatif etiket üretildi","Negative labels produced"),bool(firms.data?.negative_labels_generated)],
        [t("Otomatik toplama","Automatic collection"),bool(readiness.data?.automatic_collection_enabled)],
      ]}/><Note>{t("UNKNOWN, uydu geçişi ve bulut kapsamı için kanıtın eksik olduğunu gösterir.","UNKNOWN indicates missing evidence for satellite swath and cloud coverage.")}</Note></section>
      <section className="inventory-card"><h2>{t("Edinim makbuzları","Acquisition receipts")}</h2>
        <div className="table-scroll"><table><thead><tr><th>{t("Kaynak","Source")}</th><th>{t("Edinim","Acquisitions")}</th><th>{t("Kabul edilen","Accepted")}</th><th>{t("Eksik","Missing")}</th></tr></thead>
          <tbody>{receipts.map((entry) => <tr key={string(entry.provider)}><td>{sourceName(string(entry.provider))}</td><td>{display(entry.acquisitions)}</td><td>{display(entry.accepted)}</td><td>{display(entry.missing)}</td></tr>)}</tbody></table></div>
      </section>
    </> : <>
      <section className="inventory-card"><h2>{t("Sağlayıcı sicili","Provider registry")}</h2><Note>{t("Otomatik toplama","Automatic collection")} · {bool(readiness.data?.automatic_collection_enabled)}. {t("Erişim probu ve saklama lisansı ayrı değerlendirilir.","Access probes and retention licences are assessed separately.")}</Note>
        <div className="table-scroll"><table><thead><tr>{[t("Kaynak","Source"),t("Erişim","Access"),t("Adaptör","Adapter"),t("Lisans","Licence"),t("Kimlik bilgisi","Credential"),t("Toplama","Collection"),t("Son erişim · UTC","Last access · UTC")].map((label) => <th key={label}>{label}</th>)}</tr></thead>
          <tbody>{items.map((entry) => <tr key={string(entry.id)}><th>{string(entry.name)}</th>
            {[entry.access_status,entry.adapter_status,entry.license_status].map((state,index) => <td key={index}>{stateName(t,string(state))}</td>)}
            <td>{bool(entry.credential_configured)}</td><td>{stateName(t,string(entry.collection_status))}</td><td>{time(locale,entry.last_access_success_at)}</td>
          </tr>)}</tbody></table></div>
      </section>
      <section className="inventory-card"><h2>{t("Saklanan veya kısıtlı ürünler","Stored or restricted products")}</h2><Fields rows={[
        ["Open-Meteo", `${display(receipts.find((item) => item.provider === "open_meteo")?.accepted)} · ${t("saklanan tahmin değeri","stored forecast values")}`],
        ["VIIRS Standard", `${display(firms.data?.historical_observation_count)} · ${t("tarihsel tespit","historical detections")}`],
        ["USGS", `${display(receipts.find((item) => item.provider === "usgs")?.accepted)} · ${t("kabul edilen katalog kaydı","accepted catalogue records")}`],
        ["AFAD", t("HTTP erişim probu · Kalıcı saklama izni incelemede","HTTP access probe · Retention licence under review")],
        ["OpenStreetMap", "ODbL 1.0 · TR-48"],
      ]}/>
      <Note><a href="https://firms.modaps.eosdis.nasa.gov/download/" target="_blank" rel="noreferrer">{t(
        "VIIRS Suomi-NPP arşiv kapsamı 2 Kasım 2026'da sona erdi. Güncel ürünler NOAA-20 ve NOAA-21.",
        "VIIRS Suomi-NPP archive coverage ended 2 November 2026. Current products use NOAA-20 and NOAA-21.",
      )}</a></Note>
      {records(weather.data?.points).map((point) => {
        const location = object(point.location);
        const forecast = object(object(point.latest).forecast);
        const id = string(location.location_id ?? forecast.location_id);
        return id && <div key={id} className="source-freshness">
          {string(location.label) || id} · {stateName(t,string(point.state))} · {time(locale,forecast.retrieved_at)} UTC
        </div>;
      })}</section>
    </>}
    <section className="inventory-card"><h2>{t("Tarihsel veri manifestleri","Historical dataset manifests")}</h2>
      {stored.map((manifest,index) => <details key={index}><summary>{sourceName(string(manifest.provider))} · {string(manifest.product)} · {stateName(t,string(manifest.origin))}</summary>
        <Fields rows={[[t("Kabul edilen kayıt","Accepted records"),display(manifest.accepted_count)],[t("Reddedilen kayıt","Rejected records"),display(manifest.rejected_count)],
          [t("Karantina","Quarantine"),Array.isArray(manifest.quarantine) && manifest.quarantine.length ? manifest.quarantine.join(", ") : "—"],
          [t("Geçerlilik · UTC","Validity · UTC"),`${time(locale,manifest.valid_from)} → ${time(locale,manifest.valid_to)}`]]}/>
        <Lineage t={t} locale={locale} properties={manifest}/>
      </details>)}
    </section>
  </div>;
}
