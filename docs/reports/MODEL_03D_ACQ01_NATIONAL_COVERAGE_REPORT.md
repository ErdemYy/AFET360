# AFET360 — MODEL-03D-ACQ-01: Ulusal Kapsam ve Sınır Aşan Havza Raporu

- **Tarih:** 1 Ocak 2027
- **Grid Kapsamı:** `lat 34,025..43,975°N`, `lon 23,025..47,975°E` (`200 × 500 = 100.000` hücre, `%68,90` kara = `~68.900` kara hücresi)

---

## 1. 81 İl, L6/L8 ve Sınır Aşan Havza Kapsamı

- **81 İl:** `81/81` ilin tamamı `smoke_2024_07` NetCDF grid sınırları içindedir (`780.043,46 km²`).
- **HydroBASINS L6 (`239` havza) & L8 (`2.416` alt havza — sıfır çift sayım):**
  - L6: `235/239 (%98,33)` havza `>= 500 km²` GloFAS temsil yeterliliğine sahiptir (`3` marjinal, `1` sub-grid).
  - L8: `1.789/2.416 (%74,05)` alt havza `>= 500 km²` temsil yeterliliğine sahiptir (`583` marjinal, `44` sub-grid).
- **Sınır Aşan Havzalar (`[34..44°N, 23..48°E]`):** Meriç/Evros (Bulgaristan–Yunanistan), Fırat–Dicle (Suriye–Irak), Aras/Çoruh (Gürcistan–Ermenistan–İran) ve Asi (Suriye) koridorları tam memba/mansap bağlamıyla kapsanmıştır.
- **Gerçek Durum Dürüstlüğü:** Şu an yalnızca `2024-07` (`1` ay) smoke verisi mevcuttur (`0/46` yıllık ulusal paket); dolayısıyla 81 ilde tam ulusal GloFAS v5 arşivi henüz tamamlanmamıştır ve `FL-P1..P4` **`OPERATIONAL_BLOCKED`** statüsü korunmaktadır.
