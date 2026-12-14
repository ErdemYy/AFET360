# AFET360 — FL-2A Kontrollü Gerçek Veri Edinimi Raporu

**Tarih:** 14 Aralık 2026  
**Ajan:** Google Antigravity  
**Dal / PR:** `antigravity/flood-fl2-historical-events` · Draft PR #11  
**Gerçek Veri Durumu:** **`PARTIALLY_ACQUIRED`** *(Açık ve lisansı doğrulanmış DFO Global Flood Records v0.9.0 ve Copernicus EMS Rapid Mapping kamu aktivasyonları edinildi; Global Flood Database v1 GEE kimlik doğrulaması nedeniyle `AUTH_REQUIRED` olarak metadata düzeyinde bırakıldı; AFAD/DSİ/MGM/EM-DAT kısıtlı kaynaklarına dokunulmadı.)*

---

## 1. Edinim Özeti (Toplam `5,03 MiB <= 2,00 GiB` Sınırı)

Ham dosyalar `.gitignore` kapsamındaki `.local/research/flood/fl2/acquisitions/` dizininde saklanır ve Git'e eklenmez.

| Kaynak (`source_id`) | Yöntem | Edinilen Hacim | Lisans Doğrulaması | Türkiye Kapsamı | Durum |
| --- | --- | ---: | --- | --- | --- |
| `dfo_global_flood_records_2026` | Zenodo API (`19288171`) — `LICENSE.txt`, `CITATION.cff`, `Global_Flood_Records.csv`, `Global_Flood_Records.gpkg` | `4,93 MiB` | **`CC0 1.0 Universal`** (`LICENSE.txt` ve `CITATION.cff` ile doğrulandı) | `5.503` küresel kayıttan **`61` Türkiye** + **`31` sınır aşan komşu** (ayrı sınıflandırıldı) | `ACQUIRED_AND_VALIDATED` |
| `cems_rapid_mapping` | Resmî kamu API (`activations/api/activations/?format=json&limit=100`, `1.073` kamu aktivasyonu tarandı) | `~18 KiB` | Copernicus EMS Terms & Conditions (yalnız kamu aktivasyonları, atıf zorunlu) | **`2` kamu Türkiye taşkın aktivasyonu** (`6` toplam ürün — ayrı sayıldı) | `ACQUIRED_AND_VALIDATED` |
| `dfo_global_flood_db` | `README_GFD.pdf` metadata kontrolü | `98,7 KiB` | **`CC BY-NC 4.0`** (ticari olmayan kullanım; Tellman vd., 2021) | GEE raster dışa aktarımı `AUTH_REQUIRED` (913 raster indirilmedi, yetki aşılmadı) | `METADATA_ONLY (AUTH_REQUIRED)` |

---

## 2. CSV vs. GeoPackage Karşılaştırması (`dfo_global_flood_records_2026`)

- `Global_Flood_Records.csv`: **5.503 satır**, 12 sütun (`Glide ﹟`: 5.013 eksik, `Main Cause`: 47 eksik, `Source`: 2 eksik, tarih/ülke/alan: 0 eksik).
- `Global_Flood_Records.gpkg` (`combined_floods` katmanı): **5.503 satır**, 17 sütun (`geom` + `SubdivisionName` + `Duration` + `Notes` dahil, 1-to-1 satır sayısı tutarlı).
- DFO GPKG poligonları geniş bölgesel/havza ölçeğinde olduğundan `spatial_precision = "BASIN_AREA"` olarak sınıflandırıldı; asla kesin uydu taşkın sınırı (`EXACT_POLYGON`) gibi sunulmadı.
