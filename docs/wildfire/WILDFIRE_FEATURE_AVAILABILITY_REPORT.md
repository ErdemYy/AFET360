# AFET360 — Gerçek Feature Erişilebilirlik ve Eksik Girdi Raporu (WF-DATASET-R2)

- **Kaynak Modül:** [`feature_store.py`](../../apps/api/afet360_api/wildfire_archive/feature_store.py) · [`build_wildfire_feature_bundle.py`](../../scripts/build_wildfire_feature_bundle.py)
- **AOI Kapsamı:** Muğla Pilot AOI v1 (`EPSG:32635`, 229 ana 10 km hücre, 1/81 il — `is_national_coverage = false`)
- **Yeni Dış Veri İndirme:** `0 B` (yalnız mevcut yerel doğrulanmış arşivler salt okunur kullanıldı)

## 1. Mevcut ve Feature Bundle'a Bağlanan Gerçek Kaynaklar

| Alan | Değişkenler | Gerçek Kaynak & Revizyon | Doğal Çözünürlük | Zamansal Destek & Sınıf | Kapsam (2021–2025) |
| --- | --- | --- | --- | --- | --- |
| **Meteoroloji** | `T2m` (ort/max), `RH2m` (ort/min), `wind_10m`, `wind_dir` (sin/cos), `precip` (24s/72s/7g/30g), FWI öğle girdileri | Open-Meteo ERA5 (`era5_mugla_hourly_2020..2025.jsonl.gz`, 47 nokta) | `0.25°` saatlik → günlük 00:00 UTC kesim | `RETROSPECTIVE_REANALYSIS` (`< cutoff`, `as_of_eligible=false`) | **Tam (2020–2025, 6 yıl)** |
| **Kuraklık** | `SPI-1/3/6/12 V2`, `SPEI-1/3/6/12 V2`, `SSMI-1/3/6/12 V2`, `SRI-3 V3` | Drought DR-2R / DR-3R / DR-4R / DR-7R (ERA5-Land V2, Muğla 165 hücre altkümesi) | `0.10°` (~9 km) aylık | Yalnız **tamamlanmış önceki takvim ayı** (`month_end < cutoff`); günlük çoğaltma yasak | **Tam (2020-12..2025-12)** |
| **Bitki Örtüsü (Dinamik)** | `NDVI`, `EVI` | NASA VIIRS `VNP13A1 v002` (`h20v05`, 232 granül Muğla hücre özetleri) | `500 m` 16 günlük bileşik | `SATELLITE_COMPOSITE` (`composite_end_utc < cutoff`, max 48 gün bayatlık) | **Tam (2020-12..2025-12)** |
| **Arazi Örtüsü (Statik)** | Orman, çalı, otlak, tarım, yapı, çıplak, su oranları | ESA WorldCover 2021 `v200` (`N36E027`, CC BY 4.0) | `10 m` → 229 hücre | `STATIC_PROXY` (2021 kesiti; fiziksel yakıt yükü değildir) | **Tam (229/229 hücre)** |
| **Topografya (Statik)** | Yükseklik (ort/std), eğim (ort/std), bakı (sin/cos) | Copernicus DEM GLO-30 Public (`elevation/slope/aspect.cog.tif`) | `30 m` `EPSG:32635` → 229 hücre | `STATIC_TOPOGRAPHY` (`as_of_eligible=true`) | **Tam (229/229 hücre)** |

## 2. Eksik / Yetersiz Kaynaklar (Sıfırla Doldurulmaz — `None` Korunur)

| Değişken / Kaynak | Durum | Eksiklik Nedeni | Ayrı Transfer / Edinim Planı (Başlatılmadı) |
| --- | --- | --- | --- |
| **VCI / VHI** (`veg_vci`, `veg_vhi`) | `INSUFFICIENT_INPUTS` | Drought DR-5R MODIS klimatolojisi Konya/Çukurova/Harran havzalarını kapsar, Muğla için `>=10` yıllık piksel klimatolojisi yoktur. | 2012–2025 Muğla `MOD13A1` + `MOD11A2` AppEEARS/LPDAAC altkümesi (~2–4 GiB, ayrı onay gerektirir). |
| **Operasyonel NWP Tahmin (NOAA GFS 0.25°)** | `AVAILABLE_PARTIAL_PILOT_ONLY` | Yalnız 6 günlük Temmuz 2021 GFS pilotu mevcuttur; çok yıllı operasyonel tahmin arşivi indirilmemiştir. | 2021–2025 Mayıs–Ekim Muğla GFS `pkg-02` (~12,35 GiB, ayrı kullanıcı onayı gerektirir). |
| **Günlük Flash Drought (CDS)** | `NOT_AVAILABLE` | DR-7 günlük CDS pilotu `PENDING_PROVIDER_QUEUE` durumundadır. | Ayrı CDS kuyruk onayı gerektirir. |
| **Ulusal Türkiye VIIRS Kapsamı** | `NOT_AVAILABLE` | Mevcut 8.189 çiftlik arşiv yalnız Muğla Pilot AOI v1 (1/81 il) içindir. | Ulusal genişletme bu görevde başlatılmaz; ayrı bütçe ve onay gerektirir. |
