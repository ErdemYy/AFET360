# AFET360 — AVALANCHE-2 Mekânsal Belirsizlik ve Geometri Raporu (`AVALANCHE_2_SPATIAL_UNCERTAINTY_REPORT`)

**Tarih:** 26 Aralık 2026 · **Faz:** `AVALANCHE-2`

---

## 1. Geometri Sınıfı Dağılımı (`11` Kanonik Olay)

| Geometri Sınıfı | Olay Sayısı | Doğrulanmış Başlangıç Zonu mu? | Açıklama |
| --- | --- | --- | --- |
| `SETTLEMENT_CENTROID` | `7` | **Hayır (`False`)** | Üzengili (`40.491667°N, 40.383333°E`, 3 olay) ve Yaylaönü (`40.587500°N, 40.300000°E`, 4 olay). Yayında köy koordinatları verilmiş olup başlangıç noktası değil etki/yerleşim merkezidir. |
| `ADMIN_PROVINCE_ONLY` | `4` | **Hayır (`False`)** | Zigana Geçidi (`TR-61`), Demirkazık (`TR-51`), Kastamonu (`TR-37`, 2 olay). Kaynakta koordinat bulunmadığından `latitude_deg = NULL, longitude_deg = NULL`; il merkezi uydurulmamıştır. |
| `POINT_RELEASE` / `RELEASE_POLYGON` | `0` | — | Açık lisanslı vektör başlangıç poligonu AV-2 kaynaklarında mevcut değildir. |

- **Uydurma Koordinat Yasağı:** `coordinates_fabricated = false` (SQL `CHECK` constraint ile zorlanır).
- **Poligon Kanıtı:** `has_verified_polygon_geometry = false` ve `geometry_sha256 = NULL` (gerçek vektör dosyası olmadan hash uydurulmamıştır).
