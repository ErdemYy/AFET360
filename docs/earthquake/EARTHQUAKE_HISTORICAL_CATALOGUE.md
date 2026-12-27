# AFET360 Deprem Modülü — Tarihsel Deprem Kataloğu ve Edinim Raporu (EQ-2)

**Sabitlenmiş Edinim Kesimi (`cutoff_at`):** `2026-11-27T16:00:00Z`  
**Snapshot Kimliği:** `eq2-aegean-v1` (yerel arşiv: `.local/research/earthquake/eq2-aegean-v1/`, Git ve Graphify dışında)  
**Otomatik Dış Veri Toplama:** `DISABLED`

---

## 1. Edinim Öncesi Envanter ve Kapsam Kararı

Büyük edinim öncesi resmî FDSN `/count` ve sınırlı sorgu uçlarıyla `eq-aoi-aegean-v1` (`25.0–31.5°E, 35.0–40.5°N`) ve `eq-aoi-mugla-offshore-v1` (`26.5–30.2°E, 35.8–38.0°N`) için aday hacimler ölçüldü:

| Sağlayıcı | 1970–1999 ($M \ge 5.0$) | 2000–cutoff ($M \ge 3.5$) | 2000–cutoff ($M \ge 3.0$) | Seçilen EQ-2 Formatı ve Lisans Kapısı |
| --- | --- | --- | --- | --- |
| **USGS** | 169 (ComCat tümü) | 4.214 | 7.150 | FDSN GeoJSON; istemci tarafı fail-closed `net=us` kamu malı kapısı (`CONTRIBUTOR_RIGHTS_UNVERIFIED` dışlanır). |
| **EMSC** | 3 (2004 öncesi arşiv boşluğu) | 7.814 | 30.941 | FDSN GeoJSON (`CC BY 4.0`, atıflı); 2004 öncesi tarihsel boşluk `availability gap` olarak raporlanır. |
| **ISC** | 130 (17,4 KiB) | ~7.823 (kompakt text) | — | Çok yıllı kapsam için kompakt FDSN Text (`isc-bulletin-text-v1`, ~123 B/olay); ayrıntılı QuakeML (`isc-bulletin-quakeml-v1`) doğrulama örneklemi için ayrı üründür. `ISC-CEL` kapalıdır. |

- **Minimum Magnitüd Filtresi Gerekçesi:** `2000–cutoff` için **`M >= 3.5`**, `1970–1999` bağlam penceresi için **`M >= 5.0`** seçilmiştir (`1970–1999` ile `2000+` kesişmez, 0 örtüşme). Bu filtre tüm 56 yıllık 3-sağlayıcı kataloğunu **7,69 MiB** ağ transferiyle (250 MiB bütçesinin %3,1'i) indirilebilir kılmıştır.
- **EQ-4 $M_c$ Etkisi (Açık Bilimsel Sınır):** `M >= 3.5` alt kesimi, bu snapshot üzerinden hesaplanacak herhangi bir $M_c$ kestirimini alttan $3.5$ ile sınırlar; kara içi $M_c < 3.5$ mikrosismisite incelemeleri `EQ-4` aşamasında ayrı alt-pencere edinimi gerektirir.

---

## 2. Gerçekleşen Tarihsel Edinim ve Kalite Özeti (`eq2-aegean-v1`)

| Metrik | Değer |
| --- | --- |
| Tamamlanan / Başarısız Batch | **33 / 0** (81 HTTP isteği, 204,91 sn, tek işçi) |
| Checkpoint Resume Doğrulaması | `already_completed=33`, `pending=0` (0 tekrar indirme) |
| Toplam Dış Ağ Transferi | **8.066.820 bayt (~7,69 MiB)** / 250 MiB bütçe |
| Ek Disk Kullanımı | **24.768.834 bayt (~23,62 MiB)** / 1 GiB bütçe |
| Tepe Python RAM | **173,19 MiB** |
| Toplam İzinli Sağlayıcı Kaydı | **19.582** (`EMSC: 7.330`, `ISC: 7.953`, `USGS net=us: 4.299`) |
| Hak Kapısıyla Dışlanan Kayıtlar | **84** (USGS ComCat 3. taraf katkıcıları — `CONTRIBUTOR_RIGHTS_UNVERIFIED`) |
| Mükerrer Sağlayıcı Event ID | **0** |
| Eksik Magnitüd / Eksik Derinlik | **0 / 1** (`null` korundu, 0 ile doldurulmadı) |
| Sabit Derinlik (`fixed_depth=true` / `unknown`) | **0 / 19.582** (özet GeoJSON/text formatlarında `depthType` yok → `null` korundu) |
| Eksik Yatay / Magnitüd Belirsizliği | **19.582 / 19.582** (kompakt formatlarda yok → `0` uydurulmadı) |
| İnceleme Durumu (`REVIEWED` / `UNKNOWN`) | **8.312 / 11.270** |
| Korunan Farklı Magnitüd Ölçeği Sayısı | **27** (`mb: 4925`, `ml: 3742`, `MD: 3279`, `MW: 1859`, `ML: 1844`, `md: 1356`, `Mw: 1239`, `mw: 278`, `Mws: 261`, `MS: 206`, `mww: 155`, `mwr: 131`, ...) |

### Dönem ve Alt-Bölge Kırılımı

| Dönem | Toplam Sağlayıcı Kaydı | EMSC | ISC | USGS (`net=us`) | Muğla Offshore (`eq-aoi-mugla-offshore-v1`) |
| --- | --- | --- | --- | --- | --- |
| **1970–1999 ($M \ge 5.0$ bağlam)** | 218 | 3 | 130 | 85 | 75 |
| **2000–cutoff ($M \ge 3.5$ birincil)** | 19.364 | 7.327 | 7.823 | 4.214 | 5.247 |
| **2010–cutoff (yüksek çöz. alt pencere)** | 10.777 | 4.482 | 4.528 | 1.767 | 2.854 |

> **Bilimsel Uyarılar:** Veri yokluğu sıfır deprem anlamına gelmez (ör. EMSC'de 2004 öncesi kayıt azlığı arşiv boşluğudur). Katalog tamlığı ($M_c$) analizi EQ-4'e bırakılmıştır.
