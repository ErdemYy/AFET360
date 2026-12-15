# AFET360 — FL-2 Tarihsel Taşkın Veri Kaynakları Araştırma Raporu

**Tarih:** 14 Aralık 2026  
**Ajan:** Google Antigravity  
**Dal:** `antigravity/flood-fl2-historical-events` (taban: PR #10 `7cfd30b`)  
**Veri Edinimi Durumu:** **`NOT_ACQUIRED`** *(FL-2 kapsamında toplu harici veri indirme, ücretli satın alma veya hesap açma yapılmadı; yalnızca kaynak araştırması, lisans/erişim incelemesi ve makine-okunur sicil kuruldu.)*

---

## 1. Aday Kaynak Envanteri (10 Kurumsal ve Bilimsel Kaynak)

Makine-okunur kaynak sicili: `apps/api/afet360_api/flood/event_contracts.py` (`HISTORICAL_FLOOD_DATA_SOURCES`) ve PostGIS `flood.flood_data_sources`.

| `source_id` | Kurum | Veri Seti | Kategori | Coğrafi Kapsam | Tarih Aralığı | Konum Hassasiyeti | Zaman Hassasiyeti | Erişim Yöntemi | Lisans & Yeniden Dağıtım | Güvenilirlik | Aktarım Durumu |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `tr_afad_tabb` | AFAD | TABB Taşkın/Sel Arşivi | `OFFICIAL_NATIONAL` | Türkiye (81 il) | 1900–günümüz | `ADMIN_AREA` / `APPROXIMATE_POINT` | `DAY` / `DATE_RANGE` | Web portalı (FL-0 TLS issuer hatası, açık API yok) | Kurumsal — izin olmadan yeniden dağıtım yasak | Yüksek (bildirim yanlılığı var) | `UNAVAILABLE` |
| `tr_dsi_flood_records` | DSİ | Taşkın Kayıtları & AGİ | `OFFICIAL_NATIONAL` | Türkiye (25 havza) | 1950–günümüz | `EXACT_POINT` / `BASIN_AREA` | `DAY` / `MONTH` / `YEAR` | Kurumsal başvuru / PDF | Kurumsal kısıtlı — protokol gerekli | Yüksek | `RESTRICTED` |
| `tr_mgm_severe_events` | MGM | Şiddetli Hava & Aşırı Yağış | `OFFICIAL_NATIONAL` | Türkiye (istasyon/il) | 1960–günümüz | `EXACT_POINT` / `ADMIN_AREA` | `HOUR` / `DAY` | Kurumsal veri talebi | Kurumsal kısıtlı | Yüksek (yağış != taşkın ispatı) | `RESTRICTED` |
| `tr_sygm_basin_plans` | SYGM | 25 Havza Taşkın Yönetim Planları | `OFFICIAL_NATIONAL` | Türkiye (25 havza) | ~1955–2020 | `BASIN_AREA` / `ADMIN_AREA` | `DAY` / `YEAR` / `DATE_RANGE` | Kamu PDF raporları (insan doğrulamalı çıkarım) | Kamu raporu — yalnız metadata/atıf | Yüksek | `METADATA_VERIFIED_ONLY` |
| `cems_rapid_mapping` | Copernicus EMS | Rapid Mapping (EMSR) | `OFFICIAL_INTERNATIONAL` | Küresel (Türkiye büyük afetler) | 2012–günümüz | `EXACT_POLYGON` (uydu izi) | `EXACT_TIMESTAMP` / `DAY` | CEMS Portal / GeoJSON / SHP | Copernicus Licence (atıfla açık) | Yüksek (ağır seçim yanlılığı) | `METADATA_VERIFIED_ONLY` |
| `copernicus_efas` | Copernicus EFAS | EFAS Bildirim & Raporlar | `OFFICIAL_INTERNATIONAL` | Avrupa / kısmi TR havzaları | 2012–günümüz | `BASIN_AREA` / `APPROXIMATE_POINT` | `HOUR` / `DAY` | EWDS/CDS API (hesap gerekli) | Copernicus Licence (EFAS şartlı) | Orta-Yüksek (TR kısmi) | `AUTH_REQUIRED` |
| `gdacs_flood_alerts` | GDACS (UN/EC) | Global Flood Alerts | `OFFICIAL_INTERNATIONAL` | Küresel (yüksek etki eşiği) | 2004–günümüz | `APPROXIMATE_POINT` / `BASIN_AREA` | `DAY` / `DATE_RANGE` | REST/GeoJSON/RSS | Lisans incelemesi gerekli | Orta (küçük olayları kaçırır) | `LICENSE_REVIEW_REQUIRED` |
| `dfo_global_flood_db` | DFO / Cloud to Street | Global Flood Database v1 | `SCIENTIFIC_RESEARCH` | Küresel (MODIS 250 m) | 2000–2018 | `EXACT_POLYGON` (250 m MODIS) | `DAY` / `DATE_RANGE` | GEE / Portal / CSV | CC BY-NC 4.0 (GFD v1, ticari olmayan) | Orta-Yüksek (dar vadi/bulut körlüğü) | `METADATA_VERIFIED_ONLY` |
| `cred_emdat` | CRED (UCLouvain) | EM-DAT Flood Subset | `SCIENTIFIC_RESEARCH` | Küresel (TR büyük afetler) | 1900–günümüz | `ADMIN_AREA` (metin, poligon yok) | `DAY` / `MONTH` / `YEAR` | Kayıtlı akademik hesap (XLSX/CSV) | Non-Commercial Academic — **yeniden dağıtım yasak** | Yüksek (yüksek etki eşiği) | `AUTH_REQUIRED` |
| `peer_reviewed_tr_flood_lit` | Hakemli Literatür | Koç & Thieken 2018; Haltas 2020; Baycan 2025 | `SCIENTIFIC_RESEARCH` | Türkiye + pilot havzalar | 1960–2024 | `ADMIN_AREA` / `BASIN_AREA` / `EXACT_POINT` | `DAY` / `MONTH` / `YEAR` | DOI tabanlı insan doğrulamalı metadata | Yayıncı telifi — yalnız bibliyografik metadata | Yüksek (kapsam sınırlı) | `METADATA_VERIFIED_ONLY` |

---

## 2. Temel Bilimsel ve Hukuki Sınırlar

- **Eksik kayıt != taşkın yok:** Tüm kaynaklar bildirim, uydu bulutluluğu veya etki eşiği yanlılığı taşır.
- **Lisans & Telif:** `cred_emdat`, `tr_afad_tabb`, `tr_dsi_flood_records` ve `tr_mgm_severe_events` açık yeniden dağıtım hakkı taşımaz; tam belgeler veya korumalı içerikler yeniden yayımlanmaz.
- **Sonraki Onaylı Adım:** Gerçek olay aktarımı için açık kullanıcı onayıyla ilk kontrollü edinim adayları `cems_rapid_mapping` (Copernicus Licence) ve `dfo_global_flood_db` (CC BY 4.0) olacaktır.
