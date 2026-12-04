import type { Translate } from "../workspace/strings";

export const groups = [
  { key: "catalogue", name: ["Katalog ve uzlaştırma", "Catalogue and reconciliation"], ids: ["earthquake_catalogue", "reconciliation"] },
  { key: "faults", name: ["Aktif fay araştırmaları", "Active fault research"], ids: ["active_faults", "fault_proximity"] },
  { key: "seismicity", name: ["Sismisite ve tamlık", "Seismicity and completeness"], ids: ["mc_analysis", "gutenberg_richter"] },
  { key: "clustering", name: ["Mekânsal kümelendirme", "Spatial clustering"], ids: ["dbscan", "exact_hdbscan", "approximate_hdbscan", "st_dbscan", "kde", "morans_i"] },
  { key: "aftershocks", name: ["Artçı dizi araştırmaları", "Aftershock sequence research"], ids: ["gardner_knopoff", "zaliapin_ben_zion", "reasenberg", "omori_utsu", "bath_law", "poisson_baseline", "temporal_etas", "spatiotemporal_etas"] },
  { key: "hazard", name: ["Yer hareketi ve tehlike", "Ground motion and hazard"], ids: ["gmm", "psha"] },
  { key: "limits", name: ["Bilimsel sınırlar", "Scientific limits"], ids: ["official_early_warning"] },
] as const;

const names: Record<string, [string, string]> = {
  earthquake_catalogue: ["Tarihsel deprem kataloğu", "Historical earthquake catalogue"],
  reconciliation: ["Çok kaynaklı uzlaştırma", "Multi-source reconciliation"],
  active_faults: ["Aktif fay verisi", "Active fault data"],
  fault_proximity: ["2B yüzey izine yakınlık", "2D surface-trace proximity"],
  mc_analysis: ["Katalog tamlığı (Mc)", "Catalogue completeness (Mc)"],
  gutenberg_richter: ["Gutenberg–Richter", "Gutenberg–Richter"],
  dbscan: ["DBSCAN", "DBSCAN"],
  exact_hdbscan: ["HDBSCAN · Kesin", "HDBSCAN · Exact"],
  approximate_hdbscan: ["HDBSCAN · Yaklaşık", "HDBSCAN · Approximate"],
  st_dbscan: ["ST-DBSCAN", "ST-DBSCAN"],
  kde: ["KDE · Olay yoğunluğu", "KDE · Event density"],
  morans_i: ["Moran’s I", "Moran’s I"],
  gardner_knopoff: ["Gardner–Knopoff", "Gardner–Knopoff"],
  zaliapin_ben_zion: ["Zaliapin–Ben-Zion", "Zaliapin–Ben-Zion"],
  reasenberg: ["Reasenberg", "Reasenberg"],
  omori_utsu: ["Omori–Utsu", "Omori–Utsu"],
  bath_law: ["Båth yasası", "Båth’s law"],
  poisson_baseline: ["Poisson referans modeli", "Poisson baseline"],
  temporal_etas: ["Zamansal ETAS", "Temporal ETAS"],
  spatiotemporal_etas: ["Mekânsal-zamansal ETAS", "Spatiotemporal ETAS"],
  gmm: ["Yer hareketi modeli (GMM)", "Ground-motion model (GMM)"],
  psha: ["Olasılıksal sismik tehlike (PSHA)", "Probabilistic seismic hazard (PSHA)"],
  official_early_warning: ["Resmî erken uyarı", "Official early warning"],
};
const states: Record<string, [string, string]> = {
  IMPLEMENTED_AND_VALIDATED: ["Doğrulanmış yöntem", "Validated method"],
  RESEARCH_ONLY: ["Araştırma amaçlı", "Research only"],
  AVAILABLE: ["Kullanılabilir", "Available"],
  VERIFIED_AVAILABLE: ["Doğrulanmış ve kullanılabilir", "Verified available"],
  PARTIAL: ["Kısmi", "Partial"],
  BLOCKED_UPSTREAM: ["Kaynakta engelli", "Blocked upstream"],
  EMPIRICAL_DIAGNOSTIC_ONLY: ["Yalnız ampirik tanı", "Empirical diagnostic only"],
  FEASIBILITY_ONLY: ["Yalnız fizibilite", "Feasibility only"],
  NOT_IMPLEMENTED: ["Uygulanmadı", "Not implemented"],
  CENSORED_BOUND_ONLY: ["Yalnızca sınır", "Bound only"],
  VALID: ["Geçerli", "Valid"],
  NO_CONVERGENCE: ["Yakınsama yok", "No convergence"],
  INSUFFICIENT_SAMPLE: ["Yetersiz örneklem", "Insufficient sample"],
  LEFT_CENSORED: ["Soldan sansürlü", "Left censored"],
  LOWER_BOUND_LIMITED: ["Alt sınırla kısıtlı", "Lower-bound limited"],
  UNCENSORED: ["Sansürsüz", "Uncensored"],
  VERIFIED_STRICT: ["TLS doğrulandı", "TLS verified"],
  HTTPS_TIMEOUT: ["HTTPS zaman aşımı", "HTTPS timed out"],
  TLS_CHAIN_FAILED: ["TLS zinciri doğrulanamadı", "TLS chain validation failed"],
  UNKNOWN: ["Bilinmiyor", "Unknown"],
  METADATA_AND_FEASIBILITY_ONLY: ["Metadata ve fizibilite", "Metadata and feasibility"],
  METADATA_ONLY: ["Yalnız metadata", "Metadata only"],
  BLOCKED_TLS_CHAIN: ["Sertifika zinciri doğrulanamadı", "Certificate chain could not be verified"],
  NOT_PERSISTED_IN_DB: ["Kayıtlı sonuç yok", "No persisted result"],
  ARCHIVE_SUMMARY_ONLY: ["Yalnız arşiv özeti", "Archive summary only"],
  PARTIALLY_SUPPORTED: ["Kısmen destekleniyor", "Partially supported"],
  REJECTED_SUPERCRITICAL: ["Süperkritik model reddedildi", "Supercritical model rejected"],
  VALID_SUBCRITICAL: ["Geçerli altkritik model", "Valid subcritical model"],
  LOCAL_RESEARCH_ONLY: ["Yalnız yerel araştırma", "Local research only"],
  "official_warning=false": ["Resmî uyarı işlevi kapalı", "Official warnings disabled"],
  "official_early_warning=false": ["Erken uyarı işlevi kapalı", "Early warnings disabled"],
  "as_of_eligible=false": ["Operasyonel zaman değerlendirmesine uygun değil", "Ineligible for operational as-of evaluation"],
};
const explanations: Record<string, [string, string]> = {
  METADATA_ONLY: ["Veri seti ve referans koşulları belgelenmiş. Sayısal çıktı ayrıca doğrulanır.", "Dataset and reference conditions are documented. Numeric output requires separate verification."],
  BLOCKED_TLS_CHAIN: ["Doğrulanmış HTTPS erişimi sağlanana kadar veri edinimi kapalı.", "Acquisition is disabled until verified HTTPS access is available."],
  NOT_PERSISTED_IN_DB: ["Seçili kapsam için güncel sözleşmeyi karşılayan sonuç bulunamadı.", "No result meeting the current contract is recorded for this scope."],
  ARCHIVE_SUMMARY_ONLY: ["Önceki araştırmanın özeti mevcut. Güncel sonuç için tam kayıt gerekir.", "An earlier research summary exists. The current result requires the full record."],
  FEASIBILITY_ONLY: ["Yöntemin uygulanabilirliği incelenmiş. Kayıtlı yöntem çıktısı sunulmuyor.", "Method feasibility was assessed. No persisted method output is provided."],
  PARTIALLY_SUPPORTED: ["Kanıt, incelenen hipotezin sınırlı bir bölümünü destekliyor.", "Evidence supports a limited part of the hypothesis."],
  REJECTED_SUPERCRITICAL: ["Bu uyum geçerli ETAS sonucu olarak kullanılamaz.", "This fit cannot be used as a valid ETAS result."],
  LOCAL_RESEARCH_ONLY: ["Bu verinin ve katkılı türevlerinin kamuya sunulması kapalıdır.", "Public serving is disabled for these data and their derived records."],
  "official_warning=false": ["Araştırma alanı resmî uyarı yayımlamaz.", "The workspace does not issue official warnings."],
  "official_early_warning=false": ["Araştırma alanı erken uyarı hizmeti sunmaz.", "The workspace does not provide an early warning service."],
  "as_of_eligible=false": ["Tarihsel kayıtlar operasyonel zamanda bilinen veri olarak kullanılamaz.", "Historical records cannot be used as data known at operational decision time."],
};
export const capabilityName = (t: Translate, key: string) => names[key] ? t(...names[key]) : key;
export const state = (t: Translate, key: string) => states[key] ? t(...states[key]) : key;
export const stateExplanation = (t: Translate, key: string) => explanations[key] ? t(...explanations[key]) : undefined;

export function regionName(t: Translate, areaId: string, fallback: string) {
  if (areaId === "eq-aoi-mugla-offshore-v1") return t("Muğla ve açıkları", "Muğla and offshore");
  if (areaId === "eq-aoi-aegean-v1") return t("Ege bölgesi", "Aegean region");
  return fallback;
}

export function snapshotName(t: Translate, label: string) {
  switch (label) {
    case "eq4-mugla-offshore-lowmag-v2": return t("Muğla ve açıkları · v2", "Muğla and offshore · v2");
    case "eq4-mugla-offshore-lowmag-v1": return t("Muğla ve açıkları · v1 (önceki)", "Muğla and offshore · v1 (previous)");
    case "eq2-aegean-v1": return t("Ege bölgesi · v1", "Aegean region · v1");
    default: return label;
  }
}

export const sources = {
  usgs_neic: { name: "USGS NEIC", provider: "usgs", detail: ["Kamu malı · yalnızca USGS üretimi (net=us).", "Public domain · USGS-authored records only (net=us)."] },
  emsc: { name: "EMSC", provider: "emsc", detail: ["CC BY 4.0 · toplu aynalama için yazılı izin gerekir.", "CC BY 4.0 · bulk mirroring requires written permission."] },
  isc: { name: "ISC", provider: "isc", detail: ["Akademik atıf ve 2023–2026 bülten gecikmesi. ISC katkılı türevler yerel araştırmayla sınırlı.", "Academic citation and 2023–2026 bulletin lag. ISC-derived records are restricted to local research."] },
  gem_gaf_db: { name: "GEM GAF-DB", provider: "gem_gaf", detail: ["CC BY-SA 4.0 · atıf ve aynı lisansla paylaşım.", "CC BY-SA 4.0 · attribution and share-alike."] },
  eshm20_doi: { name: "ESHM20", provider: "", detail: ["DOI arşivi · CC BY 4.0 metadata.", "DOI archive · CC BY 4.0 metadata."] },
  afad: { name: "AFAD", provider: "afad", detail: ["Kalıcı saklama ve yeniden dağıtım hakları doğrulanmadı.", "Permanent storage and redistribution rights remain unverified."] },
  koeri: { name: "KOERI", provider: "koeri", detail: ["HTTPS bağlantısı zaman aşımına uğradı. HTTP üzerinden edinim kapalı.", "The HTTPS connection timed out. Ingestion over HTTP is disabled."] },
  mta: { name: "MTA", provider: "mta", detail: ["Toplu edinim ve yeniden dağıtım yazılı izne bağlı.", "Bulk ingestion and redistribution require written permission."] },
  efehr_portal: { name: "EFEHR", provider: "efehr", detail: ["Portalın TLS sertifika zinciri doğrulanamadı.", "The portal’s TLS certificate chain could not be verified."] },
} as const;
