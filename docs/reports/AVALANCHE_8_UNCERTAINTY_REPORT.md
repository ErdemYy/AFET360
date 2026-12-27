# AFET360 — AVALANCHE-8 Belirsizlik ve Bağımsız Örneklem Yeterliliği Raporu

**Tarih:** 27 Aralık 2026 · **Gerçek Veri Statüsü:** **`INSUFFICIENT_INDEPENDENT_SAMPLES`**

## 1. Bağımsız Örneklem Muhasebesi Kuralı

- Binlerce raster pikseli üzerinden yapay olarak büyütülen örneklem sayıları kesinlikle yasaktır (`pixel_count_inflation_prohibited = true`).
- Desteklenen bağımlılık-korumalı bootstrap şemaları (`compute_cluster_bootstrap_ci`):
  - `EVENT_GROUP_BOOTSTRAP`
  - `SEASON_BLOCK_BOOTSTRAP`
  - `SPATIAL_BLOCK_BOOTSTRAP`
- Bağımsız grup sayısı `min_independent_groups = 10` altındaysa %95 güven aralığı (`ci_95_lower`, `ci_95_upper`) **`NULL`** döndürülür.

## 2. 11 Kanonik Olayın Görev Bazlı Kullanılabilirliği

- Mekânsal PRA doğrulaması: `0` · Yayılım doğrulaması: `0` · Meteorolojik eşleştirme: `2` · Zamansal doğrulama: `6` · Belgelenmiş etki: `5` (hiçbiri `>= 10` bağımsız doğrulanmış pozitif+negatif grup eşiğini sağlamaz; gerçek veri GA üretilmemiştir).
