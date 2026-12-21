# AFET360 Kuraklık Modülü — Aday Geliştirme Yol Haritası (DROUGHT-0..DROUGHT-FE)

**Statü:** Aday Roadmap (DROUGHT-1 ve sonrası kullanıcı açık onayı olmadan başlatılmaz)  
**Taban Checkpoint:** MET-9R (`209b066399e12a8669e1b2c2537ce11a7f3f4b75`, CI `49992488408` SUCCESS)

| Faz | Amaç ve Bilimsel Kapsam | Ön Koşul / Bağımlılık | Durum |
|---|---|---|---|
| **DROUGHT-0 / 0R** | Foundation & Contract QA: 12 kavramlı taksonomi, 30 fail-closed kaynak (9 boyutlu yönetişim), 37 değişken, 16 indeks, 14 sertleştirilmiş contract, SPI/SPEI warm-up & yeterlilik kapısı, `dr_0001_foundation` ve 13 API | MET-9R (`209b0663`) | `REVIEW_REQUIRED_WITH_LIMITATIONS` (PR #31 `59746dd`, CI `50049168723` SUCCESS) |
| **DROUGHT-1** | Ulusal coğrafya (81 il + 115 HydroBASINS EU L6, %99,997 kapsama), CORINE 2018 fizibilitesi, resumable 500 MiB acquisition motoru, ERA5-Land aylık `0,10°` gerçek edinim (`1989–2025` warm-up/ref/eval), crosswalk, istasyon-grid QA, `dr_0002_national_data` (11 tablo) ve 33 salt okunur API | DROUGHT-0R (`59746dd`) + 500 MiB bütçe | `REVIEW_REQUIRED_WITH_LIMITATIONS` |
| **DROUGHT-2** | Meteorolojik kuraklık: donmuş 1991–2020 baseline üzerinde SPI-1/3/6/9/12/24, yağış anomalisi, CDD entegrasyonu ve kuru-yaz sıfır-yağış belirsizliği | `baseline_frozen=true` (ERA5 1991–2020) + DROUGHT-1 | `NOT_STARTED` |
| **DROUGHT-3** | FAO-56 Penman–Monteith ET0, Hargreaves–Samani/Thornthwaite karşılaştırmalı PET, iklimsel su dengesi (`P - ET0`) ve SPEI-1/3/6/9/12/24 | ERA5-Land radyasyon/nem/rüzgâr + DROUGHT-2 | `NOT_STARTED` |
| **DROUGHT-4** | Toprak nemi ve tarımsal kuraklık: ERA5-Land L1–L4 (`0–7`, `7–28`, `28–100`, `100–289 cm`), kök bölgesi (`0–100 cm`), SSMI ve ESA CCI/SMAP çapraz kontrolü | DROUGHT-1/3 + sulama/arazi örtüsü maskesi | `NOT_STARTED` |
| **DROUGHT-5** | Uydu bitki stresi: MODIS NDVI/EVI/LST (AppEEARS subset), VCI, TCI, VHI (soğuk-bölge enerji-kısıtlı maske ile) ve ESI | DROUGHT-4 + Earthdata kontrollü bütçe | `NOT_STARTED` |
| **DROUGHT-6** | Hidrolojik kuraklık: GloFAS akım (SSI), ERA5-Land akış (SRI), kar su eşdeğeri (SWE ≠ SNWD), JRC yüzey suyu alanı (alan ≠ hacim) ve GRACE TWS (TWS ≠ yeraltı suyu) | DROUGHT-1 + 25 havza geometrisi | `NOT_STARTED` |
| **DROUGHT-7** | Flash drought çoklu-tanım ailesi (Ford & Labosier 2017, SESR, EDDI), ekolojik kuraklık ve MET-4 bileşik sıcaklık–kuraklık epizotları | DROUGHT-3/4/5 + MET-4 epizotları | `NOT_STARTED` |
| **DROUGHT-8** | Tarihsel kuraklık envanteri ve doğrulanmış etki veri kaynakları (MGM/DSİ/Tarım Bakanlığı lisans izinli veya hakemli akademik olay kataloğu) | Lisans/izin doğrulaması | `NOT_STARTED` |
| **DROUGHT-9** | Kuraklık tahmini, C3S ECMWF SEAS5 mevsimsel ensemble hindcast doğrulaması ve strict-as-of erken uyarı araştırması | DROUGHT-2..8 + strict-as-of protokolü | `NOT_STARTED` |
| **DROUGHT-10** | Bilimsel doğrulama, kalibrasyon hazırlığı, cross-hazard entegrasyon denetimi ve backend final kapanışı | DROUGHT-9 | `NOT_STARTED` |
| **DROUGHT-FE** | Codex frontend araştırma çalışma alanı devri (`apps/web/` sıfır değişiklik kuralı backend fazlarında korunur) | DROUGHT-10 + OpenAPI parity sözleşmesi | `NOT_STARTED` |

> **Revizyon Politikası:** Kaynak erişimi, veri lisansı, bilimsel yeterlilik ve CPU-only donanım bütçesi (`<= 2 GiB RSS`) sonuçlarına göre faz sırası veya kapsamı gerekçeli olarak revize edilebilir.


## DROUGHT-1R + DROUGHT-2 Durum G�ncellemesi (21 Aral�k 2026)
- **DROUGHT-1R (PR #32):** `REVIEW_REQUIRED_WITH_LIMITATIONS` (HEAD `98fd083b`, CI `50624323206` SUCCESS).
- **DROUGHT-2 (PR #34 Draft):** `REVIEW_REQUIRED_WITH_LIMITATIONS` � ulusal SPI-1/3/6/9/12/24 motoru, `ERA5_LAND_MONTHLY_PRCP_1991_2020_V1` �r�ne �zg� kontroll� freeze (genel `baseline_frozen=false`), `dr_0003_meteorological_drought`, +20 API (53 toplam), 11 DROUGHT-2 raporu. CHIRPS/GPCC `NOT_ACQUIRED` (`0 B`).
- **DROUGHT-3 (Aday / NOT_STARTED):** Bkz. [DROUGHT_3_EVAPOTRANSPIRATION_SPEI_PLAN.md](DROUGHT_3_EVAPOTRANSPIRATION_SPEI_PLAN.md) (kullan�c� a��k onay� olmadan ba�lat�lmaz).


## DROUGHT-2R Incident Recovery Kapan��� (21 Aral�k 2026)
- PR #34 �zerinde ECMWF DR2_ERA5L_ACCUMULATION_202209_202402 onar�m�, SciPy say�sal QA, V2 ger�ek parametre artifact'� ve ulusal SPI-1..24 yeniden hesaplamas� tamamland� (REVIEW_REQUIRED_WITH_LIMITATIONS). DROUGHT-3 kullan�c� onay� olmadan ba�lat�lmaz.
