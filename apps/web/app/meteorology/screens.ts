import type { Endpoint } from "../../lib/meteorology";

type Labels = readonly [string, string];
interface Screen {
  title: Labels;
  description: Labels;
  boundary: Labels;
  panels: readonly (readonly [Endpoint, string, string])[];
}

export const screens = {
  "overview": {
    title: ["Türkiye Meteoroloji Araştırmaları","Türkiye Meteorology Research"],
    description: ["Türkiye coğrafi referansı, yer gözlemleri ve tarihsel araştırma kapsamı.","Türkiye geographic reference, surface observations and historical research coverage."],
    boundary: ["İl sınırları referans coğrafyadır. Meteorolojik gözlem ve doğrulanmış model kapsamı ayrı ölçülür.","Province boundaries show reference geography. Observation and validated model coverage are measured separately."],
    panels: [
      ["geography/overview","Ulusal coğrafya","National geography"],
      ["stations/statistics","İstasyon ve gözlem kapsamı","Station and observation coverage"],
      ["events/statistics","Tarihsel envanter","Historical inventory"],
      ["sources","Kaynak sicili","Source registry"],
      ["climatology/overview","ERA5 ve klimatoloji","ERA5 and climatology"],
      ["forecast-status","Tahmin hazırlığı","Forecast readiness"],
      ["model-status","Model hazırlığı","Model readiness"],
      ["scientific-readiness","Bilimsel sınırlamalar","Scientific limitations"],
      ["taxonomy","Meteorolojik olay tipleri","Meteorological event types"],
    ],
  },
  "stations": {
    title: ["İstasyon atlası ve gözlemler","Station Atlas and Observations"],
    description: ["NOAA GHCN-Daily ve ISD Global Hourly istasyonlarını kaynak, kapsam ve QC bilgileriyle inceleyin.","Explore NOAA GHCN-Daily and ISD Global Hourly stations with coverage and QC metadata."],
    boundary: ["Katalog istasyon kaydı ve ölçüm kapsamı ayrı tutulur. Takma kimlikler bağımsız istasyon sayımı olarak kullanılmaz.","Catalogue metadata and measurement coverage are separate. Aliases do not count as independent stations."],
    panels: [
      ["stations/statistics","İstasyon istatistikleri","Station statistics"],
      ["observations/coverage","Gerçek gözlem kapsamı","Observation coverage"],
      ["data-quality","Kalite kontrolü","Quality control"],
    ],
  },
  "climatology": {
    title: ["Klimatoloji ve iklim normalleri","Climatology and Climate Normals"],
    description: ["1991–2020 aday referans dönemi, ERA5 manifesti ve ETCCDI indeksleri.","1991–2020 candidate reference period, ERA5 manifest and ETCCDI indices."],
    boundary: ["WMO tamlık ölçütleri değerlendirilir. 10 km araştırma grid’i geçicidir. Raster sicili metadata kapsamındadır.","WMO completeness is assessed. The 10 km research grid is provisional. Raster registry entries are metadata."],
    panels: [
      ["climatology/overview","Üretim ve edinim durumu","Production and acquisition status"],
      ["climatology/baselines","Referans dönemleri","Baselines"],
      ["climatology/definitions","WMO yöntemleri","WMO methods"],
      ["climatology/assets","ERA5 varlık sicili","ERA5 asset registry"],
      ["climatology/stations","İstasyon normalleri","Station normals"],
      ["grids","Grid ve doğal çözünürlük","Grids and native resolution"],
      ["grids/crosswalk","Crosswalk ve alan ağırlıkları","Crosswalk and area weights"],
      ["extremes/indices","ETCCDI tanımları","ETCCDI definitions"],
      ["extremes/annual","Yıllık indeksler","Annual indices"],
      ["extremes/seasonal","Mevsimsel indeksler","Seasonal indices"],
      ["climatology/coverage","Kapsam","Coverage"],
      ["climatology/quality","Veri kalitesi","Data quality"],
    ],
  },
  "temperature": {
    title: ["Sıcaklık aşırılıkları","Temperature Extremes"],
    description: ["Tmax, Tmin, don ve sıcaklık epizotları için yöntem ve istasyon filtreleri.","Station and method filters for Tmax, Tmin, frost and temperature episodes."],
    boundary: ["Kesintili ve sansürlü epizotlarda sınır ve eksik gün bayraklarını inceleyin. Strict ve exploratory yöntemlerin sonuçları ayrı değerlendirilir.","Review boundary and missing-day flags on interrupted and censored episodes. Strict and exploratory results are evaluated separately."],
    panels: [
      ["temperature/overview","Kapsam özeti","Coverage overview"],
      ["temperature/heatwaves","Sıcak hava dalgaları","Heat waves"],
      ["temperature/cold-waves","Soğuk hava dalgaları","Cold waves"],
      ["temperature/compound-heat","Bileşik sıcaklık olayları","Compound heat events"],
      ["temperature/tropical-nights","Tropikal geceler","Tropical nights"],
      ["temperature/frost","Don ve buz günleri","Frost and ice days"],
      ["temperature/definitions","Eşikler ve 3/5/6 gün tanımları","Thresholds and 3/5/6-day definitions"],
      ["temperature/stations","İstasyon kapsamı","Station coverage"],
      ["extremes/annual","Yıllık Tmax ve Tmin indeksleri","Annual Tmax and Tmin indices"],
      ["temperature/quality","Eksik veri ve kalite","Missing data and quality"],
    ],
  },
  "precipitation-wind": {
    title: ["Aşırı yağış ve rüzgâr","Extreme Precipitation and Wind"],
    description: ["Günlük uçlar, birikim pencereleri, hamleler ve bileşik adaylar.","Daily extremes, accumulation windows, gusts and compound candidates."],
    boundary: ["Rx1day çevresinde eksik gün varsa Rx5day karşılaştırması sınırlıdır. Eksik ISD 1 ve 3 saat pencereleri NOT_AVAILABLE. Sürekli rüzgâr süresi bağımsız kanıt gerektirir.","Missing days around Rx1day limit Rx5day comparisons. Missing ISD 1h and 3h windows are NOT_AVAILABLE. Sustained wind duration requires independent evidence."],
    panels: [
      ["precipitation/overview","Yağış kapsamı","Precipitation coverage"],
      ["precipitation/extremes","Rx1day, Rx5day, CDD ve CWD","Rx1day, Rx5day, CDD and CWD"],
      ["precipitation/windows","1–72 saat birikim pencereleri","1–72 hour accumulation windows"],
      ["precipitation/episodes","Yağış epizotları","Precipitation episodes"],
      ["precipitation/definitions","Yağış yöntemleri ve eşikleri","Precipitation methods and thresholds"],
      ["wind/extremes","Sürekli rüzgâr","Sustained wind"],
      ["wind/gusts","Rüzgâr hamleleri","Wind gusts"],
      ["wind/direction","Dairesel rüzgâr yönü","Circular wind direction"],
      ["analysis/compound-weather","Bileşik rüzgâr–yağış","Compound wind and precipitation"],
      ["analysis/extreme-value-readiness","GEV ve GPD hazırlığı","GEV and GPD readiness"],
      ["analysis/precipitation-wind-quality","Kalite ve veri boşlukları","Quality and data gaps"],
    ],
  },
  "convective": {
    title: ["Konvektif fırtına ortamları","Convective Storm Environments"],
    description: ["Atmosferik profiller, kararlılık, rüzgâr kesmesi ve tarihsel vaka araştırmaları.","Atmospheric profiles, instability, wind shear and historical case research."],
    boundary: ["10 m–500 hPa proxy ve gerçek AGL kesmesi farklı değişkenlerdir. Çevresel göstergeler hortum olasılığı veya dolu çapı vermez.","10 m–500 hPa proxy and AGL shear are different variables. Environmental indicators do not estimate tornado probability or hail size."],
    panels: [
      ["convection/overview","Araştırma kapsamı","Research coverage"],
      ["convection/cases","Tarihsel vakalar","Historical cases"],
      ["convection/profiles","Dikey profiller","Vertical profiles"],
      ["convection/instability","CAPE/CIN ve SB/ML/MU","CAPE/CIN and SB/ML/MU"],
      ["convection/wind-shear","AGL kesmesi ve proxy","AGL shear and proxy"],
      ["convection/helicity","Fırtına bağıl helisite","Storm-relative helicity"],
      ["convection/freezing-level","Donma seviyesi","Freezing level"],
      ["convection/tornado-readiness","Hortum kaynak hazırlığı","Tornado source readiness"],
      ["convection/hail-readiness","Dolu kaynak hazırlığı","Hail source readiness"],
      ["convection/lightning","Yıldırım kaynak hazırlığı","Lightning source readiness"],
      ["convection/quality","Profil kalitesi","Profile quality"],
    ],
  },
  "winter-hazards": {
    title: ["Kış meteorolojisi","Winter Meteorology"],
    description: ["Kar, görüş, yağış fazı ve çığ araştırması için ölçüm ve yöntem kayıtları.","Measurement and method records for snow, visibility, precipitation phase and avalanche research."],
    boundary: ["Kar derinliği SWE sağlamaz. Düşük görüş tek başına tipi kanıtı değildir. Gözlem yokluğu olay yokluğu anlamına gelmez.","Snow depth does not provide SWE. Low visibility alone is insufficient evidence of a blizzard. Missing observations do not imply no events."],
    panels: [
      ["winter/overview","Kış kapsamı","Winter coverage"],
      ["winter/snowfall","Kar yağışı","Snowfall"],
      ["winter/snow-depth","Kar derinliği","Snow depth"],
      ["winter/snow-episodes","Kar epizotları","Snow episodes"],
      ["winter/blizzard","Tipi araştırması","Blizzard research"],
      ["winter/freezing-rain","Donan yağmur","Freezing rain"],
      ["winter/precipitation-phase","Yağış fazı","Precipitation phase"],
      ["atmosphere/fog","Sis","Fog"],
      ["atmosphere/visibility","Görüş mesafesi","Visibility"],
      ["convection/freezing-level","Donma seviyesi","Freezing level"],
      ["winter/avalanche-readiness","Çığ araştırması devri","Avalanche research handoff"],
      ["winter/quality","Kış verisi kalitesi","Winter data quality"],
    ],
  },
  "dust": {
    title: ["Atmosferik toz","Atmospheric Dust"],
    description: ["ISD present-weather gözlemleri, tarihsel vakalar ve CAMS kaynak hazırlığı.","ISD present-weather observations, historical cases and CAMS readiness."],
    boundary: ["PM10 ile mineral toz göstergeleri ayrı değişkenlerdir. CAMS AUTH_REQUIRED veya METADATA_ONLY durumunda haritalanabilir raster yoktur.","PM10 and mineral dust are distinct variables. CAMS AUTH_REQUIRED or METADATA_ONLY provides no displayable raster."],
    panels: [
      ["atmosphere/dust","Toz gözlemleri ve CAMS","Dust observations and CAMS"],
      ["atmosphere/dust/cases","Tarihsel toz vakaları","Historical dust cases"],
      ["atmosphere/present-weather","ISD present-weather","ISD present weather"],
      ["atmosphere/visibility","Görüş mesafesi","Visibility"],
      ["sources","Kaynak sicili","Source registry"],
      ["winter/coverage","Veri kapsamı","Data coverage"],
    ],
  },
  "forecasts": {
    title: ["NWP ve ensemble araştırmaları","NWP and Ensemble Research"],
    description: ["GFS, GEFS ve ECMWF arşivleri, model vadesi ve üye kapsamı.","GFS, GEFS and ECMWF archives, model lead time and member coverage."],
    boundary: ["Tarihsel arşiv araştırması. Ham üye aşım oranı kalibre edilmemiştir. Quantile bantları örneklem dağılımını gösterir.","Historical archive research. Raw member exceedance fractions are uncalibrated. Quantile bands describe the member sample distribution."],
    panels: [
      ["forecasts/overview","Arşiv kapsamı","Archive coverage"],
      ["forecasts/models","Model ve doğal çözünürlük","Models and native resolution"],
      ["forecasts/runs","Başlangıç ve yayın zamanları","Initialization and publication times"],
      ["forecasts/deterministic","Deterministik tahmin","Deterministic forecast"],
      ["forecasts/ensemble/members","Kontrol ve perturbed üyeler","Control and perturbed members"],
      ["forecasts/ensemble/statistics","Quantile ve ensemble bantları","Quantiles and ensemble bands"],
      ["forecasts/ensemble/exceedance","Ham üye eşik aşımı","Raw member exceedance"],
      ["forecasts/strict-as-of","Strict As-Of","Strict As-Of"],
      ["forecasts/availability","Edinim ve erişim","Acquisition and access"],
      ["forecasts/assets","Kaynak revizyonları","Source revisions"],
      ["forecasts/readiness","Model hazırlığı","Model readiness"],
    ],
  },
  "verification": {
    title: ["Tahmin doğrulama","Forecast Verification"],
    description: ["2023–2024 tarihsel pilotun tahmin–gözlem eşleşmelerini ve metriklerini inceleyin.","Explore forecast–observation pairs and metrics from the 2023–2024 historical pilot."],
    boundary: ["Eşleşmeler istasyon ve zaman örnekleridir. Sıfır paydalı metrikler NULL kalır. Bağımsız fiziksel afet doğrulaması için ayrı envanter gerekir.","Matches are station-time samples. Metrics with zero denominators remain NULL. Independent physical hazard verification requires a separate inventory."],
    panels: [
      ["verification/overview","Doğrulama özeti","Verification overview"],
      ["verification/studies","Tarihsel araştırma çalışmaları","Historical research studies"],
      ["verification/pairs","Tahmin–gözlem eşleşmeleri","Forecast–observation pairs"],
      ["verification/deterministic","Bias, MAE, RMSE, MedAE ve korelasyon","Bias, MAE, RMSE, MedAE and correlation"],
      ["verification/categorical","2×2 tablo ve eşik metrikleri","2×2 table and threshold metrics"],
      ["verification/baselines","Persistence ve referans becerisi","Persistence and baseline skill"],
      ["verification/coverage","Örneklem kapsamı","Sample coverage"],
      ["verification/quality","Eşleşme muhasebesi","Match accounting"],
    ],
  },
  "ensemble-skill": {
    title: ["Ensemble doğrulama ve beceri","Ensemble Verification and Skill"],
    description: ["Üye kapsamı, beceri metrikleri ve gözlem tabanlı tanı grafikleri.","Member coverage, skill metrics and observation-based diagnostics."],
    boundary: ["Tam 31 üyeli tarihsel pilot küçük bir eşleşme örneklemidir. FSS için mekânsal gözlem desteği gerekir. Kalibrasyon ve baseline bekleyen BSS değerleri NULL kalır.","The full 31-member historical pilot uses a small matched sample. FSS requires spatial observations. BSS pending calibration or a baseline remains NULL."],
    panels: [
      ["verification/ensemble","Tam kadro ve altküme","Full roster and subset"],
      ["verification/crps","Empirical CRPS ve Fair CRPS","Empirical CRPS and Fair CRPS"],
      ["verification/brier","Brier Score ve Brier Skill Score","Brier Score and Brier Skill Score"],
      ["verification/reliability","Güvenilirlik diyagramı","Reliability diagram"],
      ["verification/rank-histogram","Talagrand sıra histogramı","Talagrand rank histogram"],
      ["verification/spread-skill","Yayılım ve beceri","Spread and skill"],
      ["verification/limitations","FSS ve örneklem sınırları","FSS and sample limitations"],
    ],
  },
  "readiness": {
    title: ["Bilimsel hazırlık ve kaynaklar","Scientific Readiness and Sources"],
    description: ["Kaynak hakları, edinim engelleri, tarihsel envanter ve bilimsel veri devirleri.","Source rights, acquisition barriers, historical inventory and scientific handoffs."],
    boundary: ["Kanonik olaylar, kaynak kayıtları ve toplu istatistikler ayrı değerlendirilir. Kayıt yokluğu negatif etiket üretmez.","Canonical events, source records and aggregate statistics are evaluated separately. Missing records do not yield negative labels."],
    panels: [
      ["scientific-readiness","Bilimsel yöntem ve hazırlık","Scientific methods and readiness"],
      ["sources","Kaynaklar ve lisanslar","Sources and licences"],
      ["events","Kanonik olaylar","Canonical events"],
      ["inventory","Kaynak envanteri","Source inventory"],
      ["aggregate-statistics","Toplu istatistikler","Aggregate statistics"],
      ["data-quality","QC ve veri kapsamı","QC and coverage"],
      ["verification/calibration-readiness","Kalibrasyon hazırlığı","Calibration readiness"],
      ["model-status","Model hazırlığı","Model readiness"],
      ["verification/limitations","Bilimsel engeller","Scientific barriers"],
    ],
  },
} as const satisfies Record<string, Screen>;

export type ScreenId = keyof typeof screens;

export function screenHref(id: ScreenId) {
  return id === "overview" ? "/meteorology" : `/meteorology/${id}`;
}
