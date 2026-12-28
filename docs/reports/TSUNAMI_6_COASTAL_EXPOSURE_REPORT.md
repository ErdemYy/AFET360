# AFET360 — TSUNAMI-6 Kıyı Nüfus, Bina ve Altyapı Maruziyeti Araştırma Raporu (`TSUNAMI_6_COASTAL_EXPOSURE_REPORT.md`)

**Tarih:** 28 Aralık 2026 · **Faz:** `TSUNAMI-6` · **Ürün Sınıfı:** **`COASTAL_BUFFER_RESEARCH_EXPOSURE_NON_SCENARIO`**
**Bilimsel Statü:** `casualty_prediction_active=false` · `building_damage_prediction_active=false` · `economic_loss_prediction_active=false` · `official_tsunami_hazard_zone=false`

## 1. Gerçek Maruziyet Kaynakları ve Lisans Koruması

- **WorldPop 2020 UN-adjusted Constrained Türkiye (100 m, `CC-BY-4.0`):** Mevcut yerel arşiv salt okunur yeniden kullanıldı (**`0 B`** dış transfer, kütle-korunumlu doğrudan piksel toplamı).
- **OpenStreetMap Overpass (`ODbL-1.0`):** 3 kıyı pilot şeridi için kontrollü bina, yol, yerleşim ve kamuya açık altyapı edinimi (**`10,1759 MiB <= 150 MiB`** transfer; benzersiz OSM kimlikleri + WGS84 geodezik alan/uzunluk).

## 2. Pilot Kıyı Şeridi Araştırma Bindirmesi (Senaryo Dışı — Taşkın Sınırı DEĞİLDİR)

| Pilot Kıyı Şeridi | İl | WorldPop 2020 Nüfus Bindirmesi | Benzersiz OSM Bina | Geodezik Yol Uzunluğu (m) | OSM Durumu |
| --- | --- | ---: | ---: | ---: | --- |
| `sigacik_seferihisar_coastal_strip` | TR-35 | 2.679,98 | 3.330 | 167.494,08 | `ACQUIRED_VERIFIED` |
| `bodrum_marina_gumbet_coastal_strip` | TR-48 | 34.274,24 | 1.616 | 238.611,57 | `ACQUIRED_VERIFIED` |
| `istanbul_yenikapi_coastal_strip` | TR-34 | 66.474,34 | 7.039 | 178.922,14 | `ACQUIRED_VERIFIED` |

> [!IMPORTANT]
> Doğrulanmış fiziksel kıyı taşkını geometrisi bulunmadığından (`INUNDATION_MODEL_BLOCKED_INPUTS`), bu sayılar kesin tsunamiye maruz kalmış veya risk altındaki nüfus değildir; ayrıca WorldPop 2020 gece yerleşik nüfus tahmini olduğundan yaz turizmi, geçici sahil/marina yoğunluğu ve anlık doluluk eksiklikleri açıkça beyan edilmiştir. Nüfus maruziyeti can kaybı tahmini, bina maruziyeti bina hasarı tahmini **değildir**.

## 3. Altyapı ve Kaynak Kullanımı

- **Transfer:** **`10,1759 MiB <= 150 MiB`** · **Peak OS RSS:** **`263,84 MiB`** · **Süre:** `10,32 s` · **Master SHA-256:** `76a1d971060b1370a3cbfa24bb7c170ba41592cf247b1088707f81b4218c27b0`
- **Migration:** `ts_0008_ts6_coastal_exposure` (`48` tablo, `0 BYTEA`, SELECT-only) · **API:** **`52`** GET (`+4`) · **Frontend (`apps/web/`):** `0`.
