# AFET360 — MET-6R Konvektif Ortam Bilimsel Kalite Güvencesi (Scientific QA) Raporu

**Tarih:** 2026-12-16 | **Dal / PR:** `antigravity/meteorology-met6-convective-environments` (PR #26) | **Motor:** `met6r.convective_env.v2`

## 1. Kapsam ve Temel Bulgular
MET-6 konvektif ortam araştırma motoru (`apps/api/afet360_api/meteorology/convective_environments.py`) 9 bilimsel bütünlük ekseninde sertleştirilmiş ve mevcut 4 gerçek Türkiye atmosferik vaka pilotu (`59.546 B` ham JSON, `0 B` ek transfer) yeni politikalarla yeniden değerlendirilmiştir.

## 2. Open-Meteo Historical Forecast API Provenance Denetimi
- **Resmî Ürün Ayrımı:** Open-Meteo `historical-forecast-api`, ERA5 reanalizi, tek bir model koşusu (`Single Runs API`) veya sabit kurşun süreli (`Previous Runs API`) arşiv değildir; operasyonel modellerin ilk tahmin saatlerini `best_match` çoklu-model dizisi olarak birleştiren kesintisiz bir seridir.
- **Doğrulanamayan Alanlar:** `actual_model_identity = "UNKNOWN_SEAMLESS_MULTI_MODEL_BEST_MATCH"`, `model_version = NULL`, `native_spatial_resolution = NULL`, `forecast_initialized_at_utc = NULL`, `issue_time_utc = NULL`, `forecast_lead_hours = NULL`, `native_model_orography_m = NULL` (varsayılan 90 m DEM istatistiksel ölçek indirgeme aktif, `elevation=nan` kullanılmadı).
- **Strict As-Of & Doğrulama Sınırı:** `strict_as_of_eligible = false`, `independent_forecast_validation = false`.

## 3. Model Orography vs İstasyon Rakımı ve Yükseklik Hassasiyet Analizi
`NormalizedVerticalProfile` ve `NormalizedProfileLevel` sözleşmeleri `station_elevation_msl_m`, `requested_elevation_m`, `api_returned_elevation_m`, `model_terrain_elevation_m`, `model_relative_agl_m` ve `station_relative_estimated_agl_m` alanlarını ayırır. Mevcut Open-Meteo yanıtlarında doğal model orografisi doğrulanamadığından tüm 4 vaka `elevation_evidence_class = API_RETURNED_DEM_ELEVATION_UNVERIFIED_OROGRAPHY` ve `agl_classification = PARTIAL_RESEARCH_ESTIMATE` olarak sınıflandırılmıştır.

| Vaka (12Z Örneği) | API DEM Rakımı (m) | İstasyon Rakımı (m) | -100 m Yeraltı / Donma AGL (m) | 0 m (Ref) Yeraltı / Donma AGL (m) | +100 m Yeraltı / Donma AGL (m) |
|---|---:|---:|---|---|---|
| Giresun (2023-09-03) | 1,0 | 37,0 | `0` / `4351,3 m` | `0` / `4350,3 m` | `0` / `4250,3 m` |
| Edirne (2023-11-04) | 65,0 | 51,0 | `1` / `3471,3 m` | `1` / `3406,3 m` | `1` / `3306,3 m` |
| Çankırı (2023-07-27) | 738,0 | 751,0 | `4` / `3913,0 m` | `4` / `3813,0 m` | `4` / `3713,0 m` |
| Kütahya (2024-11-26) | 974,0 | 969,0 | `4` / `293,4 m` | `4` / `193,4 m` | `5` / `169,8 m` |

Toplam yeraltı basınç seviyesi dışlama sayısı mevcut API DEM referansıyla yeniden doğrulanmıştır: **231** seviye-saat (Giresun `0`, Edirne `42`, Çankırı `93`, Kütahya `96`). Kütahya `+100 m` hassasiyetinde 4'ten 5 seviyeye çıktığı gösterilmiştir.

## 4. 4 Gerçek Vakanın MET-6 (v1) vs MET-6R (v2) Karşılaştırması
MET-6R sürüm politikası `MAX_SHEAR_GAP_0_6KM_M = 1500 m`, `MAX_SHEAR_GAP_0_1KM_M = 600 m` ve katman-bazlı SRH boşluk kapılarını (`0-1 km <= 600 m`, `0-3 km <= 1200 m`, `0-6 km <= 1800 m`) uygular. 12 basınç seviyeli arşivde `500 hPa` ile `400 hPa` arasındaki dikey boşluk **1.617–1.692 m** olduğundan `0–6 km AGL` shear ve `Bunkers SRH` artık sahte kesintisiz profil gibi sunulmaz; dürüstçe `EXCESSIVE_VERTICAL_GAP` / `INSUFFICIENT_VERTICAL_RESOLUTION` (`NULL`) döndürülür.

| Vaka | 500–400 hPa Maks. Boşluk (m) | MET-6 v1 0–6 km Shear (m/s) | MET-6R v2 0–6 km Shear | 10m–500hPa Proxy (m/s) | 0–1 km AGL Shear (m/s) | MET-6 v1 0–3 km SRH | MET-6R v2 0–3 km SRH | CAPE / CIN (J/kg) | Donma Seviyesi AGL (m) |
|---|---:|---:|---|---:|---:|---|---|---|---:|
| **Giresun** (`24h`) | 1.679–1.687 | 12,42 | `NULL` (`EXCESSIVE_VERTICAL_GAP`, 24/24) | 12,691 | 7,180 (`24/24`, `PARTIAL`) | 67,7 (`24/24`) | `NULL` (`INSUFFICIENT`, 24/24) | `440 / -81..-11` (`0` çelişki) | 4.256,3–4.492,6 (`24/24 SINGLE`) |
| **Edirne** (`48h`) | 1.617–1.681 | 38,09 | `NULL` (`EXCESSIVE_VERTICAL_GAP`, 48/48) | 36,357 | 24,890 (`48/48`, `PARTIAL`) | 432,75 (`48/48`) | `NULL` (`INSUFFICIENT`, 48/48) | `1000 / -258..0` (`0` çelişki) | 2.578,9–3.945,0 (`48/48 SINGLE`) |
| **Çankırı** (`24h`) | 1.675–1.692 | 25,89 | `NULL` (`EXCESSIVE_VERTICAL_GAP`, 24/24) | 24,765 | 14,807 (`24/24`, `PARTIAL`) | 120,52 (`3/24`) | `NULL` (`INSUFFICIENT`, 24/24) | `1280 / -287..0` (`0` çelişki) | 3.596,2–3.932,7 (`24/24 SINGLE`) |
| **Kütahya** (`24h`) | 1.617–1.628 | 33,62 | `NULL` (`EXCESSIVE_VERTICAL_GAP`, 24/24) | 29,010 | 13,300 (`24/24`, `PARTIAL`) | 195,52 (`24/24`) | `NULL` (`INSUFFICIENT`, 24/24) | `0 / 0..0` (`0` çelişki) | 34,9–234,1 (`13 SFC_BELOW, 9 SINGLE, 2 MULTIPLE`) |

## 5. Sertleştirilen Motor Sözleşmeleri
1. **Dikey Profil Bütünlüğü:** Sonlu koordinatlar (`[-90,90]`, `[-180,180]`), saat dilimli `valid_time_utc`, `300–1100 hPa` yüzey basıncı, jeopotansiyel $\Phi/g_0$ vs $Z$ tutarlılığı (`<= 2 m`), basınç azaldıkça monoton yükseklik artışı (`NON_MONOTONIC_HEIGHT_ORDER` / `DUPLICATE_GEOPOTENTIAL_HEIGHT`), RH/özgül nem fiziksel sınırları ve profil kimliğinde sürüm/model/koordinat koruması.
2. **CAPE / CIN İşaret Konvansiyonu:** `NEGATIVE_J_PER_KG` altında pozitif CIN değeri artık `min(0, value)` ile sessizce sıfırlanmaz; `SOURCE_CONVENTION_CONFLICT` döndürülür. `VALID_ZERO` ile `UNKNOWN_MISSING` ayrılmıştır. `PROVIDER_UNSPECIFIED` parsel tanımı kanonik SCP/STP/EHI uygunluğunu kapatır.
3. **AGL Shear & SRH / Bunkers:** 10 m rüzgârı olmadan > 150 m'den başlayan profil `INSUFFICIENT_NEAR_SURFACE_SUPPORT` ile reddedilir. Bunkers 0–6 km ortalama rüzgârında yükseklik-ağırlıklı trapez integrasyon ile aritmetik ortalama birlikte raporlanır; sıfıra yakın shear (`< 1,0 m/s`) durumunda sessiz ortalama-rüzgâr dönüşü kaldırılıp `BUNKERS_DEGENERATE_LOW_SHEAR` döndürülür. SRH işareti analitik saat-yönünde çeyrek-daire hodografta doğrulanmıştır (`metpy` kurulu değildir; yeni bağımlılık eklenmemiştir).
4. **Donma Seviyesi & Bileşik İndeksler:** Ardışık `0 °C` seviyeleri `ZERO_TEMPERATURE_LAYER` aralığı olarak tekilleştirilir; yüzey sıcaklığı eksikse kesin `SURFACE_BELOW_FREEZING` yerine `SAMPLED_COLUMN_BELOW_FREEZING_SURFACE_UNKNOWN` döndürülür. Tüm sıcak/soğuk katman sırası MET-7 donan yağmur motoru için korunur. Sabit katmanlı bileşikler `AFET360_EXPLORATORY_PROXY` olarak etiketlenir.

## 6. ERA5 CDS Checkpoint & Korunan Sınırlar
- `5c1d87e1-7f92-4246-9ead-00fc81c45d33` (Tmin smoke) salt okunur kontrolde hâlâ `accepted` (`QUEUED`); yeniden gönderilmemiştir. `smoke_tmax_2024_07.nc` (`27.686 B`, SHA-256 `3beb8b50cbbc808c...`) korundu (`1/3` smoke, `0/105` üretim, MET-3 defteri `75.273.766 B / 1,25 GiB`).
- `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `negative_label_count = 0`, `official_warning = false`, `apps/web/` `0` değişiklik.
