# AFET360 — AVALANCHE-3 Kar Hattı Yüksekliği Araştırma Raporu

**Tarih:** 27 Aralık 2026 · **DEM Kaynağı:** AV-1R Copernicus DEM GLO-30 (30 m, `0 B` ek transfer) × Sentinel-2 L2A (20 m)

---

## 1. 200 m Yükselti Kuşağı Geçiş Sonuçları (`122` Yükselti Bandı)

| Pilot Bölge | Mevsim | Tarih | DEM Paftası | Statü | Tahmini Kar Hattı (m) |
| --- | --- | --- | --- | --- | ---: |
| Van / Bahçesaray | Kış | `2024-02-20` | `N38E042` | `SNOWLINE_RESEARCH_ESTIMATE_AVAILABLE` | **`1.687,1 m`** |
| Erzurum / Palandöken | Kış | `2024-02-11` | `N39E041` | `SNOWLINE_RESEARCH_ESTIMATE_AVAILABLE` | **`1.956,4 m`** |
| Toroslar / Aladağlar | Kış | `2024-02-24` | `N37E035` | `SNOWLINE_RESEARCH_ESTIMATE_AVAILABLE` | **`2.043,5 m`** |
| Bayburt / Üzengili | Kış | `2024-02-11` | `N40E040` | `SNOWLINE_INSUFFICIENT_SUPPORT` | `NULL` (alanın tamamı >%50 karlı) |
| Rize / Kaçkarlar | Kış | `2024-02-26` | `N40E041` | `SNOWLINE_INSUFFICIENT_SUPPORT` | `NULL` (alanın tamamı >%50 karlı) |
| Hakkâri / Cilo | Kış | `2024-03-11` | `N37E043` | `SNOWLINE_INSUFFICIENT_SUPPORT` | `NULL` (alanın tamamı >%50 karlı) |
| Tüm 6 Pilot | Yaz Kontrolü | Ağus. 2024 | — | `SNOWLINE_INSUFFICIENT_SUPPORT` | `NULL` (kar örtüsüz / <%50) |

- Bir bölgedeki en düşük kar pikseli asla kesin kar hattı olarak sunulmaz (`lowest_snow_pixel_is_snowline=false`).
- Yükseltiye bağlı %50 kar örtüsü geçişi desteklenmiyorsa `SNOWLINE_INSUFFICIENT_SUPPORT` atanır.
