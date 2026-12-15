# AFET360 — Codex Frontend Devir Teslim Gereksinimleri (Sel ve Taşkın Modülü)

**Sürüm:** 1.0 (Phase FL-0 — Yalnızca Handoff Spesifikasyonu; FL-0'da frontend uygulanmaz)  
**Tarih:** 12 Aralık 2026  
**Hedef Ajan:** Codex (Phase FL-9'da kullanıcı açık onayıyla başlatılır)  
**Bağlı Tasarım Sistemi:** [Frontend Tasarım Sistemi](../FRONTEND_DESIGN_SYSTEM.md) · [Harita Katman Sözleşmeleri](../MAP_LAYER_CONTRACTS.md)

---

## 1. Tasarım ve Bilimsel UX İlkeleri

- Mevcut AFET360 platformunun yüksek görsel kalitesi ve koyu/açık tema tutarlılığı korunurken, Sel ve Taşkın modülü için özgün bir **hidrolojik görsel kimlik** (su/akış hiyerarşisi, renk körlüğü uyumlu mavi-camgöbeği-çivit ölçekleri, belirsizlik tarama desenleri) tasarlanacaktır.
- **Sıfır Sahte Veri Kuralı:** Arayüzde rastgele/uydurma debi, derinlik veya olasılık üretilmez. Backend `NOT_AVAILABLE` veya `INSUFFICIENT_DATA` döndüğünde ekran dürüst, bilgilendirici boş/kısıtlı durum bileşeni gösterir.
- **Kalıcı Bilimsel Sınır Rozeti:** Her öngörü, duyarlılık ve simülasyon ekranında çıktı sınıfı (`OBSERVED`, `SUSCEPTIBILITY`, `REANALYSIS`, `PROBABILISTIC_FORECAST`, `HYPOTHETICAL_SIMULATION`) ve *"Resmî AFAD/MGM/DSİ uyarısı değildir"* bilimsel etiketi görünür kalır.
- **İki Dilli Destek ve Erişilebilirlik:** TR/EN tam dil desteği, klavye navigasyonu, WCAG 2.1 AA kontrast ve ekran okuyucu uyumlu veri tabloları.

---

## 2. Planlanan 10 Araştırma Yüzeyi (Surfaces 01–10)

| # | Yüzey Adı | Birincil Bileşenler ve Harita Katmanları | Tükettiği API Uç Noktaları | Zorunlu Durum / Kısıt Gösterimi |
| --- | --- | --- | --- | --- |
| **01** | **Flood Overview** | 81 il / 25 havza ulusal özet haritası, yetenek matrisi, tarihsel özet, kaynak tazeliği, pilot havza hızlı geçişi | `/capabilities`, `/overview`, `/basins`, `/sources` | Pilot vs. ulusal kapsama rozeti, `RESTRICTED` kaynak uyarısı |
| **02** | **Flood Atlas** | Etkileşimli MapLibre haritası: 25 havza, alt havza, akarsu ağı (MVT), tarihsel olaylar, taşkın yayılımı, il/havza/zaman filtreleri | `/tiles/*`, `/basins`, `/catchments`, `/historical-events`, `/flood-extent` | Olay güven düzeyi ve `UNKNOWN` kapsama uyarısı |
| **03** | **Meteorology Laboratory** | Havza yağış birikimi, 3/7/14/30g öncül yağış (API), toprak nemi, kar erimesi, tarihsel karşılaştırma grafikleri | `/meteorology` | `RETROSPECTIVE_REANALYSIS` etiketi, kaba grid yumuşatma notu |
| **04** | **Hydrology Laboratory** | Nehir debisi hidrografları, dönüş periyodu eşikleri ($Q_2/Q_5/Q_{20}$), topluluk bantları (`p10/p50/p90`) | `/discharge`, `/basins` | `OBSERVED_GAUGE` vs. `MODEL_VIRTUAL_NODE` (GloFAS) kesin ayrımı |
| **05** | **Satellite Observation Studio** | SAR/GFM taşkın yayılımı, olay öncesi/sonrası karşılaştırma (swipe), JRC kalıcı su maskesi, `exclusion_mask` katmanı | `/flood-extent`, `/observation-coverage` | "Eksik gözlem != kuru alan" açıklaması, GFM olasılık bandı |
| **06** | **Susceptibility Laboratory** | HAND, TWI, eğim, geçirimsizlik, toprak katmanları; duyarlılık haritası, nokta örnekleme, özellik katkısı, belirsizlik | `/susceptibility`, `/raster/sample`, `/uncertainty` | "Duyarlılık != kısa vadeli tahmin / tam afet riski" sabit uyarısı |
| **07** | **Forecast Research Center** | Yalnız doğrulanmış havza/ufuklarda öngörü grafikleri, eşik aşım olasılığı, topluluk dağılımı, tazelik, güvenilirlik | `/forecasts`, `/uncertainty`, `/capabilities` | Doğrulanmamış ufuk/havzada fail-closed `NOT_AVAILABLE` görünümü |
| **08** | **Hydraulic Scenario Studio** | Pilot vadi 3B/2B arazi görünümü, senaryo parametre seçici, koşullu yayılım ve simüle su derinliği | `/scenarios`, `/raster/sample` | Kalıcı `HYPOTHETICAL_SIMULATION` filigranı ve DSM/batimetri sınırı |
| **09** | **Scientific Evaluation Center** | Model karşılaştırma tablosu, havza-blok CV vs. rastgele split kıyası, güvenilirlik diyagramı, olay bazlı performans | `/evaluation`, `/uncertainty` | Bootstrap %95 GA ve sızıntı denetim rozeti |
| **10** | **Scientific Source Center** | 29 kaynaklık veri sicili, 51 doğrulanmış DOI referansı, lisanslar, köken (provenance), tekrarlanabilirlik manifesti | `/sources`, `/methodology` | Canlı doğrulama statü filtreleri ve atıf dışa aktarma |

---

## 3. Gelecek Görsel Kabul Ölçütleri (FL-9 İçin)

1. Next.js same-origin allowlist proxy üzerinden yalnız `/api/v1/flood/*` erişimi (doğrudan tarayıcıdan harici bilimsel API çağrısı yasak).
2. Masaüstü (`1440×900`), tablet (`1024×768`) ve mobil (`390×844`) kırılımlarında sıfır taşma ve sıfır konsol/HTTP hatası.
3. Tüm 10 yüzeyde `loading`, `empty`, `error`, `stale` ve `NOT_AVAILABLE` durumlarının Playwright E2E ile doğrulanması.
4. Mevcut Muğla yangın ve deprem arayüzlerinin hiç bozulmaması.

## FL-FE-01 arayüzü

PR #12 exact-head tabanlı frontend, ana haritanın Sel bağlantısından veya `/flood` üzerinden açılır. BFF `/api/flood/*`, ulusal harita ve katalog için geçerli FL-3R GET sözleşmelerine bağlanır. Ortam için mevcut sunucu tarafı `AFET360_WEB_API_BASE_URL` ayarı kullanılır. Altı rota, veri sınırları ve kullanıcı kabulü [frontend raporunda](../reports/FL_FE_01_FRONTEND_REPORT.md) kayıtlıdır.
