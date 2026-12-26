import type { Endpoint } from "../../lib/drought";

type Pair = readonly [string, string];
type Screen = {
  title: Pair;
  description: Pair;
  boundary: Pair;
  panels: readonly (readonly [Endpoint, string, string])[];
};

export const screens = {
  "overview": {
    title: ["Türkiye Kuraklık Araştırmaları","Türkiye Drought Research"],
    description: ["1991–2025 araştırma dönemi · Yağış, su dengesi, toprak nemi ve akış","1991–2025 study period · Precipitation, water balance, soil moisture and runoff"],
    boundary: ["Kayıt sayısı, kesintisiz zaman veya alan kapsamı anlamına gelmez.","Record counts do not establish continuous temporal or spatial coverage."],
    panels: [
      ["geography/coverage","Coğrafi kapsam","Geographic coverage"],
      ["compound/status","Bileşik kuraklık","Compound drought"],
      ["model-status","Model hazırlığı","Model readiness"],
      ["impacts/data-quality","Etki verisi kalitesi","Impact quality"],
      ["observations/coverage","Gözlemler","Observations"],
      ["capabilities","Yetenekler","Capabilities"],
    ],
  },
  "atlas": {
    title: ["Türkiye Kuraklık Atlası","Türkiye Drought Atlas"],
    description: ["İller, araştırma havzaları ve özgün grid hücreleri","Provinces, research basins and native grid cells"],
    boundary: ["81 il ve 115 HydroBASINS EU L6 alt havzası hedef kapsamdır. Resmî 25 SYGM havzası ayrı bir katmandır.","Target scope covers 81 provinces and 115 HydroBASINS EU L6 units, distinct from the 25 official SYGM basins."],
    panels: [
      ["meteorological/severity","SPI · Şiddet ve alan","SPI · Severity and area"],
      ["meteorological/provinces","SPI · İl","SPI · Province"],
      ["meteorological/basins","SPI · Havza","SPI · Basin"],
      ["spei/provinces","SPEI · İl","SPEI · Province"],
      ["soil-moisture/provinces","SSMI · İl","SSMI · Province"],
      ["hydrological/provinces","SRI · İl","SRI · Province"],
      ["compound/provinces","Bileşik · İl","Compound · Province"],
      ["compound/map/layers","Katman bilgisi","Layer metadata"],
    ],
  },
  "meteorological": {
    title: ["Meteorolojik kuraklık","Meteorological drought"],
    description: ["SPI V2 · 1, 3, 6, 9, 12 ve 24 aylık yağış pencereleri","SPI V2 · 1, 3, 6, 9, 12 and 24 month precipitation windows"],
    boundary: ["1991–2020 referans dönemi. Eksik aylar sıfır yağış sayılmaz.","1991–2020 reference period. Missing months do not indicate zero rain."],
    panels: [
      ["meteorological/spi/timeseries","SPI · Zaman serisi","SPI · Time series"],
      ["meteorological/overview","Araştırma özeti","Research summary"],
      ["meteorological/baselines","Referans","Baseline"],
      ["meteorological/anomalies","Yağış anomalileri","Rainfall anomalies"],
      ["meteorological/episodes","Epizotlar","Episodes"],
      ["meteorological/provinces","İller","Provinces"],
      ["meteorological/basins","Havzalar","Basins"],
      ["meteorological/severity","Şiddet dağılımı","Severity distribution"],
      ["meteorological/fit-quality","Dağılım uyumu","Distribution fit"],
      ["meteorological/spi/coverage","Kapsam","Coverage"],
    ],
  },
  "evapotranspiration": {
    title: ["Evapotranspirasyon","Evapotranspiration"],
    description: ["SPEI · Yağış ve atmosferik su talebi","SPEI · Precipitation and atmospheric demand"],
    boundary: ["Aylık FAO-56 ET₀ yaklaşık değerdir. Sağlayıcının PEV değişkeni ayrı tutulur.","Monthly FAO-56 ET₀ is approximate. Provider PEV is a separate variable."],
    panels: [
      ["evapotranspiration/methods","ET₀ yöntemleri","ET₀ methods"],
      ["evapotranspiration/timeseries","FAO-56 ET₀","FAO-56 ET₀"],
      ["evapotranspiration/provider-pev","PEV","PEV"],
      ["water-balance","İklimsel su dengesi","Climatic water balance"],
      ["spei/timeseries","SPEI","SPEI"],
      ["spei/baselines","Referans","Baseline"],
      ["spei/spi-comparison","SPI / SPEI","SPI / SPEI"],
      ["spei/limitations","Yöntem sınırları","Method limits"],
    ],
  },
  "soil-moisture": {
    title: ["Toprak nemi","Soil moisture"],
    description: ["L1–L4 · Kök bölgesi 0–100 cm · SSMI-1/3/6/12","L1–L4 · Root zone 0–100 cm · SSMI-1/3/6/12"],
    boundary: ["Tarımsal stres bağlamı tek başına ürün kaybını doğrulamaz.","Soil stress alone cannot establish crop damage."],
    panels: [
      ["soil-moisture/layers","Derinlik katmanları","Depth layers"],
      ["soil-moisture/root-zone","Kök bölgesi","Root zone"],
      ["soil-moisture/timeseries","Nem serisi","Moisture series"],
      ["soil-moisture/ssmi/timeseries","SSMI","SSMI"],
      ["soil-moisture/ssmi/baselines","Referans","Baseline"],
      ["soil-moisture/anomalies","Anomaliler","Anomalies"],
      ["soil-moisture/coverage","Kapsam","Coverage"],
      ["soil-moisture/provinces","İl alanları","Provincial areas"],
      ["agricultural-drought/readiness","Tarımsal hazırlık","Agricultural readiness"],
    ],
  },
  "vegetation": {
    title: ["Bitki stresi","Vegetation stress"],
    description: ["MODIS C6.1 · Bitki örtüsü ve yüzey sıcaklığı","MODIS C6.1 · Vegetation and surface temperature"],
    boundary: ["Beş pilot bölge ulusal uydu kapsamı sağlamaz. Referans dönemi 2001–2020.","Five pilot regions do not provide national coverage. Reference period 2001–2020."],
    panels: [
      ["vegetation/products","Uydu ürünleri","Satellite products"],
      ["vegetation/vi-observations","NDVI / EVI","NDVI / EVI"],
      ["vegetation/vci","VCI","VCI"],
      ["vegetation/tci","TCI","TCI"],
      ["vegetation/vhi","VHI","VHI"],
      ["vegetation/coverage","Kalite ve kapsam","Quality and coverage"],
      ["vegetation/indices","Stres serileri","Stress series"],
    ],
  },
  "hydrological": {
    title: ["Hidrolojik kuraklık","Hydrological drought"],
    description: ["SRI-1/3/6/12/24 · Ampirik ve Gamma yöntemleri","SRI-1/3/6/12/24 · Empirical and Gamma methods"],
    boundary: ["ERA5-Land akış üretimi ölçülmüş debi veya baraj hacmi değildir. JRC yalnız tarihsel su yüzeyini gösterir.","ERA5-Land runoff does not measure discharge or reservoir volume. JRC shows historical surface extent only."],
    panels: [
      ["hydrological/sri/baselines","SRI yöntemleri","SRI methods"],
      ["hydrological/sri/timeseries","SRI","SRI"],
      ["hydrological/runoff/timeseries","Akış üretimi","Runoff"],
      ["hydrological/snow/swe","Kar su eşdeğeri","Snow water equivalent"],
      ["hydrological/snow/drought","Kar kuraklığı","Snow drought"],
      ["hydrological/surface-water","JRC yüzey suyu","JRC surface water"],
      ["hydrological/basins","Havza karşılaştırması","Basin comparison"],
      ["hydrological/coverage","Kapsam","Coverage"],
    ],
  },
  "compound": {
    title: ["Bileşik kuraklık","Compound drought"],
    description: ["Meteorolojik, tarımsal ve hidrolojik alanların kesişimi","Overlap of meteorological, agricultural and hydrological domains"],
    boundary: ["Bileşik skor kalibre edilmiş afet olasılığı değildir.","The composite score is not a calibrated disaster probability."],
    panels: [
      ["compound/indicators","Göstergeler","Indicators"],
      ["compound/state","İkili ve üçlü kuraklık","Dual and triple drought"],
      ["compound/agreement","Uyum","Agreement"],
      ["compound/disagreement","Ayrışma","Disagreement"],
      ["spei/spi-comparison","SPI / SPEI","SPI / SPEI"],
      ["compound/sensitivity","Duyarlılık","Sensitivity"],
      ["compound/timeseries","Zaman serisi","Time series"],
    ],
  },
  "flash-drought": {
    title: ["Hızlı gelişen kuraklık","Flash drought"],
    description: ["Pentad · Beş günlük araştırma aralıkları ve pilot edinim","Pentads · Five-day study intervals and pilot acquisition"],
    boundary: ["Günlük girdi olmadan olay çıkarımı yapılamaz.","Event detection requires daily inputs."],
    panels: [
      ["compound/flash/pilot-regions","Pilot bölgeler ve yöntemler","Pilots and methods"],
      ["compound/flash/eddi-sesr-readiness","EDDI / SESR","EDDI / SESR"],
      ["acquisition/status","Edinim","Acquisition"],
      ["compound/flash/pentad-percentiles","Pentad yüzdelikleri","Pentad percentiles"],
      ["compound/flash/events","Olay kayıtları","Event records"],
    ],
  },
  "impacts": {
    title: ["Tarihsel etkiler","Historical impacts"],
    description: ["Kaynak envanteri, aday ve doğrulanmış kayıtlar","Source inventory, candidate and verified records"],
    boundary: ["World Bank tahıl serisi ulusaldır. Verim düşüşü kuraklık zararını kanıtlamaz. NATIONAL_SERIES_NOT_PROVINCE","The World Bank cereal series is national. Yield declines do not prove drought damage. NATIONAL_SERIES_NOT_PROVINCE"],
    panels: [
      ["impacts/sources","Kaynaklar","Sources"],
      ["impacts/events","Olaylar","Events"],
      ["impacts/reconciliation","Doğrulama","Reconciliation"],
      ["impacts/agriculture/production","Tahıl üretimi","Cereal production"],
      ["impacts/agriculture/yield","Verim","Yield"],
      ["impacts/agriculture/anomalies","Tarımsal anomaliler","Agricultural anomalies"],
      ["impacts/water-resources","Su kaynakları","Water resources"],
      ["impacts/economic","Ekonomik etkiler","Economic impacts"],
    ],
  },
  "forecasts": {
    title: ["Tahmin doğrulama","Forecast verification"],
    description: ["Geriye dönük süreklilik ve klimatoloji deneyleri","Retrospective persistence and climatology experiments"],
    boundary: ["SEAS5.1 edinilmedi. Fixed ve Fold-Only ayrı deneylerdir. Canlı tahmin yoktur.","SEAS5.1 has not been acquired. Fixed and Fold-Only are separate experiments. No live forecast."],
    panels: [
      ["forecasts/sources","Tahmin kaynakları","Forecast sources"],
      ["forecasts/systems","Mevsimlik hazırlık","Seasonal readiness"],
      ["forecasts/verification/baselines","Referans deneyleri","Baseline experiments"],
      ["forecasts/verification/deterministic","Deterministik · RMSE / MAE","Deterministic · RMSE / MAE"],
      ["forecasts/verification/categorical","Kategorik","Categorical"],
      ["forecasts/verification/probabilistic","Olasılıksal · Brier / CRPS","Probabilistic · Brier / CRPS"],
      ["forecasts/calibration-readiness","Kalibrasyon","Calibration"],
      ["forecasts/spei-readiness","SPEI","SPEI"],
    ],
  },
  "readiness": {
    title: ["Bilimsel hazırlık","Scientific readiness"],
    description: ["Kaynaklar, veri sürümü, kalite ve kullanılabilirlik","Sources, revisions, quality and availability"],
    boundary: ["Kaynak kataloğu, verinin edinildiğini veya modelin doğrulandığını göstermez.","A catalogue listing does not establish data acquisition or model validation."],
    panels: [
      ["sources","Kaynak kataloğu","Source registry"],
      ["observations/coverage","Veri kapsamı","Data coverage"],
      ["assets","Veri sürümleri","Dataset revisions"],
      ["baseline-definitions","Referans tanımları","Baseline definitions"],
      ["data-quality","Veri kalitesi","Data quality"],
      ["scientific-readiness","Bilimsel sınırlar","Scientific limits"],
      ["model-status","Model hazırlığı","Model readiness"],
      ["acquisition/status","Edinim","Acquisition"],
      ["forecasts/strict-as-of","Strict-as-of","Strict-as-of"],
      ["impacts/model-readiness","Etki modeli","Impact model"],
    ],
  },
} as const satisfies Record<string, Screen>;

export type ScreenId = keyof typeof screens;

export function screenHref(id: ScreenId) {
  return id === "overview" ? "/drought" : `/drought/${id}`;
}
