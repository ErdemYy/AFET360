import { useState } from "react";
import { Database, Search, ShieldCheck } from "lucide-react";
import { get, object, string, type Grid, type Locale, type Properties, type Resolution } from "./catalog";
import { items, useSampling } from "./data";
import { SelectField } from "./filters";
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
  grid?: Grid; resolution: Resolution; onResolution: (value: Resolution) => void; sampling: ReturnType<typeof useSampling>; retry: () => void }

export function Inventory({ mode, t, locale, inventory, grid, resolution, onResolution, sampling, retry }: Props) {
  const { status, readiness, quality, manifests, providers, firms, weather } = inventory;
  const isQuality = mode === "quality";
  const [query,setQuery] = useState("");
  const [access,setAccess] = useState("");
  const [adapter,setAdapter] = useState("");
  const [license,setLicense] = useState("");
  const records = (value: unknown) => Array.isArray(value) ? value.map(object) : [];
  const display = (value: unknown) => typeof value === "number" ? count(locale,value) : "—";
  const bool = (value: unknown) => typeof value !== "boolean" ? "—" : value ? t("Evet", "Yes") : t("Hayır", "No");
  const stored = manifests.data?.map((record) => object(record.manifest)) ?? [];
  const receipts = records(quality.data?.provider_receipts);
  const providersList = providers.data ?? [];
  const normalize = (value: string) => value.toLocaleLowerCase(locale).normalize("NFD").replace(/\p{Diacritic}/gu,"").replaceAll("ı","i");
  const q = normalize(query.trim());
  const visible = providersList.filter((provider) =>
    (!q || normalize(`${string(provider.name)} ${string(provider.id).replaceAll("_"," ")}`).includes(q)) &&
    (!access || provider.access_status === access) &&
    (!adapter || provider.adapter_status === adapter) &&
    (!license || provider.license_status === license));
  const tally = (key: string, value: string) => providers.data && providersList.filter((provider) => provider[key] === value).length;
  const options = (key: string): [string,string][] => [["",t("Tümü","All")],
    ...[...new Set(providersList.map((provider) => string(provider[key])).filter(Boolean))].map((value): [string,string] => [value,stateName(t,value)])];
  const statuses = [readiness, quality, manifests, isQuality ? status : providers];
  const loading = statuses.some((remote) => remote.status === "loading");
  const metrics = isQuality ? [
    [t("Araştırma AOI","Research AOIs"),status.data?.aois],[t("Grid tanımı","Grid definitions"),status.data?.grids],
    [t("Seçili grid hücreleri","Cells in selected grid"),grid?.details.cell_count],
    [t("Mekânsal ilişki","Spatial associations"),status.data?.associations],
    [t("Gözlem kapsamı","Observation coverage"),stateName(t,string(status.data?.observation_coverage))],
  ] : [
    [t("Sağlayıcılar","Providers"),providers.data?.length],
    [t("Erişimi doğrulanan","Access verified"),tally("access_status","ACCESS_VERIFIED")],
    [t("Adaptörü uygulanan","Adapter implemented"),tally("adapter_status","IMPLEMENTED")],
    [t("Kimlik doğrulaması gerekli","Authentication required"),tally("access_status","AUTH_REQUIRED")],
    [t("Lisans incelemesi","Licence review"),tally("license_status","LICENSE_REVIEW_REQUIRED")],
    [t("Otomatik toplama","Automatic collection"),readiness.data ? (readiness.data.automatic_collection_enabled ? t("Açık","Enabled") : t("Kapalı","Disabled")) : "—"],
  ];
  const total = grid?.details.cell_count;
  const balance = [
    [t("Canlı tahmin","Live forecast"),sampling.data?.forecast.size],
    [t("Tarihsel arşiv","Historical archive"),sampling.data?.archive.size],
  ] as const;
  return <div className="inventory">
    <header><span className="section-icon">{isQuality ? <ShieldCheck size={24}/> : <Database size={24}/>}</span><div>
      <h1>{isQuality ? t("Veri Kalitesi", "Data Quality") : t("Veri Kaynakları", "Data Sources")}</h1>
      <p>{isQuality ? t("Muğla pilotunun geometrik kapsamı, saklanan gözlemleri ve bilimsel uygunluğu.", "Spatial coverage, stored observations and scientific eligibility for the Muğla pilot.") :
        t("Sağlayıcı erişimi, lisanslar ve saklanan ürünler.", "Provider access, licences and stored products.")}</p>
    </div></header>
    <div className="inventory-feedback">
      {loading && <Status remote={{status:"loading"}} t={t}/>}
      {statuses.map((remote,index) => remote.status !== "loading" && <Status key={index} remote={remote} t={t} retry={retry}/>)}
    </div>
    <div className="inventory-metrics">{metrics.map(([name,value]) => <div key={String(name)}>
      <span>{String(name)}</span><strong>{typeof value === "number" ? display(value) : string(value) || "—"}</strong>
    </div>)}</div>
    {isQuality ? <>
      <div className="inventory-analysis">
        <section className="inventory-card sampling-analysis">
          <div className="section-heading"><h2>{t("Meteorolojik örnekleme","Weather sampling")}</h2>
            <SelectField label={t("Grid çözünürlüğü","Grid resolution")} value={String(resolution)} onChange={(value) => onResolution(value === "5000" ? 5000 : 10000)}
              values={[["10000","10 km"],["5000","5 km"]]}/></div>
          <Status remote={sampling} t={t} retry={retry}/>
          {balance.map(([label,sampled]) => {
            const ratio = total && sampled !== undefined ? sampled / total * 100 : undefined;
            return <div className="sampling-product" key={label}>
              <div className="section-heading"><h3>{label}</h3><strong>{ratio !== undefined ? new Intl.NumberFormat(locale,{style:"percent",maximumFractionDigits:2}).format(ratio / 100) : "—"}</strong></div>
              <div className="sampling-bar" aria-hidden="true"><span style={{width:`${ratio ?? 0}%`}}/></div>
              <div className="sampling-values">
                <span>{t("Örnekli","Sampled")} <b>{display(sampled)}</b></span>
                <span>{t("Örneklenmemiş","Unsampled")} <b>{display(total !== undefined && sampled !== undefined ? total - sampled : undefined)}</b></span>
                <span>{t("Toplam","Total")} <b>{display(total)}</b></span>
              </div>
            </div>;
          })}
        </section>
        <section className="inventory-card"><h2>{t("Bilimsel hazırlık","Scientific readiness")}</h2><Fields rows={[
          [t("Coğrafi altyapı","Spatial foundation"),status.data?.status === "GRID_AVAILABLE" ? t("Grid kullanılabilir","Grid available") : stateName(t,string(status.data?.status))],
          [t("Veri kökeni","Provenance"),grid ? `v${grid.details.version} · EPSG:${grid.details.srid}` : "—"],
          [t("Uydu gözlem kapsamı","Satellite observation coverage"),stateName(t,string(status.data?.observation_coverage)) || "—"],
          [t("As-of uygun","As-of eligible"),bool(readiness.data?.as_of_eligible)],
          [t("Negatif etiket üretildi","Negative labels produced"),bool(firms.data?.negative_labels_generated)],
          [t("Model eğitimi hazır","Model training ready"),bool(readiness.data?.training_ready)],
          [t("Otomatik toplama","Automatic collection"),bool(readiness.data?.automatic_collection_enabled)],
        ]}/><Note>{t("UNKNOWN, uydu geçişi ve bulut kapsamı için kanıtın eksik olduğunu gösterir.","UNKNOWN indicates missing evidence for satellite swath and cloud coverage.")}</Note></section>
      </div>
      <section className="inventory-card"><h2>{t("Edinim makbuzları","Acquisition receipts")}</h2>
        <div className="table-scroll"><table><thead><tr><th>{t("Kaynak","Source")}</th><th>{t("Edinim","Acquisitions")}</th><th>{t("Kabul edilen","Accepted")}</th><th>{t("Eksik","Missing")}</th></tr></thead>
          <tbody>{receipts.map((entry) => <tr key={string(entry.provider)}><td>{sourceName(string(entry.provider))}</td><td>{display(entry.acquisitions)}</td><td>{display(entry.accepted)}</td><td>{display(entry.missing)}</td></tr>)}</tbody></table></div>
      </section>
    </> : <>
      <section className="inventory-card source-inventory">
        <div className="section-heading"><h2>{t("Sağlayıcı sicili","Provider registry")}</h2>
          {providers.data && <output>{visible.length} / {providersList.length} {t("sağlayıcı","providers")}</output>}</div>
        <div className="provider-filters">
          <label className="filter-field provider-search"><span><Search size={13}/>{t("Sağlayıcı ara","Search providers")}</span>
            <input type="search" value={query} onChange={(event) => setQuery(event.target.value)}/></label>
          <SelectField label={t("Erişim durumu","Access status")} value={access} onChange={setAccess} values={options("access_status")}/>
          <SelectField label={t("Adaptör durumu","Adapter status")} value={adapter} onChange={setAdapter} values={options("adapter_status")}/>
          <SelectField label={t("Lisans durumu","Licence status")} value={license} onChange={setLicense} values={options("license_status")}/>
        </div>
        {!visible.length && providers.data && <Note>{t("Bu filtrelerle eşleşen sağlayıcı yok.","No providers match these filters.")}</Note>}
        <div className="table-scroll provider-table" tabIndex={0} role="region" aria-label={t("Sağlayıcı tablosu", "Provider table")}><table><thead><tr>{[t("Kaynak","Source"),t("Erişim","Access"),t("Adaptör","Adapter"),t("Lisans","Licence"),t("Kimlik bilgisi","Credential"),t("Toplama","Collection"),t("Son erişim · UTC","Last access · UTC")].map((label) => <th scope="col" key={label}>{label}</th>)}</tr></thead>
          <tbody>{visible.map((entry) => <tr key={string(entry.id)}><th scope="row"><details><summary>{string(entry.name)}</summary>
            <p>{t("Entegrasyon fazı","Integration phase")} · {string(entry.integration_phase) || "—"}</p>
            <p>{t("Erişim koşulu","Credential requirement")} · {stateName(t,string(entry.credential_requirement))}</p>
            {/^https:\/\//.test(string(entry.documentation_url)) && <a href={string(entry.documentation_url)} target="_blank" rel="noreferrer">{t("Kaynak belgeleri","Source documentation")}</a>}
          </details></th>
            {[entry.access_status,entry.adapter_status,entry.license_status].map((state,index) => <td key={index}><span className="provider-state" data-status={string(state)}>{stateName(t,string(state))}</span></td>)}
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
