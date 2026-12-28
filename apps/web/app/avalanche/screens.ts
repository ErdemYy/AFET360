type Pair = [string, string];
type Panel = [string, string, string];
function area(title: Pair, description: Pair, boundary: Pair, ...panels: Panel[]) {
  return { title, description, boundary, panels };
}
const provinces: Panel = [
  "terrain/province-summaries",
  "İl bazında arazi desteği",
  "Terrain support by province",
];
const candidates: Panel = ["susceptibility/release-candidates", "PRA adayları", "Release candidates"];
const tracks: Panel = ["runout/tracks", "Potansiyel güzergâhlar", "Potential tracks"];
const envelopes: Panel = ["runout/envelopes", "Yayılım zarfları", "Runout envelopes"];
const cover: Panel = ["snow/cover", "Gözlenen kar örtüsü", "Observed snow cover"];
const buildings: Panel = ["exposure/buildings", "Bina izleri ve noktaları", "Building footprints and points"];
const roads: Panel = ["exposure/roads", "Yollar ve tüneller", "Roads and tunnels"];
const events: Panel = ["events", "Kanonik olaylar", "Canonical events"];
const coverage: Panel = ["geography/coverage", "Ulusal arazi kapsamı", "National terrain coverage"];
const comparison: Panel = ["exposure/scenario-comparison", "Senaryo karşılaştırması", "Scenario comparison"];
export const screens = {
  overview: area(
    ["Türkiye Çığ Araştırmaları", "Avalanche research in Türkiye"],
    [
      "Ulusal veri kapsamını, pilot çalışmaları ve model hazırlığını birlikte inceleyin.",
      "Explore national data coverage, pilot studies and model readiness.",
    ],
    [
      "Bir kaydın eksik olması, o bölgede çığ yaşanmadığını göstermez. Pilot sonuçları Türkiye geneline taşınamaz.",
      "Missing records do not imply absence of avalanches. Pilot results cannot be extrapolated nationally.",
    ],
    ["overview", "Araştırma özeti", "Research summary"],
    coverage,
    ["events/temporal-distribution", "Yıllara göre olaylar", "Events by year"],
  ),
  atlas: area(
    ["Çığ Atlası", "Avalanche atlas"],
    [
      "Harita alanını değiştirerek kayıtları süzün. Gri sınırlar idari referanstır.",
      "Move the map to filter records. Grey outlines are administrative references.",
    ],
    [
      "Yerleşim merkezleri yaklaşık konumlardır. Değerlendirilmemiş alanlarda güvenlik çıkarımı yapılamaz. Geometrisi olmayan katmanlarda yalnız kayıtlar gösterilir.",
      "Settlement centres are approximate. Unassessed areas carry no safety inference. Layers without geometry show records only.",
    ],
    ["geography/provinces", "İl sınırları", "Province boundaries"],
    events,
    provinces,
    ["terrain/tiles", "DEM paftaları", "DEM tiles"],
    cover,
    candidates,
    tracks,
    envelopes,
    buildings,
    roads,
    ["exposure/province-summaries", "İl maruziyet kapsamı", "Provincial exposure coverage"],
  ),
  history: area(
    ["Tarihsel Envanter", "Historical inventory"],
    [
      "Olayları kaynak kayıtları, tarih hassasiyeti ve belgelenmiş etkileriyle inceleyin.",
      "Review events, source records, date precision and documented impacts.",
    ],
    [
      "Yerleşim merkezi kesin başlangıç noktası değildir. Belirsiz tarihler yıllık dağılımda eksik kalabilir. Bildirim sıklığı iklim eğilimi değildir.",
      "Settlement centres are not release points. Imprecise dates may be absent from annual counts. Reporting frequency does not establish climate trends.",
    ],
    events,
    ["events/sources", "Ham kaynak kayıtları", "Raw source records"],
    ["events/impacts", "Belgelenmiş etkiler", "Documented impacts"],
    ["events/reconciliation", "Kayıt eşleştirme", "Reconciliation"],
    ["events/temporal-distribution", "Yıllık dağılım", "Annual distribution"],
    ["events/terrain-matches", "Arazi eşleşmesi", "Terrain matches"],
  ),
  terrain: area(
    ["Arazi ve Topoğrafya", "Terrain and topography"],
    [
      "DEM kapsamını, eksik paftaları ve geçerli piksellerden üretilen türevleri inceleyin.",
      "Review DEM coverage, missing tiles and derivatives from valid pixels.",
    ],
    [
      "AV‑4R tam fiziksel desteği Türkiye’nin %14,48’iyle sınırlı. DEM kapsamı farklıdır. Düz yüzeyde bakı tanımsızdır. Raster · METADATA_ONLY",
      "AV‑4R full physical support covers 14.48% of Türkiye. DEM coverage differs. Aspect is undefined on flat surfaces. Raster · METADATA_ONLY",
    ],
    coverage,
    provinces,
    ["terrain/tiles", "DEM ve yükselti", "DEM and elevation"],
    ["terrain/derivatives", "Eğim ve bakı", "Slope and aspect"],
    ["terrain/land-cover", "Arazi örtüsü", "Land cover"],
    ["terrain/coverage", "Fiziksel kapsam", "Physical coverage"],
  ),
  snowpack: area(
    ["Kar Örtüsü ve Kar Paketi", "Snow cover and snowpack"],
    [
      "ERA5-Land aylık bağlamını uydu gözlemlerinden ayrı inceleyin.",
      "Compare monthly ERA5-Land context with satellite observations.",
    ],
    [
      "Örtü çığ olasılığı değildir. Kar derinliği ve su eşdeğeri (SWE), stratigrafi ve zayıf katman gözleminin yerini tutmaz. Günlük stabilite doğrulanmadı.",
      "Cover is not avalanche probability. Depth and snow water equivalent (SWE) cannot replace stratigraphy or weak-layer observations. Daily stability is unverified.",
    ],
    ["snow/climatology", "Aylık klimatoloji", "Monthly climatology"],
    cover,
    ["snow/depth", "Yeniden analiz · Derinlik", "Reanalysis · Depth"],
    ["snow/swe", "Kar su eşdeğeri", "Snow water equivalent"],
    ["snow/scenes", "Uydu sahneleri", "Satellite scenes"],
    ["snow/wet-snow", "Islak kar işleme hazırlığı", "Wet snow processing readiness"],
    ["snow/data-quality", "İl veri yeterliliği", "Provincial data quality"],
  ),
  "release-areas": area(
    ["Başlangıç Alanları", "Release areas"],
    [
      "Potansiyel başlangıç alanlarını (PRA) senaryo ve arazi desteğine göre inceleyin.",
      "Explore potential release areas (PRA) by scenario and terrain support.",
    ],
    [
      "Duyarlılık skoru kalibre edilmiş olasılık değildir. Pafta sınırı ile pilot AOI sınırı farklıdır. Sınır sansürlü adayları tam iç adaylarla birleştirmeyin.",
      "Susceptibility is not calibrated probability. Tile and pilot AOI boundaries differ. Keep censored and interior candidates separate.",
    ],
    candidates,
    ["susceptibility/scenarios", "PRA senaryoları", "PRA scenarios"],
    ["susceptibility/provinces", "İl özetleri", "Province summaries"],
    ["runout/boundary-censoring", "Pilot ve AOI sınır sansürü", "Pilot and AOI boundary censoring"],
    ["susceptibility/validation", "PRA doğrulaması", "PRA validation"],
  ),
  triggers: area(
    ["Meteorolojik Tetikleyiciler", "Meteorological triggers"],
    [
      "ERA5-Land geriye dönük saatlik serileri ve dönem özetleri.",
      "Retrospective ERA5-Land hourly series and period summaries.",
    ],
    [
      "Geometrik bağlı 26 hücrenin yalnız 6’sında saatlik seri var. Dönem puanları eş zamanlılığı kanıtlamaz. Yeniden analiz canlı tahmin değildir.",
      "Only 6 of 26 linked cells have hourly series. Period scores cannot establish coincidence. Reanalysis is not a live forecast.",
    ],
    ["triggers/observations", "Saatlik gözlemler", "Hourly observations"],
    ["triggers/snowfall", "Kar yağışı", "Snowfall"],
    ["triggers/wind-snow-transport", "Rüzgârla taşınım", "Wind transport"],
    ["triggers/snow-storage", "SWE ve depolama", "SWE and storage"],
    ["triggers/rain-on-snow", "Kar üzerine yağmur", "Rain on snow"],
    ["triggers/warming", "Hızlı ısınma", "Rapid warming"],
    ["triggers/freeze-thaw", "Donma ve çözülme", "Freeze and thaw"],
    ["triggers/compound", "Bileşik göstergeler", "Compound indicators"],
    ["triggers/episodes", "Dönem özetleri", "Episode summaries"],
    ["triggers/coverage", "Hücre desteği", "Cell support"],
  ),
  runout: area(
    ["Yayılım Senaryoları", "Runout scenarios"],
    [
      "Geometrik ulaşım açısını seçerek senaryo parametrelerini ve zarfları inceleyin.",
      "Select a geometric travel angle to inspect parameters and envelopes.",
    ],
    [
      "Açılar tehlike düzeyi değildir. Pilot AOI payı %0,0886. DYNAMIC_SOLVER_NOT_RUN · validated_runout_prediction=false",
      "Angles are not hazard levels. Pilot AOI share 0.0886%. DYNAMIC_SOLVER_NOT_RUN · validated_runout_prediction=false",
    ],
    ["runout/scenarios", "Geometrik senaryo", "Geometric scenario"],
    envelopes,
    tracks,
    ["runout/terrain-profiles", "Topoğrafik profil", "Terrain profile"],
    ["runout/boundary-censoring", "Sınır sansürü", "Boundary censoring"],
    ["runout/pilot-summaries", "Pilot özetleri", "Pilot summaries"],
  ),
  exposure: area(
    ["Maruziyet Araştırması", "Exposure research"],
    [
      "Dört geometrik senaryoda kesişimleri başlangıç alanı gruplarına göre karşılaştırın.",
      "Compare intersections across four geometric scenarios by release group.",
    ],
    [
      "OSM sorgu alanı %0,1718. Kayıt yokluğu yapı yokluğu değildir. WorldPop yerleşik nüfus tahmini anlık doluluk, tahliye ihtiyacı veya can kaybını göstermez.",
      "OSM query footprint 0.1718%. Unmapped assets may exist. WorldPop resident estimates do not indicate occupancy, evacuation needs or casualties.",
    ],
    comparison,
    ["exposure/province-summaries", "İl bazında destek", "Provincial support"],
    buildings,
    roads,
    ["exposure/settlements", "Yerleşim referansları", "Settlement references"],
    ["exposure/infrastructure", "Altyapı kategorileri", "Infrastructure categories"],
    ["exposure/population", "WorldPop · Yerleşik nüfus", "WorldPop · Residents"],
    ["exposure/coverage", "Envanter kapsamı", "Inventory coverage"],
  ),
  verification: area(
    ["Bilimsel Doğrulama", "Scientific verification"],
    [
      "Etiket yeterliliğini, doğrulama protokollerini ve ölçülemeyen metrikleri inceleyin.",
      "Inspect label sufficiency, validation protocols and unavailable metrics.",
    ],
    [
      "Sentetik test başarısı bilimsel performans değildir. Kayıt olmayan yerler doğrulanmış negatif etiket değildir.",
      "Synthetic tests do not measure scientific performance. Missing records are not verified negatives.",
    ],
    ["verification/label-readiness", "Tarihsel etiketler", "Historical labels"],
    ["verification/data-quality", "Negatif etiketler", "Negative labels"],
    ["susceptibility/validation", "PRA doğrulaması", "PRA verification"],
    ["verification/runout-verification", "Yayılım doğrulaması", "Runout verification"],
    [
      "verification/protocols",
      "Meteorolojik doğrulama ve protokoller",
      "Meteorological verification and protocols",
    ],
    ["verification/temporal-validation", "Zamansal sızıntı", "Temporal leakage"],
    ["verification/spatial-validation", "Mekânsal sızıntı", "Spatial leakage"],
    ["verification/baselines", "Referans modeller", "Reference baselines"],
    ["verification/uncertainty", "Belirsizlik", "Uncertainty"],
    ["verification/calibration-readiness", "Kalibrasyon", "Calibration"],
  ),
  sources: area(
    ["Kaynaklar ve Veri Kalitesi", "Sources and data quality"],
    [
      "Lisans, erişim ve veri kökenini kaynağında inceleyin.",
      "Inspect licence, access and provenance at source.",
    ],
    [
      "Açık erişim yeniden dağıtım izni vermez. Yalnız etkin revizyonlar sorgulanır. Önceki sürümler kapsam dışıdır.",
      "Open access does not grant redistribution rights. Only active revisions are requested. Superseded versions are excluded.",
    ],
    ["sources", "Kaynak kaydı", "Source registry"],
    ["terrain/artifacts", "Arazi revizyonları", "Terrain revisions"],
    ["snow/artifacts", "Kar revizyonları", "Snow revisions"],
    ["runout/artifacts", "Yayılım revizyonları", "Runout revisions"],
    ["events/data-quality", "Envanter kalitesi", "Inventory quality"],
    ["triggers/data-quality", "Meteoroloji kalitesi", "Meteorological quality"],
  ),
  readiness: area(
    ["Model Hazırlığı", "Model readiness"],
    [
      "Altı araştırma ürünü için on iki bağımsız hazırlık boyutu.",
      "Twelve independent readiness dimensions for six research products.",
    ],
    [
      "Hazırlık boyutları tek bir başarı yüzdesine dönüştürülemez. Planlanan akışlar veri indirmez. CONTRACT_ONLY_NOT_ACTIVE",
      "Readiness dimensions cannot be reduced to a success percentage. Planned streams do not download data. CONTRACT_ONLY_NOT_ACTIVE",
    ],
    ["verification/overview", "Ürün ve boyut matrisi", "Product and dimension matrix"],
    ["verification/prospective-capture-readiness", "Planlanan veri akışları", "Planned streams"],
    ["verification/calibration-readiness", "Kalibrasyon hazırlığı", "Calibration readiness"],
  ),
};
export type ScreenId = keyof typeof screens;
export const screenHref = (id: ScreenId) => (id === "overview" ? "/avalanche" : "/avalanche/" + id);
