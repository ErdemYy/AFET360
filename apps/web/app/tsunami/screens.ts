import type { Endpoint } from "../../lib/tsunami";

type Pair = readonly [string, string];
export const screens = {
  overview: {
    title: ["Ulusal tsunami araştırmaları", "National tsunami research"],
    description: [
      "Türkiye kıyılarındaki veri kapsamını, tarihsel kayıtları ve araştırma pilotlarını inceleyin.",
      "Explore data coverage, historical records and research pilots along Türkiye’s coasts.",
    ],
    boundary: [
      "Ulusal veri altyapısı, tüm kıyılar için doğrulanmış bir model sağlamaz.",
      "National data coverage does not establish model validity across all coasts.",
    ],
    panels: [
      ["overview", "Kıyı envanteri", "Coastal inventory"],
      ["capabilities", "Yetenekler", "Capabilities"],
      ["scientific-readiness", "Bilimsel hazırlık", "Scientific readiness"],
      ["cross-hazard-handoffs", "Afetler arası aktarım", "Cross-hazard exchange"],
    ],
  },
  atlas: {
    title: ["Ulusal tsunami atlası", "National tsunami atlas"],
    description: [
      "Deniz sistemlerini, kıyı çizgisini ve gözlem noktalarını katmanlara göre inceleyin.",
      "Explore marine systems, shorelines and observations by layer.",
    ],
    boundary: [
      "Kesikli zarflar geçici araştırma alanlarıdır. Dar boğazlarda belirsizlik yüksektir. İç iller için güvenlik çıkarımı yapılamaz.",
      "Dashed envelopes are provisional research areas. Narrow straits have high uncertainty. Inland status carries no safety assessment.",
    ],
    panels: [
      ["marine-systems", "Deniz sistemleri", "Marine systems"],
      ["coastal-segments", "Kıyı kesimleri", "Segments"],
      ["coastal-provinces", "İller", "Provinces"],
      ["national-coverage", "Veri kapsamı", "Coverage"],
      ["coastline-summary", "Kıyı özeti", "Coastline"],
      ["geography", "İdari yapı", "Geography"],
    ],
  },
  history: {
    title: ["Tarihsel tsunami envanteri", "Historical tsunami inventory"],
    description: [
      "Kaynak olayları, kıyı gözlemlerini ve yayımlanmış saha çalışmalarını ayrı inceleyin.",
      "Inspect source events, coastal observations and field studies separately.",
    ],
    boundary: [
      "Bir olayın birden fazla kıyı gözlemi olabilir. Eksik ölçüm dalga yüksekliği hakkında bilgi vermez.",
      "One event may have multiple observations. Missing measurements give no wave height.",
    ],
    panels: [
      ["history/atlas-summary", "Kayıt sınıfları", "Record classes"],
      ["history/events", "Olaylar", "Events"],
      ["history/runups", "Kıyı gözlemleri", "Run-up"],
      ["history/field-surveys", "Saha çalışmaları", "Surveys"],
      ["history/reconciliation", "Eşleştirme", "Reconciliation"],
      ["events/readiness", "Hazırlık", "Readiness"],
    ],
  },
  bathymetry: {
    title: ["Deniz tabanı ve kıyı topografyası", "Bathymetry and coastal topography"],
    description: [
      "Batimetri ürünlerini ve kıyı yükseklik verilerini çözünürlük ve referans yüzeyine göre karşılaştırın.",
      "Compare bathymetry and elevation products by resolution and reference surface.",
    ],
    boundary: [
      "MSL, LAT ve EGM2008 uzlaştırılmadı. Copernicus GLO-30 bina ve bitki örtüsünü içeren bir DSM’dir.",
      "MSL, LAT and EGM2008 remain separate. Copernicus GLO-30 is a DSM that includes buildings and vegetation.",
    ],
    panels: [
      ["bathymetry/catalog", "Ürünler", "Products"],
      ["bathymetry/comparisons", "Karşılaştırma", "Comparison"],
      ["rasters", "Rasterler", "Rasters"],
      ["dem-tiles", "DEM paftaları", "DEM tiles"],
      ["grid-supports", "Izgaralar", "Grids"],
      ["coastal-profiles", "Profiller", "Profiles"],
      ["vertical-datums", "Dikey datum", "Vertical datums"],
      ["nearshore-adequacy", "Boğazlar", "Straits"],
    ],
  },
  "source-mechanisms": {
    title: ["Tsunami kaynak mekanizmaları", "Tsunami source mechanisms"],
    description: [
      "Sismik kaynaklar, moment tensörleri ve alternatif fay düzlemleri.",
      "Seismic sources, moment tensors and alternative fault planes.",
    ],
    boundary: [
      "NP1 ve NP2 koşullu senaryolardır. Denizaltı heyelanları ve volkanik kaynaklar için veri eksikleri sürüyor.",
      "NP1 and NP2 are conditional scenarios. Submarine landslide and volcanic source data remain incomplete.",
    ],
    panels: [
      ["source-mechanisms/seismic", "Sismik kaynaklar", "Seismic sources"],
      ["source-mechanisms/fault-scenarios", "Fay senaryoları", "Fault scenarios"],
      ["source-mechanisms/deformation-runs", "Deformasyon", "Deformation"],
      ["source-mechanisms/sensitivity", "Duyarlılık", "Sensitivity"],
      ["source-mechanisms/nonseismic-gaps", "Veri açıkları", "Non-seismic gaps"],
      ["source-mechanisms/benchmarks", "Referans testleri", "Benchmarks"],
    ],
  },
  propagation: {
    title: ["Dalga yayılımı", "Wave propagation"],
    description: [
      "Koşullu araştırma koşularının sayısal kararlılığını ve sanal ölçüm özetlerini karşılaştırın.",
      "Compare numerical stability and virtual gauge summaries for conditional research runs.",
    ],
    boundary: [
      "Kinematik süreler operasyonel varış zamanı vermez. Özetlerden dalga hareketi üretilemez.",
      "Kinematic travel times cannot establish operational arrivals. Summaries cannot reproduce wave motion.",
    ],
    panels: [
      ["propagation/runs", "Pilot koşular", "Pilot runs"],
      ["propagation/virtual-gauges", "Sanal mareograflar", "Virtual gauges"],
      ["propagation/travel-times", "Seyahat süreleri", "Travel times"],
      ["propagation/solvers", "Çözücüler", "Solvers"],
      ["propagation/benchmarks", "Referans testleri", "Benchmarks"],
      ["propagation/domain-coverage", "Alan kapsamı", "Domains"],
    ],
  },
  inundation: {
    title: ["Kıyı su basması", "Coastal inundation"],
    description: [
      "Fiziksel model için eksik girdileri ve bağlantılı düşük kotlu alan taramalarını inceleyin.",
      "Review missing physical inputs and connected low-elevation screening.",
    ],
    boundary: [
      "Dikey datum dönüşümü, çıplak zemin DTM’si, yüksek çözünürlüklü liman batimetrisi ve doğrulanmış doğrusal olmayan çözücü gerekir.",
      "A datum transformation, bare-earth DTM, high-resolution harbour bathymetry and verified nonlinear solver are required.",
    ],
    panels: [
      ["inundation/readiness", "Model engelleri", "Model blockers"],
      ["inundation/pilot-blocks", "Pilotlar", "Pilots"],
      ["inundation/connected-screening", "DSM taraması", "DSM screening"],
      ["inundation/sensitivity-design", "Duyarlılık tasarımı", "Sensitivity design"],
    ],
  },
  exposure: {
    title: ["Nüfus ve altyapı maruziyeti", "Population and infrastructure exposure"],
    description: [
      "Kıyı tamponları içindeki nüfus, bina, yol ve kamu altyapısı envanteri.",
      "Population, building, road and public infrastructure inventory within coastal buffers.",
    ],
    boundary: [
      "WorldPop 2020 yerleşik nüfus tahminidir. Bu envanterden can kaybı, hasar veya ekonomik kayıp hesaplanamaz.",
      "WorldPop 2020 estimates resident population. This inventory cannot establish casualties, damage or economic losses.",
    ],
    panels: [
      ["exposure/pilots", "Pilot envanteri", "Pilot inventory"],
      ["exposure/coastal-buffers", "Kıyı tamponları", "Coastal buffers"],
      ["exposure/infrastructure", "Altyapı", "Infrastructure"],
      ["exposure/disclosures", "Lisans ve kapsam", "Licences and scope"],
    ],
  },
  "sea-level": {
    title: ["Deniz seviyesi gözlemleri", "Sea-level observations"],
    description: [
      "Mareograf ağlarını örnekleme aralığı ve istasyon datumuna göre inceleyin.",
      "Inspect tide gauge networks by sampling interval and station datum.",
    ],
    boundary: [
      "PSMSL aylık ve yıllık serileri dakika ölçeği için yetersizdir. Kayıt tekrarı çevrimdışıdır. Sinyal adayları doğrulama gerektirir.",
      "Monthly and annual PSMSL series lack minute resolution. Replay is offline. Signal candidates require verification.",
    ],
    panels: [
      ["sea-level/stations", "İstasyon ağı", "Station network"],
      ["sea-level/observations", "Ölçümler", "Observations"],
      ["monitoring/signal-replay", "Çevrimdışı tekrar", "Offline replay"],
    ],
  },
  verification: {
    title: ["Bilimsel doğrulama", "Scientific verification"],
    description: [
      "Sayısal testleri, bağımsız gözlemleri ve belirsizlik kaynaklarını ayrı değerlendirin.",
      "Evaluate numerical tests, independent observations and uncertainty separately.",
    ],
    boundary: [
      "Yazılım testleri fiziksel doğruluğu kanıtlamaz. Keşifsel varış zamanı örneklemi genelleme için çok küçüktür.",
      "Software tests cannot establish physical accuracy. The exploratory arrival sample is too small to generalise.",
    ],
    panels: [
      ["verification/classes", "Doğrulama sınıfları", "Validation classes"],
      ["verification/metrics", "Metrikler", "Metrics"],
      ["verification/uncertainty", "Belirsizlik", "Uncertainty"],
      ["data-quality", "Kalite", "Quality"],
      ["limitations", "Sınırlamalar", "Limitations"],
    ],
  },
  sources: {
    title: ["Veri kaynakları", "Data sources"],
    description: [
      "Sağlayıcı, yöntem ve değişken kayıtlarında lisans ve bilimsel kullanım koşullarını arayın.",
      "Search providers, methods and variables for licensing and scientific usage conditions.",
    ],
    boundary: [
      "Portal erişimi verinin edinildiğini veya yeniden yayımlanabileceğini göstermez.",
      "Portal access establishes neither acquisition nor redistribution rights.",
    ],
    panels: [
      ["sources", "Sağlayıcılar", "Providers"],
      ["methods", "Yöntemler", "Methods"],
      ["variables", "Değişkenler", "Variables"],
    ],
  },
  readiness: {
    title: ["Model ve erken uyarı hazırlığı", "Model and early warning readiness"],
    description: [
      "Model durumunu, izleme sözleşmelerini ve kurum bültenlerini ayrı inceleyin.",
      "Review model status, monitoring contracts and agency bulletins separately.",
    ],
    boundary: [
      "AFET360 resmî bülten yayımlamaz. Canlı izleme ve tahmin kapalıdır.",
      "AFET360 issues no official bulletins. Live monitoring and forecasts are inactive.",
    ],
    panels: [
      ["model-readiness", "Model", "Model"],
      ["verification/ml-readiness", "Makine öğrenmesi", "Machine learning"],
      ["monitoring/adapters", "Adaptörler", "Adapters"],
      ["monitoring/bulletins", "Kurum bültenleri", "Agency bulletins"],
      ["monitoring/readiness", "İzleme", "Monitoring"],
    ],
  },
} as const satisfies Record<
  string,
  { title: Pair; description: Pair; boundary: Pair; panels: readonly [Endpoint, string, string][] }
>;
export type ScreenId = keyof typeof screens;
export const screenHref = (s: ScreenId) => (s === "overview" ? "/tsunami" : "/tsunami/" + s);
