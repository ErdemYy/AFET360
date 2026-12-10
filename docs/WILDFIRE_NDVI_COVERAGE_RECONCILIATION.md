# AFET360 — NASA VNP13A1 v002 NDVI/EVI Kapsam Uzlaştırma Raporu (`WILDFIRE_NDVI_COVERAGE_RECONCILIATION`)

- **Tarih:** 9 Aralık 2026
- **Ürün:** NASA LP DAAC VIIRS/S-NPP **`VNP13A1` Collection `002`** (`500 m`, `h20v05`, native Sinusoidal)
- **Doğrulanan Yerel Kaynaklar:** `vnp13a1_2021_2025_inventory.json`, `vnp13a1_streaming_checkpoint.json`, `vnp13a1_series/*.json.gz` (`232` dosya), `vnp13a1_appeears/pilot_parity_report.json`

---

## 1. Önceki Hedef (`240` CMR Öğesi) ile Nihai Sayı (`232` Benzersiz Kompozit) Farkının Kesin Nedeni

Önceki envanterde yer alan **`240` granül öğesi** ile nihai yerel arşivdeki **`232` benzersiz kompozit tarihi** arasındaki **`8` öğelik fark**, eksik veri değil **NASA CMR yıllık sorgu sınırındaki kesin 8 çift-sayım (year-boundary overlap) tekrarından** kaynaklanmaktadır:

1. **VNP13A1.002 Resmî Ürün Sözleşmesi ve Kadansı (Düzeltme):**
   - `VNP13A1.002`, **`16 günlük kompozit penceresine`** (`500_m_16_days_NDVI`, `500_m_16_days_EVI`) sahip olup **`8 günlük kayan adım (rolling cadence)`** ile üretilir (`DOY 001, 009, 017, …, 353, 361`).
   - Bu nedenle her takvim yılında teorik olarak **tam `46` benzersiz kompozit** üretilir (`5 yıl × 46 = 230` kompozit).
   - **Önceki Rapordaki İfade Düzeltmesi:** `WF_4A_PARALLEL_PRODUCTION_RECOVERY_REPORT.md` içindeki *"8-günlük kompozit"* ifadesi bilimsel olarak **hatalı kısaltmadır**; doğru tanım **"8 günlük kayan adımda üretilen 16 günlük kompozit"**tir. Bu ayrım zamansal sızıntı için kritiktir: bir kompozitin bitiş zamanı (`composite_end_utc`), başlangıcından (`composite_start_utc`) 8 gün değil **15–16 gün** sonradır (`composite_end_utc <= forecast_issue_time` zorunludur).
2. **CMR Yıllık Sorgu Çakışmasının Matematiği (`240 - 8 = 232`):**
   - Her yılın son iki kompoziti (`DOY 353` = 18/19 Aralık ve `DOY 361` = 26/27 Aralık) 16 günlük pencere nedeniyle bir sonraki yılın Ocak ayına taşar (ör. `2020-12-18..2021-01-02` ve `2020-12-26..2021-01-10`).
   - `vnp13a1_2021_2025_inventory.json` oluşturulurken CMR yıllık takvim pencereleriyle sorgulandığı için her yıl `46 + 2 = 48` öğe döndürmüştür (`5 × 48 = 240` ham CMR kaydı).
   - `2021–2025` içindeki **4 yıl geçişinde** (`2021→2022`, `2022→2023`, `2023→2024`, `2024→2025`) aynı Aralık kompozitleri ikişer kez listelenmiştir (`4 × 2 = 8` birebir tekrar):
     - `2021-12-19` (`×2`), `2021-12-27` (`×2`)
     - `2022-12-19` (`×2`), `2022-12-27` (`×2`)
     - `2023-12-19` (`×2`), `2023-12-27` (`×2`)
     - `2024-12-18` (`×2`), `2024-12-26` (`×2`)
   - Tekrarlar çıkarıldığında benzersiz kompozit sayısı **`240 - 8 = 232`** olur:
     - **`2` pre-2021 sınır-ötesi kompozit:** `2020-12-18`, `2020-12-26`
     - **`230` tam 2021–2025 takvim kompoziti:** `2021: 46`, `2022: 46`, `2023: 46`, `2024: 46`, `2025: 46`

---

## 2. Beklenen Teorik Envanter vs Gerçek Arşiv Doğrulaması

| Doğrulama Boyutu | Beklenen (`VNP13A1.002`, `h20v05`, 2021–2025) | Gerçek Arşiv (`vnp13a1_series/`) | Sonuç |
| --- | ---: | ---: | --- |
| Tek pafta (`tile_id`) | `h20v05` (Muğla AOI %100 tek pafta) | `h20v05` (`82.703` native Sinusoidal piksel) | **EŞLEŞTİ** |
| Teorik `2021–2025` 8-günlük adım (`46/yıl`) | `230` benzersiz tarih (`DOY 001..361`) | `230` benzersiz tarih (`missing_vs_theoretical = []`) | **`230/230` TAM** |
| Pre-2021 sınır-ötesi (`2020-12-18`, `2020-12-26`) | `2` (2021-01 başı ilk geçerli gözlem için) | `2` (`2020-12-18`, `2020-12-26`) | **`2/2` TAM** |
| Toplam benzersiz kompozit | `232` | `232` | **`232/232` TAM** |
| Artifact SHA-256 doğrulaması | `232` `.json.gz` | `232/232` SHA-256 eşleşti (`bad=0`, `missing=0`) | **`232/232` TAM** |

---

## 3. `20` HDF5 ve `212` AppEEARS Kayıtlarının Uzlaştırılması & Parity Kapsamı

| Kanal | Benzersiz Kompozit Sayısı | Tarih Aralığı | Kanonik Seride Çakışma | Not |
| --- | ---: | --- | ---: | --- |
| **Doğrudan HDF5 Streaming** | `20` | `2020-12-18` .. `2021-05-17` | `0` | İlk 20 kompozit doğrudan LAADS HDF5'ten işlendi. |
| **NASA AppEEARS Native Sinusoidal** | `212` | `2021-05-25` .. `2025-12-27` | `0` | Sıfır yeniden örnekleme (`projection=native`, `resampling=none`), 4 katman (`NDVI`, `EVI`, `pixel_reliability`, `VI_Quality`). |
| **Toplam Kanonik Seri** | **`232`** | `2020-12-18` .. `2025-12-27` | **`0` çakışma / `0` boşluk** | `vnp13a1_streaming_summary.json` dosyasının 26 Kasım 2026 tarihli eski özette (`20/240`) kaldığı tespit edilmiştir; kanonik kaynak `vnp13a1_streaming_checkpoint.json` (`232/232`) ve disk SHA-256 doğrulamasıdır. |

- **4 Granüllük Parity Kanıtının Gerçek Kapsamı:** `pilot_parity_report.json` içinde **`4` örtüşen kompozit** (`2021113`, `2021121`, `2021129`, `2021137`) üzerinde HDF5 vs AppEEARS karşılaştırması yapılmış ve her dördünde `ndvi_mean_delta = 0.0`, `evi_mean_delta = 0.0`, `hq_pixel_count_delta = 0` elde edilmiştir. Bu sonuç tüm `212` AppEEARS granülünün her birinin ham HDF5 ile ayrı ayrı yeniden karşılaştırıldığı anlamına gelmez; **4 granül üzerinde kanıtlanmış eşdeğerlik sözleşmesinin** (native Sinusoidal, sıfır resampling, aynı QA rank kuralları) kalan `212` kompozite deterministik uygulanmasına dayanır.

---

## 4. Nihai Bilimsel Hüküm

- **2021–2025 Temporal Coverage:** **`COMPLETED` (`230/230` tam takvim + `2` pre-2021 sınır kompoziti = `232/232` benzersiz kompozit, `0` eksik tarih, `232/232` SHA-256 TAM).**
- **Korunan Bilimsel Sınırlar:** `publication_evidence = UNKNOWN`, `as_of_eligible = false`, 16 günlük kompozit penceresi (`composite_end_utc <= forecast_issue_time` zorunlu), NDVI/EVI fiziksel yakıt nemi değildir.
