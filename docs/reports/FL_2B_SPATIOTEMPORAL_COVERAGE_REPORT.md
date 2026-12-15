# AFET360 — FL-2B Mekânsal-Zamansal Kapsam Raporu

**Tarih:** 14 Aralık 2026  
**Veri Kaynağı:** `.local/research/flood/fl2/processed/fl2b_real_catalog_summary.json` (`63` gerçek Türkiye kaynağı kaydı, `1988–2023`)

---

## 1. Zamansal Dağılım (`1988–2023`, `0` Eksik Başlangıç Tarihi)

- **Dönem:** `1988` – `2023` (`36` yıllık aralıkta `26` yılda en az 1 kayıt).
- **En yoğun yıllar:** `1997` (5), `2001` (5), `2003` (4), `2009` (4), `2023` (4).
- **Mevsimsellik (Aylık):** Aralık (**9**), Haziran (**8**), Temmuz (**8**), Ağustos (**7**), Mayıs (**6**), Mart (**5**), Ocak (**4**), Şubat (**4**), Ekim (**4**), Eylül (**3**), Kasım (**3**), Nisan (**2**).
- **Zaman Hassasiyeti:** `DAY`: **61**, `EXACT_TIMESTAMP`: **2**, `UNKNOWN`: **0**.

---

## 2. Mekânsal Kapsam ve Bildirim/Ölçek Yanlılığı

- **İller:** DFO'nun geniş havza/bölge poligonları (`spatial_precision = BASIN_AREA`) toplam **81/81** ille kesişmektedir; en sık kesişen iller: Erzurum (`25`: 12), Trabzon (`61`: 11), Balıkesir (`10`: 11), Tokat (`60`: 11), Sivas (`58`: 10), Bayburt (`69`: 10), İzmir (`35`: 10), Manisa (`45`: 10), Giresun (`28`: 9), Gümüşhane (`29`: 9).
- **Resmî 25 SYGM Havzası (temsili merkez ataması):** **19 / 25** havzada kayıt mevcut (en yoğun: Doğu Karadeniz `22`: 8, Kuzey Ege `04`: 6, Meriç-Ergene `01`: 5, Marmara `02`: 5, Fırat-Dicle `21`: 5, Van Gölü `25`: 5). **6 havzada kayıt olmaması o havzalarda taşkın yaşanmadığı anlamına gelmez.**
- **HydroBASINS L6 Alternatif Geometri Kesişimi:** **63 / 63** kayıt HydroBASINS L6 ile kesişmektedir.
- **Konum Hassasiyeti:** `BASIN_AREA`: **61**, `APPROXIMATE_POINT`: **2**, `EXACT_POLYGON`: **0** *(uyarı: DFO poligonları kaba etki alanlarıdır, kesin su basma sınırı değildir)*.
- **Olay Türü:** `RIVERINE_FLOOD`: **39**, `FLASH_FLOOD`: **24**.


---

> [!IMPORTANT]
> **FL-2C Düzeltme Notu (2026-12-15, Revizyon `FL-2C-v1`):**
> - Önceki `19/25 resmî havza` (nearest-centroid) ve `81 il kapsama` yorumları **SUPERSEDED** edilmiştir.
> - Düzeltilmiş kapsam: `authoritative_official_basins_assigned = 0` (SYGM poligonları `NOT_AVAILABLE`), `hydrobasins_l6_candidate_intersecting_records = 63` (`HYDROBASINS_L6_CANDIDATE_INTERSECTION`), `candidate_provinces_intersected = 81` (`COARSE_REGION_INTERSECTION_CANDIDATE`), `verified_affected_provinces = 0`.
> - Ayrıntılar: `docs/reports/FL_2C_SPATIAL_AND_EVENT_TYPE_SEMANTICS_REPORT.md`.
