# AFET360 — Sel ve Taşkın Uygulama Yol Haritası (FL-0 – FL-10)

**Sürüm:** 1.0 (Phase FL-0)  
**Tarih:** 12 Aralık 2026  
**Kural:** Her faz önceki fazın kullanıcı tarafından `ACCEPTED` olarak onaylanması ve yeni faz için açık başlangıç onayı verilmesiyle başlar. **FL-1 otomatik başlatılmaz.** Gelecekteki çoklu-modül platform birleştirmesi (PR #6/#7/#8/#9 + Flood) ayrı ve kontrollü bir entegrasyon fazında yürütülür.

---

## 1. Faz Özeti ve Paralelleştirme Haritası

| Faz | Adı | Sorumlu Ajan | Ön Koşul | Paralel Yürütülebilirlik | Durum |
| --- | --- | --- | --- | --- | --- |
| **FL-0** | Bilimsel Temel ve Mimari | Antigravity | `main` (`01c7b99b`) | — | **`READY_FOR_REVIEW`** |
| **FL-1** | Ulusal Coğrafi ve Hidrolojik Temel | Antigravity | FL-0 `ACCEPTED` | Temel omurga (ardışık) | `NOT_STARTED` |
| **FL-2** | Tarihsel Taşkın Olay Kataloğu | Antigravity | FL-1 `ACCEPTED` | **FL-3 ile paralel yürütülebilir** | `NOT_STARTED` |
| **FL-3** | Meteorolojik ve Hidrolojik Veri Temeli | Antigravity | FL-1 `ACCEPTED` | **FL-2 ile paralel yürütülebilir** | `NOT_STARTED` |
| **FL-4** | Uydu Taşkın Gözlemi ve Yayılım Analizi | Antigravity | FL-1 + FL-2 `ACCEPTED` | FL-3 ile kısmen paralel | `NOT_STARTED` |
| **FL-5** | Taşkın Duyarlılık ve Arazi İstihbaratı | Antigravity | FL-1 + FL-2 + FL-4 | FL-6 ile kısmen paralel | `NOT_STARTED` |
| **FL-6** | Hidrolojik Modelleme ve Öngörü Araştırması | Antigravity | FL-1 + FL-3 `ACCEPTED` | FL-5 ile paralel yürütülebilir | `NOT_STARTED` |
| **FL-7** | Bilimsel Değerlendirme, Kalibrasyon ve Belirsizlik | Antigravity | FL-5 + FL-6 `ACCEPTED` | Ardışık kapı | `NOT_STARTED` |
| **FL-8** | Kalıcı Backend, PostGIS ve API Entegrasyonu | Antigravity | FL-7 `ACCEPTED` | Ardışık kapı | `NOT_STARTED` |
| **FL-9** | Codex ile Profesyonel Frontend Geliştirme | **Codex** | FL-8 `ACCEPTED` + API sözleşmesi | Ardışık kapı | `NOT_STARTED` |
| **FL-10** | Nihai Bilimsel ve Teknik Modül Kabulü | Antigravity + Codex | FL-9 `ACCEPTED` | Son kabul | `NOT_STARTED` |

---

## 2. Faz Bazlı Ayrıntılı Şartname

### FL-0 — Bilimsel Temel ve Mimari (`READY_FOR_REVIEW`)
- **Amaç:** İzole worktree, literatür taraması, veri kaynak sicili, sınırlı problar, hipotezler, mimari ve yol haritası.
- **Kabul Ölçütü:** 25+ temel belge, 51 doğrulanmış DOI, 29 kaynaklık makine-okunur sicil, Graphify tabanı, güvenlik/link/şema doğrulamaları, taslak PR ve CI raporu.

### FL-1 — Ulusal Coğrafi ve Hidrolojik Temel (Önerilen Sonraki Faz)
- **Amaç:** Türkiye'nin 81 ili, 25 nehir havzası (SYGM ↔ HydroBASINS crosswalk), akarsu ağı (HydroRIVERS), 4 pilot havzanın 30 m Copernicus DEM GLO-30 + HAND/TWI/eğim türevleri ve PostGIS şemasının (`fl_0001_flood_geography`) kurulması.
- **Ön Koşul:** FL-0 kullanıcı kabulü + HydroSHEDS/MERIT Hydro lisans kararı.
- **Veri & Kaynak Bütçesi:** `~1,5–2,0 GiB` transfer, `~1,2 GiB` disk, RAM `< 4 GiB`, CPU.
- **Güvenlik & Engeller:** TLS zorunlu; MERIT Hydro HTTP-only ve CC BY-NC kararı kullanıcı onayına sunulur.
- **Kabul Ölçütü:** 81 il ↔ 25 havza topolojik eşleme %100, 4 pilot havzada deterministik HAND/TWI COG + SHA-256 manifest, PostGIS GiST testleri ve idempotent replay PASS.

### FL-2 — Tarihsel Taşkın Olay Kataloğu
- **Amaç:** Çok kaynaklı Türkiye taşkın kataloğunun (CEMS Rapid Mapping, Global Flood Database, SYGM/hakemli literatür kayıtları, varsa izinli AFAD/TABB) standart şemada tekilleştirilmesi ve güven puanlaması.
- **Ön Koşul:** FL-1 `ACCEPTED`.
- **Kaynak Bütçesi:** `< 1 GiB` transfer, `< 500 MiB` disk.
- **Engeller:** AFAD TLS/açık API eksikliği; haber kayıtları yer gerçeği sayılmaz.
- **Kabul Ölçütü:** Mükerrer olay oranı %0, her olayda `source_revision_id` + `confidence_level` + havza bağlantısı.

### FL-3 — Meteorolojik ve Hidrolojik Veri Temeli
- **Amaç:** 4 pilot havza ve ulusal havza özetleri için CDS ERA5-Land (yağış, yüzey/yüzeyaltı akış, toprak nemi, kar erimesi), EWDS/Open-Meteo GloFAS v4 debi serileri ve olay pencerelerinde GPM IMERG / NOAA GFS alt kümelemesi.
- **Ön Koşul:** FL-1 `ACCEPTED` + CDS/EWDS/Earthdata kimlik bilgilerinin yerel `.env` / `.cdsapirc` içinde hazır olması.
- **Kaynak Bütçesi:** Pilot `~1,6 GiB` / Ulusal `~14–20 GiB` transfer (hard cap ve checkpoint ile).
- **Kabul Ölçütü:** `as_of_eligible` ve `RETROSPECTIVE` etiketleri %100 doğrulanmış, 00:00 UTC ERA5-Land sıfırlama testi PASS, GEV/GPD eşik serileri hesaplanmış.

### FL-4 — Uydu Taşkın Gözlemi ve Yayılım Analizi
- **Amaç:** Copernicus GFM, CEMS Rapid Mapping, JRC GSW kalıcı su maskesi ve seçili pilot olaylarda STAC COG pencere-okuma Sentinel-1 RTC/Sentinel-2 ile `OBSERVED_POSITIVE` / `OBSERVED_NEGATIVE` / `INSUFFICIENT_COVERAGE` etiket haritalarının üretimi.
- **Ön Koşul:** FL-1 + FL-2 `ACCEPTED` + CDSE hesabı (GFM/S1 için).
- **Kaynak Bütçesi:** Pilot olaylar `~2–4 GiB` transfer, `<= 2 GiB` geçici disk.
- **Kabul Ölçütü:** JRC kalıcı su dışlaması ve GFM `exclusion_mask` doğrulanmış, CEMS bağımsız olaylarında IoU/CSI/POD/FAR raporlanmış, FL-H4 test edilmiş.

### FL-5 — Taşkın Duyarlılık ve Arazi İstihbaratı
- **Amaç:** HAND/TWI fiziksel referansı, Lojistik Regresyon, GAM, Random Forest ve LightGBM ile havza-blok CV (leave-basin-out) duyarlılık modellemesi; FL-H1 ve FL-H3 testleri.
- **Ön Koşul:** FL-1 + FL-2 + FL-4 `ACCEPTED`.
- **Kabul Ölçütü:** Rastgele split vs. havza-blok CV kıyaslaması, train-only ön-işleme denetimi, PR-AUC/Brier/ECE raporlaması.

### FL-6 — Hidrolojik Modelleme ve Öngörü Araştırması
- **Amaç:** GloFAS v4 topluluk kıyaslaması, GR4J/HBV yağış-akış ve lag-özellikli ML (ve koşullu olarak LSTM) ile debi öngörüsü; FL-H2 ve FL-H6 testleri; seçili pilot kesit için koşullu `SIMULATED` hidrolik senaryo fizibilitesi.
- **Ön Koşul:** FL-1 + FL-3 `ACCEPTED`.
- **Engeller:** DSİ AGİ verisi kısıtlıysa model değerlendirmesi açıkça `MODEL_BENCHMARK_AGAINST_GLOFAS` olarak etiketlenir.
- **Kabul Ölçütü:** Kalıcılık ve mevsimsel klimatoloji referanslarına karşı KGE/NSE/CRPS/CRPSS, gerçek gecikmeyle desteklenen öngörü ufuklarının dondurulması.

### FL-7 — Bilimsel Değerlendirme, Kalibrasyon ve Belirsizlik
- **Amaç:** Üçlü ayrım (`train/cal/frozen_test`) üzerinde Platt/Isotonic/EMOS kalibrasyon, 6 belirsizlik kaynağının ayrıştırılması, görülmemiş bölge transfer matrisi (FL-H5, FL-H7).
- **Ön Koşul:** FL-5 + FL-6 `ACCEPTED`.
- **Kabul Ölçütü:** Tüm modeller için dondurulmuş final test raporu, güvenilirlik diyagramı, OOD çekinme (abstention) kuralları.

### FL-8 — Kalıcı Backend ve API Entegrasyonu
- **Amaç:** `afet360_api.flood` modüler monolit paketinin, Alembic migration'larının, PostGIS MVT/TileJSON, COG örnekleme ve `/api/v1/flood/*` salt okunur API uç noktalarının tam uygulaması.
- **Ön Koşul:** FL-7 `ACCEPTED`.
- **Kabul Ölçütü:** Tam birim/entegrasyon/güvenlik testleri, fail-closed capability testleri, `afet360_app` yalnız `SELECT` doğrulaması, OpenAPI şeması ihracı.

### FL-9 — Codex ile Profesyonel Frontend Geliştirme
- **Amaç:** `FLOOD_FRONTEND_HANDOFF.md` kapsamında 10 araştırma yüzeyinin (Flood Overview → Scientific Source Center) Codex tarafından Next.js + MapLibre ile geliştirilmesi.
- **Ön Koşul:** FL-8 `ACCEPTED` ve kullanıcı tarafından Codex devrinin onaylanması.
- **Kabul Ölçütü:** 10/10 yüzey, TR/EN, WCAG AA, Playwright E2E, sıfır sahte veri ve sıfır görsel taşma.

### FL-10 — Nihai Bilimsel ve Teknik Modül Kabulü
- **Amaç:** Bağımsız tekrarlanabilirlik koşusu, tam güvenlik/lisans denetimi, Graphify nihai güncellemesi ve kullanıcı kabulüyle modülün platform entegrasyonuna hazır hâle getirilmesi.
