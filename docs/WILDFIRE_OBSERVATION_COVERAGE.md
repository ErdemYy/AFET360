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


## 4. Phase 4A-R2 Güncellemesi — 9-Metrik Payda Denetimi, 2018–2025 CMR Envanteri, Harmony ve Streaming Pilotu

- **9-Metrik Şeffaf Payda Tanımı (`viirs-14img-03img-pixel-coverage.v2`):** Önceki `2022-06-22 01:00Z NOAA-20` pilotundaki `1.0` değeri yalnızca `land_observation_opportunity = (clear_land + fire) / (clear_land + fire + clouds) = 46.356 / 46.356` oranıdır; su (`24.446` px, `%25,91`) ve bow-tie (`23.530` px, `%24,94`) dahil edildiğinde `clear_valid_land_fraction_of_non_water = 0,6633` ve `clear_valid_land_fraction_of_total = 0,4914` olarak ayrıştırılmıştır.
- **2018–2025 CMR Envanteri & Harmony Kontrolü:** Bbox `23.602` ateş maskesi granülü, gerçek Muğla poligon kesişim oranı `%93,68` (`445/475`, bbox FP `%6,32`), tahmini `22.110` AOI çift (`2018–2025: 3,613 TiB` geo; `2021–2025: 2,456 TiB` geo). NASA Harmony 7/7 VIIRS ürününde **`spatial_subsetting = false`** dönmüştür.
- **3 Koşullu Streaming Pilotu (`<= 2 GiB` bütçe):** Suomi-NPP Yaz Gündüz (`land_obs_opp=0,9486`, bulut `%5,14`), NOAA-20 Kış Bulutlu (`land_obs_opp=0,7620`, bulut `%23,80`), NOAA-21 İlkbahar Gece (`land_obs_opp=1,0`, bow-tie `%25,02`). Toplam transfer `529,21 MiB`, pik geçici disk `178,70 MiB`, pik RAM `832,74 MiB`, kalıcı sıkıştırılmış çıktı `39,50 KiB`, kalan geçici dosya `0`. Pilot dışı tarihler çok yıllı çalıştırma onaylanana kadar **`UNKNOWN`** kalır. [Phase 4A-R2 raporu](reports/PHASE_4A_R2_REPORT.md)

## 5. Phase 4A-R3 Kesin 1-to-1 Sezonluk Eşleştirme ve Ardışık Üretim Blokları

- **2021–2025 Mayıs–Ekim Kesin CMR Eşleştirmesi (`build_exact_seasonal_pairing_inventory`):** Örneklem tabanlı `7.720` çift tahmini yerine tüm CMR sayfaları taranarak **`7.613` gerçek Muğla AOI çifti (`1,268 TiB`, `174,67 MiB/çift`)** belirlendi (`4` eksik geo, `6` eksik fire, `117` mükerrer fire zaman damgası, `0` koleksiyon/footprint hatası). Şubat 15–28 sezon dışı kontrol blokları: **`580` çift (`99,07 GiB`)**.
- **Ön-Kayıtlı Ardışık 4 Günlük Doğrulama Blokları (`<= 10 GiB` üst sınır):** `block_2021_fire_season_jul15_18` içinde **`14` ardışık çift** işlendi (`2,396 GiB` transfer, `4,85 MiB/s`, `7,5 s/çift`, `109,94 KiB` çıktı, `0` geçici kalıntı). `2021-07-15 06:00Z` çıpası için 24/48/72 saatlik pencerelerde **`194 / 193 / 191` nitelikli hücre** (`>= 10` kara-gökyüzü pikseli, `land_obs_opp >= 0,70`, `>= 2/4/6` geçiş) belirlenirken **`33` düşük pikselli kıyı/sınır hücresi reddedildi** ve eksik geçişli hücreler **`UNKNOWN`** korundu (`0` negatif eğitim etiketi). [Phase 4A-R3 raporu](reports/PHASE_4A_R3_REPORT.md) · [Çok yıllı edinim planı](WILDFIRE_MULTIYEAR_ACQUISITION_PLAN.md)
