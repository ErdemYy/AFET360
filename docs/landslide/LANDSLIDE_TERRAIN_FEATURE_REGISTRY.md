# AFET360 — LS-3 / LS-5 Arazi Hazırlayıcı Faktör (Conditioning Feature) Kayıt Defteri

**Tarih:** 2026-12-16  
**Durum:** Yalnızca özellik hazırlık taslağı (`MODEL_NOT_TRAINED`, `negative_label_count = 0`)

## 1. Statik Arazi ve Toprak Özellikleri (Event-Independent Conditioning Covariates)

| Özellik ID | Sınıf | Birim | Native Çözünürlük | İşaret / Politikası | Bilimsel Sınırlama |
|---|---|---|---|---|---|
| `elevation` | `STATIC_TERRAIN` | `m` | `30 m` (GLO-30) | `EGM2008` | DSM (orman kanopisi ve binaları içerir; DTM değil) |
| `slope_deg` | `STATIC_TERRAIN` | `derece` | `30 m` (Horn 3×3) | `[0, 90]` | 30 m altındaki dik mikro-şevleri yumuşatır |
| `aspect_deg` | `STATIC_TERRAIN` | `derece` | `30 m` (Horn 3×3) | `NaN` (`slope < 0.01°`) | 0/360° dairesel süreksizlik; ML için `northness/eastness` kullan |
| `northness` / `eastness` | `STATIC_TERRAIN` | `birimsiz` | `30 m` | `[-1, 1]`, düz=`NaN` | Düzlükte tanımsız |
| `plan_curvature` | `STATIC_TERRAIN` | `m^-1` | `30 m` (Z&T 1987) | `+` sırt / `-` çukur | DSM gürültüsüne ve kanopi kenarlarına duyarlı |
| `profile_curvature` | `STATIC_TERRAIN` | `m^-1` | `30 m` (Z&T 1987) | `+` hızlanan / `-` yavaşlayan | DSM gürültüsüne duyarlı |
| `tri` | `STATIC_TERRAIN` | `m` | `30 m` (Riley 3×3) | `>= 0` | Ölçek bağımlı pürüzlülük |
| `tpi` | `STATIC_TERRAIN` | `m` | `30 m` (Weiss 3×3) | `+` sırt / `-` vadi | Pencere boyutuna duyarlı |
| `relative_relief` | `STATIC_TERRAIN` | `m` | `30 m` (5×5, 150 m) | `>= 0` | Yerel rölyef; havza ölçeği düşüşünü yansıtmaz |
| `twi` | `STATIC_TERRAIN` | `ln(m)` | `30 m` (D8) | `tan(slope) >= tan(0.001)` | Topografik indeks; gözlenmiş toprak nemi DEĞİL |
| `spi` | `STATIC_TERRAIN` | `m^2/m` | `30 m` (D8) | `>= 0` | Aşındırma gücü vekili; nehir debisi DEĞİL |
| `drainage_distance_m` | `STATIC_TERRAIN` | `m` | `30 m` (`FA>=100`) | `>= 0` | Kanal başlangıç eşiğine bağımlı |
| `drainage_density_km_per_km2` | `STATIC_TERRAIN` | `km/km²` | `30 m` (17×17) | `>= 0` | Kanal başlangıç eşiğine bağımlı |
| `sg_{clay,sand,silt,bdod}_{0_5,30_60}_{mean,Q005,Q095}` | `STATIC_SOIL` | `%`, `g/cm³` | **`250 m` (native)** | **30 m resample YOK** | İstatistiksel tahmin; geoteknik parametreye dönüştürülmez |

## 2. Sızıntı Önleme ve LS-5 Modelleme Sınırları

- **Statik vs Tetikleyici Ayrımı:** Yağış epizotları, öncül toprak nemi ve sismik PGA (LS-4) kesinlikle `EVENT_TRIGGER` sınıfında ayrı tutulacaktır.
- **Gelecek Bilgi Sızıntısı Yasağı:** Olay tarihinden sonraki arazi örtüsü/NDVI/yapılaşma katmanları geçmiş olaylara bağlanamaz.
- **Epizot Gruplaması:** `Dogankent_2020` (`%58,4`) baskınlığını önlemek için LS-5'te `episode-group weighting` ve `leave-one-event-out` doğrulaması uygulanacaktır.
- **Holdout Koruması:** Holdout bölgeleri özellik seçimi veya eşik ayarı için kullanılamaz.
- **Eksik Katmanlar:** MTA litoloji (`PURCHASE_REQUIRED`), AFAD (`LICENSE_REVIEW_REQUIRED`), MGM (`PURCHASE_REQUIRED`) ve EGMS (`NO_TURKEY_COVERAGE`) açık engel olarak korunur.
