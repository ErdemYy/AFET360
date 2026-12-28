# AFET360 — TSUNAMI-2 Tarihsel Tsunami Envanteri ve Deniz Seviyesi Gözlem Raporu (`TSUNAMI_2_HISTORICAL_INVENTORY_REPORT.md`)

**Tarih:** 28 Aralık 2026 · **Faz:** `TSUNAMI-2` · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`
**Bilimsel Statü:** `MODEL_NOT_TRAINED` · `NOT_MODEL_READY` · `NOT_CALIBRATED` · `official_tsunami_warning=false`

## 1. Gerçek Tarihsel Olay Envanteri (NOAA/NCEI Public Domain REST API v1)

- **Bölgesel kaynak olay sayısı (`33°N–45°N`, `20°E–43°E`):** **`273`** (tüm sayfalar eksiksiz edinildi)
- **Zaman aralığı (gerçek arşivden türetilmiş):** **`MÖ 2000` (`-2000` BCE) – `2025` CE** (`18` BCE antik olay dahil; kaba tarihler için yapay `00:00:00Z` üretilmedi)
- **Doğrulanmış benzersiz tsunami olay sayısı:** **`56`** (`30` `VERIFIED_INSTRUMENTAL_EVENT` + `25` `VERIFIED_HISTORICAL_EVENT` + `1` `FIELD_SURVEY_SUPPORTED_EVENT`)
- **Belirsiz / doğrulanmamış olay sayısı:** **`217`** (`71` `PROBABLE_CANDIDATE`, `71` `QUESTIONABLE_EVENT`, `69` `INVALID_EVENT`, `6` `UNVERIFIED_SOURCE_RECORD`)
- **Türkiye kıyı etkisi doğrulanmış olay sayısı:** **`51`** (yalnız gerçek Türkiye run-up gözlemleri veya saha araştırmasıyla kanıtlanmış olaylar; dış kaynak koordinatlarından otomatik Türkiye etkisi türetilmedi)
- **Bölgesel kıyı run-up gözlem sayısı:** **`814`** (bunların **`298`** adedi doğrudan Türkiye kıyılarında)
- **Kaynak havza dağılımı:** Ege Denizi `82`, Bölgesel Sınır Ötesi `78`, Marmara ve Boğazlar `37`, Helenik Yay `28`, Karadeniz `21`, Levant Havzası `20`, Kıbrıs Yayı ve Doğu Akdeniz `7`.

## 2. Akademik Saha Araştırmaları ve Olay Uzlaştırma

- **Açık lisanslı (`CC-BY-4.0`) saha araştırması:** Dogan et al. (2021, *NHESS*, `10.5194/nhess-21-2085-2021`) 30 Ekim 2020 Samos–İzmir tsunamisi özet tablosu (`Sığacık 1,9 m / 320 m`, `Akarca 3,8 m / 420 m`, `Zeytineli/Alaçatı 2,3 m / 2.400 m`).
- **Yayıncı telifli / belirsiz lisanslı yayınlar:** Dogan et al. (2019, *Pure Appl. Geophys.*, 2017 Bodrum–Kos) ve Altınok et al. (2011) yalnız `METADATA_REFERENCE_ONLY` düzeyinde tutuldu; makale grafiklerinden sayısal sayısallaştırma yapılmadı (`digitized_from_figure = false`).
- **Olay uzlaştırma:** **`6`** çapraz kaynak aday bağı (`auto_merged = 0`, `negative_tsunami_label_count = 0`).

## 3. Deniz Seviyesi ve Mareograf Arşivi

- **Toplam bölgesel istasyon metadata'sı:** **`131`**
  - **IOC SLSMF:** **`86`** bölgesel istasyon (`HIGH_FREQUENCY_1MIN_TO_5MIN_CANDIDATE`, tsunami analizi için örnekleme çözünürlüğü uygun; ham seri QC & de-tiding gerektirir).
  - **PSMSL (RLR):** **`45`** bölgesel istasyon (`MONTHLY_AND_ANNUAL_MEAN_ONLY`, `sampling_resolution_sufficient_for_tsunami = false` — dakika ölçeğindeki tsunami dalgası/varış zamanı uydurulmaz).
  - **UHSLC:** `0` bölgesel istasyon (meta.geojson doğrulandı).
- **Negatif dalga çekilmesi:** Sözleşme ve DB `CHECK` kısıtı ile korunur (`negative_withdrawals_preserved = TRUE`).
- **Kısıtlı ulusal ağlar (Fail-Closed):** HGM TUDES, KOERI-RETMC ve AFAD yazılı izin olmadan `BLOCKED_PERMISSION_REQUIRED` (`0 B` izinsiz transfer).

## 4. Veri Bütçesi ve Artifact Provenance

- **TSUNAMI-2 Transfer Defteri:** **`3,7317 MiB <= 150 MiB`** (`0 B` retry/failed)
- **Peak OS RSS:** **`49,53 MiB`** (`MEASURED_OS_RSS`)
- **Master Manifest SHA-256:** `0ea2b078ed6c01e928df770e70bc5b1c5b8de2006c03daeda17f04b757740d59`
