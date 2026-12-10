# AFET360 — Phase 4A.1 Çok Yıllı VIIRS Termal Tespit Arşivi (2018–2025)

- **Tarih:** 26 Kasım 2026
- **Kaynak:** NASA LANCE FIRMS (EOSDIS) VIIRS 375 m **Standard Archive** (`VIIRS_SNPP_SP`, `VIIRS_NOAA20_SP`, `VIIRS_NOAA21_SP`)
- **Mevcut Pilot Koruması:** Phase 2E'de kabul edilen `138` kayıtlık 22 Haziran 2022 NOAA-20 pilot veri seti korunmuştur; çok yıllı arşiv ayrı sürümlü edinim olarak `.local/research/wildfire/` altında üretilmiştir.
- **Bilimsel Uyarı:** Aşağıdaki sayılar uydu termal anomali tespit satırlarıdır; **bağımsız yangın olayı sayısı, doğrulanmış tutuşma veya yanmış alan büyüklüğü değildir.** Farklı uyduların aynı fiziksel yangını eşzamanlı gözlemesi ayrı korunmuştur.

## 1. Platform ve Ürün Kapsamı (Canlı Data Availability Doğrulaması — 26 Kasım 2026)

| Ürün Kodu | Platform | Canlı Arşiv Başlangıcı | Canlı Arşiv Bitişi | Phase 4A Edinim Penceresi | 5 Günlük Pencere (Tamamlanan / İstenen) | Kabul Edilen Tespit (Bbox) | Reddedilen / Mükerrer | SHA-256 (ilk 16) |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | --- |
| `VIIRS_SNPP_SP` | Suomi-NPP (`N`) | 2012-01-20 | 2026-08-31 | 2018-01-01 – 2025-12-31 | **585 / 585** | 6.728 | 0 / 0 | `55c5ea3b4a875a4f` |
| `VIIRS_NOAA20_SP` | NOAA-20 (`N20`) | 2018-04-01 | 2026-08-31 | 2018-04-01 – 2025-12-31 | **567 / 567** | 6.539 | 0 / 0 | `32f2637fab4b16a2` |
| `VIIRS_NOAA21_SP` | NOAA-21 (`N21`) | 2023-03-01 | 2026-08-31 | 2023-03-01 – 2025-12-31 | **208 / 208** | 1.424 | 0 / 0 | `404493f5ae9eaa6b` |
| **Toplam** | **3 platform** | — | — | **2018-01-01 – 2025-12-31** | **1.360 / 1.360 (%100)** | **14.691** | **0 / 0** | — |

- Suomi-NPP canlı NRT akışının 2 Kasım 2026'da kapanmış olması tarihsel `VIIRS_SNPP_SP` Standard Archive verisinin geçerliliğini etkilemez; NRT ve Standard ürünler ayrı tutulmuştur.
- İstek kutusu Muğla AOI v1 gerçek geometri sınırlarından (`27.118, 36.235, 29.793, 37.602`) türetilen güvenli `27.1, 36.2, 29.8, 37.65` bbox'tır; bilimsel AOI üyeliği ayrı poligon kontrolüyle ayrılmıştır.

## 2. Yıllara Göre Çok Yıllı Termal Envanter (2018–2025)

| Yıl | Güvenli Bbox Toplam | **Muğla AOI v1 İçi (`INSIDE_AOI`)** | Bbox İçi / AOI Dışı | SNPP (`VIIRS_SNPP_SP`) | NOAA-20 (`VIIRS_NOAA20_SP`) | NOAA-21 (`VIIRS_NOAA21_SP`) | Benzersiz Edinim Günü (Bbox) | Primary Grid Hücresi (229'dan) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **2018** | 405 | **150** | 255 | 216 | 189 | — | 142 | 40 |
| **2019** | 656 | **446** | 210 | 297 | 359 | — | 146 | 49 |
| **2020** | 557 | **195** | 362 | 320 | 237 | — | 167 | 49 |
| **2021** | 7.974 | **7.374** | 600 | 3.904 | 4.070 | — | 170 | 79 |
| **2022** | 1.032 | **772** | 260 | 505 | 527 | — | 145 | 56 |
| **2023** | 1.140 | **143** | 997 | 412 | 272 | 456 | 160 | 41 |
| **2024** | 1.772 | **628** | 1.144 | 668 | 507 | 597 | 186 | 64 |
| **2025** | 1.155 | **704** | 451 | 406 | 378 | 371 | 172 | 63 |
| **Toplam** | **14.691** | **10.412** | **4.279** | **6.728** | **6.539** | **1.424** | **1.288** (AOI içi: **651**) | **135 / 229 (%58,95)** |

## 3. Aylık, Güven, Gündüz/Gece ve Grid Dağılımları

- **Mevsimsellik (yanlı seçim yok — tüm 2.922 gün tarandı):** Yangın sezonu (Mayıs–Ekim): **`12.767`** tespit (%86,9); sezon dışı (Kasım–Nisan): **`1.924`** tespit (%13,1).
- **Aylık dağılım (Bbox):** Oca `144`, Şub `389`, Mar `368`, Nis `190`, May `131`, Haz `906`, Tem `2.672`, Ağu `7.187`, Eyl `1.089`, Eki `782`, Kas `666`, Ara `167`.
- **Güven sınıfı (`confidence`):** `HIGH` = `1.333` (%9,1), `NOMINAL` = `12.390` (%84,3), `LOW` = `968` (%6,6). (Kategorik VIIRS güvenidir; kalibre olasılık değildir.)
- **Gündüz / Gece (`daynight`):** Gündüz (`D`) = `6.750` (%45,9), Gece (`N`) = `7.941` (%54,1).
- **Mekânsal grid kapsama (yalnızca `INSIDE_AOI`):**
  - **Primary 10 km grid:** **`135 / 229`** hücrede en az 1 tespit (%58,95).
  - **Sensitivity 5 km grid:** **`319 / 813`** hücrede en az 1 tespit (%39,24).
- **Korunan alanlar:** `latitude`, `longitude`, `acq_date`, `acq_time`, `observed_at_utc`, `satellite`, `sensor`, `product`, `product_version`, `bright_ti4_k`, `bright_ti5_k` (K — gerçek yangın sıcaklığı değildir), `frp_mw` (MW), `confidence`, `daynight`, `scan_km`, `track_km`, `aoi_membership`, `primary_cell_key`, `sensitivity_cell_key`, `source_revision_id`, `provenance_record_id`, `historical_acquisition_id`.
- **Değişmeyen bilimsel sınırlar:** `ObservationCoverage = UNKNOWN`, `as_of_eligible = false`, `0` negatif eğitim etiketi, final olay kümesi henüz üretilmedi.
