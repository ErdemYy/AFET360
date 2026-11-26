# AFET360 — Phase 4A.2 Gözlem Kapsamı (Observation Coverage), Bulut Maskesi ve EFFIS Fizibilitesi

- **Tarih:** 26 Kasım 2026
- **Gözlem Kapsamı Durumu:** **`UNKNOWN`** (değiştirilmedi — piksel düzeyi bulut/yangın maskesi indirmesi `BLOCKED_USER_ACTION`)

## 1. Bilimsel Problem

NASA FIRMS aktif yangın tespit listesinin belirli bir gün ve hücrede boş olması, orada yangın çıkmadığının kanıtı değildir (`OBSERVED_NEGATIVE` üretilemez). Güvenilir negatif örnek için gerçek uydu geçişi, sensör ayak izi, geolocation, piksel düzeyi bulut maskesi, geçerli piksel oranı ve QA bayrakları kanıtlanmalıdır. Phase 4A'da negatif eğitim etiketi üretilmez.

## 2. NASA CMR & LAADS / LP DAAC Ürün Doğrulaması (22 Haziran 2022 Marmaris Pilotu)

Mevcut kabul edilmiş **22 Haziran 2022 NOAA-20 VIIRS 138 tespitlik Marmaris pilotu** (ve NOAA-21 için **22 Haziran 2024**) üzerinde NASA CMR kamu katalog API'si ile gerçek granül ve swath ayak izi eşleştirmesi yapıldı:

| Ürün Kodu | Platform | Rol | Doğrulanan Sürüm | Pilot Tarihi (UTC) | Eşleşen Granül | Örnek Granül Boyutu | Piksel İndirme Durumu |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `VNP03IMG` | Suomi-NPP | I-Band Geolocation (375 m) | `2` | 2022-06-22 | 4 | ~165 MiB | `BLOCKED_USER_ACTION` (Earthdata Login) |
| `VJ103IMG` | NOAA-20 | I-Band Geolocation (375 m) | `2.1` | 2022-06-22 | 3 | ~177 MiB | `BLOCKED_USER_ACTION` (Earthdata Login) |
| `VJ203IMG` | NOAA-21 | I-Band Geolocation (375 m) | `2.1` | 2024-06-22 | 1 | ~166 MiB | `BLOCKED_USER_ACTION` (Earthdata Login) |
| `CLDMSK_L2_VIIRS_SNPP` | Suomi-NPP | L2 Bulut Maskesi (750 m) | `2` | 2022-06-22 | 4 | ~42–280 MiB | `BLOCKED_USER_ACTION` (Earthdata Login) |
| `CLDMSK_L2_VIIRS_NOAA20` | NOAA-20 | L2 Bulut Maskesi (750 m) | `2` | 2022-06-22 | 0 (bu tarihte CMR boş; koleksiyon kapsamı ayrıca teyit edilmeli) | — | `BLOCKED_USER_ACTION` |
| `CLDMSK_L2_VIIRS_NOAA21` | NOAA-21 | L2 Bulut Maskesi (750 m) | `1` | 2024-06-22 | 1 | ~48 MiB | `BLOCKED_USER_ACTION` (Earthdata Login) |
| `VNP14IMG` | Suomi-NPP | Aktif Yangın Maskesi (375 m) | `002` | 2022-06-22 | 4 | ~0,43 MiB | `BLOCKED_USER_ACTION` (Earthdata Login) |
| `VJ114IMG` | NOAA-20 | Aktif Yangın Maskesi (375 m) | `002` | 2022-06-22 | 3 | ~0,88 MiB | `BLOCKED_USER_ACTION` (Earthdata Login) |
| `VJ214IMG` | NOAA-21 | Aktif Yangın Maskesi (375 m) | `002` | 2024-06-22 | 1 | ~0,90 MiB | `BLOCKED_USER_ACTION` (Earthdata Login) |

- **Toplam eşleşen CMR granülü:** `21` (tahmini toplam piksel indirme boyutu tek pilot günü için `2.088,64 MiB` — 8 yıllık ham swath + geolocation arşivi terabayt ölçeğine çıkacağından, Phase 4B'de Earthdata Login açıldığında yalnızca kompakt `VNP14IMG`/`VJ114IMG`/`VJ214IMG` (~0,5–0,9 MiB/granül, içinde piksel düzeyi fire/cloud/water maskesi bulunur!) veya sunucu tarafı Harmony/subsetting tercih edilmelidir!).
- **Kimlik doğrulama kanıtı:** Hem LP DAAC (`VNP14IMG`) hem LAADS DAAC (`CLDMSK_L2_VIIRS_SNPP`) veri bağlantıları doğrudan GET isteğinde `HTTP 302 -> https://urs.earthdata.nasa.gov/oauth/authorize` döndürdü. Bu nedenle piksel düzeyi edinim `BLOCKED_USER_ACTION` olarak kaydedildi.
- **Bilimsel sınır:** CMR geometrik swath örtüşmesi (ör. %85,3–%100,0) **bulutsuz gözlem fırsatı kanıtı değildir**; katalog metadata'sı ile piksel içeriği birbirinden ayrılmıştır ve `ObservationCoverage = UNKNOWN` korunmuştur.

## 3. Bağımsız Yanmış Alan Çapraz Kontrolü — Copernicus EFFIS Pilotu

- **Ürün:** `ms:modis.ba.poly` (Copernicus CEMS EFFIS kamu WFS 1.0.0, **CC BY 4.0**).
- **Gerçek pilot sonucu:** Muğla bbox (`27.1,36.2,29.8,37.65`) için **`156` yanmış alan poligonu** başarıyla edinildi (`969.675 B` GML yanıtı, manifest: `.local/research/wildfire/manifests/effis_burned_areas_pilot_manifest.json`).
- **Bilimsel sınırlar:**
  - EFFIS yanmış alan poligonları yalnızca ilerideki VIIRS termal tespit kümelerinin bağımsız bilimsel çapraz kontrolü içindir.
  - Yanmış alan ürünü tek başına kesin tutuşma zamanını kanıtlamaz ve **kesinlikle bulut maskesi yerine kullanılamaz**.
