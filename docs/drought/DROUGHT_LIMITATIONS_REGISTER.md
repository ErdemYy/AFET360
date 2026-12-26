# AFET360 KuraklÄ±k ModÃ¼lÃ¼ â€” Bilimsel ve Teknik SÄ±nÄ±rlamalar Sicili



1. **Ulusal Klimatolojik Baseline DonmadÄ± (`baseline_frozen = false`):** ERA5 1991â€“2020 ulusal Ã¼retimi `0/105` (smoke `2/3`). Bu nedenle ulusal SPI/SPEI hesaplamalarÄ± kapalÄ±dÄ±r.

2. **GHCN-Daily Ä°stasyon YetersizliÄŸi (`0/59`):** Mevcut 59 TÃ¼rkiye istasyonunun hiÃ§biri katÄ± WMO-No. 1203 PRCP 1991â€“2020 ÅŸartÄ±nÄ± saÄŸlamamaktadÄ±r; homojenizasyon `NOT_APPLIED`.

3. **Toprak Nemi, Radyasyon, ET ve SWE EksikliÄŸi:** ERA5-Land `swvl1..4`, `ssrd`, `e`, `pev`, `ro`, `sd` (SWE) ve MODIS NDVI/LST verileri DROUGHT-0'da indirilmemiÅŸtir.

4. **ResmÃ® Kurumsal Veriler KÄ±sÄ±tlÄ± (`BLOCKED_PERMISSION_REQUIRED`):** MGM istasyon ham verileri, DSÄ° akÄ±m/baraj/piyezometre serileri ve GRDC aÃ§Ä±k yeniden daÄŸÄ±tÄ±ma kapalÄ±dÄ±r.

5. **Fiziksel EÅŸdeÄŸersizlik SÄ±nÄ±rlarÄ±:** `ET0 â‰  PET â‰  AET`, `GRACE TWSA â‰  yeraltÄ± suyu seviyesi`, `rezervuar alanÄ± â‰  su hacmi`, `SNWD â‰  SWE`, `MET-9 T2m/Wind doÄŸrulamasÄ± â‰  yaÄŸÄ±ÅŸ tahmini doÄŸrulamasÄ±`.

6. **Sulama ve Baraj RegÃ¼lasyonu:** ERA5-Land toprak nemi ve GloFAS akÄ±ÅŸ modelleri TÃ¼rkiye'deki yerel sulama Ã§ekimlerini ve baraj kapak iÅŸletmesini tam temsil etmez.

7. **Model ve ResmÃ® Ä°lan SÄ±nÄ±rÄ±:** `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `forecast_active=false`, `official_drought_declaration=false`.





## DROUGHT-2 Açık Bilimsel Sınırlamalar (21 Aralık 2026)

1. **Bağımsız Doğrulama Eksikliği:** CHIRPS v2.0 ve GPCC v2022 `NOT_ACQUIRED` olduğu için 2023 ERA5-Land kuraklık sinyali (geçerli alanın %100'ü SPI-12 <= -1, yıllık ~400 mm) bağımsız ürünle doğrulanmamıştır.

2. **Kuyruk Belirsizliği ve Kırpma Sınırı:** 30 yıllık (1991–2020) referansta SPI <= -2 kuyruğu belirsizdir; `TAIL_CLIP_EPS=1e-6` sınırı |SPI| = 4.7534 üretir (ulusal 2022-08..2025-12 epizodunda 9 ay ve 29/81 il bu sınıra ulaşmıştır).

3. **Harici Referans Paket Kıyaslaması:** .venv'de SciPy bulunmadığından harici referans SPI kıyaslaması `NOT_RUN`'dur (skaler-vektörleştirilmiş iç tutarlılık <= 1.2e-7).

4. **Resmî Havza Geometrisi Yokluğu:** 115 HydroBASINS EU L6 araştırma alt havzası resmî 25 SYGM havzası yerine geçmez.





## DROUGHT-2R Güncellemesi (21 Aralık 2026)

- Çözülenler: ECMWF 18 aylık yağış hatası 00:00 UTC onarımıyla giderildi (2023 ERA5-Land +13,97% vs MGM +11,9%; SPI-12 kırpma 11.629 -> 0); izole scipy==1.15.2 sayısal QA PASS verdi (max SPI farkı 1,05e-10).

- Kalan Sınırlamalar: CHIRPS (HTTP 429) ve GPCC (yerel SSL) halen NOT_ACQUIRED; MGM özetleri grid-düzeyi doğrulama değildir; 25 resmî SYGM havza poligonu erişilemez.

## DROUGHT-3 Güncellemesi (24 Aralık 2026)
1. **Aylık FAO-56 Yaklaşıklığı (`APPROXIMATE_METHOD`):** Ulusal günlük ERA5 (`0/105`) mevcut olmadığından aylık `t2m`, `d2m` ve vektör rüzgâr normu kullanılmıştır; günlük FAO-56 ve Hargreaves–Samani ulusal ölçekte `INSUFFICIENT_INPUTS`.
2. **ERA5-Land `pev` ≠ FAO-56 `ET0`:** Ulusal ortalama `pev` (`1.716,67 mm/yıl`) FAO-56 aylık yaklaşık `ET0` (`757,64 mm/yıl`) değerinin 2,27 katıdır.
3. **Destek Dışı SPEI Gözlemleri (`out_of_support`):** `x <= gamma` gözlemleri (`SPEI-1: 1.377`, `SPEI-12: 58`, `SPEI-24: 26`) sessizce kırpılmamış, `NaN` tutulmuştur.
4. **R `SPEI` & Bağımsız ET:** R çalışma zamanı yok (`NOT_RUN`, izole SciPy 1.15.2 `PASS` `3,33e-16`); MGM tava / MODIS / GLEAM `NOT_ACQUIRED`.
5. **Değişmez Sınırlar:** `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `global_system_baseline_frozen=false`, `official_drought_declaration=false`, `attribution_claim=false`, Graphify `NOT_RUN`.

## DROUGHT-4 Güncellemesi (24 Aralık 2026)
1. **Model Yeniden Analizi ≠ İstasyon Gözlemi:** ERA5-Land `swvl1..4` H-TESSEL model çıktısıdır (doğrudan toprak nemi asimilasyonu yok, sıvı + buz toplam su).
2. **Kök Bölgesi Toplam Suyu ≠ PAW:** `0–100 cm` kök bölgesi toplam toprak suyudur; ulusal FC/PWP/PAW/REW haritası `INSUFFICIENT_INPUTS`.
3. **Arazi Örtüsü & Sulama Eksikliği:** Cropland maskesi `FEASIBILITY_ONLY`, sulama maskesi `NOT_AVAILABLE`.
4. **Uydu Çapraz Doğrulama Eksikliği:** ESA CCI `BLOCKED_TERMS_OR_ACCESS`, NASA SMAP `AUTH_REQUIRED` (`0 B`); SPI–SPEI–SSMI ortak ECMWF kökenlidir.
5. **Değişmez Sınırlar:** `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `global_system_baseline_frozen=false`, `official_agricultural_drought_declaration=false`, `crop_yield_prediction_active=false`, `crop_loss_estimation_active=false`, Graphify `NOT_RUN`.

## DROUGHT-5 Uydu Bitki Örtüsü Sınırlılıkları (24 Aralık 2026)

- NASA Earthdata `AUTH_REQUIRED` nedeniyle ulusal 0.05° CMG (`MOD13C2`/`MOD11C3`) ve standart `ALEXI ESI` edinilmemiştir; gerçek MODIS C6.1 kapsamı 5 Türkiye agro-iklim pilot bölgesiyle sınırlıdır.
- Planetary Computer MODIS COG overview piramitleri kategorik QA bitmask'larını bozduğu için yasaklanmış ve yalnızca native çözünürlük kullanılmıştır.
- `2001–2020` uydu referans dönemi (`N<=20`), `1991–2020` ERA5-Land iklim baseline'ından (`N=30`) kesin olarak ayrıdır.
- VHI (`alpha=0.5`) keşifseldir ve soğuk/enerji-kısıtlı koşullarda su kuraklığı kanıtı değildir; MODIS LST `t2m` değildir; ESA WorldCover sulama ayrımı içermez; ürün verimi/kayıp tahmini ve resmî ilan yoktur.

## DROUGHT-6 Hidrolojik Kuraklık Sınırlılıkları (24 Aralık 2026)

- ERA5-Land runoff (`ro`, `sro`, `ssro`) yönlendirilmiş nehir debisi (`m³/s`) veya yeraltı suyu recharge ölçümü değildir.
- Resmî 25 SYGM havza poligonları (`OFFICIAL_BASIN_GEOMETRY_NOT_ACQUIRED`), DSİ istasyon/kuyu verileri (`NOT_ACQUIRED_LICENSE_REVIEW_REQUIRED`), GloFAS v4 EWDS (`SEPARATE_AUTH_OR_TERMS_REQUIRED`) ve NASA GRACE (`AUTH_REQUIRED`) edinilmemiştir.
- JRC 30m yüzey suyu alanından batimetri olmadan baraj hacmi hesaplanmaz (`INSUFFICIENT_INPUTS`); `P - E - R` `EXPLORATORY_UNCLOSED_WATER_BALANCE` olarak kalır; resmî hidrolojik kuraklık ilanı veya baraj işletme tahmini yoktur.

## DROUGHT-8 Sınırlılık Kayıtları
- **DR8-L1 (81 İl Tarımsal İstatistik):** TÜİK il-bazlı toplu API erişimi olmadığından gerçek nicel tarımsal seri ulusal World Bank/FAOSTAT (`1991–2024`) düzeyindedir; 81 il kapsamı olarak sunulmaz.
- **DR8-L2 (Ekonomik Kayıp):** Açık doğrulanmış yıllık parasal kuraklık zararı envanteri olmadığından yıllık zarar `NULL` tutulmuştur; sigorta ödemesi veya üretim×fiyat ikame edilmez.
- **DR8-L3 (Su Kaynakları):** DSİ nicel baraj/yeraltı suyu serileri `NOT_ACQUIRED`; ERA5-Land runoff ikame edilmez.
- **DR8-L4 (Nedensellik ve Sulama):** Kuraklık–verim korelasyonları keşifseldir (`MIXED` sulama); nedensellik veya yağmura bağlı duyarlılık iddiası yapılmaz.

## DROUGHT-9 Sınırlılık Kayıtları
- **DR9-L1 (SEAS5.1 Hindcast Edinimi):** C3S `seasonal-monthly-single-levels` paketi `PENDING_CDS_SEASONAL_QUEUE_NOT_ACQUIRED`; sahte ensemble üretilmemiş, 5 gerçek ERA5-Land istatistiksel referans baseline'ı doğrulanmıştır.
- **DR9-L2 (Kalibrasyon):** `NOT_CALIBRATED`; ham üye aşım oranı kalibre olasılık yerine kullanılmaz (`calibrated_probability = NULL`).
- **DR9-L3 (SPEI/SSMI/SRI/Flash):** `SPEI_FORECAST_INSUFFICIENT_INPUTS`, `SSMI_FORECAST_NOT_AVAILABLE`, `SRI_FORECAST_NOT_AVAILABLE`, `FLASH_DROUGHT_FORECAST_NOT_VALIDATED`.
- **DR9-L4 (Mekânsal Çözünürlük):** `1,0°` kaba tahmin grid'inin 81 ile eşlenmesi downscaling değildir (`is_downscaling_model=false`).

## DROUGHT-10 Nihai Sınırlılık ve Frontend Açıklama Özeti
- Tüm açık bilimsel sınırlamalar `docs/reports/DROUGHT_10_LIMITATIONS_AND_FUTURE_WORK_REPORT.md` ve `docs/drought/DROUGHT_FRONTEND_SCIENTIFIC_DISCLOSURE_GUIDE.md` içinde Codex devrine bağlanmıştır. `MODEL_NOT_TRAINED`, `NOT_CALIBRATED`, `forecast_active=false`, `official_drought_declaration=false`, `global_system_baseline_frozen=false`, Graphify `NOT_RUN`.
